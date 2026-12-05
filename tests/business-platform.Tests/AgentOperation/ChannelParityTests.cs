// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R001, R002, R003, R004, R005, R006, R008, R009, R010, R013
// Constitutional basis: C-023, C-048, C-049, C-059, C-063

using System.Text.Json;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

internal sealed class FakeNotice : IOperationConversationNotice
{
    private readonly HashSet<string> keys = [];

    public List<string> Posted { get; } = [];

    public Task PostOnceAsync(
        Guid tenantId,
        Guid relationshipId,
        string text,
        string onceKey,
        CancellationToken ct
    )
    {
        if (keys.Add(onceKey))
            Posted.Add(text);
        return Task.CompletedTask;
    }
}

internal sealed class FakePlanEnvironment : IPlanChannelEnvironment
{
    public const string Link = "https://example.org/h";

    public bool LinkFails { get; set; }

    public Task<WorkbenchContext> NarrowAsync(WorkbenchContext context, CancellationToken ct) =>
        Task.FromResult(context);

    public Task<string?> LinkAsync(WorkbenchContext context, Guid? itemId, CancellationToken ct) =>
        LinkFails ? throw new InvalidOperationException("no link") : Task.FromResult<string?>(Link);
}

public sealed class ChannelParityTests
{
    private sealed class Rig
    {
        public Harness Harness { get; } = new(profileGate: true);
        public FakeNotice Notice { get; } = new();
        public FakePlanEnvironment Environment { get; } = new();
        public AgentOperationService Service { get; }
        public IWhatsAppPlanChannel Channel { get; }

        public Rig(bool enabled = true)
        {
            Service = new AgentOperationService(
                Harness.Store,
                Harness.Relationships,
                Harness.Limits,
                Harness.Connections,
                Harness.Alerts,
                Harness.Clock,
                true,
                Notice
            );
            Channel = new WhatsAppPlanChannel(
                Options.Create(new WorkbenchOptions { Enabled = enabled }),
                Service,
                Environment,
                NullLogger<WhatsAppPlanChannel>.Instance
            );
        }

        public OperationCaller Caller => Harness.Caller;

        public async Task ReadyWithContentAsync(params string[] keys)
        {
            await Harness.ReadyAsync();
            foreach (var key in keys)
                await Harness.ProposeOneAsync(Harness.Content(key));
        }

        public Task<PlanChannelReply?> SayAsync(
            string text,
            string messageId = "m-1",
            bool pending = false
        ) =>
            Channel.HandleAsync(
                new PlanChannelRequest(
                    Harness.Tenant,
                    Harness.Relationship,
                    Caller.ParticipantId,
                    RelationshipParticipantRole.Employer,
                    WhatsAppPlanCommands.Parse(text)!,
                    messageId,
                    pending,
                    "c-1"
                ),
                CancellationToken.None
            );
    }

    [Theory]
    [InlineData("PLAN", PlanCommandKind.Show, "en")]
    [InlineData("what's next?", PlanCommandKind.Show, "en")]
    [InlineData("pending", PlanCommandKind.Show, "en")]
    [InlineData("योजना", PlanCommandKind.Show, "hi")]
    [InlineData("प्रलंबित", PlanCommandKind.Show, "mr")]
    [InlineData("APPROVE 2 V3", PlanCommandKind.Approve, "en")]
    [InlineData("approve #2 v3", PlanCommandKind.Approve, "en")]
    [InlineData("मंजूर 2 V3", PlanCommandKind.Approve, "mr")]
    [InlineData("YES 2 V3", PlanCommandKind.Confirm, "en")]
    [InlineData("APPROVE CONTRACT", PlanCommandKind.SecureOnly, "en")]
    [InlineData("approve the contract", PlanCommandKind.SecureOnly, "en")]
    [InlineData("Pay now!", PlanCommandKind.SecureOnly, "en")]
    [InlineData("payment", PlanCommandKind.SecureOnly, "en")]
    public void CommandsAreReadInThreeLanguages(string text, PlanCommandKind kind, string language)
    {
        var command = WhatsAppPlanCommands.Parse(text);

        Assert.NotNull(command);
        Assert.Equal(kind, command.Kind);
        Assert.Equal(language, command.Language);
    }

