// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R037, WC219-R038, WC219-R039, WC219-R040, WC219-R041
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-063, ADR-069

using Microsoft.Extensions.Configuration;
using Moq;
using Waooaw.BusinessPlatform.Services.Messaging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.Messaging;

public sealed class MessagingExecutorTests
{
    private static readonly string[] SevenOperations =
    [
        ExecutorOperations.InstagramCommentReply,
        ExecutorOperations.FacebookCommentReply,
        ExecutorOperations.MetaPrivateReplySend,
        ExecutorOperations.InstagramDmReply,
        ExecutorOperations.FacebookMessengerReply,
        ExecutorOperations.WhatsAppSessionReply,
        ExecutorOperations.WhatsAppTemplateSend,
    ];

    [Theory]
    [InlineData(ExecutorOperations.InstagramCommentReply)]
    [InlineData(ExecutorOperations.FacebookCommentReply)]
    [InlineData(ExecutorOperations.MetaPrivateReplySend)]
    [InlineData(ExecutorOperations.InstagramDmReply)]
    [InlineData(ExecutorOperations.FacebookMessengerReply)]
    [InlineData(ExecutorOperations.WhatsAppSessionReply)]
    [InlineData(ExecutorOperations.WhatsAppTemplateSend)]
    public async Task EveryOneOfTheSevenOperationsReachesAClientOnlyWithTheEngineDecisionOfItsOwnOperation(
        string operation
    )
    {
        var rig = new MsgRig();

        var result = await rig.RunAsync(MsgKit.CaseFor(operation));

        Assert.True(result.Succeeded, result.Code);
        Assert.Equal([operation], rig.Guard.Operations);
        Assert.Equal(1, rig.Sends);
        var cleared = operation
            is ExecutorOperations.WhatsAppSessionReply
                or ExecutorOperations.WhatsAppTemplateSend
            ? null
            : rig.Meta.Sends.Single().Clearance;
        if (cleared is not null)
        {
            Assert.Equal(PublicationKit.Decision, cleared.DecisionRef);
            Assert.Equal(operation, cleared.Operation);
        }
        Assert.True(
            rig.Log.IndexOf("guard") < rig.Log.FindIndex(entry => entry.StartsWith("client.")),
            "the engine decision comes before any client call"
        );
    }

