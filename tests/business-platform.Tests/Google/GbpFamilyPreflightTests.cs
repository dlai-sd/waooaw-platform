// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R034, WC217-R037, WC217-R039, WC217-R044, WC217-R045
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Reflection;
using System.Text.RegularExpressions;
using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.GoogleFamily;

public sealed class GbpFamilyPreflightTests
{
    private static async Task<PreflightResult> CheckFourAsync(
        GbpHarness harness,
        ExecutorRequest? request = null
    ) => await harness.Family.CheckConnectionAsync(request ?? GbpTestData.Post(), default);

    [Fact]
    public async Task AnOwnerWithNoGoogleConnectionReadsNeedsConnection()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R044
        var harness = new GbpHarness();
        harness.Connection.Facts = null;

        (await CheckFourAsync(harness)).Should().Be(PreflightResult.Refuse("NEEDS_CONNECTION"));
    }

    [Fact]
    public async Task AMissingBusinessProfileScopeReadsScopeUpgradeNeededAndNothingIsRequested()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R044, WC217-R045
        var harness = new GbpHarness();
        harness.Connection.Facts = GbpTestData.ReadyFacts(
            groups: [GoogleScopeGroups.SearchConsole]
        );

        (await CheckFourAsync(harness)).Should().Be(PreflightResult.Refuse("SCOPE_UPGRADE_NEEDED"));
        GoogleReadinessEvaluator
            .Evaluate(harness.Connection.Facts, GoogleScopeGroups.BusinessProfile)
            .Prompt.Should()
            .Be(GoogleReadinessEvaluator.UpgradePrompt);
        harness.Client.Writes.Should().BeEmpty();
        harness.Client.Reads.Should().BeEmpty();
    }

    [Fact]
    public async Task Preflight4ReadsTheConnectionFactsOfPackH()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R045
        var harness = new GbpHarness();

        harness.Connection.Facts = GbpTestData.ReadyFacts(apiAccess: GoogleApiAccess.Quota0);
        (await CheckFourAsync(harness))
            .Should()
            .Be(PreflightResult.Refuse(PublicationCodes.NotConfigured));

        harness.Connection.Facts = GbpTestData.ReadyFacts(health: "NEEDS_REPAIR");
        (await CheckFourAsync(harness)).Should().Be(PreflightResult.Refuse("NEEDS_REPAIR"));

        harness.Connection.Facts = GbpTestData.ReadyFacts(review: "SOON");
        (await CheckFourAsync(harness))
            .Should()
            .Be(PreflightResult.Refuse(PublicationCodes.CapabilityStale));

        foreach (var review in GoogleReviewStatuses.All)
        {
            harness.Connection.Facts = GbpTestData.ReadyFacts(review: review);
            (await CheckFourAsync(harness)).Passed.Should().BeTrue(review);
        }
    }

    [Fact]
    public async Task AnItemWithoutBothOwnerActsOrTheActionOptInIsRefused()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R037
        var harness = new GbpHarness();
        var request = GbpTestData.Reply();

        harness.Acts.Acts = new GbpOwnerActs(
            false,
            true,
            new HashSet<string> { request.Operation }
        );
        (await CheckFourAsync(harness, request)).Code.Should().Be(PublicationCodes.NotApproved);

        harness.Acts.Acts = new GbpOwnerActs(true, true, new HashSet<string>());
        (await CheckFourAsync(harness, request)).Code.Should().Be(GoogleCodes.ActionOptInMissing);

        // An opt-in for another action type does not cover this one.
        harness.Acts.Acts = new GbpOwnerActs(
            true,
            true,
            new HashSet<string> { ExecutorOperations.GbpPostCreate }
        );
        (await CheckFourAsync(harness, request)).Code.Should().Be(GoogleCodes.ActionOptInMissing);

        harness.Acts.Acts = new GbpOwnerActs(
            true,
            false,
            new HashSet<string> { request.Operation }
        );
        (await CheckFourAsync(harness, request)).Passed.Should().BeTrue();
        (await harness.Family.CheckTargetAsync(request, default))
            .Code.Should()
            .Be(GoogleCodes.ScopeConfirmationMissing);

        harness.Acts.Acts = GbpOwnerActs.None;
        (await harness.RunAsync(request)).Code.Should().Be(PublicationCodes.NotApproved);
        harness.Client.Writes.Should().BeEmpty();
    }

    [Fact]
    public async Task TheLocationMustBeOneOfTheConnectionsAndTheGuardRunsFirst()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R029, WC217-R039
        var harness = new GbpHarness();
        harness.Guard.Allowed.Add("locations/2");
        var other = GbpTestData.Make(
            ExecutorOperations.GbpPostCreate,
            "{\"text\":\"hi\"}",
            "k",
            "locations/2"
        );

        (await harness.Family.CheckTargetAsync(other, default))
            .Code.Should()
            .Be(PublicationCodes.ScopeTargetChanged);
        harness
            .Guard.Calls.Should()
            .ContainSingle()
            .Which.Should()
            .Be(("GOOGLE_PROFILE", "GBP_LOCATION", "locations/2"));

        var outside = GbpTestData.Make(
            ExecutorOperations.GbpPostCreate,
            "{\"text\":\"hi\"}",
            "k",
            "locations/9"
        );
        (await harness.Family.CheckTargetAsync(outside, default))
            .Code.Should()
            .Be(PublicationCodes.SandboxOnly);
        harness.Family.Family.Should().Be(SandboxFamilies.GoogleProfile);
    }

    [Fact]
    public void NoStandingRuleOrAutomaticPathExists()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R037
        var automatic = new Regex(
            "Standing|Automatic|AutoPublish|AutoReply|AutoApprove|Unattended",
            RegexOptions.IgnoreCase
        );
        var types = typeof(GbpExecutor)
            .Assembly.GetTypes()
            .Where(t => t.Namespace == typeof(GbpExecutor).Namespace);

        foreach (var type in types)
        {
            automatic.IsMatch(type.Name).Should().BeFalse(type.Name);
            foreach (
                var member in type.GetMembers(
                    BindingFlags.Public
                        | BindingFlags.NonPublic
                        | BindingFlags.Instance
                        | BindingFlags.Static
                        | BindingFlags.DeclaredOnly
                )
            )
                automatic.IsMatch(member.Name).Should().BeFalse($"{type.Name}.{member.Name}");
        }
        typeof(GbpExecuteCommand)
            .GetProperties()
            .Select(p => p.PropertyType)
            .Should()
            .NotContain(typeof(bool));
    }

    [Fact]
    public async Task TheGoogleFamilyIsOffUntilBothSettingsAreOnAndStoresNothingWhenOff()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R031, WC217-R045
        var harness = new GbpHarness(enabled: false);

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.Code.Should().Be(PublicationCodes.NotConfigured);
        harness.Intents.All.Should().BeEmpty();
        harness.Client.Writes.Should().BeEmpty();
    }
}

