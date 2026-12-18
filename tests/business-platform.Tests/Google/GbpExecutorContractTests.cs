// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R031, WC217-R032, WC217-R033, WC217-R035, WC217-R036, WC217-R038, WC217-R039, WC217-R040, WC217-R041, WC217-R042
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Reflection;
using System.Text.Json;
using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.GoogleFamily;

public sealed class GbpExecutorContractTests
{
    private static ExecutorRequest RequestFor(string operation) =>
        operation switch
        {
            ExecutorOperations.GbpPostCreate => GbpTestData.Post(),
            ExecutorOperations.GbpProfileUpdate => GbpTestData.Update(),
            _ => GbpTestData.Reply(),
        };

    [Theory]
    [InlineData(ExecutorOperations.GbpPostCreate)]
    [InlineData(ExecutorOperations.GbpProfileUpdate)]
    [InlineData(ExecutorOperations.GbpReviewReply)]
    public async Task NoGoogleCallRunsWithoutACeDecisionId(string operation)
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R031
        var harness = new GbpHarness();

        foreach (var decision in new Guid?[] { null, Guid.Empty })
        {
            var receipt = await harness.Executor.ExecuteAsync(
                new GbpExecuteCommand(RequestFor(operation), decision),
                CancellationToken.None
            );
            receipt.State.Should().Be(PublicationStates.Blocked);
            receipt.Code.Should().Be(PublicationCodes.NotApproved);
        }