    [Theory]
    [InlineData("")]
    [InlineData("instagram.comment.hide")]
    [InlineData("whatsapp.broadcast.send")]
    [InlineData("Instagram.Comment.Reply")]
    public async Task AMissingOrUnlistedOperationIsDeniedByTheChainAndByTheExecutorBeforeAnyCall(
        string operation
    )
    {
        var rig = new MsgRig();
        var item = MsgKit.CommentReply();
        rig.Use(item);
        var request = item.Request with { Operation = operation };

        var chain = await rig.Chain.RunAsync(request, default);
        var executor = await rig.Executor.ExecuteAsync(request, default);

        Assert.Equal(PublicationCodes.OperationNotAdmitted, chain.Code);
        Assert.Equal(PublicationCodes.OperationNotAdmitted, executor.Code);
        Assert.Empty(rig.Guard.Operations);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AMemberOfTheFamilyInterfaceRefusesAnOperationThatBelongsToAnotherMember()
    {
        var rig = new MsgRig();
        var item = MsgKit.Session();
        rig.Use(item);

        var asComment = await rig.Executor.ReplyToCommentAsync(item.Request, default);
        var asTemplate = await rig.Executor.SendWhatsAppTemplateAsync(item.Request, default);
        var otherFamily = await rig.Executor.ExecuteAsync(
            item.Request with
            {
                Family = SandboxFamilies.Payment,
            },
            default
        );

        Assert.Equal(PublicationCodes.OperationNotAdmitted, asComment.Code);
        Assert.Equal(PublicationCodes.OperationNotAdmitted, asTemplate.Code);
        Assert.Equal(PublicationCodes.OperationNotAdmitted, otherFamily.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task WithoutAnEngineDecisionNoClientIsCalledNeitherForAPlainPassNorForADeniedDecision()
    {
        var plain = new MsgRig(preflight: new PassAllPreflight());
        var denied = new MsgRig();
        denied.Guard.Verdict = new PublishGuardVerdict(false, "ENGINE_DENIED");

        foreach (var operation in SevenOperations)
        {
            var item = MsgKit.CaseFor(operation);
            plain.Use(item);
            var passed = await plain.Executor.ExecuteAsync(item.Request, default);
            var refused = await denied.RunAsync(item);

            Assert.Equal(MetaPublishCodes.EvidenceVerificationRequired, passed.Code);
            Assert.Equal("ENGINE_DENIED", refused.Code);
        }
        Assert.Equal(0, plain.Sends);
        Assert.Equal(0, denied.Sends);
    }

    [Fact]
    public void EveryMemberOfBothClientInterfacesTakesTheEngineClearanceFirst()
    {
        var members = typeof(IMetaMessagingClient)
            .GetMethods()
            .Concat(typeof(IWhatsAppBusinessClient).GetMethods())
            .Where(method => !method.IsSpecialName)
            .ToArray();

        Assert.Equal(7, members.Length);
        Assert.All(
            members,
            method =>
                Assert.Equal(typeof(ExecutorClearance), method.GetParameters()[0].ParameterType)
        );
    }

    [Fact]
    public async Task OnlyTheExactApprovedTextIsSentAnEditIsANewDigestAndANewCheck()
    {
        var rig = new MsgRig();
        var approved = MsgKit.CommentReply("Thank you for asking.");
        rig.Use(approved);

        // The text changed but the digest did not: the approved record no longer matches what would go out.
        var edited = approved.Request with
        {
            Rendering = MsgKit.CommentReply("Thank you for asking!").Request.Rendering,
        };
        var sameDigest = await rig.Executor.ExecuteAsync(edited, default);
        // A new digest is a new check, and the owner has not approved it yet.
        var newDigest = MsgKit.CommentReply("Thank you for asking!", digest: new string('c', 64));
        var unapproved = await rig.Executor.ExecuteAsync(newDigest.Request, default);

        Assert.Equal(PublicationCodes.DigestMismatch, sameDigest.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, unapproved.Code);
        Assert.Equal(0, rig.Sends);

        var sent = await rig.RunAsync(newDigest);

        Assert.True(sent.Succeeded, sent.Code);
        Assert.Equal("Thank you for asking!", rig.Meta.Sends.Single().Call.Text);
    }

    [Fact]
    public async Task OnlyTheExactApprovedTemplateAndVariableValuesAreSent()
    {
        var rig = new MsgRig();
        var item = MsgKit.TemplateSend();
        rig.Use(item);
        var changed = MsgKit.TemplateSend(MsgKit.Booking(time: "11:00"));

        var refused = await rig.Executor.ExecuteAsync(changed.Request, default);
        var sent = await rig.Executor.ExecuteAsync(item.Request, default);

        Assert.Equal(PublicationCodes.DigestMismatch, refused.Code);
        Assert.True(sent.Succeeded, sent.Code);
        var call = rig.WhatsApp.TemplateSends.Single();
        Assert.Equal("10:00", call.Variables["time"]);
        Assert.Equal("booking_confirm", call.TemplateName);
    }

    [Fact]
    public async Task AnAllowWithChangesVerdictOrAHoldAtExecutionIsNotSent()
    {
        var verdict = PolicyVerdictKind.AllowWithChanges;
        var service = new Mock<IPolicyCheckService>();
        service.SetupGet(policy => policy.Enabled).Returns(true);
        service
            .Setup(policy => policy.RecheckAsync(It.IsAny<PolicyCheckRequest>(), default))
            .ReturnsAsync(() => new PolicyCheckResult(verdict, "1", "d", [], [], [], null, null));
        var rig = new MsgRig(policy: service.Object);

        var changes = await rig.RunAsync(MsgKit.Session());
        verdict = PolicyVerdictKind.HoldForOwner;
        var hold = await rig.RunAsync(MsgKit.Session(digest: new string('d', 64)));
        service
            .Setup(policy => policy.RecheckAsync(It.IsAny<PolicyCheckRequest>(), default))
            .ThrowsAsync(new PolicyArtifactNotFoundException());
        var missing = await rig.RunAsync(MsgKit.Session(digest: new string('e', 64)));
        verdict = PolicyVerdictKind.Allow;
        service
            .Setup(policy => policy.RecheckAsync(It.IsAny<PolicyCheckRequest>(), default))
            .ReturnsAsync(new PolicyCheckResult(verdict, "1", "d", [], [], [], null, null));
        var allowed = await rig.RunAsync(MsgKit.Session(digest: new string('f', 64)));

        Assert.Equal(PublicationCodes.PolicyBlocked, changes.Code);
        Assert.Equal(PublicationCodes.PolicyBlocked, hold.Code);
        Assert.Equal(PublicationCodes.PolicyBlocked, missing.Code);
        Assert.True(allowed.Succeeded, allowed.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AnItemWithoutBothOwnerActsOrWithoutAnApprovalIsRefused()
    {
        var rig = new MsgRig();

        var withoutActs = await rig.RunAsync(MsgKit.Session(ownerActs: false));
        rig.MsgApprovals.Approval = null;
        var withoutApproval = await rig.Executor.ExecuteAsync(MsgKit.Session().Request, default);
        rig.MsgApprovals.Throws = true;
        var unreadable = await rig.Executor.ExecuteAsync(MsgKit.Session().Request, default);

        Assert.Equal(PublicationCodes.NotApproved, withoutActs.Code);
        Assert.Equal(PublicationCodes.NotApproved, withoutApproval.Code);
        Assert.Equal(PublicationCodes.NotApproved, unreadable.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task NoStandingRulePathAndNoSystemActorActExistsAtLaunch()
    {
        var rig = new MsgRig();
        var rule = MsgKit.Build(
            ExecutorOperations.InstagramDmReply,
            MessagingChannels.Instagram,
            MsgKit.InstagramAccount,
            MsgKit.Contact,
            MsgKit.Thread,
            null,
            MsgKit.Text,
            standingRule: true
        );
        var system = MsgKit.Build(
            ExecutorOperations.InstagramDmReply,
            MessagingChannels.Instagram,
            MsgKit.InstagramAccount,
            MsgKit.Contact,
            MsgKit.Thread,
            null,
            MsgKit.Text,
            systemActor: true,
            digest: new string('2', 64)
        );

        var byRule = await rig.RunAsync(rule);
        var bySystem = await rig.RunAsync(system);

        Assert.Equal(MessagingCodes.StandingRuleRefused, byRule.Code);
        Assert.Equal(MessagingCodes.SystemActorRefused, bySystem.Code);
        Assert.False(ApprovalClasses.StandingRuleEligible("MESSAGE_REPLY"));
        Assert.False(ApprovalClasses.StandingRuleEligible("MESSAGE_OUTBOUND"));
        Assert.True(ApprovalClasses.NeverEligibleForStandingRule("MESSAGE_OUTBOUND"));
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AFirstMessageToANewContactIsNeverSentWithoutTheirOwnOptInEvenWithBothOwnerActs()
    {
        var rig = new MsgRig();
        rig.Threads.Thread = new ContactThread(null, false, false, false, [], []);
        rig.Consent.Entries = [];

        var template = await rig.RunAsync(MsgKit.TemplateSend());
        var message = await rig.RunAsync(MsgKit.DirectReply());

        Assert.Equal(MessagingCodes.ConsentMissing, template.Code);
        Assert.Equal(MessagingCodes.WindowClosed, message.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task TheSameRequestTwiceSendsOnceAndReturnsTheOriginalReceipt()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();

        var first = await rig.RunAsync(item);
        var second = await rig.RunAsync(item);

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(first.Receipt, second.Receipt);
        Assert.Equal(first.MessageRef, second.MessageRef);
        Assert.Equal(1, rig.Sends);
        Assert.Equal(1, rig.Log.Count(entry => entry == "guard"));
    }

    [Fact]
    public async Task ACommentThatAlreadyCarriesOurReplyGetsNone()
    {
        var rig = new MsgRig();
        rig.Meta.Replies[FakeMetaMessaging.Key("comment", MsgKit.Comment)] =
            new MessagingProviderMessage(
                "earlier",
                ProviderMessageStates.Accepted,
                MsgKit.TextDigest("An earlier reply."),
                MsgKit.Now
            );

        var result = await rig.RunAsync(MsgKit.CommentReply());

        Assert.Equal(MessagingCodes.CommentAlreadyReplied, result.Code);
        Assert.Equal(PublicationStates.Failed, result.Receipt.State);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task AReplyFoundOnTheCommentThatIsTheApprovedOneIsReportedSentWithoutSendingAgain()
    {
        var rig = new MsgRig();
        var item = MsgKit.CommentReply();
        rig.Meta.Replies[FakeMetaMessaging.Key("comment", MsgKit.Comment)] =
            new MessagingProviderMessage(
                "already-there",
                ProviderMessageStates.Accepted,
                MsgKit.TextDigest(MsgKit.Text),
                MsgKit.Now
            );

        var result = await rig.RunAsync(item);

        Assert.True(result.Succeeded, result.Code);
        Assert.Equal("already-there", result.MessageRef);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ASecondApprovedDigestForTheSameCommentGetsNoReplyEvenWhenTheProviderHidesOurs()
    {
        var rig = new MsgRig();
        var first = await rig.RunAsync(MsgKit.CommentReply("First answer."));
        rig.Meta.HideReplies = true;

        var second = await rig.RunAsync(
            MsgKit.CommentReply("Second answer.", digest: new string('9', 64))
        );

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(MessagingCodes.CommentAlreadyReplied, second.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AFailedFirstReplyFreesTheCommentForAnotherApprovedDigest()
    {
        var rig = new MsgRig();
        rig.Meta.Failures.Enqueue(
            new MessagingProviderRejectedException(MessagingCodes.ContentRejected)
        );

        var rejected = await rig.RunAsync(MsgKit.CommentReply("Rejected answer."));
        var second = await rig.RunAsync(
            MsgKit.CommentReply("A better answer.", digest: new string('8', 64))
        );

        Assert.Equal(MessagingCodes.ContentRejected, rejected.Code);
        Assert.True(second.Succeeded, second.Code);
        Assert.Equal(2, rig.Sends);
    }

    [Fact]
    public async Task AMessageHasOnePrivateReplyPerCommentAndItIsNotAPublicReply()
    {
        var rig = new MsgRig();

        var first = await rig.RunAsync(MsgKit.PrivateReply("First private answer."));
        var second = await rig.RunAsync(
            MsgKit.PrivateReply("Second private answer.", digest: new string('7', 64))
        );
        var publicReply = await rig.RunAsync(MsgKit.CommentReply("A public answer."));

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(MessagingCodes.PrivateReplyAlreadySent, second.Code);
        Assert.True(publicReply.Succeeded, publicReply.Code);
        Assert.Equal(2, rig.Sends);
    }

    [Fact]
    public async Task ADuplicateThatArrivesWhileTheFirstIsOnTheWireIsNotSentAndTheFirstStillSettles()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        MessagingExecutorResult? duplicate = null;
        rig.Meta.OnSend = _ =>
            duplicate = rig.Executor.ExecuteAsync(item.Request, default).GetAwaiter().GetResult();

        var first = await rig.RunAsync(item);

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(PublicationStates.Reconciling, duplicate!.Receipt.State);
        Assert.Equal(1, rig.Sends);
        Assert.Equal(PublicationStates.Published, (await rig.IntentAsync(item.Request))!.State);
    }

    [Fact]
    public async Task ADuplicateThatArrivesBeforeTheSendStartsIsToldTheRequestIsInFlight()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        MessagingExecutorResult? duplicate = null;
        rig.Targets.OnRead = count =>
        {
            if (count == 2)
                duplicate = rig
                    .Executor.ExecuteAsync(item.Request, default)
                    .GetAwaiter()
                    .GetResult();
        };

        var first = await rig.RunAsync(item);

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(MessagingCodes.RequestInFlight, duplicate!.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task TheIdempotencyKeyMustBeTheTargetAndDigestPairAndAnotherKeyIsRefused()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Use(item);

        var refused = await rig.Executor.ExecuteAsync(
            item.Request with
            {
                IdempotencyKey = "any-other-key",
            },
            default
        );

        Assert.Equal(PublicationCodes.InvalidRequest, refused.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Theory]
    [InlineData("""{"channel":"instagram"}""")]
    [InlineData("""[1]""")]
    [InlineData("""{"channel":"instagram","threadRef":"has space","text":"x"}""")]
    [InlineData("""{"channel":"whatsapp","threadRef":"thread-1","text":"x"}""")]
    [InlineData("""{"channel":"instagram","threadRef":"thread-1","text":"   "}""")]
    public async Task AMalformedRenderingIsRefusedBeforeAnyCheckReadsIt(string json)
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Use(item);
        var request = item.Request with
        {
            Rendering = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                json
            ),
        };

        var result = await rig.Executor.ExecuteAsync(request, default);

        Assert.Equal(PublicationCodes.InvalidRequest, result.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task TheStatusOfAMessageIsReadFromOurOwnIntentAndNeverFromTheProvider()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        var op = item.Request.Operation;

        var before = await rig.Executor.GetMessageStatusAsync(
            PublicationKit.Tenant,
            op,
            MsgKit.Thread,
            PublicationKit.Digest,
            default
        );
        await rig.RunAsync(item);
        var after = await rig.Executor.GetMessageStatusAsync(
            PublicationKit.Tenant,
            op,
            MsgKit.Thread,
            PublicationKit.Digest,
            default
        );
        var unlisted = await rig.Executor.GetMessageStatusAsync(
            PublicationKit.Tenant,
            "made.up",
            MsgKit.Thread,
            PublicationKit.Digest,
            default
        );

        Assert.Equal(MessageStatuses.NotFoundUnproven, before);
        Assert.Equal(MessageStatuses.Published, after);
        Assert.Equal(MessageStatuses.NotFoundUnproven, unlisted);
        Assert.Equal(0, rig.Meta.Finds);
    }

    [Fact]
    public async Task EveryStateOfAnIntentHasAMessageStatus()
    {
        var rig = new MsgRig();
        var statuses = new Dictionary<string, string>
        {
            [PublicationStates.Failed] = MessageStatuses.Failed,
            [PublicationStates.Blocked] = MessageStatuses.Failed,
            [PublicationStates.OutcomeUnknown] = MessageStatuses.OutcomeUnknown,
            [PublicationStates.Reconciling] = MessageStatuses.Processing,
            [PublicationStates.Dispatching] = MessageStatuses.Processing,
        };
        foreach (var (state, expected) in statuses)
        {
            var key = MessagingIdempotency.KeyFor(
                ExecutorOperations.InstagramDmReply,
                $"thread-{state}",
                PublicationKit.Digest
            );
            var (intent, _) = await rig.Intents.BeginAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                SandboxFamilies.Messaging,
                ExecutorOperations.InstagramDmReply,
                key,
                "d",
                default
            );
            await rig.Intents.SaveAsync(intent with { State = state }, default);

            Assert.Equal(
                expected,
                await rig.Executor.GetMessageStatusAsync(
                    PublicationKit.Tenant,
                    ExecutorOperations.InstagramDmReply,
                    $"thread-{state}",
                    PublicationKit.Digest,
                    default
                )
            );
        }
    }

    [Fact]
    public void TheRenderingAndTheKeysDescribeOneReplyOnlyOnceAndAreStable()
    {
        var item = MsgKit.CommentReply();
        var parsed = MessagingRendering.TryParse(item.Request.Rendering)!;

        Assert.Equal(MsgKit.Comment, parsed.TargetOf(item.Request.Operation));
        Assert.Equal(MsgKit.TextDigest(MsgKit.Text), parsed.ContentDigest());
        Assert.NotEqual(
            MessagingIdempotency.ClaimKey(ExecutorOperations.MetaPrivateReplySend, "c", 0),
            MessagingIdempotency.ClaimKey(ExecutorOperations.InstagramCommentReply, "c", 0)
        );
        Assert.Equal(
            MessagingIdempotency.ClaimKey(ExecutorOperations.InstagramCommentReply, "c", 1),
            MessagingIdempotency.ClaimKey(ExecutorOperations.FacebookCommentReply, "c", 1)
        );
        Assert.Empty(MessagingIdempotency.ClaimKey(ExecutorOperations.InstagramDmReply, "c", 0));
        Assert.Null(
            MessagingRendering.TryParse(
                System.Text.Json.JsonSerializer.SerializeToElement(
                    new { template = new { name = 1 } }
                )
            )
        );
    }

    [Fact]
    public void TheMessagingFlagAndItsAllowListKeyAreTheClosedOnes()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [MessagingOptions.EnabledKey] = "true",
                    [MessagingOptions.SweepSecondsKey] = "7",
                }
            )
            .Build();

        var options = MessagingOptions.From(configuration, "Demo");

        Assert.Equal("MessagingExecutor:Enabled", MessagingOptions.EnabledKey);
        Assert.Equal("Sandbox:AllowMessaging", ConfigurationSandboxAllowLists.KeyFor("MESSAGING"));
        Assert.True(options.Enabled);
        Assert.Equal("demo", options.Environment);
        Assert.Equal(TimeSpan.FromSeconds(7), options.SweepInterval);
    }

    [Fact]
    public void EveryMemberOfTheFamilyInterfaceAndItsPortsKeepsToTheClosedOperations()
    {
        var members = typeof(IMessagingConnection)
            .GetMethods()
            .Select(method => method.Name)
            .Order()
            .ToArray();

        Assert.Equal(
            [
                "GetMessageStatusAsync",
                "ReplyToCommentAsync",
                "ReplyToMessageAsync",
                "SendPrivateReplyAsync",
                "SendWhatsAppSessionReplyAsync",
                "SendWhatsAppTemplateAsync",
            ],
            members
        );
        Assert.All(
            typeof(IMessagingConnection)
                .GetMethods()
                .Where(method => method.Name != "GetMessageStatusAsync"),
            method => Assert.Equal(typeof(ExecutorRequest), method.GetParameters()[0].ParameterType)
        );
        Assert.Equal(7, MessagingOperations.All.Count);
        Assert.Equal(
            SevenOperations.Order(),
            MessagingOperations.All.Order(),
            StringComparer.Ordinal
        );
    }
}
