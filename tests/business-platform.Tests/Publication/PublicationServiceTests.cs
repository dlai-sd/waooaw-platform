// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R002 to WC217-R009, WC217-R012, WC217-R014, WC217-R017, WC217-R020 to WC217-R022
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class PublicationServiceTests
{
    private static MetaPublishException Failure(MetaPublishFailure failure, string? words = null) =>
        new(failure, words);

    private static int Count(PublicationRig rig, string entry) =>
        rig.Log.Count(value => value == entry);

    [Fact]
    public async Task TheSamePublishRequestTwiceIsOnePostAndTheSameReceipt()
    {
        var rig = new PublicationRig();

        var first = await rig.PublishAsync();
        var second = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Published, first.Receipt.State);
        Assert.Equal("m1", first.Receipt.PublicationRef);
        Assert.Equal(first.Receipt, second.Receipt);
        Assert.NotNull(first.Receipt.ReceiptDigest);
        Assert.Equal(1, rig.Meta.CreateCalls);
        Assert.Equal(1, Count(rig, "provider.publish"));
        Assert.Equal(PublicationItemStates.Published, first.ItemState);
        Assert.Contains(rig.Timeline.Entries, entry => entry.State == PublicationStates.Published);
    }

    [Fact]
    public async Task TheSameKeyWithADifferentRequestHashIsAConflictBeforeAnyProviderCall()
    {
        var rig = new PublicationRig();
        await rig.Store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            "slot-key-0001",
            "earlier-digest",
            default
        );

        var outcome = await rig.PublishAsync(PublicationKit.Request(requestDigest: "later-digest"));

        Assert.Equal(PublicationCodes.IdempotencyConflict, outcome.Receipt.Code);
        Assert.Empty(rig.Guard.Operations);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task AFailureAfterTheContainerWasCreatedResumesFromTheStoredContainerIdAndCreatesOnePost()
    {
        var rig = new PublicationRig();
        rig.Meta.FailStatusOnce(Failure(MetaPublishFailure.Unavailable));

        var first = await rig.PublishAsync();
        var stored = MetaPublishStep.Parse((await rig.IntentAsync()).StepRef);
        var second = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Reconciling, first.Receipt.State);
        Assert.Equal("c1", stored!.ContainerId);
        Assert.False(stored.PublishAttempted);
        Assert.Equal(PublicationStates.Published, second.Receipt.State);
        Assert.Equal(1, rig.Meta.CreateCalls);
        Assert.Equal(["c1"], rig.Meta.Published);
    }

    [Fact]
    public async Task AContainerThatIsAlreadyPublishedGetsItsReceiptAndNoSecondMediaPublishCall()
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.Published, null),
        ]);

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Published, outcome.Receipt.State);
        Assert.Equal("c1", outcome.Receipt.PublicationRef);
        Assert.Equal(0, Count(rig, "provider.publish"));
    }

    [Fact]
    public async Task AnExpiredConnectionIsNotRetriedNeedsRepairAndLeavesTheItemApprovedAndWaiting()
    {
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(Failure(MetaPublishFailure.CredentialExpired));

        var outcome = await rig.PublishAsync();
        rig.Meta.Readiness = MetaReadinessStates.NeedsRepair;
        var again = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Failed, outcome.Receipt.State);
        Assert.Equal(PublicationCodes.CredentialExpired, outcome.Receipt.Code);
        Assert.Equal(PublicationItemStates.Scheduled, outcome.ItemState);
        Assert.Equal(PublicationCodes.NeedsRepair, again.Receipt.Code);
        Assert.Equal(1, Count(rig, "provider.create"));
    }

    [Fact]
    public async Task ATimeoutWaitsInReconcilingAndTheWorkerReadsTheProviderAndNeverPublishesAgain()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Failure(MetaPublishFailure.Unavailable));

        var first = await rig.PublishAsync();
        var repeat = await rig.PublishAsync();
        // The provider did post it before the timeout.
        rig.Meta.Published.Add("c1");
        var looked = await rig.Reconciler.RunOnceAsync(default);
        var settled = await rig.IntentAsync();

        Assert.Equal(PublicationStates.Reconciling, first.Receipt.State);
        Assert.Equal(PublicationStates.Reconciling, repeat.Receipt.State);
        Assert.Equal(1, looked);
        Assert.Equal(PublicationStates.Published, settled.State);
        Assert.Equal(1, Count(rig, "provider.publish"));
        var settlement = Assert.Single(rig.Settler.Settlements);
        Assert.Equal(PublicationItemStates.Published, settlement.ItemState);
        Assert.Equal(PublicationKit.Slot, settlement.SlotId);
    }

    [Fact]
    public async Task AnIntentThatStaysUnprovenPastTheBoundedTimeBecomesOutcomeUnknownAndIsNeverPublished()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Failure(MetaPublishFailure.Unavailable));
        await rig.PublishAsync();

        rig.Clock.Value = PublicationKit.Now.AddHours(25);
        await rig.Reconciler.RunOnceAsync(default);
        var intent = await rig.IntentAsync();

        Assert.Equal(PublicationStates.OutcomeUnknown, intent.State);
        Assert.Equal(PublicationItemStates.Scheduled, PublicationItemStates.Of(intent.State));
        Assert.Equal(1, Count(rig, "provider.publish"));
        Assert.Empty(rig.Settler.Settlements);
    }

    [Fact]
    public async Task ALateSuccessWhilePublicationIsStoppedIsRecordedAsEvidenceOnly()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Failure(MetaPublishFailure.Unavailable));
        await rig.PublishAsync();
        rig.Meta.Published.Add("c1");
        rig.Stop.State = new PublicationStopState(false, false, true);

        await rig.Reconciler.RunOnceAsync(default);
        var intent = await rig.IntentAsync();

        Assert.Equal(PublicationStates.Stopped, intent.State);
        Assert.Equal(MetaPublishCodes.LateSuccessEvidence, intent.Code);
        Assert.Equal("c1", intent.PublicationRef);
        Assert.Empty(rig.Settler.Settlements);
    }

    [Fact]
    public async Task ATimeoutReadThatCannotBeMadeLeavesTheIntentWaitingUntouched()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Failure(MetaPublishFailure.Unavailable));
        await rig.PublishAsync();
        rig.Stop.Throws = true;

        await rig.Reconciler.RunOnceAsync(default);

        Assert.Equal(PublicationStates.Reconciling, (await rig.IntentAsync()).State);
    }

    [Fact]
    public async Task AKillSwitchStopsThePublicationBeforeAnyProviderCall()
    {
        var rig = new PublicationRig();
        rig.Stop.State = new PublicationStopState(true, false, false);

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Stopped, outcome.Receipt.State);
        Assert.Equal(PublicationCodes.KillSwitch, outcome.Receipt.Code);
        Assert.Equal(PublicationItemStates.Scheduled, outcome.ItemState);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task AProviderContentRefusalGoesBackForARewriteSpendsNothingAndNeedsANewDigestAndANewPolicyCheck()
    {
        var rig = new PublicationRig();
        rig.Meta.FailCreateOnce(
            Failure(
                MetaPublishFailure.ContentRejected,
                "The wording about results was not accepted."
            )
        );

        var refused = await rig.PublishAsync();
        var repeat = await rig.PublishAsync();
        var rewritten = await rig.PublishAsync(
            PublicationKit.Request(key: "slot-key-0002", requestDigest: "digest-of-the-rewrite")
        );

        Assert.Equal(PublicationStates.Failed, refused.Receipt.State);
        Assert.Equal(MetaPublishCodes.ContentRejected, refused.Receipt.Code);
        Assert.Equal("The wording about results was not accepted.", refused.RewriteReason);
        Assert.Equal(PublicationItemStates.PublishFailed, refused.ItemState);
        Assert.Equal(PublicationStates.Failed, repeat.Receipt.State);
        Assert.Equal(2, Count(rig, "provider.create"));
        Assert.Equal(PublicationStates.Published, rewritten.Receipt.State);
        Assert.Equal(2, rig.Policy.Calls);
    }

    [Fact]
    public async Task AMissingScopeConfirmationRefusesPublicationBeforeTheProviderIsCalled()
    {
        var rig = new PublicationRig();
        rig.Guard.Verdict = new PublishGuardVerdict(false, "SCOPE_CONFIRMATION_MISSING");

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Blocked, outcome.Receipt.State);
        Assert.Equal("SCOPE_CONFIRMATION_MISSING", outcome.Receipt.Code);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
    }

    [Theory]
    [InlineData("instagram.delete_content")]
    [InlineData("email.send")]
    [InlineData(ExecutorOperations.GbpPostCreate)]
    public async Task AnOperationThatIsNotTheInstagramPostIsRefusedAndNoIntentIsCreated(
        string operation
    )
    {
        var rig = new PublicationRig();

        var outcome = await rig.PublishAsync(PublicationKit.Request(operation: operation));

        Assert.Equal(PublicationCodes.OperationNotAdmitted, outcome.Receipt.Code);
        Assert.Null(await rig.Store.FindAsync(PublicationKit.Tenant, "slot-key-0001", default));
    }

    [Fact]
    public async Task WithThePublicationFlagOffNothingRunsAndNoIntentIsWritten()
    {
        var rig = new PublicationRig(enabled: false);

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationCodes.NotConfigured, outcome.Receipt.Code);
        Assert.Empty(rig.Log);
        Assert.Null(await rig.Store.FindAsync(PublicationKit.Tenant, "slot-key-0001", default));
    }

    [Fact]
    public async Task AfterTheContainerIsExpiredAResumeCreatesANewContainerAndANewStepAndNeverReusesTheOldId()
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.InProgress, null),
            new MetaContainerStatus(MetaContainerStatusCodes.InProgress, null),
            new MetaContainerStatus(MetaContainerStatusCodes.InProgress, null),
            new MetaContainerStatus(MetaContainerStatusCodes.Expired, null),
        ]);

        var waiting = await rig.PublishAsync();
        var resumed = await rig.PublishAsync();
        var step = MetaPublishStep.Parse((await rig.IntentAsync()).StepRef);

        Assert.Equal(PublicationStates.Reconciling, waiting.Receipt.State);
        Assert.Equal(MetaPublishCodes.ContainerInProgress, waiting.Receipt.Code);
        Assert.Equal(PublicationStates.Published, resumed.Receipt.State);
        Assert.Equal(["c1", "c2"], rig.Meta.Created);
        Assert.Equal(["c2"], rig.Meta.Published);
        Assert.All(rig.Meta.StatusReads.Skip(4), container => Assert.Equal("c2", container));
        Assert.Equal(2, step!.Attempt);
        Assert.Equal("c2", step.ContainerId);
    }

    [Fact]
    public async Task AMissingPagePublishingAuthorizationIsAccountUnsupportedWithTheOwnerMessage()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(
            Failure(
                MetaPublishFailure.AccountUnsupported,
                MetaPublishCodes.PagePublishingAuthorizationMessage
            )
        );

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationCodes.AccountUnsupported, outcome.Receipt.Code);
        Assert.Equal(MetaPublishCodes.PagePublishingAuthorizationMessage, outcome.OwnerMessage);
        Assert.Equal(PublicationItemStates.Scheduled, outcome.ItemState);
    }

    [Fact]
    public async Task AConfigIssueIsReconcilingWithTheReasonShownAndTheWorkerLeavesItForAPerson()
    {
        var rig = new PublicationRig();
        rig.Meta.ConfigIssue = "CAPTION_NOT_ATTACHED";

        var outcome = await rig.PublishAsync();
        await rig.Reconciler.RunOnceAsync(default);
        var intent = await rig.IntentAsync();

        Assert.Equal(PublicationStates.Reconciling, outcome.Receipt.State);
        Assert.Equal("config_issue:CAPTION_NOT_ATTACHED", outcome.Receipt.Code);
        Assert.Contains("caption not attached", outcome.OwnerMessage);
        Assert.Equal("m1", outcome.Receipt.PublicationRef);
        Assert.Equal(PublicationStates.Reconciling, intent.State);
        Assert.Empty(rig.Settler.Settlements);
    }

    [Fact]
    public void TheAdapterMapsEveryGraphRefusalToTheClosedRefusalOfTheMetaFamily()
    {
        var accountUnsupported = InstagramAdapter.ToPublishFailure(
            new MetaGraphException(MetaGraphFailure.AccountUnsupported)
        );

        Assert.Equal(MetaPublishFailure.AccountUnsupported, accountUnsupported.Failure);
        Assert.Equal(
            MetaPublishCodes.PagePublishingAuthorizationMessage,
            accountUnsupported.OwnerMessage
        );
        Assert.Equal(
            MetaPublishFailure.CredentialExpired,
            InstagramAdapter
                .ToPublishFailure(new MetaGraphException(MetaGraphFailure.AuthRejected))
                .Failure
        );
        Assert.Equal(
            MetaPublishFailure.RateLimited,
            InstagramAdapter
                .ToPublishFailure(new MetaGraphException(MetaGraphFailure.RateLimited))
                .Failure
        );
        Assert.Equal(
            MetaPublishFailure.Unavailable,
            InstagramAdapter
                .ToPublishFailure(new MetaGraphException(MetaGraphFailure.Unavailable))
                .Failure
        );
        Assert.Equal(
            MetaPublishFailure.ContentRejected,
            InstagramAdapter
                .ToPublishFailure(new MetaGraphException(MetaGraphFailure.ContentRejected))
                .Failure
        );
    }

    [Fact]
    public void TheItemStateOfEveryPublicationStateFollowsSection6()
    {
        var states = typeof(PublicationStates)
            .GetFields()
            .Where(field => field.IsLiteral)
            .Select(field => (string)field.GetRawConstantValue()!)
            .ToArray();

        Assert.Equal(13, states.Length);
        foreach (var state in states)
        {
            var expected = state switch
            {
                PublicationStates.Published
                or PublicationStates.CorrectionRequired
                or PublicationStates.DeletePending
                or PublicationStates.Deleted => OperationVocabulary.States.Published,
                PublicationStates.Failed => OperationVocabulary.States.PublishFailed,
                _ => OperationVocabulary.States.Scheduled,
            };
            Assert.Equal(expected, PublicationItemStates.Of(state));
        }
        Assert.Equal(
            OperationVocabulary.States.Scheduled,
            PublicationItemStates.Of(PublicationStates.Reconciling)
        );
        Assert.Equal(
            OperationVocabulary.States.Scheduled,
            PublicationItemStates.Of(PublicationStates.OutcomeUnknown)
        );
        Assert.Equal(
            OperationVocabulary.States.Scheduled,
            PublicationItemStates.Of(PublicationStates.Failed, PublicationCodes.CredentialExpired)
        );
        Assert.Equal(
            OperationVocabulary.States.PublishFailed,
            PublicationItemStates.Of(PublicationStates.Failed, MetaPublishCodes.ContentRejected)
        );
    }

    [Fact]
    public async Task TheCapabilityRuleSetCarriesItsFetchDateAndAnExpiredSetRaisesCapabilityStale()
    {
        var seed = CapabilityRuleSet.Seed;
        var rig = new PublicationRig();
        rig.Clock.Value = new DateTimeOffset(2027, 3, 11, 9, 0, 0, TimeSpan.Zero);

        var outcome = await rig.PublishAsync();

        Assert.Equal(new DateOnly(2026, 12, 10), seed.FetchedOn);
        Assert.True(seed.ExpiresOn > seed.FetchedOn);
        Assert.False(seed.IsExpired(PublicationKit.Now));
        Assert.True(seed.IsExpired(rig.Clock.Value));
        Assert.Equal(PublicationCodes.CapabilityStale, outcome.Receipt.Code);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
    }

    [Theory]
    [InlineData("image/png")]
    [InlineData("image/gif")]
    public void ARenderingThatBreaksTheRuleSetIsRefusedBeforeAnyProviderCall(string contentType)
    {
        var rendering = InstagramRendering.Read(
            PublicationKit.ImageRendering(contentType: contentType)
        );

        var code = InstagramRenderingValidator.Validate(
            rendering,
            CapabilityRuleSet.Seed,
            PublicationKit.Now
        );

        Assert.Equal(PublicationCodes.InvalidRequest, code);
    }

    [Fact]
    public void ACaptionOverTheLimitOrWithTooManyHashtagsIsRefused()
    {
        var tooLong = InstagramRendering.Read(
            PublicationKit.ImageRendering(caption: new string('a', 2201))
        );
        var tooManyTags = InstagramRendering.Read(
            PublicationKit.ImageRendering(
                caption: string.Join(' ', Enumerable.Range(0, 31).Select(index => $"#tag{index}"))
            )
        );
        var fine = InstagramRendering.Read(PublicationKit.ImageRendering());

        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                tooLong,
                CapabilityRuleSet.Seed,
                PublicationKit.Now
            )
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            InstagramRenderingValidator.Validate(
                tooManyTags,
                CapabilityRuleSet.Seed,
                PublicationKit.Now
            )
        );
        Assert.Null(
            InstagramRenderingValidator.Validate(fine, CapabilityRuleSet.Seed, PublicationKit.Now)
        );
    }
}
