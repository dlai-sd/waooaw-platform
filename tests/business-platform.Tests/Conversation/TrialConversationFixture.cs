// Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md C.2, C.4
// constitutional_basis: C-023, C-049, C-059, C-063, ADR-059

using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Moq;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

internal sealed class TrialConversationOptions
{
    public EmploymentRelationshipState State { get; init; } =
        EmploymentRelationshipState.TrialActive;
    public DateTimeOffset TrialExpiresAt { get; init; } = DateTimeOffset.UtcNow.AddDays(14);
    public string TrialStatus { get; init; } = "ACTIVE";
    public bool Stopped { get; init; }
    public bool BindCustomerProfiling { get; init; } = true;
    public bool ManifestBound { get; init; } = true;
    public bool ManifestAvailable { get; init; } = true;
    public Action<JsonNode>? AdjustAdmission { get; init; }
    public Action<JsonNode>? AdjustManifest { get; init; }
}

/// <summary>
/// A relationship of the digital marketing agent built from the repository's real admission record and employment
/// manifest, so the derivation is proven against the shapes the agent actually ships.
/// </summary>
internal sealed class TrialConversationFixture : IDisposable
{
    public const string AgentType = "DIGITAL_MARKETING_LOCAL_SERVICE";
    public const string ManifestVersion = "1.3.0";
    public const string MarketResearch = "MARKET_RESEARCH_AND_MATURITY";
    public const string CustomerProfiling = "CUSTOMER_PROFILING";

    private readonly JsonDocument? _manifest;

    private TrialConversationFixture(
        InMemoryEmploymentRelationshipFactory factory,
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        Mock<IAdmittedExperienceManifestSource> manifests,
        ConversationSkillCatalogue catalogue,
        JsonDocument? manifest
    )
    {
        Factory = factory;
        TenantId = tenantId;
        ParticipantId = participantId;
        RelationshipId = relationshipId;
        Manifests = manifests;
        Catalogue = catalogue;
        _manifest = manifest;
    }

    public InMemoryEmploymentRelationshipFactory Factory { get; }
    public Guid TenantId { get; }
    public Guid ParticipantId { get; }
    public Guid RelationshipId { get; }
    public Mock<IAdmittedExperienceManifestSource> Manifests { get; }
    public ConversationSkillCatalogue Catalogue { get; }

    public EmploymentWorkspaceCaller Caller =>
        new(ParticipantId.ToString("D"), "EMPLOYER", Guid.NewGuid().ToString("D"));

    public OperationalMandateResolver Resolver => new(Factory, Catalogue);

    public static async Task<TrialConversationFixture> CreateAsync(
        TrialConversationOptions? options = null
    )
    {
        options ??= new TrialConversationOptions();
        var factory = new InMemoryEmploymentRelationshipFactory($"trial-{Guid.NewGuid():N}");
        var tenantId = Guid.NewGuid();
        var participantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var admissionId = Guid.NewGuid();
        var admission = JsonNode.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json"
                )
            )
        )!;
        // The package's real admission is used as shipped: its Hire operations stay in the admitted record, and a Trial
        // still derives the skill as advice-only because the Trial mandate never carries an operation.
        options.AdjustAdmission?.Invoke(admission);
        var manifestNode = JsonNode.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json"
                )
            )
        )!;
        options.AdjustManifest?.Invoke(manifestNode);

        await using (var db = factory.CreateDbContext())
        {
            db.EmploymentRelationships.Add(
                new EmploymentRelationship
                {
                    TenantId = tenantId,
                    RelationshipId = relationshipId,
                    ProfessionalAdmissionId = admissionId,
                    ProfessionalType = AgentType,
                    ProfessionalVersion = "1.0.0",
                    EvaluationIntentId = Guid.NewGuid(),
                    InitiatingParticipantId = participantId,
                    State = options.State,
                    StoppedAt = options.Stopped ? DateTimeOffset.UtcNow : null,
                }
            );
            db.RelationshipParticipants.Add(
                new RelationshipParticipant
                {
                    TenantId = tenantId,
                    RelationshipId = relationshipId,
                    ParticipantId = participantId,
                    Role = RelationshipParticipantRole.Employer,
                    BoundEvidenceId = Guid.NewGuid(),
                }
            );
            db.RelationshipTrialBindings.Add(
                new RelationshipTrialBinding
                {
                    TenantId = tenantId,
                    RelationshipId = relationshipId,
                    CustomerId = participantId,
                    CorrelationId = Guid.NewGuid(),
                    TrialId = Guid.NewGuid(),
                    StartsAt = DateTimeOffset.UtcNow.AddDays(-1),
                    ExpiresAt = options.TrialExpiresAt,
                    Status = options.TrialStatus,
                }
            );
            db.AgentAdmissions.Add(
                new AgentAdmission
                {
                    TenantId = tenantId,
                    AdmissionId = admissionId,
                    ProfessionalTypeId = AgentType,
                    ProfessionalVersion = "1.0.0",
                    OwnerSubjectId = Guid.NewGuid(),
                    State = AgentAdmissionState.Active,
                    CurrentRevision = 1,
                    AdmissionContentDigest = "sha256:" + new string('3', 64),
                    ArtifactDigest = "sha256:" + new string('4', 64),
                }
            );
            db.AgentAdmissionRevisions.Add(
                new AgentAdmissionRevision
                {
                    TenantId = tenantId,
                    AdmissionId = admissionId,
                    Revision = 1,
                    ContractSchemaVersion = "1.0.0",
                    AdmissionContentDigest = "sha256:" + new string('3', 64),
                    AdmissionContentJson = admission.ToJsonString(),
                    ActorSubjectId = Guid.NewGuid(),
                }
            );
            foreach (
                var skillId in new[]
                {
                    CustomerProfiling,
                    MarketResearch,
                    "CONTENT_STRATEGY_AND_CALENDAR",
                }
            )
            {
                if (skillId == CustomerProfiling && !options.BindCustomerProfiling)
                    continue;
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
            }
            await db.SaveChangesAsync();
        }

        var manifest = options.ManifestAvailable
            ? JsonDocument.Parse(manifestNode.ToJsonString())
            : null;
        var manifests = new Mock<IAdmittedExperienceManifestSource>();
        manifests
            .Setup(source =>
                source.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>())
            )
            .ReturnsAsync(manifest);
        var workspace = new EmploymentWorkspaceOptions();
        if (options.ManifestBound)
            workspace.AdmittedManifests.Add(
                new AdmittedManifestBinding
                {
                    AgentType = AgentType,
                    AgentVersion = "1.0.0",
                    ManifestVersion = ManifestVersion,
                }
            );
        return new TrialConversationFixture(
            factory,
            tenantId,
            participantId,
            relationshipId,
            manifests,
            new ConversationSkillCatalogue(manifests.Object, Options.Create(workspace)),
            manifest
        );
    }

    public async Task<EmploymentRelationship> RelationshipAsync()
    {
        await using var db = Factory.CreateDbContext();
        return await db
            .EmploymentRelationships.AsNoTracking()
            .SingleAsync(value =>
                value.TenantId == TenantId && value.RelationshipId == RelationshipId
            );
    }

    public void Dispose() => _manifest?.Dispose();
}
