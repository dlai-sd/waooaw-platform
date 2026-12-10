// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R062, WC213-R063, WC213-R064, WC213-R065, WC213-R066
// Constitutional basis: C-001, C-023, C-049, C-059, C-063, ADR-058

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class WC213ApprovalCoreTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Actor = Guid.NewGuid();

    private sealed class FakeGateway : IRelationshipConstitutionalGateway
    {
        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) => Task.FromResult(Guid.NewGuid());
    }

    private sealed class RecordingPublisher(Func<int, bool> succeedsOnAttempt)
        : IApprovalDecidedPublisher
    {
        private readonly TaskCompletionSource _first = new(
            TaskCreationOptions.RunContinuationsAsynchronously
        );
        public List<ApprovalDecidedNotice> Notices { get; } = [];
        public int Attempts { get; private set; }

        public Task FirstArrived => _first.Task;

        public Task<bool> PublishAsync(
            ApprovalDecidedNotice notice,
            CancellationToken cancellationToken
        )
        {
            lock (Notices)
            {
                Attempts++;
                if (!succeedsOnAttempt(Attempts))
                    return Task.FromResult(false);
                Notices.Add(notice);
            }
            _first.TrySetResult();
            return Task.FromResult(true);
        }
    }

    private sealed class ThrowingPublisher : IApprovalDecidedPublisher
    {
        public int Attempts { get; private set; }

        public Task<bool> PublishAsync(
            ApprovalDecidedNotice notice,
            CancellationToken cancellationToken
        )
        {
            Attempts++;
            throw new HttpRequestException("the runtime is unreachable");
        }
    }

    private sealed class Harness
    {
        public InMemoryRealWorkLedger Ledger { get; } = new();
        public RealWorkArtifactService Artifacts { get; }
        public RealWorkDecisionService Decisions { get; }
        public RealWorkTimelineService Timeline { get; }
        public RealWorkWithdrawalService Withdrawals { get; }

        public Harness(ApprovalDecidedNotifier? notifier = null)
        {
            Artifacts = new RealWorkArtifactService(Ledger, TimeProvider.System);
            Decisions = new RealWorkDecisionService(
                Ledger,
                Artifacts,
                new FakeGateway(),
                TimeProvider.System,
                null,
                notifier
            );
            Timeline = new RealWorkTimelineService(Ledger, Decisions, TimeProvider.System);
            Withdrawals = new RealWorkWithdrawalService(Artifacts, Timeline, TimeProvider.System);
        }

        public ArtifactView Propose(
            string artifactType = "CONTENT",
            string content = """{"text":"Spring offer"}"""
        ) =>
            Artifacts.Propose(
                Tenant,
                Relationship,
                new ArtifactProposal(artifactType, Json(content), "A post for the spring offer.")
            );

        public Task<DecisionView> Approve(ArtifactView artifact, Guid? tenant = null) =>
            Decisions.ApproveAsync(
                tenant ?? Tenant,
                Relationship,
                Actor,
                "agent",
                artifact.ArtifactId,
                artifact.Digest,
                Guid.NewGuid(),
                7,
                CancellationToken.None
            );
    }

    private static JsonElement Json(string text)
    {
        using var document = JsonDocument.Parse(text);
        return document.RootElement.Clone();
    }

    [Fact]
    public void WithdrawMovesAProposedArtifactToSupersededAndLeavesOneSentenceOnTheTimeline()
    {
        var h = new Harness();
        var artifact = h.Propose();

        var withdrawn = h.Withdrawals.Withdraw(Tenant, Relationship, artifact.ArtifactId);

        Assert.Equal(ArtifactStatus.Superseded, withdrawn.Status);
        Assert.Null(withdrawn.SupersedesArtifactId);
        var events = h.Timeline.Read(Tenant, Relationship).Events;
        var sentence = Assert.Single(events);
        Assert.Equal(TimelineReasons.Withdrawn, sentence.ReasonCode);
        Assert.Equal("The content was withdrawn and will not run.", sentence.Sentence);
    }

    [Fact]
    public async Task AWithdrawnArtifactCannotBeApprovedOrExecuted()
    {
        var h = new Harness();
        var artifact = h.Propose();
        h.Withdrawals.Withdraw(Tenant, Relationship, artifact.ArtifactId);

        var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            h.Approve(artifact)
        );

        Assert.Equal("REAL_WORK_ARTIFACT_STATE_CONFLICT", refused.Code);
        var state = h.Decisions.Check(Tenant, Relationship, artifact.ArtifactId, artifact.Digest);
        Assert.False(state.Executable);
        Assert.Equal("ARTIFACT_SUPERSEDED", state.BlockedReason);
    }

    [Fact]
    public void WithdrawingTwiceChangesNothingAndAddsNoSecondSentence()
    {
        var h = new Harness();
        var artifact = h.Propose();

        h.Withdrawals.Withdraw(Tenant, Relationship, artifact.ArtifactId);
        var again = h.Withdrawals.Withdraw(Tenant, Relationship, artifact.ArtifactId);

        Assert.Equal(ArtifactStatus.Superseded, again.Status);
        Assert.Single(h.Timeline.Read(Tenant, Relationship).Events);
        Assert.Single(h.Ledger.List(Tenant, Relationship, RealWorkKinds.ArtifactSuperseded));
    }

    [Fact]
    public async Task AnApprovedArtifactCannotBeWithdrawn()
    {
        var h = new Harness();
        var artifact = h.Propose();
        await h.Approve(artifact);

        var refused = Assert.Throws<RealWorkConflictException>(() =>
            h.Withdrawals.Withdraw(Tenant, Relationship, artifact.ArtifactId)
        );

        Assert.Equal("REAL_WORK_ARTIFACT_STATE_CONFLICT", refused.Code);
        Assert.Equal(
            ArtifactStatus.Locked,
            h.Artifacts.Get(Tenant, Relationship, artifact.ArtifactId)!.Status
        );
    }

    [Fact]
    public async Task AnotherTenantsArtifactIsNotFoundToWithdrawApproveOrRead()
    {
        var h = new Harness();
        var artifact = h.Propose();
        var otherTenant = Guid.NewGuid();

        var withdraw = Assert.Throws<RealWorkConflictException>(() =>
            h.Withdrawals.Withdraw(otherTenant, Relationship, artifact.ArtifactId)
        );
        var approve = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            h.Approve(artifact, otherTenant)
        );

        Assert.Equal("REAL_WORK_ARTIFACT_NOT_FOUND", withdraw.Code);
        Assert.Equal("REAL_WORK_ARTIFACT_NOT_FOUND", approve.Code);
        Assert.Null(h.Artifacts.Get(otherTenant, Relationship, artifact.ArtifactId));
        Assert.Equal(
            ArtifactStatus.Proposed,
            h.Artifacts.Get(Tenant, Relationship, artifact.ArtifactId)!.Status
        );
        Assert.Empty(h.Timeline.Read(otherTenant, Relationship).Events);
    }

    [Theory]
    [InlineData(
        null,
        "The content was withdrawn and will not run.",
        "The approval for the content expired, so nothing ran. A fresh decision is needed."
    )]
    [InlineData(
        "en-IN",
        "The content was withdrawn and will not run.",
        "The approval for the content expired, so nothing ran. A fresh decision is needed."
    )]
    [InlineData(
        "hi-IN",
        "कार्य वापस ले लिया गया और अब नहीं चलेगा।",
        "कार्य की मंज़ूरी की अवधि खत्म हो गई, इसलिए कुछ नहीं चला। नई मंज़ूरी चाहिए।"
    )]
    [InlineData(
        "mr",
        "काम मागे घेतले गेले आणि आता चालणार नाही.",
        "काम च्या मंजुरीची मुदत संपली, त्यामुळे काहीही चालले नाही. नवी मंजुरी हवी आहे."
    )]
    public void TheTimelineShowsOnePlainSentenceForWithdrawalAndExpiryInTheOwnersLanguage(
        string? language,
        string withdrawn,
        string expired
    )
    {
        var h = new Harness();
        var first = h.Propose(content: """{"text":"one"}""");
        h.Withdrawals.Withdraw(Tenant, Relationship, first.ArtifactId);
        h.Timeline.Ingest(
            Tenant,
            Relationship,
            new TimelineEventInput(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "CONTENT",
                TimelineStates.Halted,
                DateTimeOffset.UtcNow,
                ReasonCode: TimelineReasons.ApprovalExpired
            )
        );

        var view = h.Timeline.Read(Tenant, Relationship, language);

        Assert.Equal(2, view.Events.Count);
        Assert.Equal(withdrawn, view.Events[0].Sentence);
        Assert.Equal(expired, view.Events[1].Sentence);
        Assert.Equal(2, view.WorkItems.Count);
        Assert.Equal(expired, view.WorkItems[1].Sentence);
    }

    [Theory]
    [InlineData("hi-IN")]
    [InlineData("mr-IN")]
    public void EveryStateAndReasonHasAPlainNativeSentence(string language)
    {
        foreach (var state in TimelineStates.All)
        foreach (var reason in new string?[] { null }.Concat(TimelineReasons.All))
        {
            var sentence = RealWorkTimelineService.SentenceIn(
                language,
                "SOCIAL_POST",
                state,
                reason
            );

            Assert.False(string.IsNullOrWhiteSpace(sentence));
            Assert.DoesNotContain("SOCIAL", sentence);
            Assert.DoesNotContain("{", sentence);
        }
    }

    [Fact]
    public void TheEnglishTimelineWordingIsUnchangedForTheExistingStates()
    {
        var h = new Harness();
        h.Timeline.Ingest(
            Tenant,
            Relationship,
            new TimelineEventInput(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "SOCIAL_POST",
                TimelineStates.Proposed,
                DateTimeOffset.UtcNow
            )
        );

        Assert.Equal(
            "The agent proposed social post.",
            Assert.Single(h.Timeline.Read(Tenant, Relationship).Events).Sentence
        );
    }

    private static IConfiguration Settings(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.ToDictionary(item => item.Key, item => (string?)item.Value)
            )
            .Build();

    [Fact]
    public void TheWindowIsReadFromSettingsPerClassAndCarriesNoBuiltInDefault()
    {
        var options = ApprovalWindowOptions.From(
            Settings(
                (ApprovalWindowOptions.HoursKey, "24"),
                (ApprovalWindowOptions.ExtendedHoursKey, "72")
            )
        );

        Assert.Equal(TimeSpan.FromHours(24), options.WindowFor("MESSAGE_REPLY"));
        Assert.Equal(TimeSpan.FromHours(24), options.WindowFor("CONTENT"));
        Assert.Equal(TimeSpan.FromHours(72), options.WindowFor("CAMPAIGN_BRIEF"));
        Assert.Equal(TimeSpan.FromHours(72), options.WindowFor("PLAN_NODE"));
    }

    [Theory]
    [InlineData(null, "72")]
    [InlineData("24", null)]
    [InlineData("0", "72")]
    [InlineData("24", "169")]
    [InlineData("24h", "72")]
    [InlineData("-5", "72")]
    [InlineData("", "72")]
    public void AMissingOrOutOfRangeWindowSettingFailsLoudly(string? hours, string? extended)
    {
        var values = new List<(string, string)>();
        if (hours is not null)
            values.Add((ApprovalWindowOptions.HoursKey, hours));
        if (extended is not null)
            values.Add((ApprovalWindowOptions.ExtendedHoursKey, extended));

        var error = Assert.Throws<ApprovalWindowNotConfiguredException>(() =>
            ApprovalWindowOptions.From(Settings(values.ToArray()))
        );

        Assert.Contains("SkillEngine:Approval", error.Message);
    }

    [Fact]
    public async Task AnEnvironmentThatDeclaresTheApprovalSettingsButOmitsAWindowFailsStartUp()
    {
        var declaredWithoutWindows = new ApprovalWindowStartupCheck(
            Settings((ApprovalWindowOptions.ExpiryKey, "false"))
        );
        var declaredWithWindows = new ApprovalWindowStartupCheck(
            Settings(
                (ApprovalWindowOptions.ExpiryKey, "false"),
                (ApprovalWindowOptions.HoursKey, "24"),
                (ApprovalWindowOptions.ExtendedHoursKey, "72")
            )
        );
        var notDeclared = new ApprovalWindowStartupCheck(Settings());

        await Assert.ThrowsAsync<ApprovalWindowNotConfiguredException>(() =>
            declaredWithoutWindows.StartAsync(default)
        );
        await declaredWithWindows.StartAsync(default);
        await notDeclared.StartAsync(default);
    }

    [Fact]
    public async Task AFailingPushIsRetriedAndNeverRaisedToTheOwnersAct()
    {
        var publisher = new ThrowingPublisher();
        var waits = new List<TimeSpan>();
        var notifier = new ApprovalDecidedNotifier(
            publisher,
            (span, _) =>
            {
                waits.Add(span);
                return Task.CompletedTask;
            }
        );

        var delivered = await notifier.NotifyAsync(Notice(), default);

        Assert.False(delivered);
        Assert.Equal(3, publisher.Attempts);
        Assert.Equal(2, waits.Count);
    }

    [Fact]
    public async Task APushThatLandsOnTheSecondTryIsDeliveredOnce()
    {
        var publisher = new RecordingPublisher(attempt => attempt >= 2);
        var notifier = new ApprovalDecidedNotifier(publisher, (_, _) => Task.CompletedTask);

        Assert.True(await notifier.NotifyAsync(Notice(), default));

        Assert.Equal(2, publisher.Attempts);
        Assert.Single(publisher.Notices);
    }

    [Fact]
    public async Task EachRecordedDecisionIsAnnouncedOnceAndAnUnreachableRuntimeDoesNotFailTheDecision()
    {
        var publisher = new RecordingPublisher(_ => true);
        var h = new Harness(new ApprovalDecidedNotifier(publisher, (_, _) => Task.CompletedTask));
        var artifact = h.Propose();

        var approval = await h.Approve(artifact);
        await publisher.FirstArrived.WaitAsync(TimeSpan.FromSeconds(5));
        await h.Approve(artifact);

        var notice = Assert.Single(publisher.Notices);
        Assert.Equal(ApprovalDecidedNotice.EventName, "approval.decided");
        Assert.Equal(DecisionKinds.Approval, notice.Decision);
        Assert.Equal(artifact.Digest, notice.ArtifactDigest);
        Assert.Equal(approval.EvidenceId, notice.EvidenceId);

        var failing = new Harness(
            new ApprovalDecidedNotifier(new ThrowingPublisher(), (_, _) => Task.CompletedTask)
        );
        var second = failing.Propose();
        var decided = await failing.Approve(second);
        Assert.Equal(DecisionKinds.Approval, decided.Kind);
        Assert.Equal(
            ArtifactStatus.Locked,
            failing.Artifacts.Get(Tenant, Relationship, second.ArtifactId)!.Status
        );
    }

    private static ApprovalDecidedNotice Notice() =>
        new(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            new string('a', 64),
            DecisionKinds.Approval,
            Guid.NewGuid(),
            DateTimeOffset.UtcNow
        );
}
