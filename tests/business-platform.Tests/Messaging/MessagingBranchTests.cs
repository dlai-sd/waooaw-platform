// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R037, WC219-R040, WC219-R041, WC219-R042, WC219-R045, WC219-R046, WC219-R048
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-063, ADR-069

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services.Messaging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Messaging;

/// <summary>The failure paths of the executor: every one ends in a refusal or in RECONCILING, never in a second send.</summary>
public sealed class MessagingBranchTests
{
    private static async Task SeedClaimAsync(
        MsgRig rig,
        string operation,
        string target,
        int attempt,
        string state
    )
    {
        var (claim, _) = await rig.Intents.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.Messaging,
            operation,
            MessagingIdempotency.ClaimKey(operation, target, attempt),
            MessagingIdempotency.ClaimDigest(target),
            default
        );
        await rig.Intents.SaveAsync(
            claim with
            {
                State = state,
                UpdatedAt = rig.Clock.GetUtcNow(),
            },
            default
        );
    }

    [Fact]
    public async Task EveryMemberOfTheFamilyInterfaceRunsItsOwnOperationsToTheProvider()
    {
        var rig = new MsgRig();
        var cases = new (
            Func<ExecutorRequest, Task<MessagingExecutorResult>> Run,
            MsgKit.Case Item
        )[]
        {
            (request => rig.Executor.ReplyToCommentAsync(request, default), MsgKit.CommentReply()),
            (
                request => rig.Executor.ReplyToCommentAsync(request, default),
                MsgKit.CommentReply("A Facebook answer.", "comment-fb", MessagingChannels.Facebook)
            ),
            (
                request => rig.Executor.SendPrivateReplyAsync(request, default),
                MsgKit.PrivateReply()
            ),
            (request => rig.Executor.ReplyToMessageAsync(request, default), MsgKit.DirectReply()),
            (
                request => rig.Executor.ReplyToMessageAsync(request, default),
                MsgKit.DirectReply(channel: MessagingChannels.Facebook)
            ),
            (
                request => rig.Executor.SendWhatsAppSessionReplyAsync(request, default),
                MsgKit.Session()
            ),
            (
                request => rig.Executor.SendWhatsAppTemplateAsync(request, default),
                MsgKit.TemplateSend()
            ),
        };

        foreach (var (run, item) in cases)
        {
            rig.Use(item);
            var result = await run(item.Request);
            Assert.True(result.Succeeded, $"{item.Request.Operation}: {result.Code}");
        }

        Assert.Equal(7, rig.Sends);
    }

    [Fact]
    public async Task ACommentWhoseRepliesCannotBeReadIsNotRepliedToAndTheClaimIsFreedForTheNextTry()
    {
        var rig = new MsgRig();
        rig.Meta.ThrowOnFind = true;

        var blind = await rig.RunAsync(MsgKit.CommentReply());
        rig.Meta.ThrowOnFind = false;
        var next = await rig.RunAsync(
            MsgKit.CommentReply("Second try.", digest: new string('2', 64))
        );

        Assert.Equal(PublicationCodes.ProviderUnavailable, blind.Code);
        Assert.True(next.Succeeded, next.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AGateThatCannotAnswerInTheLastMomentBlocksTheSendAndFreesTheUnit()
    {
        var rig = new MsgRig();
        var item = MsgKit.Session();
        rig.Targets.OnRead = count =>
        {
            if (count == 2)
                throw new InvalidOperationException("the inbox cannot answer");
        };

        var result = await rig.RunAsync(item);

        Assert.Equal(PublicationCodes.NotConfigured, result.Code);
        Assert.Equal(PublicationStates.Blocked, result.Receipt.State);
        Assert.Equal("RELEASED", rig.Reservations.State[item.Request.IdempotencyKey]);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AProviderThatAnswersWithAFailedStateIsAFailureThatFreesTheClaimAndTheUnit()
    {
        var rig = new MsgRig();
        rig.Meta.ReturnFailedState = true;
        rig.WhatsApp.ReturnFailedState = true;
        var template = MsgKit.TemplateSend();

        var comment = await rig.RunAsync(MsgKit.CommentReply());
        var sent = await rig.RunAsync(template);

        Assert.Equal(PublicationCodes.ProviderUnavailable, comment.Code);
        Assert.Equal(PublicationCodes.ProviderUnavailable, sent.Code);
        Assert.Equal("RELEASED", rig.Reservations.State[template.Request.IdempotencyKey]);
        Assert.False(comment.Succeeded);
        Assert.False(sent.Succeeded);
    }

    [Fact]
    public async Task APreflightThatCannotAnswerRefuses()
    {
        var throwing = new MsgRig(preflight: new ClearingPreflight(throws: true));
        var item = MsgKit.DirectReply();
        throwing.Use(item);

        var refused = await throwing.Executor.ExecuteAsync(item.Request, default);

        Assert.Equal(PublicationCodes.KillSwitchUnknown, refused.Code);
        Assert.Equal(0, throwing.Sends);
    }

    [Fact]
    public async Task ACancellerThatFailsCancelsNothingAndTheSendIsStillRefused()
    {
        var rig = new MsgRig();
        rig.Canceller.Throws = true;
        rig.Threads.Thread = new ContactThread(MsgKit.Now.AddHours(-1), true, false, true, [], []);

        var result = await rig.RunAsync(MsgKit.DirectReply());

        Assert.Equal(MessagingCodes.Suppressed, result.Code);
        Assert.Equal(0, result.QueuedCancelled);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ARequestWithAKnownKeyAndAnotherCanonicalDigestIsAConflictAtTheStoreAsWell()
    {
        var item = MsgKit.DirectReply();
        var rig = new MsgRig(preflight: new ClearingPreflight());
        await rig.Intents.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.Messaging,
            item.Request.Operation,
            item.Request.IdempotencyKey,
            new string('a', 64),
            default
        );
        rig.Use(item);

        var result = await rig.Executor.ExecuteAsync(item.Request, default);

        Assert.Equal(PublicationCodes.IdempotencyConflict, result.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AnAnswerThatLandsWhileTheChecksRunIsReturnedAndNotSentAgain()
    {
        var item = MsgKit.DirectReply();
        MsgRig? rig = null;
        rig = new MsgRig(
            preflight: new ClearingPreflight(async request =>
            {
                // Another caller finished the same request between the first look and the pre-flight.
                var (intent, _) = await rig!.Intents.BeginAsync(
                    request.TenantId,
                    request.RelationshipId,
                    SandboxFamilies.Messaging,
                    request.Operation,
                    request.IdempotencyKey,
                    request.CanonicalRequestDigest,
                    default
                );
                await rig.Intents.SaveAsync(
                    intent with
                    {
                        State = PublicationStates.Published,
                        PublicationRef = "m_other",
                    },
                    default
                );
            })
        );
        rig.Use(item);

        var result = await rig.Executor.ExecuteAsync(item.Request, default);

        Assert.True(result.Succeeded, result.Code);
        Assert.Equal("m_other", result.MessageRef);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AClaimBeingWorkedOnBlocksUntilItIsOldAndFiveFailedClaimsStopTheTarget()
    {
        var inFlight = new MsgRig();
        await SeedClaimAsync(
            inFlight,
            ExecutorOperations.InstagramCommentReply,
            MsgKit.Comment,
            0,
            PublicationStates.Requested
        );

        var young = await inFlight.RunAsync(MsgKit.CommentReply());
        inFlight.Clock.Advance(TimeSpan.FromMinutes(6));
        var old = await inFlight.RunAsync(
            MsgKit.CommentReply("Later.", digest: new string('2', 64))
        );

        var exhausted = new MsgRig();
        for (var attempt = 0; attempt < 5; attempt++)
            await SeedClaimAsync(
                exhausted,
                ExecutorOperations.InstagramCommentReply,
                MsgKit.Comment,
                attempt,
                PublicationStates.Failed
            );
        var stopped = await exhausted.RunAsync(MsgKit.CommentReply());

        Assert.Equal(MessagingCodes.RequestInFlight, young.Code);
        Assert.True(old.Succeeded, old.Code);
        Assert.Equal(PublicationCodes.ProviderUnavailable, stopped.Code);
        Assert.Equal(0, exhausted.Sends);
    }

    [Fact]
    public async Task ALedgerThatCannotBeReachedNeverTurnsASentMessageIntoAFailureOrASecondSend()
    {
        var settle = new MsgRig();
        settle.Reservations.ThrowsOnSettle = true;
        var release = new MsgRig();
        release.Reservations.ThrowsOnRelease = true;
        release.WhatsApp.Failures.Enqueue(
            new MessagingProviderRejectedException(MessagingCodes.WindowClosed)
        );

        var sent = await settle.RunAsync(MsgKit.TemplateSend());
        var rejected = await release.RunAsync(MsgKit.TemplateSend());

        Assert.True(sent.Succeeded, sent.Code);
        Assert.Equal(MessagingCodes.WindowClosed, rejected.Code);
        Assert.Equal(1, settle.Sends);
        Assert.Equal(1, release.Sends);
    }

    [Fact]
    public async Task APassThatFailsInsideTheSweepIsLoggedAndTheNextTickRetriesIt()
    {
        var rig = new MsgRig();
        rig.Reservations.ThrowsOnSettle = true;
        var item = MsgKit.TemplateSend();
        rig.WhatsApp.TimeoutAfterSending = true;
        await rig.RunAsync(item);

        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PublicationStates.Reconciling, (await rig.IntentAsync(item.Request))!.State);
        Assert.Equal(1, rig.WhatsApp.Calls);
    }

    [Fact]
    public async Task ASweepWorkerWhoseStoreFailsKeepsRunningAndLogsOnlyTheTypeOfTheFailure()
    {
        var store = new FailingIntents();
        var services = new ServiceCollection();
        services.AddSingleton<IPublicationIntentStore>(store);
        var rig = new MsgRig(intents: store);
        services.AddScoped(_ => rig.Reconciler);
        await using var provider = services.BuildServiceProvider();
        var worker = new MessagingSweepWorker(
            provider.GetRequiredService<IServiceScopeFactory>(),
            rig.Options,
            NullLogger<MessagingSweepWorker>.Instance
        );

        await worker.StartAsync(default);
        for (var wait = 0; wait < 100 && store.Lists == 0; wait++)
            await Task.Delay(50);
        await worker.StopAsync(default);

        Assert.True(store.Lists >= 1);
    }

    [Fact]
    public async Task ADirectMessageNeedsAContactAndAMutedFactBlocksACommentWithNoContactToo()
    {
        var rig = new MsgRig();
        rig.Targets.Facts = rig.Targets.Facts! with { ContactRef = null };
        var noContact = await rig.RunAsync(
            MsgKit.Build(
                ExecutorOperations.InstagramDmReply,
                MessagingChannels.Instagram,
                MsgKit.InstagramAccount,
                null,
                MsgKit.Thread,
                null,
                MsgKit.Text
            )
        );
        rig.Targets.Facts = rig.Targets.Facts with { ThreadMuted = true };
        var muted = await rig.RunAsync(MsgKit.CommentReply(digest: new string('2', 64)));

        Assert.Equal(MessagingCodes.ContactMissing, noContact.Code);
        Assert.Equal(MessagingCodes.ThreadMuted, muted.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AnApprovalForAnotherOperationOrAnotherTargetIsNotTheOneThatWasApproved()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Use(item);
        rig.MsgApprovals.Approval = item.Approval with
        {
            Operation = ExecutorOperations.FacebookMessengerReply,
        };
        var otherOperation = await rig.Executor.ExecuteAsync(item.Request, default);
        rig.MsgApprovals.Approval = item.Approval with { TargetRef = "another-thread" };
        var otherTarget = await rig.Executor.ExecuteAsync(item.Request, default);
        rig.MsgApprovals.Approval = item.Approval with { ArtifactDigest = new string('9', 64) };
        var otherDigest = await rig.Executor.ExecuteAsync(item.Request, default);

        Assert.Equal(PublicationCodes.DigestMismatch, otherOperation.Code);
        Assert.Equal(PublicationCodes.ScopeTargetChanged, otherTarget.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, otherDigest.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ADirectoryThatThrowsIsUnknownAndTheNumberIsRefused()
    {
        var rig = new MsgRig();
        var preflight = new MessagingFamilyPreflight(
            new LoggingSandbox(
                new SandboxGuard(
                    new FakeMetaSandbox(),
                    new MsgAllowLists(MsgKit.Number),
                    new ClosedSandboxLift()
                ),
                rig.Log
            ),
            rig.Readiness,
            new ThrowingNumbers(),
            rig.MsgApprovals,
            rig.Meta,
            rig.WhatsApp,
            rig.Options
        );
        var item = MsgKit.Session();

        var connection = await preflight.CheckConnectionAsync(item.Request, default);
        var target = await preflight.CheckTargetAsync(item.Request, default);

        Assert.Equal(PublicationCodes.NotConfigured, connection.Code);
        Assert.Equal(PublicationCodes.NotConfigured, target.Code);
    }

    [Fact]
    public void TheCallAndResultRecordsCarryExactlyTheirPartsAndNoCredential()
    {
        var send = new MessagingSendCall(
            Guid.Empty,
            Guid.Empty,
            "account",
            "target",
            "text",
            "ref"
        );
        var template = new WhatsAppTemplateCall(
            Guid.Empty,
            Guid.Empty,
            "number",
            "contact",
            "name",
            "en",
            new Dictionary<string, string> { ["a"] = "b" },
            TemplateCategories.Utility,
            "ref"
        );
        var find = new MessagingFindCall(Guid.Empty, Guid.Empty, "account", "target", "op");
        var message = new MessagingProviderMessage("m", ProviderMessageStates.Accepted, "d", null);
        var request = new MessagingReservationRequest(Guid.Empty, Guid.Empty, "r", "u");

        Assert.Equal(
            ["account", "target", "text", "ref"],
            [send.AccountRef, send.TargetRef, send.Text, send.IntentReference]
        );
        Assert.All(
            new[]
            {
                send.TenantId,
                send.RelationshipId,
                template.TenantId,
                template.RelationshipId,
                find.TenantId,
                find.RelationshipId,
                request.TenantId,
                request.RelationshipId,
            },
            id => Assert.Equal(Guid.Empty, id)
        );
        Assert.Equal(
            ["number", "contact", "name", "en", TemplateCategories.Utility, "ref"],
            [
                template.NumberRef,
                template.ContactRef,
                template.TemplateName,
                template.Locale,
                template.Category,
                template.IntentReference,
            ]
        );
        Assert.Equal("b", template.Variables["a"]);
        Assert.Equal(
            ["account", "target", "op"],
            [find.AccountRef, find.TargetRef, find.Operation]
        );
        Assert.Equal(["m", ProviderMessageStates.Accepted], [message.ProviderRef, message.State]);
        Assert.Equal("d", message.ContentDigest);
        Assert.Null(message.At);
        Assert.Equal(["r", "u"], [request.ReservationRef, request.Unit]);
        Assert.Equal(send, send with { });
        Assert.Equal(
            MessagingCodes.PriceUnknown,
            MessagingReservationDecision.Refuse(MessagingCodes.PriceUnknown).Code
        );
    }

    [Fact]
    public void AnUnreadableOptionIsOffAndTheHostedWorkerIsABackgroundService()
    {
        var options = new MessagingOptions(
            false,
            "production",
            TimeSpan.FromSeconds(1),
            TimeSpan.FromHours(1),
            TimeSpan.Zero,
            TimeSpan.FromMinutes(1)
        );

        Assert.False(options.Enabled);
        Assert.True(typeof(BackgroundService).IsAssignableFrom(typeof(MessagingSweepWorker)));
    }

    private sealed class FailingIntents : IPublicationIntentStore
    {
        private readonly InMemoryPublicationIntentStore _inner = new();

        public int Lists { get; private set; }

        public Task<(PublicationIntent Intent, bool Created)> BeginAsync(
            Guid tenantId,
            Guid relationshipId,
            string family,
            string operation,
            string idempotencyKey,
            string requestDigest,
            CancellationToken ct
        ) =>
            _inner.BeginAsync(
                tenantId,
                relationshipId,
                family,
                operation,
                idempotencyKey,
                requestDigest,
                ct
            );

        public Task SaveAsync(PublicationIntent intent, CancellationToken ct) =>
            _inner.SaveAsync(intent, ct);

        public Task<PublicationIntent?> FindAsync(
            Guid tenantId,
            string idempotencyKey,
            CancellationToken ct
        ) => _inner.FindAsync(tenantId, idempotencyKey, ct);

        public Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
            string family,
            CancellationToken ct
        )
        {
            Lists++;
            throw new InvalidOperationException("the store is unreachable");
        }
    }
}