        harness.Client.Writes.Should().BeEmpty();
        harness.Client.Reads.Should().BeEmpty();
        harness.Intents.All.Should().BeEmpty();
        harness.Chain.Runs.Should().Be(0);
    }

    [Theory]
    [InlineData("")]
    [InlineData("gbp.location.create")]
    [InlineData("gbp.review.delete")]
    [InlineData(ExecutorOperations.InstagramPostContent)]
    public async Task AMissingOrUnlistedOperationIsDenied(string operation)
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R031
        var harness = new GbpHarness();
        var request = GbpTestData.Make(operation, "{\"text\":\"hello\"}");

        var receipt = await harness.RunAsync(request);

        receipt.Code.Should().Be(PublicationCodes.OperationNotAdmitted);
        harness.Client.Writes.Should().BeEmpty();
        harness.Client.Reads.Should().BeEmpty();
        harness.Intents.All.Should().BeEmpty();
    }

    [Fact]
    public void EveryClientMethodIsReachableOnlyThroughTheExecutorPath()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R031
        var assembly = typeof(GbpExecutor).Assembly;
        const BindingFlags all =
            BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;

        IEnumerable<string> Holders(Type service) =>
            assembly
                .GetTypes()
                .Where(type =>
                    type.GetConstructors(all)
                        .Any(c => c.GetParameters().Any(p => p.ParameterType == service))
                )
                .Select(type => type.Name);

        Holders(typeof(IGoogleBusinessClient)).Should().Equal(nameof(GbpExecutor));
        // Only read-only holders: the reconciler and the trial reader (WC220-R067), so neither can ever write.
        Holders(typeof(IGoogleBusinessReader))
            .Should()
            .BeEquivalentTo(nameof(GbpReconciler), "TrialObservationReadService");
    }

    [Fact]
    public async Task ChangedContentIsRefusedWithDigestMismatchBeforeAnyCall()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R032
        var harness = new GbpHarness();
        var tampered = new[]
        {
            GbpTestData.Post("approved") with
            {
                Rendering = GbpTestData.Post("changed").Rendering,
            },
            GbpTestData.Make(
                ExecutorOperations.GbpPostCreate,
                "{\"text\":\"approved\",\"media\":[{\"ref\":\"m1\",\"digest\":\"d1\"}]}"
            ) with
            {
                Rendering = JsonDocument
                    .Parse("{\"text\":\"approved\",\"media\":[{\"ref\":\"m1\",\"digest\":\"d2\"}]}")
                    .RootElement.Clone(),
            },
            GbpTestData.Update("[\"mon-sat 9-6\"]") with
            {
                Rendering = GbpTestData.Update("[\"tampered\"]").Rendering,
            },
            GbpTestData.Reply("reviews/1") with
            {
                Rendering = GbpTestData.Reply("reviews/2").Rendering,
            },
            GbpTestData.Reply(text: "approved reply") with
            {
                Rendering = GbpTestData.Reply(text: "another reply").Rendering,
            },
        };

        foreach (var request in tampered)
            (await harness.RunAsync(request)).Code.Should().Be(PublicationCodes.DigestMismatch);

        harness.Client.Writes.Should().BeEmpty();
        harness.Client.Reads.Should().BeEmpty();
        harness.Intents.All.Should().BeEmpty();
        harness.Chain.Runs.Should().Be(0);
    }

    [Fact]
    public async Task ProfileFieldsOutsideTheClosedSetAreInvalidRequest()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R032
        var harness = new GbpHarness();

        (await harness.RunAsync(GbpTestData.Update(field: "phone")))
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
        (
            await harness.RunAsync(
                GbpTestData.Make(
                    ExecutorOperations.GbpPostCreate,
                    "{\"text\":\"x\",\"extra\":1}",
                    "k2"
                )
            )
        )
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
        harness.Client.Writes.Should().BeEmpty();

        (await harness.RunAsync(GbpTestData.Update("[\"cut\"]", "services", "k3")))
            .State.Should()
            .Be(PublicationStates.Published);
    }

    [Theory]
    [InlineData(ExecutorOperations.GbpPostCreate)]
    [InlineData(ExecutorOperations.GbpProfileUpdate)]
    [InlineData(ExecutorOperations.GbpReviewReply)]
    public async Task TheSameRequestTwiceIsOneEffectAndTheSameReceipt(string operation)
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R033
        var harness = new GbpHarness();
        var request = RequestFor(operation);

        var first = await harness.RunAsync(request);
        var second = await harness.RunAsync(request);

        first.State.Should().Be(PublicationStates.Published);
        second.Should().Be(first);
        harness.Client.Writes.Should().HaveCount(1);
        harness.Intents.All.Should().ContainSingle();
    }

    [Fact]
    public async Task TheSameKeyWithADifferentHashIsAnIdempotencyConflictBeforeAnyProviderCall()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R033
        var harness = new GbpHarness();
        await harness.RunAsync(GbpTestData.Post("first text", "same-key"));
        var reads = harness.Client.Reads.Count;

        var conflict = await harness.RunAsync(GbpTestData.Post("second text", "same-key"));

        conflict.Code.Should().Be(PublicationCodes.IdempotencyConflict);
        harness.Client.Writes.Should().HaveCount(1);
        harness.Client.Reads.Should().HaveCount(reads);
    }

    [Fact]
    public async Task AChangedBeforeValueWritesNothingAndShowsTheOwnerBothValues()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R035
        var harness = new GbpHarness();
        harness.Client.LiveFieldValue = "[\"mon-fri 10-4\"]";

        var receipt = await harness.RunAsync(GbpTestData.Update());

        receipt.State.Should().Be(PublicationStates.Blocked);
        receipt.Code.Should().Be(GoogleCodes.BeforeValueChanged);
        harness.Client.Writes.Should().BeEmpty();
        var notice = harness.Notifier.BeforeValueNotices.Should().ContainSingle().Subject;
        notice.ApprovedBeforeDigest.Should().Be(GbpTestData.BeforeDigest);
        notice.LiveDigest.Should().NotBe(GbpTestData.BeforeDigest);
        notice.LiveValueForDisplay.Should().Contain(FakeGoogleClient.LiveSentinel);
    }

    [Fact]
    public async Task AnUnchangedBeforeValueIsWrittenAndReadBack()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R035
        var harness = new GbpHarness();

        var receipt = await harness.RunAsync(GbpTestData.Update("[\"mon-sat 9-6\"]"));

        receipt.State.Should().Be(PublicationStates.Published);
        receipt.ReceiptDigest.Should().NotBeNullOrEmpty();
        harness.Client.LiveFieldValue.Should().Be("[\"mon-sat 9-6\"]");
        harness.Notifier.BeforeValueNotices.Should().BeEmpty();
    }

    [Fact]
    public async Task AReviewThatAlreadyHasAReplyGetsNoSecondWriteAndTheOwnerIsTold()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R036
        var harness = new GbpHarness();
        harness.Client.Reviews["reviews/1"] = (true, "existing-reply-digest");

        var receipt = await harness.RunAsync(GbpTestData.Reply());

        receipt.State.Should().Be(PublicationStates.Blocked);
        receipt.Code.Should().Be(GoogleCodes.VersionConflict);
        harness.Client.Writes.Should().BeEmpty();
        harness.Notifier.Replied.Should().Be(1);
    }

    [Theory]
    [InlineData("kill_switch")]
    [InlineData("kill_switch_unknown")]
    [InlineData("STOPPED")]
    public async Task AKillSwitchOrAnEmergencyStopStopsDispatchAndNothingIsSent(string code)
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R038
        var harness = new GbpHarness();
        harness.Chain.ForcedCode = code;

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.Code.Should().Be(code);
        harness.Client.Writes.Should().BeEmpty();
        harness.Client.Reads.Should().BeEmpty();
        harness
            .Intents.All.Single()
            .State.Should()
            .Be(
                code == PublicationCodes.Stopped
                    ? PublicationStates.Stopped
                    : PublicationStates.Blocked
            );
    }

    [Fact]
    public async Task ALateSuccessAfterAStopIsRecordedAsEvidenceOnly()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R038
        var harness = new GbpHarness();
        harness.Client.OnWrite = () => harness.Intents.ForceState(PublicationStates.Stopped);

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.State.Should().Be(PublicationStates.Stopped);
        receipt.Code.Should().Be(GoogleCodes.LateSuccessEvidenceOnly);
        receipt.PublicationRef.Should().NotBeNull();
        harness.Intents.All.Single().State.Should().Be(PublicationStates.Stopped);
        harness.Client.Writes.Should().HaveCount(1);
    }

    [Fact]
    public async Task TheSandboxGuardRunsBeforeAnyClientCall()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R039
        var harness = new GbpHarness();

        (await harness.RunAsync(GbpTestData.Post())).State.Should().Be(PublicationStates.Published);

        harness.Guard.Calls.Should().NotBeEmpty();
        harness
            .Guard.Calls.Should()
            .OnlyContain(c =>
                c.Family == SandboxFamilies.GoogleProfile
                && c.Kind == SandboxTargetKinds.GbpLocation
                && c.Ref == "locations/1"
            );
        harness.Events.IndexOf("guard").Should().BeLessThan(harness.Events.IndexOf("client"));
    }

    [Fact]
    public async Task ALocationOutsideTheAllowListIsRefusedSandboxOnlyBeforeAnyCall()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R039
        var harness = new GbpHarness();
        harness.Guard.Allowed.Clear();

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.Code.Should().Be(PublicationCodes.SandboxOnly);
        harness.Client.Writes.Should().BeEmpty();
        harness.Client.Reads.Should().BeEmpty();
    }

    [Fact]
    public async Task AnUnreadableGuardMeansOnAndRefuses()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R039
        var harness = new GbpHarness();
        harness.Guard.Throws = true;

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.Code.Should().Be(PublicationCodes.SandboxOnly);
        harness.Client.Writes.Should().BeEmpty();
    }

    [Fact]
    public void TheClientHasNoCreateLocationMethodSoNoTestListingCanBeMade()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R039
        var methods = typeof(IGoogleBusinessClient)
            .GetMethods()
            .Concat(typeof(IGoogleBusinessReader).GetMethods())
            .Select(m => m.Name)
            .Order();

        methods
            .Should()
            .Equal(
                "CreatePostAsync",
                "FindPostByContentAsync",
                "GetPostAsync",
                "GetProfileFieldAsync",
                "GetReviewAsync",
                "ReplyToReviewAsync",
                "UpdateProfileFieldAsync"
            );
        methods.Should().NotContain(name => name.Contains("Location") || name.Contains("Listing"));
    }

    [Fact]
    public async Task AnInvalidGrantIsCredentialExpiredSetsNeedsRepairIsNotRetriedAndLeavesTheItemWaiting()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R040
        var harness = new GbpHarness();
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.InvalidGrant);
        var request = GbpTestData.Post();

        var receipt = await harness.RunAsync(request);

        receipt.State.Should().Be(PublicationStates.Blocked);
        receipt.Code.Should().Be(PublicationCodes.CredentialExpired);
        harness.Connection.RepairCalls.Should().Be(1);
        harness.Notifier.Repair.Should().Be(1);
        harness.Client.Writes.Should().HaveCount(1);
        harness.Delay.Waits.Should().BeEmpty();

        // The item is still approved and waiting: once the owner reconnects the same request goes through.
        (await harness.RunAsync(request))
            .State.Should()
            .Be(PublicationStates.Published);
        harness.Client.Writes.Should().HaveCount(2);
    }

    [Fact]
    public void WritesArePacedUnderTheProviderEditLimit()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R041
        var harness = new GbpHarness();

        for (var i = 0; i < harness.Options.EditsPerMinute; i++)
            harness.Pacer.TryAcquire("locations/1").Should().BeTrue();
        harness.Pacer.TryAcquire("locations/1").Should().BeFalse();
        harness.Pacer.TryAcquire("locations/2").Should().BeTrue();
        harness.Clock.Advance(TimeSpan.FromSeconds(61));
        harness.Pacer.TryAcquire("locations/1").Should().BeTrue();
        harness
            .Options.EditsPerMinute.Should()
            .BeLessThan(GoogleOptions.ProviderEditLimitPerMinute);
    }

    [Fact]
    public async Task RateLimitedIsRetriedOnceAndSpendsNothing()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R041
        var harness = new GbpHarness();
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.RateLimited);

        var receipt = await harness.RunAsync(GbpTestData.Post());

        receipt.State.Should().Be(PublicationStates.Published);
        harness.Client.Writes.Should().HaveCount(2);
        harness.Delay.Waits.Should().Equal(harness.Options.RateLimitRetryDelay);
        harness.Notifier.Slipped.Should().Be(0);
    }

    [Fact]
    public async Task RateLimitedTwiceSlipsAndTellsTheOwnerOnce()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R041
        var harness = new GbpHarness();
        var request = GbpTestData.Post();
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.RateLimited);
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.RateLimited);

        var slipped = await harness.RunAsync(request);

        slipped.State.Should().Be(PublicationStates.Accepted);
        slipped.Code.Should().Be(PublicationCodes.RateLimited);
        harness.Client.Writes.Should().HaveCount(2);
        harness.Notifier.Slipped.Should().Be(1);

        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.RateLimited);
        harness.Client.WriteFailures.Enqueue(GoogleClientFailure.RateLimited);
        (await harness.RunAsync(request)).Code.Should().Be(PublicationCodes.RateLimited);
        harness.Notifier.Slipped.Should().Be(1);

        (await harness.RunAsync(request)).State.Should().Be(PublicationStates.Published);
    }

    [Fact]
    public async Task AWriteOverThePaceSlipsWithoutReachingGoogle()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R041
        var harness = new GbpHarness(editsPerMinute: 1);
        (await harness.RunAsync(GbpTestData.Post("one", "a")))
            .State.Should()
            .Be(PublicationStates.Published);
        var second = GbpTestData.Post("two", "b");

        var slipped = await harness.RunAsync(second);

        slipped.Code.Should().Be(PublicationCodes.RateLimited);
        harness.Client.Writes.Should().HaveCount(1);
        harness.Clock.Advance(TimeSpan.FromSeconds(61));
        (await harness.RunAsync(second)).State.Should().Be(PublicationStates.Published);
        harness.Client.Writes.Should().HaveCount(2);
    }

    [Fact]
    public async Task StoredTracesHoldOnlyIdsAndDigestsTaggedGoogleDerivedWithAThirtyDayPurge()
    {
        // Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R042
        var harness = new GbpHarness();
        harness.Client.LiveFieldValue = "[\"mon-fri 10-4\"]";
        var receipts = new List<ExecutorReceipt>
        {
            await harness.RunAsync(GbpTestData.Update(key: "u1")),
            await harness.RunAsync(GbpTestData.Reply(key: "r1")),
            await harness.RunAsync(GbpTestData.Post("approved post", "p1")),
        };

        var stored =
            JsonSerializer.Serialize(harness.Intents.All) + JsonSerializer.Serialize(receipts);
        stored.Should().NotContain(FakeGoogleClient.LiveSentinel);
        var traces = await harness.Derived.ListAsync(default);
        traces.Should().NotBeEmpty();
        traces
            .Should()
            .OnlyContain(t =>
                t.Tag == GoogleDerived.Tag
                && t.PurgeAfter - t.StoredAt == TimeSpan.FromDays(GoogleDerived.RetentionDays)
                && !t.Digest.Contains(FakeGoogleClient.LiveSentinel)
                && t.Digest.Length == 64
            );

        (await harness.Derived.PurgeExpiredAsync(harness.Clock.Now.AddDays(29), default))
            .Should()
            .Be(0);
        (await harness.Derived.PurgeExpiredAsync(harness.Clock.Now.AddDays(31), default))
            .Should()
            .Be(traces.Count);
        (await harness.Derived.ListAsync(default)).Should().BeEmpty();
    }
}
