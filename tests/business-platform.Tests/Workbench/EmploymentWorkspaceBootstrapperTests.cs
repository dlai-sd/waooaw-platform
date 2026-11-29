// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R002
// Implements: architecture/reference/conversational-employment-workspace.md §9A.2 Creation
// Constitutional basis: C-059 (Implementation Traceability), C-049, C-026, ADR-057

using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.EntityFrameworkCore;
using Moq;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Workbench;

/// <summary>
/// A customer who starts a Trial (or a Hire) must find a workspace for the relationship, so Induct, Goals and Operations
/// are reachable. Version 1 is built only from the admitted manifest, once, and never shared across tenants.
/// </summary>
public sealed class EmploymentWorkspaceBootstrapperTests
{
    private const string NotAvailable = "The employment workspace is not available yet.";

    private static EmploymentWorkspaceCaller Caller(WorkbenchProjectionFixture fixture) =>
        new(
            fixture.ParticipantId.ToString(),
            RelationshipRoleCodec.ToDatabase(fixture.Role),
            Guid.NewGuid().ToString("D")
        );

    private static async Task<EmploymentRelationship> RelationshipAsync(
        WorkbenchProjectionFixture fixture
    )
    {
        await using var db = fixture.Store.CreateDbContext();
        return await db.EmploymentRelationships.AsNoTracking().SingleAsync();
    }

    private static string Text(JsonElement element, params string[] path)
    {
        foreach (var name in path)
            element = element.GetProperty(name);
        return element.GetString()!;
    }

    private static EmploymentWorkspaceSnapshot? Stored(WorkbenchProjectionFixture fixture) =>
        fixture.Employment.GetWorkspace(fixture.TenantId, fixture.RelationshipId);

    private static void AssertAppended(WorkbenchProjectionFixture fixture, Times times) =>
        fixture.Persistence.Verify(
            item => item.AppendWorkspace(It.IsAny<EmploymentWorkspaceSnapshot>()),
            times
        );