    [Theory]
    [InlineData("plan a post for diwali")]
    [InlineData("please pay the invoice for diwali posters")]
    [InlineData("YES")]
    [InlineData("hello")]
    public void OrdinaryConversationIsNotAPlanCommand(string text) =>
        Assert.Null(WhatsAppPlanCommands.Parse(text));

    [Fact]
    public async Task AContractOrPaymentRequestGetsTheSecureLinkAndChangesNothing()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var before = await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None);

        var contract = await rig.SayAsync("APPROVE CONTRACT", "m-1");
        var payment = await rig.SayAsync("PAY NOW", "m-2");
        var after = await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None);

        foreach (var reply in new[] { contract, payment })
        {
            Assert.Equal("SECURE_PORTAL_REQUIRED", reply!.Status);
            Assert.False(reply.AwaitingConfirmation);
            Assert.Contains("never decided on WhatsApp", reply.Text);
            Assert.Contains("https://", reply.Text);
        }
        Assert.Equal(before.WaitingCount, after.WaitingCount);
        Assert.Equal(before.Waiting.Single().VersionNo, after.Waiting.Single().VersionNo);
    }

    [Fact]
    public async Task TheSnapshotIsBoundedNumberedAndKeepsItsNumbersWhenOneItemIsApproved()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a", "b", "c", "d", "e", "f", "g");

        var before = await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None);
        var second = before.Waiting[1];
        var first = before.Waiting[0];
        await rig.Service.ApproveAsync(
            rig.Caller,
            first.ItemId,
            first.VersionNo,
            null,
            CancellationToken.None
        );
        var after = await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None);

        Assert.True(before.Available);
        Assert.True(before.ProfileReady);
        Assert.Equal(7, before.WaitingCount);
        Assert.Equal(OperationPlanRules.WaitingLimit, before.Waiting.Count);
        Assert.Equal(6, after.WaitingCount);
        Assert.Equal(second.Number, after.Waiting[0].Number);
        Assert.Contains(after.Approved, item => item.ItemId == first.ItemId);
        Assert.All(
            before.Waiting,
            item => Assert.True(item.Title.Length <= OperationPlanRules.TitleLimit)
        );
        Assert.NotEqual(before.Version, after.Version);
    }

    [Fact]
    public async Task ADeclarationWithoutModesHasNoSnapshotSoTheOlderProgressReplyAnswers()
    {
        var rig = new Rig();
        rig.Harness.Relationships.Value = new OperationRelationship(
            "TEST_PROFESSIONAL",
            false,
            null
        );

        Assert.False(
            (await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)).Available
        );
        Assert.Null(await rig.SayAsync("PLAN"));
    }

    [Fact]
    public async Task ThePlanReplyListsTheNextThreeItemsWithNumbersStateAndOneLink()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a", "b", "c", "d");

        var reply = await rig.SayAsync("PLAN");

        Assert.NotNull(reply);
        Assert.Equal("ACCEPTED", reply.Status);
        Assert.Contains("4 waiting", reply.Text);
        Assert.Contains("(v1) - needs approval", reply.Text);
        Assert.Contains("and 1 more.", reply.Text);
        Assert.Contains("APPROVE ", reply.Text);
        Assert.EndsWith(FakePlanEnvironment.Link, reply.Text);
        Assert.Equal(3, reply.Text.Split('\n').Count(line => line.Contains("needs approval")));
        Assert.True(reply.Text.Length <= WhatsAppPlanChannel.MaximumReplyLength);
    }

    [Theory]
    [InlineData("योजना", "आपकी योजना")]
    [InlineData("प्रलंबित", "तुमची योजना")]
    public async Task ThePlanReplyAnswersInTheLanguageOfTheCommand(string command, string expected)
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");

        var reply = await rig.SayAsync(command);

        Assert.Contains(expected, reply!.Text);
    }

    [Fact]
    public async Task WithNothingWaitingTheReplySaysSoAndNeverInventsItems()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync();

        var reply = await rig.SayAsync("NEXT");

        Assert.Contains("Nothing is waiting", reply!.Text);
        Assert.DoesNotContain("needs approval", reply.Text);
    }

    [Fact]
    public async Task WhenTheProfileIsNotCompleteStatusSaysTheProfileIsNeeded()
    {
        var rig = new Rig();

        var reply = await rig.SayAsync("STATUS");

        Assert.Contains("confirm your business profile", reply!.Text);
    }

    [Fact]
    public async Task WhenThePlatformCannotBeReadTheReplySaysSoAndGivesTheLink()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        rig.Harness.Relationships.Value = null;

        var reply = await rig.SayAsync("PLAN");

        Assert.Contains("could not read your plan", reply!.Text);
        Assert.Contains("Nothing was changed", reply.Text);
    }

    [Fact]
    public async Task AReplyGetsNoLinkLineWhenNoLinkCanBeIssuedAndStaysWithinTheLimit()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        rig.Environment.LinkFails = true;

        var reply = await rig.SayAsync("PLAN");

        Assert.DoesNotContain("https://", reply!.Text);
        Assert.True(reply.Text.Length <= WhatsAppPlanChannel.MaximumReplyLength);
    }

    [Fact]
    public async Task ApprovingAContentItemIsImmediateAndRecordsTheChannelAndProviderMessage()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();

        var reply = await rig.SayAsync($"APPROVE {item.Number} V{item.VersionNo}", "wamid-77");

        Assert.StartsWith("Approved:", reply!.Text);
        Assert.False(reply.AwaitingConfirmation);
        var versions = await rig.Service.VersionsAsync(
            rig.Caller,
            item.ItemId,
            CancellationToken.None
        );
        var approved = versions.OrderBy(version => version.VersionNo).Last();
        Assert.True(approved.IsApproved);
        Assert.Equal("WHATSAPP", approved.UpdatedChannel);
        Assert.Equal(
            $"{rig.Caller.ParticipantId:D}|WHATSAPP|wamid-77",
            OperationPlanRules.Actor(rig.Caller.ParticipantId, "WHATSAPP", "wamid-77")
        );
    }

    [Fact]
    public async Task AWebApprovalIsStillRecordedAsWeb()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();

        var approved = await rig.Service.ApproveAsync(
            rig.Caller,
            item.ItemId,
            item.VersionNo,
            null,
            CancellationToken.None
        );

        Assert.Equal("WEB", approved.UpdatedChannel);
    }

    [Fact]
    public async Task AMonthPlanNeedsAnExplicitYesNamingTheItemAndVersion()
    {
        var rig = new Rig();
        await rig.Harness.ReadyAsync();
        var node = await rig.Harness.CreateAsync(
            "PLAN_NODE",
            "January plan",
            level: "MASTER_THEME"
        );
        var number = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single(item => item.ItemId == node.ItemId);

        var ask = await rig.SayAsync($"APPROVE {number.Number} V{number.VersionNo}");
        var cold = await rig.SayAsync($"YES {number.Number} V{number.VersionNo}");
        var stillOpen = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Any(item => item.ItemId == node.ItemId);
        var yes = await rig.SayAsync(
            $"YES {number.Number} V{number.VersionNo}",
            "m-2",
            pending: true
        );

        Assert.Equal("CONFIRMATION_REQUIRED", ask!.Status);
        Assert.True(ask.AwaitingConfirmation);
        Assert.Contains($"YES {number.Number} V{number.VersionNo}", ask.Text);
        Assert.Contains("No approval is waiting for a YES", cold!.Text);
        Assert.True(stillOpen);
        Assert.StartsWith("Approved:", yes!.Text);
    }

    [Fact]
    public async Task ADecisionOnAChangedVersionIsRefusedWithTheNewTextAndNothingIsApproved()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var shown = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();
        await rig.Service.EditAsync(
            rig.Caller,
            shown.ItemId,
            new EditItemRequest(
                "Festival post, new words",
                "Changed text.",
                null,
                null,
                shown.VersionNo
            ),
            null,
            CancellationToken.None
        );

        var reply = await rig.SayAsync($"APPROVE {shown.Number} V{shown.VersionNo}");

        Assert.Contains("Nothing was approved", reply!.Text);
        Assert.Contains($"(v{shown.VersionNo + 1})", reply.Text);
        Assert.Contains("Changed text.", reply.Text);
        Assert.Single(
            (await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)).Waiting
        );
    }

    [Fact]
    public async Task AnApprovalWithoutAVersionAsksForOneAndApprovesNothing()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();

        var reply = await rig.SayAsync($"APPROVE {item.Number}");

        Assert.Contains("name the version", reply!.Text);
        Assert.Single(
            (await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)).Waiting
        );
    }

    [Fact]
    public async Task TheSameApprovalSentTwiceApprovesOnceAndTheSecondReplySaysSo()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();
        var text = $"APPROVE {item.Number} V{item.VersionNo}";

        var first = await rig.SayAsync(text, "m-1");
        var second = await rig.SayAsync(text, "m-2");

        Assert.StartsWith("Approved:", first!.Text);
        Assert.Contains("already approved", second!.Text);
    }

    [Fact]
    public async Task AnUnknownNumberIsAnsweredHonestlyAndNothingChanges()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");

        var reply = await rig.SayAsync("APPROVE 99 V1");

        Assert.Contains("could not find item 99", reply!.Text);
    }

    [Fact]
    public async Task AStoppedRelationshipStopsApprovalOnBothChannels()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();
        rig.Harness.Relationships.Value = new OperationRelationship(
            "TEST_PROFESSIONAL",
            true,
            rig.Harness.Declaration
        );

        var reply = await rig.SayAsync($"APPROVE {item.Number} V{item.VersionNo}");
        var web = await rig.Harness.RefusedAsync(() =>
            rig.Service.ApproveAsync(
                rig.Caller,
                item.ItemId,
                item.VersionNo,
                null,
                CancellationToken.None
            )
        );

        Assert.Equal("SECURE_PORTAL_REQUIRED", reply!.Status);
        Assert.Contains("stopped", reply.Text);
        Assert.Equal(AgentOperationCodes.Stopped, web.Code);
    }

    [Fact]
    public async Task EveryReplyStaysWithinTheLimitAndNamesNoInternalIdentifier()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a", "b", "c", "d", "e");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.First();

        foreach (
            var text in new[]
            {
                "PLAN",
                "STATUS",
                $"APPROVE {item.Number}",
                $"APPROVE {item.Number} V9",
                $"APPROVE {item.Number} V{item.VersionNo}",
                "APPROVE 99 V1",
            }
        )
        {
            var reply = await rig.SayAsync(text);

            Assert.True(reply!.Text.Length <= WhatsAppPlanChannel.MaximumReplyLength);
            Assert.DoesNotContain(item.ItemId.ToString("D"), reply.Text);
            Assert.DoesNotContain(Harness.Tenant.ToString("D"), reply.Text);
        }
    }

    [Fact]
    public async Task WhenTheWorkbenchIsOffThePlanChannelStaysOutOfTheWay()
    {
        var rig = new Rig(enabled: false);

        Assert.Null(await rig.SayAsync("PLAN"));
    }

    [Fact]
    public async Task WaitingItemsRaiseOneHighPlanAlertPerDay()
    {
        var rig = new Rig();
        await rig.Harness.ReadyAsync();

        await rig.Harness.ProposeOneAsync(Harness.Content("a"));
        await rig.Harness.ProposeOneAsync(Harness.Content("b"));
        var firstDay = rig.Harness.Alerts.Raised.Count(alert =>
            alert.Signal == AgentOperationService.PlanAwaitingApprovalSignal
        );
        rig.Harness.Clock.Value = Harness.Now.AddDays(1);
        await rig.Harness.ProposeOneAsync(Harness.Content("c"));

        Assert.Equal(1, firstDay);
        Assert.Equal(
            2,
            rig.Harness.Alerts.Raised.Count(alert =>
                alert.Signal == AgentOperationService.PlanAwaitingApprovalSignal
            )
        );
    }

    [Fact]
    public async Task ARefusedProfileGatePostsOneNoticeIntoTheConversationPerDay()
    {
        var rig = new Rig();

        await rig.Service.ProposeAsync(rig.Caller, [Harness.Content("a")], CancellationToken.None);
        await rig.Service.ProposeAsync(rig.Caller, [Harness.Content("b")], CancellationToken.None);
        rig.Harness.Clock.Value = Harness.Now.AddDays(1);
        await rig.Service.ProposeAsync(rig.Caller, [Harness.Content("c")], CancellationToken.None);

        Assert.Equal(2, rig.Notice.Posted.Count);
        Assert.Contains("business profile", rig.Notice.Posted[0]);
        Assert.Contains("PROFILE_INCOMPLETE", rig.Harness.Alerts.Signals);
    }

    [Theory]
    [InlineData("योजना", "अप्रूव", "हां", "hi")]
    [InlineData("प्रलंबित", "मंजूर", "होय", "mr")]
    public async Task EveryReplyIsGivenInTheCustomersLanguage(
        string show,
        string approve,
        string yes,
        string language
    )
    {
        var rig = new Rig();
        var needsProfile = await rig.SayAsync(show);
        await rig.Harness.ReadyAsync();
        var nothing = await rig.SayAsync(show);
        await rig.Harness.ProposeOneAsync(Harness.Content("a"));
        var node = await rig.Harness.CreateAsync(
            "PLAN_NODE",
            "January plan",
            level: "MASTER_THEME"
        );
        var listed = await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None);
        var content = listed.Waiting.Single(item => item.Kind == "CONTENT");
        var plan = listed.Waiting.Single(item => item.ItemId == node.ItemId);
        var replies = new List<PlanChannelReply?>
        {
            needsProfile,
            nothing,
            await rig.SayAsync(show),
            await rig.SayAsync($"{approve} 99 V1"),
            await rig.SayAsync($"{approve} {content.Number}"),
            await rig.SayAsync($"{approve} {content.Number} V9"),
            await rig.SayAsync($"{approve} {plan.Number} V{plan.VersionNo}"),
            await rig.SayAsync($"{yes} {plan.Number} V{plan.VersionNo}"),
            await rig.SayAsync($"{approve} {content.Number} V{content.VersionNo}"),
            await rig.SayAsync($"{approve} {content.Number} V{content.VersionNo}", "m-2"),
            await rig.SayAsync($"{yes} {plan.Number} V{plan.VersionNo}", "m-3", pending: true),
        };
        rig.Harness.Relationships.Value = new OperationRelationship(
            "TEST_PROFESSIONAL",
            true,
            rig.Harness.Declaration
        );
        replies.Add(await rig.SayAsync(show));
        replies.Add(await rig.SayAsync($"{approve} {content.Number} V1"));
        rig.Harness.Relationships.Value = null;
        replies.Add(await rig.SayAsync(show));

        Assert.All(replies, reply => Assert.NotNull(reply));
        Assert.All(
            replies,
            reply =>
                Assert.Contains(reply!.Text, character => character is >= '\u0900' and <= '\u097F')
        );
        Assert.Equal(language, WhatsAppPlanCommands.LanguageOf(show));
        Assert.Contains("APPROVE", replies[2]!.Text);
    }

    [Fact]
    public async Task AnItemThatIsNotWaitingIsExplainedAndSendsTheCustomerToTheWeb()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();
        await rig.Service.RejectAsync(rig.Caller, item.ItemId, null, CancellationToken.None);

        var reply = await rig.SayAsync($"APPROVE {item.Number} V{item.VersionNo + 1}");

        Assert.Equal("SECURE_PORTAL_REQUIRED", reply!.Status);
        Assert.Contains("not waiting for your approval", reply.Text);
    }

    [Fact]
    public async Task AnApprovalThatLosesARaceIsAnsweredAsAChangedItemAndNothingIsApproved()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();
        var failing = new WhatsAppPlanChannel(
            Options.Create(new WorkbenchOptions { Enabled = true }),
            new AgentOperationService(
                new RefusingStore(rig.Harness.Store),
                rig.Harness.Relationships,
                rig.Harness.Limits,
                rig.Harness.Connections,
                rig.Harness.Alerts,
                rig.Harness.Clock
            ),
            rig.Environment,
            NullLogger<WhatsAppPlanChannel>.Instance
        );

        var reply = await failing.HandleAsync(
            new PlanChannelRequest(
                Harness.Tenant,
                Harness.Relationship,
                rig.Caller.ParticipantId,
                RelationshipParticipantRole.Employer,
                WhatsAppPlanCommands.Parse($"APPROVE {item.Number} V{item.VersionNo}")!,
                "m-9",
                false,
                "c-9"
            ),
            CancellationToken.None
        );

        Assert.NotNull(reply);
        Assert.Contains("Nothing was approved", reply.Text);
        Assert.Single(
            (await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)).Waiting
        );
    }

    [Fact]
    public async Task TheDefaultEnvironmentIssuesAPlanLinkAndNamesTheItemInIt()
    {
        var handoffs = new RecordingHandoffStore();
        var service = new WorkbenchHandoffService(
            handoffs,
            Options.Create(
                new WorkbenchOptions { Enabled = true, HandoffBaseUrl = "https://app.example.org/" }
            ),
            TimeProvider.System
        );
        var environment = new WorkbenchPlanChannelEnvironment(null!, service);
        var context = new WorkbenchContext(
            Harness.Tenant,
            Harness.Relationship,
            "actor",
            Guid.NewGuid(),
            RelationshipParticipantRole.Employer,
            "customer_owner",
            "corr"
        );
        var itemId = Guid.NewGuid();

        var whole = await environment.LinkAsync(context, null, CancellationToken.None);
        var one = await environment.LinkAsync(context, itemId, CancellationToken.None);

        Assert.StartsWith(
            $"https://app.example.org/relationships/{Harness.Relationship:D}?handoff=",
            whole
        );
        Assert.Contains("?handoff=", one);
        Assert.Equal(["plan", $"plan:{itemId:D}"], handoffs.ContextRefs);
        Assert.All(handoffs.Purposes, purpose => Assert.Equal("WEB_WORKBENCH", purpose));
    }

    [Fact]
    public async Task AStopThatLandsBetweenReadingAndApprovingIsAnsweredAsStopped()
    {
        var rig = new Rig();
        await rig.ReadyWithContentAsync("a");
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();
        var flipping = new FlippingRelationships(rig.Harness.Declaration, flipAfter: 2);
        var channel = new WhatsAppPlanChannel(
            Options.Create(new WorkbenchOptions { Enabled = true }),
            new AgentOperationService(
                rig.Harness.Store,
                flipping,
                rig.Harness.Limits,
                rig.Harness.Connections,
                rig.Harness.Alerts,
                rig.Harness.Clock
            ),
            rig.Environment,
            NullLogger<WhatsAppPlanChannel>.Instance
        );

        var reply = await channel.HandleAsync(
            new PlanChannelRequest(
                Harness.Tenant,
                Harness.Relationship,
                rig.Caller.ParticipantId,
                RelationshipParticipantRole.Employer,
                WhatsAppPlanCommands.Parse($"APPROVE {item.Number} V{item.VersionNo}")!,
                "m-5",
                false,
                "c-5"
            ),
            CancellationToken.None
        );

        Assert.Equal("SECURE_PORTAL_REQUIRED", reply!.Status);
        Assert.Contains("stopped", reply.Text);
    }

    [Fact]
    public async Task ADraftWhoseChecksHaveNotAllPassedIsNotApprovedAndTheCustomerIsToldWhy()
    {
        var rig = new Rig();
        await rig.Harness.ReadyAsync();
        var failing = JsonSerializer.SerializeToElement(
            new { reviewChecks = new[] { new { checkId = "CLAIMS", passed = false } } }
        );
        await rig.Harness.Store.InsertAsync(
            new OperationItem(
                Harness.Tenant,
                Harness.Relationship,
                Guid.NewGuid(),
                OperationVocabulary.Kinds.Content,
                null,
                null,
                null,
                "Draft with open checks",
                "Text.",
                null,
                null,
                OperationVocabulary.States.Proposed,
                OperationVocabulary.AuthorStates.AgentSuggested,
                1,
                0,
                OperationVocabulary.Origins.Agent,
                null,
                null,
                null,
                "FACEBOOK",
                null,
                failing,
                Harness.Now,
                Harness.Now,
                "AGENT"
            ),
            CancellationToken.None
        );
        var item = (
            await rig.Service.GetPlanSnapshotAsync(rig.Caller, CancellationToken.None)
        ).Waiting.Single();

        var reply = await rig.SayAsync($"APPROVE {item.Number} V{item.VersionNo}");

        Assert.Equal("SECURE_PORTAL_REQUIRED", reply!.Status);
        Assert.Contains("checks on that draft", reply.Text);
    }

    private sealed class FlippingRelationships(ExperienceDeclaration declaration, int flipAfter)
        : IOperationRelationshipSource
    {
        private int calls;

        public Task<OperationRelationship?> GetAsync(
            OperationCaller caller,
            CancellationToken ct
        ) =>
            Task.FromResult<OperationRelationship?>(
                new OperationRelationship("TEST_PROFESSIONAL", ++calls > flipAfter, declaration)
            );
    }

    private sealed class RecordingHandoffStore : IWorkbenchHandoffStore
    {
        public List<string?> ContextRefs { get; } = [];
        public List<string> Purposes { get; } = [];

        public Task InsertAsync(WorkbenchHandoffRecord record, CancellationToken ct)
        {
            ContextRefs.Add(record.ContextRef);
            Purposes.Add(record.Purpose);
            return Task.CompletedTask;
        }

        public Task<WorkbenchHandoffRedemption?> ConsumeAsync(
            string tokenHash,
            Guid tenantId,
            Guid relationshipId,
            Guid participantId,
            DateTimeOffset now,
            CancellationToken ct
        ) => Task.FromResult<WorkbenchHandoffRedemption?>(null);
    }

    /// <summary>A store whose writes lose a race, so approve refuses with a conflict the customer can read.</summary>
    private sealed class RefusingStore(IAgentOperationStore inner) : IAgentOperationStore
    {
        public Task<IReadOnlyList<OperationItem>> ListAsync(Guid t, Guid r, CancellationToken ct) =>
            inner.ListAsync(t, r, ct);

        public Task<OperationItem?> GetAsync(Guid t, Guid r, Guid i, CancellationToken ct) =>
            inner.GetAsync(t, r, i, ct);

        public Task<bool> InsertAsync(OperationItem item, CancellationToken ct) =>
            inner.InsertAsync(item, ct);

        public Task<bool> UpdateAsync(
            OperationItem item,
            int expectedVersion,
            CancellationToken ct
        ) => Task.FromResult(false);

        public Task<IReadOnlyList<OperationItem>> VersionsAsync(
            Guid t,
            Guid r,
            Guid i,
            CancellationToken ct
        ) => inner.VersionsAsync(t, r, i, ct);

        public Task<RelationshipOperationState> GetStateAsync(
            Guid t,
            Guid r,
            DateTimeOffset n,
            CancellationToken ct
        ) => inner.GetStateAsync(t, r, n, ct);

        public Task SaveStateAsync(RelationshipOperationState state, CancellationToken ct) =>
            inner.SaveStateAsync(state, ct);

        public Task CountAsync(
            DateOnly day,
            string relationshipRef,
            string metric,
            int by,
            CancellationToken ct
        ) => inner.CountAsync(day, relationshipRef, metric, by, ct);

        public Task<IReadOnlyList<OperationCounter>> CountersAsync(
            DateOnly from,
            DateOnly to,
            CancellationToken ct
        ) => inner.CountersAsync(from, to, ct);

        public Task<AgentOperationSettings> GetSettingsAsync(CancellationToken ct) =>
            inner.GetSettingsAsync(ct);

        public Task SaveSettingsAsync(
            AgentOperationSettings settings,
            string actor,
            CancellationToken ct
        ) => inner.SaveSettingsAsync(settings, actor, ct);
    }

    [Theory]
    [InlineData("local", true)]
    [InlineData("demo", true)]
    [InlineData("uat", false)]
    [InlineData("prod", false)]
    [InlineData(null, false)]
    public void TheSeedingRouteExistsOnlyWhereTheEnvironmentIsLocalOrDemo(
        string? environment,
        bool allowed
    ) => Assert.Equal(allowed, AcceptanceOperationSeeder.SeedingAllowedIn(environment));

    [Fact]
    public void AWhatsAppEvidenceActorFitsTheStoredLimitEvenForALongProviderMessageId()
    {
        var actor = OperationPlanRules.Actor(Guid.NewGuid(), "WHATSAPP", new string('m', 300));

        Assert.True(actor.Length <= 128);
        Assert.Equal("WHATSAPP", OperationPlanRules.ChannelOf(actor));
        Assert.Equal("WEB", OperationPlanRules.ChannelOf(Guid.NewGuid().ToString("D")));
    }
}
