// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R002
// Implements: architecture/reference/conversational-employment-workspace.md §9A.2 Creation
// Constitutional basis: C-059 (Implementation Traceability), C-023, C-026, ADR-057

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The Demo defect: a Trial was admitted and business.employment_workspace_versions stayed empty. This admits Trials
/// through the real relationship service on the real tables and writes the workspace as the application role under
/// forced row security.
/// </summary>
public sealed class EmploymentWorkspacePostgresIntegrationTests : IAsyncLifetime
{
    private const string AgentType = "DIGITAL_MARKETING_LOCAL_SERVICE";
    private static readonly string Password = Guid.NewGuid().ToString("N");
    private PostgreSqlContainer? _container;
    private string _ownerConnectionString = string.Empty;
    private string _businessConnectionString = string.Empty;
    private PooledDbContextFactory<EmploymentRelationshipDbContext> _factory = null!;

    public async Task InitializeAsync()
    {
        _container = new PostgreSqlBuilder("pgvector/pgvector:pg16")
            .WithDatabase("waooaw")
            .WithUsername("waooaw")
            .WithPassword(Password)
            .Build();
        await _container.StartAsync();
        _ownerConnectionString = _container.GetConnectionString();
        _businessConnectionString = new NpgsqlConnectionStringBuilder(_ownerConnectionString)
        {
            Username = "business_app",
            Password = Password,
        }.ConnectionString;
        await using var connection = new NpgsqlConnection(_ownerConnectionString);
        await connection.OpenAsync();
        await ExecuteAsync(
            connection,
            $"""
            CREATE SCHEMA business; CREATE SCHEMA payload_store; CREATE SCHEMA professional;
            CREATE ROLE business_app LOGIN PASSWORD '{Password}';
            CREATE ROLE runtime_app; CREATE ROLE ai_runtime_app; CREATE ROLE wbe_app;
            CREATE ROLE domain_adapter_app;
            GRANT USAGE ON SCHEMA business TO business_app;
            """
        );
        await ExecuteFileAsync(
            connection,
            "infrastructure/postgres/init/19-ae01-employment-relationship.sql"
        );
        await ExecuteAsync(
            connection,
            "ALTER TABLE business.employment_relationships ADD COLUMN acquisition_mode VARCHAR(8);"
        );
        foreach (
            var file in new[]
            {
                "20b-ae01-context-configuration.sql",
                "25-agent-admission.sql",
                "31-agent-instance-binding.sql",
                "21-conversation-core.sql",
                "36-wc095-operational-mandates.sql",
                "51-wc112-acquisition-contract-transfer.sql",
                "53-wc115-conversational-employment.sql",
            }
        )
            await ExecuteFileAsync(connection, $"infrastructure/postgres/init/{file}");
        _factory = new PooledDbContextFactory<EmploymentRelationshipDbContext>(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(_ownerConnectionString)
                .Options
        );
    }

    public async Task DisposeAsync()
    {
        if (_container is not null)
            await _container.DisposeAsync();
    }