public sealed class GbpReconcilerTests
{
    private static GbpReconciler ReconcilerFor(GbpHarness harness) =>
        new(harness.Intents, harness.Client, harness.Connection, harness.Options, harness.Clock);

    [Fact]
    public async Task ATimeoutEntersReconcilingAndTheWorkerReadsFirstAndNeverWritesAgain()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R034
        var harness = new GbpHarness();
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.Timeout);
        harness.Client.ApplyDespiteFailure = true;

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.State.Should().Be(PublicationStates.Reconciling);
        harness.Client.Writes.Should().HaveCount(1);
        harness.Client.ForbidWrites = true;

        (await ReconcilerFor(harness).RunOnceAsync(default)).Should().Be(1);

        var intent = harness.Intents.All.Single();
        intent.State.Should().Be(PublicationStates.Published);
        intent.PublicationRef.Should().NotBeNull();
        harness.Client.Reads.Should().Contain("find_post");
        harness.Client.Writes.Should().HaveCount(1);
    }

    [Fact]
    public async Task AWriteThatCannotBeReadBackIsReconciledFromTheStoredReference()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R034
        var harness = new GbpHarness();
        harness.Client.ReadbackFails = true;

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.State.Should().Be(PublicationStates.Reconciling);
        receipt.PublicationRef.Should().NotBeNull();
        harness.Client.ReadbackFails = false;
        harness.Client.ForbidWrites = true;

        (await ReconcilerFor(harness).RunOnceAsync(default)).Should().Be(1);

        harness.Intents.All.Single().State.Should().Be(PublicationStates.Published);
        harness.Client.Reads.Should().Contain("get_post");
    }

    [Theory]
    [InlineData(ExecutorOperations.GbpProfileUpdate)]
    [InlineData(ExecutorOperations.GbpReviewReply)]
    public async Task EditsAndRepliesAreProvenFromGoogleStateBeforeAnythingElse(string operation)
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R034
        var harness = new GbpHarness();
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.Timeout);
        harness.Client.ApplyDespiteFailure = true;
        var request =
            operation == ExecutorOperations.GbpProfileUpdate
                ? GbpTestData.Update("[\"mon-sat 9-6\"]")
                : GbpTestData.Reply();

        (await harness.RunAsync(request)).State.Should().Be(PublicationStates.Reconciling);
        harness.Client.ForbidWrites = true;

        (await ReconcilerFor(harness).RunOnceAsync(default)).Should().Be(1);

        harness.Intents.All.Single().State.Should().Be(PublicationStates.Published);
        harness.Client.Writes.Should().HaveCount(1);
    }

    [Fact]
    public async Task AnUnprovenOutcomeIsOutcomeUnknownAfterTheWindowAndBlocksAReplacement()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R034
        var harness = new GbpHarness();
        var request = GbpTestData.Post();
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.Timeout);
        (await harness.RunAsync(request)).State.Should().Be(PublicationStates.Reconciling);
        harness.Client.ForbidWrites = true;
        var worker = ReconcilerFor(harness);

        (await worker.RunOnceAsync(default)).Should().Be(0);
        harness.Intents.All.Single().State.Should().Be(PublicationStates.Reconciling);

        harness.Clock.Advance(harness.Options.ReconcileWindow + TimeSpan.FromMinutes(1));
        (await worker.RunOnceAsync(default)).Should().Be(1);

        harness.Intents.All.Single().State.Should().Be(PublicationStates.OutcomeUnknown);
        var again = await harness.RunAsync(request);
        again.State.Should().Be(PublicationStates.OutcomeUnknown);
        again.Code.Should().Be(PublicationCodes.OutcomeUnknown);
        harness.Client.Writes.Should().HaveCount(1);
    }
}