    private static void AssertManifestReads(WorkbenchProjectionFixture fixture, Times times) =>
        fixture.Manifests.Verify(
            item =>
                item.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>()),
            times
        );

    private static JsonElement[] Operations(EmploymentWorkspaceSnapshot workspace, string name) =>
        workspace.Workspace.GetProperty("operations").GetProperty(name).EnumerateArray().ToArray();

    [Fact]
    public async Task ATrialCustomerGetsAnHonestVersionOneThatPassesTheProtocolValidation()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        var relationship = await RelationshipAsync(fixture);

        var outcome = await fixture.Workspaces!.EnsureAsync(
            relationship,
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );

        Assert.Equal(EmploymentWorkspaceEnsureStatus.Created, outcome.Status);
        var workspace = Stored(fixture)!;
        Assert.Equal("ws-1", workspace.WorkspaceVersion);
        Assert.Equal("1.2.0", workspace.ManifestVersion);
        Assert.Null(workspace.CurrentPlanVersion);
        Assert.Empty(workspace.Plans);
        Assert.Equal(1, workspace.DecisionSpaceVersion);
        Assert.Equal(
            new[] { "INDUCTION", "OPERATIONS", "PLANNING" },
            workspace.Phases.Keys.OrderBy(value => value, StringComparer.Ordinal).ToArray()
        );
        Assert.Equal("NOT_STARTED", Text(workspace.Readiness, "induction"));
        Assert.Equal("NO_PLAN", Text(workspace.Readiness, "plan"));
        Assert.Equal("LOCKED", Text(workspace.Readiness, "operations"));
        Assert.Equal("NOT_ESTABLISHED", Text(workspace.Readiness, "performance"));
        Assert.Equal("TRIAL_ADVISORY", Text(workspace.Workspace, "operations", "mode"));
        Assert.Equal(WorkbenchProjectionFixture.AgentType, Text(workspace.Workspace, "agentType"));
        Assert.Contains(
            "CUSTOMER_PROFILING",
            Operations(workspace, "lockedSkillRefs").Select(value => value.GetString())
        );
        Assert.Empty(Operations(workspace, "eligibleSkillRefs"));
        AssertAppended(fixture, Times.Once());
    }

    [Fact]
    public async Task AHireCustomerGetsTheBoundedOperatingModeAndNoAuthority()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            state: EmploymentRelationshipState.Configuring,
            withWorkspaceBootstrapper: true
        );

        var outcome = await fixture.Workspaces!.EnsureAsync(
            await RelationshipAsync(fixture),
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );

        Assert.Equal(EmploymentWorkspaceEnsureStatus.Created, outcome.Status);
        var workspace = Stored(fixture)!;
        Assert.Equal("ACTIVE_BOUNDED", Text(workspace.Workspace, "operations", "mode"));
        Assert.Equal("LOCKED", Text(workspace.Workspace, "operations", "eligibility"));
        Assert.Empty(Operations(workspace, "permittedOperationClasses"));
    }

    [Fact]
    public async Task WhenSeveralManifestsAreApprovedTheLatestOneIsUsed()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive
        );
        var relationship = await RelationshipAsync(fixture);
        var bootstrapper = new EmploymentWorkspaceBootstrapper(
            fixture.Employment,
            fixture.Manifests.Object,
            Microsoft.Extensions.Options.Options.Create(
                new EmploymentWorkspaceOptions
                {
                    AdmittedManifests =
                    [
                        Binding(relationship, "1.2.0"),
                        Binding(relationship, "1.10.0"),
                        Binding(relationship, "1.9.0"),
                    ],
                }
            ),
            TimeProvider.System,
            Microsoft
                .Extensions
                .Logging
                .Abstractions
                .NullLogger<EmploymentWorkspaceBootstrapper>
                .Instance
        );

        await bootstrapper.EnsureAsync(
            relationship,
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );

        fixture.Manifests.Verify(
            item =>
                item.GetAsync(
                    It.Is<AdmittedManifestRequest>(request => request.ManifestVersion == "1.10.0"),
                    It.IsAny<CancellationToken>()
                ),
            Times.Once()
        );
    }

    private static AdmittedManifestBinding Binding(
        EmploymentRelationship relationship,
        string manifestVersion
    ) =>
        new()
        {
            AgentType = relationship.ProfessionalType,
            AgentVersion = relationship.ProfessionalVersion!,
            ManifestVersion = manifestVersion,
        };

    [Fact]
    public async Task ASecondEnsureLeavesTheExistingVersionAloneAndDoesNotReadTheManifestAgain()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        var relationship = await RelationshipAsync(fixture);
        await fixture.Workspaces!.EnsureAsync(
            relationship,
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );
        var first = Stored(fixture);

        var second = await fixture.Workspaces.EnsureAsync(
            relationship,
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.SelfHeal,
            CancellationToken.None
        );

        Assert.Equal(EmploymentWorkspaceEnsureStatus.AlreadyExists, second.Status);
        Assert.Same(first, Stored(fixture));
        AssertAppended(fixture, Times.Once());
        AssertManifestReads(fixture, Times.Once());
    }

    [Fact]
    public async Task AVersionAnotherReplicaAlreadyWroteIsNeverOverwritten()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        fixture.SetWorkspace();

        var outcome = await fixture.Workspaces!.EnsureAsync(
            await RelationshipAsync(fixture),
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.SelfHeal,
            CancellationToken.None
        );

        Assert.Equal(EmploymentWorkspaceEnsureStatus.AlreadyExists, outcome.Status);
        Assert.Equal("workspace-1", Stored(fixture)!.WorkspaceVersion);
        AssertAppended(fixture, Times.Never());
    }

    [Fact]
    public async Task AnAgentThatDeclaresNoExperienceGetsNoInventedWorkspaceAndTheProjectionSaysSo()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            mutateManifest: manifest => ((JsonObject)manifest).Remove("experience"),
            withWorkspaceBootstrapper: true
        );

        var outcome = await fixture.Workspaces!.EnsureAsync(
            await RelationshipAsync(fixture),
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );
        var data = await fixture.Service.LoadAsync(fixture.Context(), CancellationToken.None);

        Assert.Equal(EmploymentWorkspaceEnsureStatus.NotCreated, outcome.Status);
        Assert.Equal("EXPERIENCE_NOT_DECLARED", outcome.Reason);
        Assert.Null(Stored(fixture));
        Assert.Contains(NotAvailable, data.Limitations);
        Assert.Null(data.Declaration);
        AssertAppended(fixture, Times.Never());
    }

    [Fact]
    public async Task AnAgentVersionWithoutAManifestBindingGetsNoWorkspace()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            professionalVersion: "9.9.9",
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );

        var outcome = await fixture.Workspaces!.EnsureAsync(
            await RelationshipAsync(fixture),
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );

        Assert.Equal("MANIFEST_NOT_BOUND", outcome.Reason);
        AssertManifestReads(fixture, Times.Never());
    }

    [Theory]
    [InlineData("MANIFEST_VERSION_UNSUPPORTED")]
    [InlineData("MANIFEST_UNAVAILABLE")]
    public async Task AnUnsupportedOrUnreachableManifestNamesItsReasonCreatesNothingAndNeverRefusesTheTrial(
        string reason
    )
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        fixture
            .Manifests.Setup(item =>
                item.ReadAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>())
            )
            .ReturnsAsync(
                reason == AdmittedManifestReasons.VersionUnsupported
                    ? AdmittedManifestResult.VersionUnsupported
                    : AdmittedManifestResult.Unavailable
            );
        var relationship = await RelationshipAsync(fixture);

        var outcome = await fixture.Workspaces!.EnsureAsync(
            relationship,
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );
        var declaration = await fixture.Workspaces.ProbeAsync(
            relationship.ProfessionalType,
            relationship.ProfessionalVersion!,
            fixture.TenantId,
            fixture.RelationshipId,
            Caller(fixture),
            CancellationToken.None
        );

        Assert.Equal(reason, outcome.Reason);
        Assert.Equal(ExperienceDeclarationState.Unknown, declaration);
        Assert.Null(Stored(fixture));
        AssertAppended(fixture, Times.Never());
    }

    [Fact]
    public async Task ABrokenRelationshipWarnsOncePerHourNotOnEveryPageRead()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            professionalVersion: "9.9.9",
            state: EmploymentRelationshipState.TrialActive
        );
        var relationship = await RelationshipAsync(fixture);
        var clock = new SteppingClock(new DateTimeOffset(2026, 11, 29, 8, 0, 0, TimeSpan.Zero));
        var logger = new CapturingLogger();
        var bootstrapper = new EmploymentWorkspaceBootstrapper(
            fixture.Employment,
            fixture.Manifests.Object,
            Microsoft.Extensions.Options.Options.Create(new EmploymentWorkspaceOptions()),
            clock,
            logger
        );

        async Task ReadAsync() =>
            await bootstrapper.EnsureAsync(
                relationship,
                Caller(fixture),
                EmploymentWorkspaceBootstrapper.SelfHeal,
                CancellationToken.None
            );

        await ReadAsync();
        await ReadAsync();
        await ReadAsync();
        Assert.Equal(1, logger.Warnings);
        clock.Advance(TimeSpan.FromMinutes(61));
        await ReadAsync();
        Assert.Equal(2, logger.Warnings);
    }

    private sealed class SteppingClock(DateTimeOffset start) : TimeProvider
    {
        private DateTimeOffset _now = start;

        public override DateTimeOffset GetUtcNow() => _now;

        public void Advance(TimeSpan span) => _now += span;
    }

    private sealed class CapturingLogger
        : Microsoft.Extensions.Logging.ILogger<EmploymentWorkspaceBootstrapper>
    {
        public int Warnings { get; private set; }

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(Microsoft.Extensions.Logging.LogLevel logLevel) => true;

        public void Log<TState>(
            Microsoft.Extensions.Logging.LogLevel logLevel,
            Microsoft.Extensions.Logging.EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        )
        {
            if (logLevel == Microsoft.Extensions.Logging.LogLevel.Warning)
                Warnings++;
        }
    }

    [Fact]
    public async Task OpeningATrialWorkbenchWithoutAWorkspaceRepairsItOnceAndShowsTheDeclaration()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );

        var first = await fixture.Service.LoadAsync(fixture.Context(), CancellationToken.None);
        var second = await fixture.Service.LoadAsync(fixture.Context(), CancellationToken.None);

        foreach (var data in new[] { first, second })
        {
            Assert.DoesNotContain(NotAvailable, data.Limitations);
            Assert.DoesNotContain(
                "The agent's experience declaration is not available yet.",
                data.Limitations
            );
            Assert.NotNull(data.Workspace);
            Assert.NotNull(data.Declaration);
            Assert.Equal("NOT_STARTED", Text(data.Workspace.Readiness, "induction"));
        }
        AssertAppended(fixture, Times.Once());
    }

    [Fact]
    public async Task AnAdmittedWorkspaceIsServedWithoutAnyRepair()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        await fixture.Workspaces!.EnsureAsync(
            await RelationshipAsync(fixture),
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );

        var data = await fixture.Service.LoadAsync(fixture.Context(), CancellationToken.None);

        Assert.DoesNotContain(NotAvailable, data.Limitations);
        Assert.NotNull(data.Declaration);
        AssertManifestReads(fixture, Times.Exactly(2));
    }

    [Fact]
    public async Task ARelationshipStillBeingConfiguredIsNotRepairedByAWorkbenchRead()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            state: EmploymentRelationshipState.Configuring,
            withWorkspaceBootstrapper: true
        );

        var data = await fixture.Service.LoadAsync(fixture.Context(), CancellationToken.None);

        Assert.Contains(NotAvailable, data.Limitations);
        AssertAppended(fixture, Times.Never());
    }

    [Fact]
    public async Task AFailedRepairLeavesTheWorkbenchReadWorkingWithTheLimitation()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        fixture
            .Persistence.Setup(item =>
                item.AppendWorkspace(It.IsAny<EmploymentWorkspaceSnapshot>())
            )
            .Throws(new InvalidOperationException("store unavailable"));

        var data = await fixture.Service.LoadAsync(fixture.Context(), CancellationToken.None);

        Assert.Contains(NotAvailable, data.Limitations);
        Assert.Null(data.Workspace);
    }

    [Fact]
    public async Task AnotherTenantNeverSeesOrRepairsTheWorkspaceOfThisRelationship()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync(
            RelationshipParticipantRole.Evaluator,
            state: EmploymentRelationshipState.TrialActive,
            withWorkspaceBootstrapper: true
        );
        await fixture.Workspaces!.EnsureAsync(
            await RelationshipAsync(fixture),
            Caller(fixture),
            EmploymentWorkspaceBootstrapper.Admission,
            CancellationToken.None
        );
        var otherTenant = Guid.NewGuid();

        Assert.Null(fixture.Employment.GetWorkspace(otherTenant, fixture.RelationshipId));
        await Assert.ThrowsAsync<KeyNotFoundException>(() =>
            fixture.Service.LoadAsync(
                fixture.Context() with
                {
                    TenantId = otherTenant,
                },
                CancellationToken.None
            )
        );
        AssertAppended(fixture, Times.Once());
    }

    [Fact]
    public void TheDeployedManifestBindingMatchesTheAgentsCompatibilityTuple()
    {
        var settings = JsonNode.Parse(
            File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/appsettings.json"))
        )!;
        var tuple = JsonNode.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "src/digital-marketing-agent/contracts/compatibility-tuple.v1.json"
                )
            )
        )!;
        var binding = Assert.Single(
            settings["EmploymentWorkspace"]!["AdmittedManifests"]!.AsArray(),
            item => item!["AgentType"]!.GetValue<string>() == WorkbenchProjectionFixture.AgentType
        )!;

        Assert.Equal(
            tuple["professionalVersion"]!.GetValue<string>(),
            binding["AgentVersion"]!.GetValue<string>()
        );
        Assert.Equal(
            tuple["manifestVersion"]!.GetValue<string>(),
            binding["ManifestVersion"]!.GetValue<string>()
        );
        using var manifest = WorkbenchProjectionFixture.Manifest();
        Assert.Equal(
            manifest.RootElement.GetProperty("manifestVersion").GetString(),
            binding["ManifestVersion"]!.GetValue<string>()
        );
    }
}