    // A new service instance stands for a restarted or second replica: nothing is cached in memory.
    private EmploymentWorkspaceBootstrapper Replica(
        out ConversationalEmploymentService employment,
        bool withExperience = true
    )
    {
        employment = new ConversationalEmploymentService(
            new PostgresConversationalEmploymentPersistence(_businessConnectionString)
        );
        var manifests = new Mock<IAdmittedExperienceManifestSource>();
        manifests
            .Setup(item =>
                item.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>())
            )
            .ReturnsAsync(() =>
                withExperience
                    ? JsonDocument.Parse(
                        File.ReadAllText(
                            RepositoryPaths.Resolve(
                                "src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json"
                            )
                        )
                    )
                    : null
            );
        return new EmploymentWorkspaceBootstrapper(
            employment,
            manifests.Object,
            Microsoft.Extensions.Options.Options.Create(
                new EmploymentWorkspaceOptions
                {
                    AdmittedManifests =
                    [
                        new AdmittedManifestBinding
                        {
                            AgentType = AgentType,
                            AgentVersion = "1.0.0",
                            ManifestVersion = "1.2.0",
                        },
                    ],
                }
            ),
            TimeProvider.System,
            NullLogger<EmploymentWorkspaceBootstrapper>.Instance
        );
    }

    private async Task<EmploymentRelationship> AdmitTrialAsync(Guid tenantId)
    {
        var relationships = new EmploymentRelationshipService(
            _factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var admission = new AgentAdmission
        {
            TenantId = tenantId,
            ProfessionalTypeId = AgentType,
            ProfessionalVersion = "1.0.0",
            OwnerSubjectId = Guid.NewGuid(),
            State = AgentAdmissionState.Active,
        };
        await using (var seed = await _factory.CreateDbContextAsync())
        {
            seed.AgentAdmissions.Add(admission);
            await seed.SaveChangesAsync();
        }
        var admitted = await relationships.AdmitFromAcquisitionAsync(
            tenantId,
            Guid.NewGuid(),
            Guid.NewGuid(),
            AgentType,
            admission.AdmissionId,
            "1.0.0",
            Guid.NewGuid(),
            new RelationshipAcquisitionEvidence(
                Guid.NewGuid(),
                "TRIAL",
                "marketplace-r1",
                "terms-v1",
                new string('a', 64),
                DateTimeOffset.UtcNow
            ),
            CancellationToken.None
        );
        return admitted.Relationship;
    }

    private static EmploymentWorkspaceCaller Caller() =>
        new(Guid.NewGuid().ToString(), "EVALUATOR", Guid.NewGuid().ToString("D"));

    private static Mock<IAdmittedExperienceManifestSource> RealManifestSource()
    {
        var manifests = new Mock<IAdmittedExperienceManifestSource>();
        manifests
            .Setup(item =>
                item.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>())
            )
            .ReturnsAsync(() =>
                JsonDocument.Parse(
                    File.ReadAllText(
                        RepositoryPaths.Resolve(
                            "src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json"
                        )
                    )
                )
            );
        return manifests;
    }

    // The agent's real admission record and its skill bindings, as the admission service stores them.
    private async Task SeedRealAdmissionRecordAsync(
        Guid tenantId,
        EmploymentRelationship relationship
    )
    {
        var content = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json"
            )
        );
        await using var db = await _factory.CreateDbContextAsync();
        // Trial admission starts the Trial binding and the Trial state in the same flow; the seed states it directly.
        var stored = await db.EmploymentRelationships.SingleAsync(value =>
            value.TenantId == tenantId && value.RelationshipId == relationship.RelationshipId
        );
        stored.State = EmploymentRelationshipState.TrialActive;
        var trialStart = DateTimeOffset.UtcNow.AddDays(-1);
        db.RelationshipTrialBindings.Add(
            new RelationshipTrialBinding
            {
                TenantId = tenantId,
                RelationshipId = relationship.RelationshipId,
                CustomerId = Guid.NewGuid(),
                CorrelationId = Guid.NewGuid(),
                TrialId = Guid.NewGuid(),
                StartsAt = trialStart,
                ExpiresAt = trialStart.AddDays(14),
                Status = "ACTIVE",
            }
        );
        var admissionId = relationship.ProfessionalAdmissionId!.Value;
        var admission = await db.AgentAdmissions.SingleAsync(value =>
            value.TenantId == tenantId && value.AdmissionId == admissionId
        );
        admission.CurrentRevision = 1;
        admission.AdmissionContentDigest = "sha256:" + new string('3', 64);
        admission.ArtifactDigest = "sha256:" + new string('4', 64);
        db.AgentAdmissionRevisions.Add(
            new AgentAdmissionRevision
            {
                TenantId = tenantId,
                AdmissionId = admissionId,
                Revision = 1,
                ContractSchemaVersion = "1.0.0",
                AdmissionContentDigest = admission.AdmissionContentDigest,
                AdmissionContentJson = content,
                ActorSubjectId = Guid.NewGuid(),
            }
        );
        foreach (
            var skillId in new[]
            {
                "CUSTOMER_PROFILING",
                "MARKET_RESEARCH_AND_MATURITY",
                "CONTENT_STRATEGY_AND_CALENDAR",
            }
        )
            db.AgentSkillRuntimeBindings.Add(
                new AgentSkillRuntimeBinding
                {
                    TenantId = tenantId,
                    AdmissionId = admissionId,
                    SkillId = skillId,
                    SkillVersion = "1.0.0",
                    ReleaseSequence = 1,
                    SpecificationRevision = "3.1",
                    SpecificationDigest = "sha256:" + new string('2', 64),
                    PromptVersion = "1.0.0",
                    PromptDigest = "sha256:" + new string('7', 64),
                    InputSchemaDigest = "sha256:" + new string('5', 64),
                    OutputSchemaDigest = "sha256:" + new string('6', 64),
                }
            );
        await db.SaveChangesAsync();
    }

    [Fact]
    public async Task ATrialCustomerGetsAWorkspaceAndExactlyTheAdvisoryConversationSkillOnRealTables()
    {
        // WC-181 R001 and R002 on the real tables: Trial admission, then the workspace, then the skill a first message
        // may use. The skill list must be exactly CUSTOMER_PROFILING: a skill with a tool never derives.
        var tenantId = Guid.NewGuid();
        var relationship = await AdmitTrialAsync(tenantId);
        await SeedRealAdmissionRecordAsync(tenantId, relationship);

        var workspace = await Replica(out _)
            .EnsureAsync(
                relationship,
                Caller(),
                EmploymentWorkspaceBootstrapper.Admission,
                CancellationToken.None
            );
        Assert.Equal(EmploymentWorkspaceEnsureStatus.Created, workspace.Status);

        var catalogue = new ConversationSkillCatalogue(
            RealManifestSource().Object,
            Microsoft.Extensions.Options.Options.Create(
                new EmploymentWorkspaceOptions
                {
                    AdmittedManifests =
                    [
                        new AdmittedManifestBinding
                        {
                            AgentType = AgentType,
                            AgentVersion = "1.0.0",
                            ManifestVersion = "1.2.0",
                        },
                    ],
                }
            )
        );
        await using var db = await _factory.CreateDbContextAsync();
        var trial = await db
            .EmploymentRelationships.AsNoTracking()
            .SingleAsync(value =>
                value.TenantId == tenantId && value.RelationshipId == relationship.RelationshipId
            );
        var set = await catalogue.ListAsync(db, trial, Caller(), CancellationToken.None);

        var skill = Assert.Single(set.Skills);
        Assert.Equal("CUSTOMER_PROFILING", skill.SkillId);
        Assert.Equal(ConversationSkillBasis.TrialAdvisoryDefault, skill.Basis);
        Assert.Null(set.ReasonCode);
        // Nothing the customer must accept was created for them.
        Assert.Empty(await db.RelationshipSkillConfigurations.ToListAsync());
    }

    private async Task<int> RowsAsync(Guid relationshipId)
    {
        await using var owner = new NpgsqlConnection(_ownerConnectionString);
        await owner.OpenAsync();
        await using var command = owner.CreateCommand();
        command.CommandText =
            "SELECT count(*) FROM business.employment_workspace_versions WHERE relationship_id = @id";
        command.Parameters.AddWithValue("id", relationshipId);
        return Convert.ToInt32(await command.ExecuteScalarAsync());
    }

    [Fact]
    public async Task AdmittingATrialLeavesExactlyOneWorkspaceRowAndAReplayAddsNone()
    {
        var tenantId = Guid.NewGuid();
        var relationship = await AdmitTrialAsync(tenantId);
        Assert.Equal(0, await RowsAsync(relationship.RelationshipId));

        var admission = await Replica(out _)
            .EnsureAsync(
                relationship,
                Caller(),
                EmploymentWorkspaceBootstrapper.Admission,
                CancellationToken.None
            );
        Assert.Equal(EmploymentWorkspaceEnsureStatus.Created, admission.Status);
        Assert.Equal(1, await RowsAsync(relationship.RelationshipId));

        var replay = await Replica(out var restarted)
            .EnsureAsync(
                relationship,
                Caller(),
                EmploymentWorkspaceBootstrapper.SelfHeal,
                CancellationToken.None
            );
        Assert.Equal(EmploymentWorkspaceEnsureStatus.AlreadyExists, replay.Status);
        Assert.Equal(1, await RowsAsync(relationship.RelationshipId));
        var stored = restarted.GetWorkspace(tenantId, relationship.RelationshipId)!;
        Assert.Equal("ws-1", stored.WorkspaceVersion);
        Assert.Equal("NOT_STARTED", stored.Readiness.GetProperty("induction").GetString());
    }

    [Fact]
    public async Task ATrialWithoutADeclaredExperienceWritesNothing()
    {
        var relationship = await AdmitTrialAsync(Guid.NewGuid());

        var outcome = await Replica(out _, withExperience: false)
            .EnsureAsync(
                relationship,
                Caller(),
                EmploymentWorkspaceBootstrapper.Admission,
                CancellationToken.None
            );

        Assert.Equal(EmploymentWorkspaceEnsureStatus.NotCreated, outcome.Status);
        Assert.Equal(0, await RowsAsync(relationship.RelationshipId));
    }

    [Fact]
    public async Task TwoTenantsEachHaveOneWorkspaceAndNeitherCanReadTheOther()
    {
        var tenantA = Guid.NewGuid();
        var tenantB = Guid.NewGuid();
        var relationshipA = await AdmitTrialAsync(tenantA);
        var relationshipB = await AdmitTrialAsync(tenantB);
        foreach (var relationship in new[] { relationshipA, relationshipB })
            await Replica(out _)
                .EnsureAsync(
                    relationship,
                    Caller(),
                    EmploymentWorkspaceBootstrapper.Admission,
                    CancellationToken.None
                );

        Replica(out var reader);
        Assert.Equal(1, await RowsAsync(relationshipA.RelationshipId));
        Assert.Equal(1, await RowsAsync(relationshipB.RelationshipId));
        Assert.NotNull(reader.GetWorkspace(tenantA, relationshipA.RelationshipId));
        Assert.Null(reader.GetWorkspace(tenantB, relationshipA.RelationshipId));
        Assert.Null(reader.GetWorkspace(tenantA, relationshipB.RelationshipId));

        var persistence = new PostgresConversationalEmploymentPersistence(
            _businessConnectionString
        );
        Assert.Null(persistence.LoadWorkspace(tenantB, relationshipA.RelationshipId));
    }

    private static async Task ExecuteAsync(NpgsqlConnection connection, string sql)
    {
        await using var command = connection.CreateCommand();
        command.CommandText = sql;
        await command.ExecuteNonQueryAsync();
    }

    private static async Task ExecuteFileAsync(NpgsqlConnection connection, string relativePath) =>
        await ExecuteAsync(
            connection,
            await File.ReadAllTextAsync(RepositoryPaths.Resolve(relativePath))
        );
}
