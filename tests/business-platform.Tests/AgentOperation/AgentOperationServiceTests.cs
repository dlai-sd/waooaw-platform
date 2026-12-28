// Implements: work-contracts/WC-174-agent-operation-modes-calendar-and-dma-journey.md WC174-R002, R005, R006, R007, R013, R015, R017, R018, R021, R028, R030, R032, R036
// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R015
// Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R029, WC215-R030, WC215-R042, WC215-R043, WC215-R044, WC215-R045
// Constitutional basis: C-001, C-005, C-023, C-059, C-061, C-063

using System.Text.Json;
using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

internal sealed class FixedClock(DateTimeOffset now) : TimeProvider
{
    public DateTimeOffset Value { get; set; } = now;

    public override DateTimeOffset GetUtcNow() => Value;
}

internal sealed class FakeRelationships : IOperationRelationshipSource
{
    public OperationRelationship? Value { get; set; }

    public Task<OperationRelationship?> GetAsync(OperationCaller caller, CancellationToken ct) =>
        Task.FromResult(Value);
}

internal sealed class FakeLimits : IOperationPackageLimits
{
    public Dictionary<string, int>? Remaining { get; set; } = new() { ["SOCIAL_PUBLICATION"] = 2 };

    public Task<IReadOnlyDictionary<string, int>?> RemainingAsync(
        OperationCaller caller,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyDictionary<string, int>?>(Remaining);
}

internal sealed record RaisedAlert(
    string Signal,
    string Period,
    string Meaning,
    string Surface,
    string? Subject
);

/// <summary>Like the alert policy, a repeat of the same tenant, relationship, signal and period is one alert.</summary>
internal sealed class FakeAlerts : IOperationAlertSink
{
    private readonly HashSet<string> keys = [];

    public List<string> Signals { get; } = [];
    public List<RaisedAlert> Raised { get; } = [];

    public Task RaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        string signal,
        string severity,
        string period,
        string meaning,
        CancellationToken ct,
        string destinationSurface = "ALERTS",
        string? destinationSubjectId = null
    )
    {
        if (keys.Add($"{tenantId:N}:{relationshipId:N}:{signal}:{period}"))
        {
            Signals.Add(signal);
            Raised.Add(
                new RaisedAlert(signal, period, meaning, destinationSurface, destinationSubjectId)
            );
        }
        return Task.CompletedTask;
    }
}

internal sealed class FakeConnections : ICustomerConnectionInterface
{
    public List<ConnectionFacts> Facts { get; } = [];
    public bool NeedsRepairOnPublish { get; set; }
    public bool Explode { get; set; }
    public List<string> Messages { get; } = [];

    public Task<IReadOnlyList<ConnectionFacts>> ListAsync(Guid tenantId, CancellationToken ct) =>
        Task.FromResult<IReadOnlyList<ConnectionFacts>>(Facts.ToArray());

    public Task<ConnectedPost> PublishAsync(
        Guid tenantId,
        Guid actorId,
        Guid connectionId,
        string message,
        string approvalNote,
        CancellationToken ct
    )
    {
        if (NeedsRepairOnPublish)
            throw new ConnectionNeedsRepairException();
        if (Explode)
            throw new InvalidOperationException("boom");
        Messages.Add(message);
        return Task.FromResult(
            new ConnectedPost($"post-{Messages.Count}", DateTimeOffset.UnixEpoch)
        );
    }
}

internal sealed class Harness
{
    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid Relationship = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly DateTimeOffset Now = new(2026, 12, 1, 9, 0, 0, TimeSpan.Zero);

    public InMemoryAgentOperationStore Store { get; } = new();
    public FakeRelationships Relationships { get; } = new();
    public FakeLimits Limits { get; } = new();
    public FakeAlerts Alerts { get; } = new();
    public FakeConnections Connections { get; } = new();
    public FixedClock Clock { get; } = new(Now);
    public AgentOperationService Service { get; }
    public OperationCaller Caller { get; } =
        new(Tenant, Relationship, Guid.NewGuid(), "customer", "customer_owner");
    public ExperienceDeclaration Declaration { get; }

    /// <param name="profileGate">Turns on the WC195-R015 rule that holds back agent plans until the business profile is complete; the older cases exercise other rules and leave it off.</param>
    public Harness(
        bool legacy = false,
        bool profileGate = false,
        IPublishEvidenceGuard? guard = null
    )
    {
        var manifest = JsonNode.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json"
                )
            )
        )!;
        if (legacy)
            foreach (
                var name in new[] { "modes", "eventLayers", "planLevels", "platforms", "views" }
            )
                manifest["experience"]!.AsObject().Remove(name);
        Declaration = ExperienceManifestScanner
            .Scan(JsonSerializer.SerializeToElement(manifest))
            .Declaration!;
        Relationships.Value = new OperationRelationship("TEST_PROFESSIONAL", false, Declaration);
        Service = new AgentOperationService(
            Store,
            Relationships,
            Limits,
            Connections,
            Alerts,
            Clock,
            profileGate,
            guard: guard
        );
    }

    public static JsonElement Pay(object value) => JsonSerializer.SerializeToElement(value);

    public static OperationProposal Event(
        string key,
        string layer,
        string title = "A festival",
        int day = 10
    ) =>
        new(
            key,
            "EVENT",
            layer,
            null,
            null,
            title,
            null,
            new DateOnly(2026, 12, day),
            null,
            "https://example.org/source",
            "Fits the business.",
            0.8,
            null,
            null,
            null
        );

    public static OperationProposal Label(string key, string title) =>
        new(
            key,
            "PROFILE_LABEL",
            null,
            null,
            null,
            title,
            null,
            null,
            null,
            null,
            "Found on a public page.",
            0.6,
            null,
            null,
            Pay(new { group = "Business" })
        );

    public static OperationProposal[] RequiredFieldLabels() =>
        [
            .. ProfileFieldCatalog
                .Fields.Where(field => field.Required)
                .Select(
                    (field, index) =>
                        new OperationProposal(
                            $"field-{index}",
                            "PROFILE_LABEL",
                            null,
                            null,
                            null,
                            $"{field.Label}: Dental clinic",
                            null,
                            null,
                            null,
                            null,
                            "Found on a public page.",
                            0.6,
                            null,
                            null,
                            Pay(
                                new
                                {
                                    group = ProfileFieldCatalog.GroupLabel(field.Group),
                                    fieldId = field.FieldId,
                                }
                            )
                        )
                ),
        ];

    /// <summary>Gives every required field of the shared list a line and confirms them all.</summary>
    public async Task ConfirmEveryRequiredFieldAsync()
    {
        await Service.ProposeAsync(Caller, RequiredFieldLabels(), CancellationToken.None);
        foreach (
            var label in await Service.ListAsync(Caller, "PROFILE_LABEL", CancellationToken.None)
        )
            await Service.ConfirmLabelAsync(
                Caller,
                label.ItemId,
                null,
                null,
                CancellationToken.None
            );
    }

    public static OperationProposal Content(string key, bool checksPass = true) =>
        new(
            key,
            "CONTENT",
            null,
            null,
            null,
            $"Festival post {key}",
            "Happy festival from the clinic.",
            null,
            null,
            null,
            null,
            null,
            "FACEBOOK",
            "SOCIAL_PUBLICATION",
            Pay(new { reviewChecks = new[] { new { checkId = "CLAIMS", passed = checksPass } } })
        );

    public static OperationProposal Node(string key, string level, string? parent) =>
        new(
            key,
            "PLAN_NODE",
            null,
            level,
            parent,
            $"{level} {key}",
            null,
            new DateOnly(2026, 12, 1),
            new DateOnly(2026, 12, 31),
            null,
            null,
            null,
            null,
            null,
            null
        );

    public Task<ProposalOutcome> ProposeAsync(params OperationProposal[] proposals) =>
        Service.ProposeAsync(Caller, proposals, CancellationToken.None);

    public async Task<ItemView> ProposeOneAsync(OperationProposal proposal)
    {
        var outcome = await ProposeAsync(proposal);
        Assert.Equal(1, outcome.Stored);
        return (await Service.ListAsync(Caller, proposal.Kind, CancellationToken.None)).Single(
            item => item.Title == proposal.Title
        );
    }

    public Task<ItemView> CreateAsync(
        string kind,
        string title,
        string? layer = null,
        string? level = null,
        Guid? parent = null,
        DateOnly? start = null,
        string? platform = null,
        string? component = null,
        Guid? key = null,
        string? route = null,
        string? fieldId = null
    ) =>
        Service.CreateItemAsync(
            Caller,
            key ?? Guid.NewGuid(),
            new CreateItemRequest(
                kind,
                layer,
                level,
                parent,
                title,
                null,
                start,
                null,
                platform,
                component,
                route,
                fieldId
            ),
            CancellationToken.None
        );

    /// <summary>Induct and Goals ready, a connected Facebook account, and an approved top-level theme.</summary>
    public async Task ReadyAsync(string connectedAccount = "page-1")
    {
        await ConfirmEveryRequiredFieldAsync();
        foreach (var platform in Declaration.Platforms)
            await Service.AnswerPlatformAsync(
                Caller,
                platform.PlatformId,
                platform.PlatformId == "FACEBOOK" ? "PRESENT" : "NOT_PRESENT",
                null,
                CancellationToken.None
            );
        foreach (var skill in Declaration.Cadence.Select(cadence => cadence.SkillId))
            await Service.SetGoalAsync(
                Caller,
                skill,
                new GoalRequest(
                    "None yet",
                    "10 posts",
                    "PLATFORM_OWNER_RECORD",
                    "MONTHLY",
                    "CUSTOMER_APPROVAL"
                ),
                null,
                CancellationToken.None
            );
        var theme = await CreateAsync("PLAN_NODE", "December theme", level: "MASTER_THEME");
        await Service.ApproveAsync(
            Caller,
            theme.ItemId,
            theme.VersionNo,
            null,
            CancellationToken.None
        );
        Connections.Facts.Add(
            new ConnectionFacts(
                Guid.NewGuid(),
                "META_FACEBOOK",
                "CONNECTED",
                connectedAccount,
                "Test page"
            )
        );
        await Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                SandboxAccountIds = [connectedAccount],
            },
            CancellationToken.None
        );
    }

    public async Task<ItemView> ApprovedContentAsync(string key = "c1")
    {
        var content = await ProposeOneAsync(Content(key));
        return await Service.ApproveAsync(
            Caller,
            content.ItemId,
            content.VersionNo,
            null,
            CancellationToken.None
        );
    }

    public async Task<AgentOperationException> RefusedAsync(Func<Task> action)
    {
        var failure = await Assert.ThrowsAsync<AgentOperationException>(action);
        return failure;
    }
}

public sealed class AgentOperationServiceTests
{
    [Fact]
    public async Task ASavedMaturityRatingComesBackWithTheFrameAndTheNewestReplacesTheLast()
    {
        var harness = new Harness();
        Assert.Null(
            (
                await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None)
            ).Maturity
        );
        SavedMaturity Rating(double score) =>
            new(
                "PUBLISHED",
                score,
                (int)Math.Round(score),
                "8/10",
                [
                    new SavedMaturityRow(
                        "ONLINE_PRESENCE",
                        "Online presence",
                        6,
                        ["Website: https://example.org"]
                    ),
                    new SavedMaturityRow("MEASUREMENT", "Measurement", null, []),
                ],
                DateTimeOffset.UnixEpoch
            );

        await harness.Service.SaveMaturityAsync(
            harness.Caller,
            Rating(4.5),
            CancellationToken.None
        );
        await harness.Service.SaveMaturityAsync(
            harness.Caller,
            Rating(6.2),
            CancellationToken.None
        );
        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            null,
            CancellationToken.None
        );

        Assert.Equal(6.2, frame.Maturity!.AuditScore);
        Assert.Equal(2, frame.Maturity.Rows.Count);
        Assert.NotEqual(DateTimeOffset.UnixEpoch, frame.Maturity.AssessedAt);
    }

    [Theory]
    [InlineData("MADE_UP", 5.0, "8/10")]
    [InlineData("PUBLISHED", 11.0, "8/10")]
    [InlineData("PUBLISHED", 5.0, "not-a-count")]
    public async Task ARatingThatIsOutOfRangeIsRefusedAndNothingIsSaved(
        string state,
        double score,
        string coverage
    )
    {
        var harness = new Harness();
        var rating = new SavedMaturity(
            state,
            score,
            5,
            coverage,
            [new SavedMaturityRow("A", "Area", 5, [])],
            DateTimeOffset.UnixEpoch
        );

        var refused = await harness.RefusedAsync(() =>
            harness.Service.SaveMaturityAsync(harness.Caller, rating, CancellationToken.None)
        );

        Assert.Equal(400, refused.Status);
        Assert.Null(
            (
                await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None)
            ).Maturity
        );
    }

    [Fact]
    public async Task ADeclarationWithoutModesShowsNoModesAndKeepsTheLegacyMenu()
    {
        var harness = new Harness(legacy: true);

        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            null,
            CancellationToken.None
        );

        Assert.False(frame.ModesDeclared);
        Assert.Empty(frame.Modes);
        Assert.Empty(frame.Layers);
    }

    [Fact]
    public async Task InductionReadinessMovesFromNotStartedThroughConfirmationAndPlatformAnswersToReady()
    {
        var harness = new Harness();
        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "INDUCT",
            CancellationToken.None
        );
        Assert.Equal(
            "NOT_STARTED",
            frame.Modes.Single(mode => mode.Mode.ModeId == "INDUCT").Readiness.State
        );
        Assert.Equal("OPEN_CONVERSATION", frame.Next!.Command);

        await harness.ProposeAsync(Harness.Label("l1", "Dental clinic"));
        frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "INDUCT",
            CancellationToken.None
        );
        Assert.Equal("CONFIRM_LABELS", frame.Next!.Command);

        var label = (
            await harness.Service.ListAsync(harness.Caller, "PROFILE_LABEL", CancellationToken.None)
        ).Single();
        await harness.Service.ConfirmLabelAsync(
            harness.Caller,
            label.ItemId,
            null,
            null,
            CancellationToken.None
        );
        frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "INDUCT",
            CancellationToken.None
        );
        Assert.Equal("OPEN_CONVERSATION", frame.Next!.Command);
        Assert.Equal("OP_NEXT_ANSWER_FIELD", frame.Next.TextKey);
        Assert.Equal("outcomes", frame.Next.Target);

        await harness.ConfirmEveryRequiredFieldAsync();
        frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "INDUCT",
            CancellationToken.None
        );
        Assert.Equal("ANSWER_PLATFORM", frame.Next!.Command);
        Assert.Equal("FACEBOOK", frame.Next.Target);

        foreach (var platform in harness.Declaration.Platforms)
            await harness.Service.AnswerPlatformAsync(
                harness.Caller,
                platform.PlatformId,
                "NOT_PRESENT",
                null,
                CancellationToken.None
            );
        frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "INDUCT",
            CancellationToken.None
        );
        var induct = frame.Modes.Single(mode => mode.Mode.ModeId == "INDUCT").Readiness;
        Assert.Equal("READY", induct.State);
        Assert.Equal(induct.Total, induct.Done);
        Assert.Contains("of", induct.Line);
    }

    [Fact]
    public async Task EveryModeOpensAtAnyTimeAndAGateBlocksOnlyTheActionWithASideEffect()
    {
        var harness = new Harness();

        // Opening the Goals and Operations screens needs nothing; a plan can be read and a mode remembered.
        await harness.Service.SetModeAsync(
            harness.Caller,
            "GOALS",
            "plan_tree",
            CancellationToken.None
        );
        var tree = await harness.Service.GetPlanTreeAsync(harness.Caller, CancellationToken.None);
        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            null,
            CancellationToken.None
        );
        Assert.Empty(tree.Nodes);
        Assert.Equal("GOALS", frame.LastMode);
        Assert.Equal("plan_tree", frame.LastSurface);

        // Scheduling is the side effect and explains which mode to finish.
        var content = await harness.ApprovedContentAsync();
        var refused = await harness.RefusedAsync(() =>
            harness.Service.ScheduleAsync(
                harness.Caller,
                Guid.NewGuid(),
                content.ItemId,
                "FACEBOOK",
                new DateOnly(2026, 12, 5),
                null,
                CancellationToken.None
            )
        );
        Assert.Equal(AgentOperationCodes.GateBlocked, refused.Code);
        Assert.Equal("INDUCT", refused.NextMode);
    }

    [Fact]
    public async Task ASensitiveLayerStartsOffAndNothingIsSuggestedOnALayerTheCustomerHasOff()
    {
        var harness = new Harness();
        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            null,
            CancellationToken.None
        );
        Assert.True(frame.Layers.Single(layer => layer.LayerId == "FESTIVAL").On);
        Assert.False(frame.Layers.Single(layer => layer.LayerId == "RELIGION").On);
        Assert.False(frame.Layers.Single(layer => layer.LayerId == "POLITICS").On);

        var off = await harness.ProposeAsync(Harness.Event("e1", "RELIGION"));
        Assert.Equal(0, off.Stored);
        Assert.Equal(AgentOperationCodes.LayerOff, off.Refused.Single().Code);

        await harness.Service.SetLayerAsync(
            harness.Caller,
            "RELIGION",
            true,
            "TOOL",
            CancellationToken.None
        );
        Assert.Equal(1, (await harness.ProposeAsync(Harness.Event("e1", "RELIGION"))).Stored);

        await harness.Service.SetLayerAsync(
            harness.Caller,
            "RELIGION",
            false,
            "TOOL",
            CancellationToken.None
        );
        Assert.Equal(
            AgentOperationCodes.LayerOff,
            (await harness.ProposeAsync(Harness.Event("e2", "RELIGION"))).Refused.Single().Code
        );
        var calendar = await harness.Service.GetCalendarAsync(
            harness.Caller,
            new DateOnly(2026, 12, 1),
            new DateOnly(2026, 12, 31),
            false,
            CancellationToken.None
        );
        Assert.DoesNotContain(calendar.Entries, entry => entry.Layer == "RELIGION");
    }

    [Fact]
    public async Task TheCustomerChoosesLayersAndAddsOwnLayerAndOwnEventsThatAlwaysShow()
    {
        var harness = new Harness();
        var layer = await harness.Service.AddCustomLayerAsync(
            harness.Caller,
            "Family dates",
            Guid.NewGuid(),
            CancellationToken.None
        );
        var unknown = await harness.RefusedAsync(() =>
            harness.Service.SetLayerAsync(
                harness.Caller,
                "NOT_A_LAYER",
                true,
                "TOOL",
                CancellationToken.None
            )
        );
        await harness.Service.SetLayerAsync(
            harness.Caller,
            "FESTIVAL",
            false,
            "ASKED",
            CancellationToken.None
        );

        var own = await harness.CreateAsync(
            "EVENT",
            "Clinic anniversary",
            layer: "FESTIVAL",
            start: new DateOnly(2026, 12, 12)
        );
        var calendar = await harness.Service.GetCalendarAsync(
            harness.Caller,
            new DateOnly(2026, 12, 1),
            new DateOnly(2026, 12, 31),
            false,
            CancellationToken.None
        );

        Assert.StartsWith("CUSTOM_", layer.LayerId);
        Assert.Equal(AgentOperationCodes.UnknownLayer, unknown.Code);
        Assert.Equal("CUSTOMER_OWNED", own.AuthorState);
        Assert.Contains(calendar.Entries, entry => entry.ItemId == own.ItemId);
        Assert.Contains(
            calendar.Layers,
            value => value.LayerId == layer.LayerId && value.On && value.Custom
        );
    }

    [Fact]
    public async Task ASuggestionIsNotAppliedUntilAcceptedAndTheCustomersOwnItemIsNeverTouchedByTheAgent()
    {
        var harness = new Harness();
        await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL", "Diwali"));
        var suggestion = (
            await harness.Service.ListAsync(harness.Caller, "EVENT", CancellationToken.None)
        ).Single();
        Assert.True(suggestion.IsSuggestion);
        Assert.Equal("SUGGESTED", suggestion.State);

        await harness.Service.HandOverAsync(
            harness.Caller,
            suggestion.ItemId,
            null,
            CancellationToken.None
        );
        var again = await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL", "Diwali"));
        Assert.Equal(AgentOperationCodes.CustomerOwned, again.Refused.Single().Code);

        await harness.Service.TakeBackAsync(
            harness.Caller,
            suggestion.ItemId,
            null,
            CancellationToken.None
        );
        var item = (
            await harness.Service.ListAsync(harness.Caller, "EVENT", CancellationToken.None)
        ).Single();
        Assert.Equal("CUSTOMER_EDITED", item.AuthorState);
        Assert.False(item.IsSuggestion);
    }

    [Fact]
    public async Task AcceptHideRestoreEditAndUndoKeepEveryVersionAndDeleteNothing()
    {
        var harness = new Harness();
        await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL", "Diwali"));
        var item = (
            await harness.Service.ListAsync(harness.Caller, "EVENT", CancellationToken.None)
        ).Single();

        var accepted = await harness.Service.AcceptAsync(
            harness.Caller,
            item.ItemId,
            null,
            CancellationToken.None
        );
        var edited = await harness.Service.EditAsync(
            harness.Caller,
            item.ItemId,
            new EditItemRequest("Diwali week", null, null, null, accepted.VersionNo),
            null,
            CancellationToken.None
        );
        var undone = await harness.Service.UndoAsync(
            harness.Caller,
            item.ItemId,
            CancellationToken.None
        );
        var hidden = await harness.Service.HideAsync(
            harness.Caller,
            item.ItemId,
            null,
            CancellationToken.None
        );
        var calendar = await harness.Service.GetCalendarAsync(
            harness.Caller,
            new DateOnly(2026, 12, 1),
            new DateOnly(2026, 12, 31),
            false,
            CancellationToken.None
        );
        var restored = await harness.Service.RestoreAsync(
            harness.Caller,
            item.ItemId,
            CancellationToken.None
        );
        var versions = await harness.Service.VersionsAsync(
            harness.Caller,
            item.ItemId,
            CancellationToken.None
        );

        Assert.Equal("ACCEPTED", accepted.State);
        Assert.Equal("Diwali week", edited.Title);
        Assert.Equal("Diwali", undone.Title);
        Assert.Equal("HIDDEN", hidden.State);
        Assert.Empty(calendar.Entries);
        Assert.Equal("ACCEPTED", restored.State);
        Assert.Equal(6, versions.Count);
        var stale = await harness.RefusedAsync(() =>
            harness.Service.EditAsync(
                harness.Caller,
                item.ItemId,
                new EditItemRequest("x", null, null, null, 1),
                null,
                CancellationToken.None
            )
        );
        Assert.Equal(AgentOperationCodes.Conflict, stale.Code);
    }

    [Fact]
    public async Task AFieldOfTheSharedListHoldsOneLineAndGivingItAgainCorrectsIt()
    {
        var harness = new Harness();

        var first = await harness.CreateAsync(
            "PROFILE_LABEL",
            "Primary location: Kothrud, Pune",
            fieldId: "location"
        );
        await harness.Service.ConfirmLabelAsync(
            harness.Caller,
            first.ItemId,
            null,
            null,
            CancellationToken.None
        );
        var corrected = await harness.CreateAsync(
            "PROFILE_LABEL",
            "Primary location: Baner, Pune",
            fieldId: "location"
        );

        Assert.Equal(first.ItemId, corrected.ItemId);
        // Version 1 was the first line, 2 its confirmation, 3 the correction.
        Assert.Equal(3, corrected.VersionNo);
        Assert.Equal("INFERRED", corrected.State);
        Assert.Equal("location", corrected.Payload.GetProperty("fieldId").GetString());
        Assert.Equal("Business", corrected.Payload.GetProperty("group").GetString());
        Assert.Single(
            await harness.Service.ListAsync(harness.Caller, "PROFILE_LABEL", CancellationToken.None)
        );
    }

    [Fact]
    public async Task AFieldThatIsNotOnTheSharedListIsRefused()
    {
        var harness = new Harness();

        var refused = await Assert.ThrowsAsync<AgentOperationException>(() =>
            harness.CreateAsync("PROFILE_LABEL", "Mood: happy", fieldId: "mood")
        );
        var notALabel = await Assert.ThrowsAsync<AgentOperationException>(() =>
            harness.CreateAsync(
                "EVENT",
                "Fair",
                start: new DateOnly(2026, 12, 20),
                fieldId: "location"
            )
        );

        Assert.Equal(AgentOperationCodes.Invalid, refused.Code);
        Assert.Equal(AgentOperationCodes.Invalid, notALabel.Code);
    }

    [Fact]
    public async Task ReadinessAsksForTheFirstRequiredFieldThatHasNoLineAndTheFrameCarriesTheList()
    {
        var harness = new Harness();
        await harness.ProposeAsync(Harness.Label("l1", "A free-standing note"));
        foreach (
            var label in await harness.Service.ListAsync(
                harness.Caller,
                "PROFILE_LABEL",
                CancellationToken.None
            )
        )
            await harness.Service.ConfirmLabelAsync(
                harness.Caller,
                label.ItemId,
                null,
                null,
                CancellationToken.None
            );

        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "INDUCT",
            CancellationToken.None
        );

        Assert.Equal("OP_NEXT_ANSWER_FIELD", frame.Next!.TextKey);
        Assert.Equal("outcomes", frame.Next.Target);
        Assert.Equal(ProfileFieldCatalog.Fields.Count, frame.ProfileFields.Count);
        Assert.Contains(
            frame.ProfileFields,
            field => field.FieldId == "location" && field.Required
        );
        Assert.Equal(
            "DMA-IND-006",
            frame.ProfileFields.Single(field => field.FieldId == "location").AgentRef
        );
    }

    [Fact]
    public void AnAgentQuestionAndAnAgentLineBothFindTheirFieldOnTheSharedList()
    {
        Assert.Equal(
            "location",
            ProfileFieldCatalog
                .ByAgentQuestion("Please tell me about your primary location.")
                ?.FieldId
        );
        Assert.Null(
            ProfileFieldCatalog.ByAgentQuestion(
                "Thank you. To keep this, add it under Our Business."
            )
        );
        Assert.Equal(
            "customers",
            ProfileFieldCatalog
                .FieldOf(
                    JsonSerializer.SerializeToElement(
                        new { requirementRef = "DMA-IND-007", group = "Business" }
                    )
                )
                ?.FieldId
        );
        Assert.Null(
            ProfileFieldCatalog.FieldOf(
                JsonSerializer.SerializeToElement(new { group = "Business" })
            )
        );
    }

    [Fact]
    public async Task ACustomerCanAddABusinessLineThatWaitsForTheirConfirmation()
    {
        var harness = new Harness();

        var created = await harness.CreateAsync("PROFILE_LABEL", "Annual revenue: 40 lakh");

        Assert.Equal("PROFILE_LABEL", created.Kind);
        Assert.Equal("INFERRED", created.State);
        Assert.Equal("CUSTOMER_OWNED", created.AuthorState);
        var confirmed = await harness.Service.ConfirmLabelAsync(
            harness.Caller,
            created.ItemId,
            null,
            null,
            CancellationToken.None
        );
        Assert.Equal("CONFIRMED", confirmed.State);
    }

    [Fact]
    public async Task ACreateIsIdempotentAndCountedOnce()
    {
        var harness = new Harness();
        var key = Guid.NewGuid();

        var first = await harness.CreateAsync(
            "NOTE",
            "Remember the banner",
            key: key,
            route: "ASKED"
        );
        var replay = await harness.CreateAsync(
            "NOTE",
            "Remember the banner",
            key: key,
            route: "ASKED"
        );

        Assert.Equal(first.ItemId, replay.ItemId);
        var share = await harness.Service.GetShareAsync(
            DateOnly.FromDateTime(Harness.Now.UtcDateTime),
            DateOnly.FromDateTime(Harness.Now.UtcDateTime),
            CancellationToken.None
        );
        Assert.Equal(1, share.Days.Single().Asked);
    }

    [Fact]
    public async Task EachPlanLevelIsBuiltOnlyUnderAnApprovedParent()
    {
        var harness = new Harness();
        await harness.ProposeAsync(Harness.Node("master", "MASTER_THEME", null));
        var master = (
            await harness.Service.ListAsync(harness.Caller, "PLAN_NODE", CancellationToken.None)
        ).Single();

        var early = await harness.ProposeAsync(Harness.Node("week1", "WEEKLY_THEME", "master"));
        Assert.Equal(AgentOperationCodes.ParentNotApproved, early.Refused.Single().Code);

        await harness.Service.ApproveAsync(
            harness.Caller,
            master.ItemId,
            master.VersionNo,
            null,
            CancellationToken.None
        );
        var later = await harness.ProposeAsync(Harness.Node("week1", "WEEKLY_THEME", "master"));
        Assert.Equal(1, later.Stored);

        var skipped = await harness.ProposeAsync(Harness.Node("story1", "STORY", "master"));
        Assert.Equal(AgentOperationCodes.Invalid, skipped.Refused.Single().Code);
        var tree = await harness.Service.GetPlanTreeAsync(harness.Caller, CancellationToken.None);
        Assert.Equal(
            new[] { "MASTER_THEME", "WEEKLY_THEME" },
            tree.Nodes.Select(node => node.LevelId)
        );
        Assert.Equal(4, tree.Levels.Count);
    }

    [Fact]
    public async Task ACustomerBuildsTheirOwnPlanAndEveryNodeHasTheSameApprovalRules()
    {
        var harness = new Harness();
        var master = await harness.CreateAsync("PLAN_NODE", "Mine", level: "MASTER_THEME");
        var week = await harness.CreateAsync(
            "PLAN_NODE",
            "Week one",
            level: "WEEKLY_THEME",
            parent: master.ItemId
        );
        var orphan = await harness.RefusedAsync(() =>
            harness.CreateAsync("PLAN_NODE", "Lost", level: "WEEKLY_THEME")
        );
        var wrongLevel = await harness.RefusedAsync(() =>
            harness.CreateAsync("PLAN_NODE", "Wrong", level: "STORY", parent: master.ItemId)
        );

        Assert.Equal("CUSTOMER_OWNED", week.AuthorState);
        Assert.Equal("DRAFT", week.State);
        Assert.Equal(AgentOperationCodes.Invalid, orphan.Code);
        Assert.Equal(AgentOperationCodes.Invalid, wrongLevel.Code);
    }

    [Fact]
    public async Task ApprovalIsOfTheExactVersionAndAnyLaterChangeNeedsApprovalAgain()
    {
        var harness = new Harness();
        var content = await harness.ProposeOneAsync(Harness.Content("c1"));

        var stale = await harness.RefusedAsync(() =>
            harness.Service.ApproveAsync(
                harness.Caller,
                content.ItemId,
                content.VersionNo + 3,
                null,
                CancellationToken.None
            )
        );
        var approved = await harness.Service.ApproveAsync(
            harness.Caller,
            content.ItemId,
            content.VersionNo,
            null,
            CancellationToken.None
        );
        var replay = await harness.Service.ApproveAsync(
            harness.Caller,
            content.ItemId,
            approved.VersionNo,
            null,
            CancellationToken.None
        );
        var edited = await harness.Service.EditAsync(
            harness.Caller,
            content.ItemId,
            new EditItemRequest(null, "A new line.", null, null, approved.VersionNo),
            null,
            CancellationToken.None
        );

        Assert.Equal(AgentOperationCodes.Conflict, stale.Code);
        Assert.True(approved.IsApproved);
        Assert.Equal(approved.VersionNo, replay.VersionNo);
        Assert.False(edited.IsApproved);
        Assert.Equal("PROPOSED", edited.State);
    }

    [Fact]
    public async Task AnAgentDraftThatFailedItsReviewChecksIsNeverStored()
    {
        var harness = new Harness();

        var outcome = await harness.ProposeAsync(Harness.Content("c1", checksPass: false));

        Assert.Equal(0, outcome.Stored);
        Assert.Equal("OPERATION_REVIEW_CHECKS_FAILED", outcome.Refused.Single().Code);
    }

    [Fact]
    public async Task PublishingNeedsTheExactApprovedVersionASeparateAuthorityATestedAccountAndASandboxAccount()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        Assert.Equal("SCHEDULED", slot.State);

        var noAuthority = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );
        Assert.Equal(AgentOperationCodes.PublishAuthorityMissing, noAuthority.Code);

        await harness.Service.SetPublishAuthorityAsync(
            harness.Caller,
            true,
            CancellationToken.None
        );
        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default,
            CancellationToken.None
        );
        var notSandbox = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );
        Assert.Equal(AgentOperationCodes.SandboxOnly, notSandbox.Code);
        Assert.Empty(harness.Connections.Messages);

        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                SandboxAccountIds = ["page-1"],
            },
            CancellationToken.None
        );
        var published = await harness.Service.PublishAsync(
            harness.Caller,
            slot.ItemId,
            CancellationToken.None
        );
        var again = await harness.Service.PublishAsync(
            harness.Caller,
            slot.ItemId,
            CancellationToken.None
        );

        Assert.Equal("PUBLISHED", published.State);
        Assert.Equal("PUBLISHED", again.State);
        Assert.Single(harness.Connections.Messages);
        Assert.Equal("Happy festival from the clinic.", harness.Connections.Messages[0]);
    }

    [Fact]
    public async Task APostChangedAfterApprovalIsNotPublished()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        await harness.Service.SetPublishAuthorityAsync(
            harness.Caller,
            true,
            CancellationToken.None
        );
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        await harness.Service.EditAsync(
            harness.Caller,
            content.ItemId,
            new EditItemRequest(null, "Changed after approval.", null, null, content.VersionNo),
            null,
            CancellationToken.None
        );

        var refused = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );

        Assert.Equal(AgentOperationCodes.NotApproved, refused.Code);
        Assert.Empty(harness.Connections.Messages);
    }

    [Fact]
    public async Task AnExpiredConnectionBecomesRepairRaisesAnAlertAndMarksTheFailedPublish()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        await harness.Service.SetPublishAuthorityAsync(
            harness.Caller,
            true,
            CancellationToken.None
        );
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        harness.Connections.NeedsRepairOnPublish = true;

        var refused = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );

        Assert.Equal(AgentOperationCodes.NotConnected, refused.Code);
        Assert.Contains("CONNECTION_NEEDS_REPAIR", harness.Alerts.Signals);
        var failed = (
            await harness.Service.ListAsync(harness.Caller, "SLOT", CancellationToken.None)
        ).Single();
        Assert.Equal("PUBLISH_FAILED", failed.State);
        var attention = await harness.Service.GetAttentionAsync(
            new DateOnly(2026, 11, 25),
            new DateOnly(2026, 12, 2),
            CancellationToken.None
        );
        Assert.Contains(attention, row => row.Metric == "PUBLISH_FAILED");
        Assert.Contains(attention, row => row.Metric == "CONNECTION_REPAIR");
    }

    [Fact]
    public async Task AFailedProviderCallRaisesAnAlertAndNeverReportsPublished()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        await harness.Service.SetPublishAuthorityAsync(
            harness.Caller,
            true,
            CancellationToken.None
        );
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        harness.Connections.Explode = true;

        var refused = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );

        Assert.Equal(502, refused.Status);
        Assert.Contains("PUBLISH_FAILED", harness.Alerts.Signals);
    }

    [Fact]
    public async Task SchedulingStopsAtThePackageLimitAndAnUnreadableOwnerIsNeverGuessed()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var first = await harness.ApprovedContentAsync("c1");
        var second = await harness.ApprovedContentAsync("c2");
        var third = await harness.ApprovedContentAsync("c3");
        await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            first.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            second.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 6),
            null,
            CancellationToken.None
        );

        var over = await harness.RefusedAsync(() =>
            harness.Service.ScheduleAsync(
                harness.Caller,
                Guid.NewGuid(),
                third.ItemId,
                "FACEBOOK",
                new DateOnly(2026, 12, 7),
                null,
                CancellationToken.None
            )
        );
        harness.Limits.Remaining = null;
        var unknown = await harness.RefusedAsync(() =>
            harness.Service.ScheduleAsync(
                harness.Caller,
                Guid.NewGuid(),
                third.ItemId,
                "FACEBOOK",
                new DateOnly(2026, 12, 7),
                null,
                CancellationToken.None
            )
        );
        harness.Limits.Remaining = new() { ["SOCIAL_PUBLICATION"] = 2 };
        var calendar = await harness.Service.GetCalendarAsync(
            harness.Caller,
            new DateOnly(2026, 12, 1),
            new DateOnly(2026, 12, 31),
            false,
            CancellationToken.None
        );

        Assert.Equal(AgentOperationCodes.LimitReached, over.Code);
        Assert.Equal(AgentOperationCodes.LimitReached, unknown.Code);
        var limit = calendar.Limits.Single(item => item.ComponentId == "SOCIAL_PUBLICATION");
        Assert.Equal(2, limit.Remaining);
        Assert.Equal(2, limit.Committed);
    }

    [Fact]
    public async Task ANothingIsScheduledOrPublishedOnAStoppedRelationship()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var content = await harness.ApprovedContentAsync();
        harness.Relationships.Value = harness.Relationships.Value! with { Stopped = true };

        var schedule = await harness.RefusedAsync(() =>
            harness.Service.ScheduleAsync(
                harness.Caller,
                Guid.NewGuid(),
                content.ItemId,
                "FACEBOOK",
                new DateOnly(2026, 12, 5),
                null,
                CancellationToken.None
            )
        );
        var propose = await harness.RefusedAsync(() =>
            harness.ProposeAsync(Harness.Event("e1", "FESTIVAL"))
        );

        Assert.Equal(AgentOperationCodes.Stopped, schedule.Code);
        Assert.Equal(AgentOperationCodes.Stopped, propose.Code);
    }

    [Fact]
    public async Task APausedRelationshipProducesSchedulesAndPublishesNothingNewAndResumingRestoresIt()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var content = await harness.ApprovedContentAsync();
        harness.Relationships.Value = harness.Relationships.Value! with { Paused = true };

        var schedule = await harness.RefusedAsync(() =>
            harness.Service.ScheduleAsync(
                harness.Caller,
                Guid.NewGuid(),
                content.ItemId,
                "FACEBOOK",
                new DateOnly(2026, 12, 5),
                null,
                CancellationToken.None
            )
        );
        var propose = await harness.RefusedAsync(() =>
            harness.ProposeAsync(Harness.Event("e1", "FESTIVAL"))
        );

        Assert.Equal(AgentOperationCodes.Paused, schedule.Code);
        Assert.Equal(AgentOperationCodes.Paused, propose.Code);

        harness.Relationships.Value = harness.Relationships.Value! with { Paused = false };
        var resumed = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        Assert.NotNull(resumed);
    }

    [Fact]
    public async Task MovingAnApprovedItemNeedsApprovalAgainButMovingAScheduledSlotDoesNot()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        var moved = await harness.Service.MoveAsync(
            harness.Caller,
            content.ItemId,
            new DateOnly(2026, 12, 20),
            null,
            null,
            CancellationToken.None
        );
        var stale = await harness.RefusedAsync(() =>
            harness.Service.ScheduleAsync(
                harness.Caller,
                Guid.NewGuid(),
                content.ItemId,
                "FACEBOOK",
                new DateOnly(2026, 12, 6),
                null,
                CancellationToken.None
            )
        );
        var slotMoved = await harness.Service.MoveAsync(
            harness.Caller,
            slot.ItemId,
            new DateOnly(2026, 12, 8),
            null,
            null,
            CancellationToken.None
        );

        Assert.False(moved.IsApproved);
        Assert.Equal(AgentOperationCodes.NotApproved, stale.Code);
        Assert.Equal("SCHEDULED", slotMoved.State);
    }

    [Fact]
    public async Task PlatformStatusIsPresentNotPresentConnectedNeedsRepairOrNotYetConnectableAndNothingTypedOrShownIsASecret()
    {
        var harness = new Harness();
        var facebook = await harness.Service.AnswerPlatformAsync(
            harness.Caller,
            "FACEBOOK",
            "PRESENT",
            null,
            CancellationToken.None
        );
        var instagram = await harness.Service.AnswerPlatformAsync(
            harness.Caller,
            "INSTAGRAM",
            "PRESENT",
            null,
            CancellationToken.None
        );
        var youtube = await harness.Service.AnswerPlatformAsync(
            harness.Caller,
            "YOUTUBE",
            "PRESENT",
            null,
            CancellationToken.None
        );
        var absent = await harness.Service.AnswerPlatformAsync(
            harness.Caller,
            "LINKEDIN",
            "NOT_PRESENT",
            null,
            CancellationToken.None
        );
        Assert.Equal("PRESENT", facebook.Presence);
        Assert.True(facebook.CanConnect);
        Assert.Equal("NOT_YET_CONNECTABLE", instagram.Presence);
        Assert.False(instagram.CanConnect);
        Assert.Equal("NOT_YET_CONNECTABLE", youtube.Presence);
        Assert.Equal("NOT_PRESENT", absent.Presence);

        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                InstagramConnectEnabled = true,
            },
            CancellationToken.None
        );
        Assert.Equal(
            "PRESENT",
            (
                await harness.Service.AnswerPlatformAsync(
                    harness.Caller,
                    "INSTAGRAM",
                    "PRESENT",
                    null,
                    CancellationToken.None
                )
            ).Presence
        );

        harness.Connections.Facts.Add(
            new ConnectionFacts(Guid.NewGuid(), "META_FACEBOOK", "CONNECTED", "page-1", "Test page")
        );
        Assert.Equal(
            "CONNECTED_TESTED",
            (
                await harness.Service.TestPlatformAsync(
                    harness.Caller,
                    "FACEBOOK",
                    CancellationToken.None
                )
            ).Presence
        );
        harness.Connections.Facts[0] = harness.Connections.Facts[0] with
        {
            Status = "NEEDS_REPAIR",
        };
        var repair = await harness.Service.TestPlatformAsync(
            harness.Caller,
            "FACEBOOK",
            CancellationToken.None
        );
        Assert.Equal("NEEDS_REPAIR", repair.Presence);
        Assert.Contains("CONNECTION_NEEDS_REPAIR", harness.Alerts.Signals);
        Assert.DoesNotContain(
            "token",
            JsonSerializer.Serialize(repair),
            StringComparison.OrdinalIgnoreCase
        );
        var badAnswer = await harness.RefusedAsync(() =>
            harness.Service.AnswerPlatformAsync(
                harness.Caller,
                "FACEBOOK",
                "PASSWORD123",
                null,
                CancellationToken.None
            )
        );
        Assert.Equal(AgentOperationCodes.Invalid, badAnswer.Code);
    }

    [Fact]
    public async Task GoalsAreSetSkillBySkillWithEveryRequiredFieldAndAMaterialRevisionWaitsForTheCustomer()
    {
        var harness = new Harness();
        var skill = harness.Declaration.Cadence[0].SkillId;
        var good = new GoalRequest(
            "None yet",
            "10 posts",
            "PLATFORM_OWNER_RECORD",
            "MONTHLY",
            "CUSTOMER_APPROVAL"
        );
        var unknownSkill = await harness.RefusedAsync(() =>
            harness.Service.SetGoalAsync(
                harness.Caller,
                "NOT_A_SKILL",
                good,
                null,
                CancellationToken.None
            )
        );
        var badCadence = await harness.RefusedAsync(() =>
            harness.Service.SetGoalAsync(
                harness.Caller,
                skill,
                good with
                {
                    Cadence = "WHENEVER",
                },
                null,
                CancellationToken.None
            )
        );
        var badAuthority = await harness.RefusedAsync(() =>
            harness.Service.SetGoalAsync(
                harness.Caller,
                skill,
                good with
                {
                    AuthorityState = "ANYTHING",
                },
                null,
                CancellationToken.None
            )
        );
        var markup = await harness.RefusedAsync(() =>
            harness.Service.SetGoalAsync(
                harness.Caller,
                skill,
                good with
                {
                    Target = "<script>",
                },
                null,
                CancellationToken.None
            )
        );
        var set = await harness.Service.SetGoalAsync(
            harness.Caller,
            skill,
            good,
            null,
            CancellationToken.None
        );

        var proposal = new OperationProposal(
            "g",
            "GOAL",
            null,
            null,
            null,
            "Goal",
            null,
            null,
            null,
            "SOURCE",
            null,
            null,
            null,
            null,
            Harness.Pay(
                new
                {
                    skillId = skill,
                    baseline = "None yet",
                    target = "20 posts",
                    evidenceSource = "PLATFORM_OWNER_RECORD",
                    cadence = "MONTHLY",
                    authorityState = "CUSTOMER_APPROVAL",
                }
            )
        );
        Assert.Equal(1, (await harness.ProposeAsync(proposal)).Stored);
        var pending = (
            await harness.Service.ListAsync(harness.Caller, "GOAL", CancellationToken.None)
        ).Single();
        Assert.Equal("PENDING_CONFIRMATION", pending.State);
        Assert.Equal("10 posts", pending.Payload.GetProperty("target").GetString());

        var confirmed = await harness.Service.ConfirmGoalAsync(
            harness.Caller,
            skill,
            true,
            null,
            CancellationToken.None
        );

        Assert.All(
            new[] { unknownSkill, badCadence, badAuthority, markup },
            failure => Assert.Equal(AgentOperationCodes.Invalid, failure.Code)
        );
        Assert.Equal("CONFIRMED", set.State);
        Assert.Equal("CONFIRMED", confirmed.State);
        Assert.Equal("20 posts", confirmed.Payload.GetProperty("target").GetString());
        Assert.Equal(
            3,
            (
                await harness.Service.VersionsAsync(
                    harness.Caller,
                    set.ItemId,
                    CancellationToken.None
                )
            ).Count
        );
    }

    [Fact]
    public async Task DecliningARevisionKeepsTheConfirmedGoal()
    {
        var harness = new Harness();
        var skill = harness.Declaration.Cadence[0].SkillId;
        await harness.Service.SetGoalAsync(
            harness.Caller,
            skill,
            new GoalRequest(
                "None yet",
                "10 posts",
                "PLATFORM_OWNER_RECORD",
                "MONTHLY",
                "CUSTOMER_APPROVAL"
            ),
            null,
            CancellationToken.None
        );
        await harness.ProposeAsync(
            new OperationProposal(
                "g",
                "GOAL",
                null,
                null,
                null,
                "Goal",
                null,
                null,
                null,
                "SOURCE",
                null,
                null,
                null,
                null,
                Harness.Pay(
                    new
                    {
                        skillId = skill,
                        baseline = "None yet",
                        target = "99 posts",
                        evidenceSource = "PLATFORM_OWNER_RECORD",
                        cadence = "MONTHLY",
                        authorityState = "CUSTOMER_APPROVAL",
                    }
                )
            )
        );

        var declined = await harness.Service.ConfirmGoalAsync(
            harness.Caller,
            skill,
            false,
            null,
            CancellationToken.None
        );

        Assert.Equal("CONFIRMED", declined.State);
        Assert.Equal("10 posts", declined.Payload.GetProperty("target").GetString());
        Assert.False(declined.Payload.TryGetProperty("pending", out _));
    }

    [Fact]
    public async Task AcceptingADigestMakesItsGoalChangesTheNextGoalVersionsAndRaisesBehindPaceAlerts()
    {
        var harness = new Harness();
        var skill = harness.Declaration.Cadence[0].SkillId;
        await harness.Service.SetGoalAsync(
            harness.Caller,
            skill,
            new GoalRequest(
                "None yet",
                "10 posts",
                "PLATFORM_OWNER_RECORD",
                "MONTHLY",
                "CUSTOMER_APPROVAL"
            ),
            null,
            CancellationToken.None
        );
        await harness.ProposeAsync(
            new OperationProposal(
                "d",
                "DIGEST",
                null,
                null,
                null,
                "2026-12 digest",
                "Do more of the festival posts.",
                null,
                null,
                null,
                null,
                null,
                null,
                null,
                Harness.Pay(
                    new
                    {
                        goalChanges = new[] { new { skillId = skill, target = "12 posts" } },
                        behindPace = new[] { skill },
                    }
                )
            )
        );
        var digest = (
            await harness.Service.ListAsync(harness.Caller, "DIGEST", CancellationToken.None)
        ).Single();

        var accepted = await harness.Service.DecideDigestAsync(
            harness.Caller,
            digest.ItemId,
            true,
            CancellationToken.None
        );

        Assert.Equal("ACCEPTED", accepted.State);
        var goal = (
            await harness.Service.ListAsync(harness.Caller, "GOAL", CancellationToken.None)
        ).Single();
        Assert.Equal("12 posts", goal.Payload.GetProperty("target").GetString());
        Assert.Contains("GOAL_BEHIND_PACE", harness.Alerts.Signals);
    }

    [Fact]
    public async Task PublicRegistryFindingsAreRefusedUntilTheFounderAllowsThem()
    {
        var harness = new Harness();
        var finding = new OperationProposal(
            "f1",
            "FINDING",
            null,
            null,
            null,
            "GST number",
            "Registered",
            null,
            null,
            "https://example.org/registry",
            "Public registry.",
            0.7,
            null,
            null,
            Harness.Pay(new { basis = "REGISTRY" })
        );

        var off = await harness.ProposeAsync(finding);
        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                RegistryReadsEnabled = true,
            },
            CancellationToken.None
        );
        var on = await harness.ProposeAsync(finding);

        Assert.Equal(AgentOperationCodes.NotEnabled, off.Refused.Single().Code);
        Assert.Equal(1, on.Stored);
    }

    [Fact]
    public async Task TheChatAllowanceDefaultsTo1000IsSetByTheFounderAndExplainsItsLimitPlainly()
    {
        var harness = new Harness();
        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            null,
            CancellationToken.None
        );
        Assert.Equal(1000, frame.Chats.Allowed);
        Assert.Equal(1000, frame.Chats.Remaining);

        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                ChatAllowanceDefault = 2,
            },
            CancellationToken.None
        );
        await harness.Service.RecordChatAsync(harness.Caller, CancellationToken.None);
        var last = await harness.Service.RecordChatAsync(harness.Caller, CancellationToken.None);
        var limit = await harness.RefusedAsync(() =>
            harness.Service.RecordChatAsync(harness.Caller, CancellationToken.None)
        );

        Assert.True(last.Reached);
        Assert.Equal(AgentOperationCodes.ChatLimitReached, limit.Code);
        Assert.Contains("still available", limit.Message);
        Assert.Contains("CHAT_ALLOWANCE_LOW", harness.Alerts.Signals);

        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                ChatAllowanceByProfessionalType = new Dictionary<string, int>
                {
                    ["TEST_PROFESSIONAL"] = 5,
                },
            },
            CancellationToken.None
        );
        Assert.Equal(
            5,
            (await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None))
                .Chats
                .Allowed
        );
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-5)]
    [InlineData(1_000_001)]
    public async Task AnInvalidChatAllowanceIsRefused(int allowance)
    {
        var harness = new Harness();

        var failure = await harness.RefusedAsync(() =>
            harness.Service.SaveSettingsAsync(
                "founder",
                AgentOperationSettings.Default with
                {
                    ChatAllowanceDefault = allowance,
                },
                CancellationToken.None
            )
        );

        Assert.Equal(AgentOperationCodes.Invalid, failure.Code);
    }

    [Fact]
    public async Task TheShareByRouteCountsOnlyTheRouteAndNeverRevealsARelationshipOrContent()
    {
        var harness = new Harness();
        await harness.CreateAsync("NOTE", "Asked for", route: "ASKED");
        await harness.CreateAsync("NOTE", "By tool", route: "TOOL");
        await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL"));
        var suggestion = (
            await harness.Service.ListAsync(harness.Caller, "EVENT", CancellationToken.None)
        ).Single();
        await harness.Service.AcceptAsync(
            harness.Caller,
            suggestion.ItemId,
            null,
            CancellationToken.None
        );
        var day = DateOnly.FromDateTime(Harness.Now.UtcDateTime);

        var share = await harness.Service.GetShareAsync(day, day, CancellationToken.None);
        var counters = await harness.Store.CountersAsync(day, day, CancellationToken.None);

        var today = share.Days.Single();
        Assert.Equal((1, 1, 1), (today.Asked, today.Accepted, today.Tool));
        Assert.Equal(0.6667, share.AssistantShare);
        Assert.Equal(1, share.RelationshipsCounted);
        Assert.All(
            counters,
            counter =>
                Assert.DoesNotContain(Harness.Relationship.ToString("N"), counter.RelationshipRef)
        );
        Assert.DoesNotContain("Asked for", JsonSerializer.Serialize(share));
    }

    [Fact]
    public async Task ACustomerCanCreateEveryKindOfOwnItemAndTheConversationContextSeesThem()
    {
        var harness = new Harness();
        await harness.CreateAsync(
            "PLACEHOLDER",
            "Something for spring",
            start: new DateOnly(2026, 12, 20)
        );
        var note = await harness.CreateAsync("NOTE", "Ask about banners");
        await harness.CreateAsync(
            "CONTENT",
            "My own post",
            platform: "FACEBOOK",
            component: "SOCIAL_PUBLICATION"
        );
        await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL"));

        var context = await harness.Service.GetContextAsync(
            harness.Caller,
            "GOALS",
            "MONTH",
            note.ItemId,
            CancellationToken.None
        );

        Assert.Equal(1, context.PendingSuggestions);
        Assert.Equal(3, context.CustomerOwned);
        Assert.Equal("Ask about banners", context.Selected!.Title);
        Assert.Equal("GOALS", context.Mode);
        Assert.Equal(1000, context.Chats.Allowed);
        var blocked = await harness.RefusedAsync(() => harness.CreateAsync("SLOT", "Direct slot"));
        var markup = await harness.RefusedAsync(() => harness.CreateAsync("NOTE", "<b>bold</b>"));
        Assert.Equal(AgentOperationCodes.Invalid, blocked.Code);
        Assert.Equal(AgentOperationCodes.Invalid, markup.Code);
    }

    [Fact]
    public async Task OperationsReadinessNamesTheOneNextStepForApprovalsThenSchedulingThenPublishing()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var content = await harness.ProposeOneAsync(Harness.Content("c1"));
        var frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "OPERATIONS",
            CancellationToken.None
        );
        Assert.Equal("OPEN_APPROVALS", frame.Next!.Command);

        await harness.Service.ApproveAsync(
            harness.Caller,
            content.ItemId,
            content.VersionNo,
            null,
            CancellationToken.None
        );
        frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "OPERATIONS",
            CancellationToken.None
        );
        Assert.Equal("OPEN_SCHEDULE", frame.Next!.Command);

        await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        frame = await harness.Service.GetFrameAsync(
            harness.Caller,
            "OPERATIONS",
            CancellationToken.None
        );
        Assert.Equal("OPEN_PUBLISHED", frame.Next!.Command);
    }

    [Fact]
    public async Task TheRelationshipIsNotFoundWhenTheOwnerCannotReadIt()
    {
        var harness = new Harness();
        harness.Relationships.Value = null;

        var failure = await harness.RefusedAsync(() =>
            harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None)
        );

        Assert.Equal(404, failure.Status);
    }

    [Fact]
    public async Task UntilTheBusinessProfileIsCompleteTheAgentAddsNoPlanDraftPostOrCalendarItemButProfileProposalsStillLand()
    {
        var harness = new Harness(profileGate: true);

        var outcome = await harness.ProposeAsync(
            Harness.Event("e1", "FESTIVAL"),
            Harness.Content("c1"),
            Harness.Node("master", "MASTER_THEME", null),
            Harness.Label("l1", "Dental clinic")
        );

        Assert.Equal(1, outcome.Stored);
        Assert.Equal(
            new[] { "e1", "c1", "master" },
            outcome.Refused.Select(refusal => refusal.ProposalKey)
        );
        Assert.All(
            outcome.Refused,
            refusal => Assert.Equal(AgentOperationCodes.GateBlocked, refusal.Code)
        );
        Assert.Empty(
            await harness.Service.ListAsync(harness.Caller, "EVENT", CancellationToken.None)
        );
        Assert.Empty(
            await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        );
        Assert.Empty(
            await harness.Service.ListAsync(harness.Caller, "PLAN_NODE", CancellationToken.None)
        );
        Assert.Single(
            await harness.Service.ListAsync(harness.Caller, "PROFILE_LABEL", CancellationToken.None)
        );
    }

    [Fact]
    public async Task OnceTheBusinessProfileIsCompleteTheAgentProposesAsBefore()
    {
        var harness = new Harness(profileGate: true);
        await harness.ReadyAsync();

        var outcome = await harness.ProposeAsync(
            Harness.Event("e1", "FESTIVAL"),
            Harness.Content("c1")
        );

        Assert.Equal(2, outcome.Stored);
        Assert.Empty(outcome.Refused);
    }

    [Fact]
    public async Task TheCustomersOwnItemsAreNeverHeldBackByTheProfileRule()
    {
        var harness = new Harness(profileGate: true);

        var theme = await harness.CreateAsync("PLAN_NODE", "Mine", level: "MASTER_THEME");
        var festival = await harness.CreateAsync(
            "EVENT",
            "Clinic anniversary",
            layer: "FESTIVAL",
            start: new DateOnly(2026, 12, 12)
        );
        var note = await harness.CreateAsync("NOTE", "Ask about banners");

        Assert.All(
            new[] { theme, festival, note },
            item => Assert.Equal("CUSTOMER_OWNED", item.AuthorState)
        );
    }

    [Fact]
    public async Task OneInAppAlertPerDayTellsTheCustomerToApproveTheProfileAndLinksToIt()
    {
        var harness = new Harness(profileGate: true);

        await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None);
        await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None);
        await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL"));

        var today = Assert.Single(harness.Alerts.Raised);
        Assert.Equal("PROFILE_INCOMPLETE", today.Signal);
        Assert.Equal("2026-12-01", today.Period);
        Assert.Equal("RELATIONSHIP", today.Surface);
        Assert.Equal("INDUCT", today.Subject);
        Assert.Contains("approve your business profile", today.Meaning);

        harness.Clock.Value = Harness.Now.AddDays(1);
        await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None);

        Assert.Equal(
            new[] { "2026-12-01", "2026-12-02" },
            harness.Alerts.Raised.Select(alert => alert.Period)
        );
    }

    [Fact]
    public async Task NoProfileAlertIsRaisedOnceTheProfileIsComplete()
    {
        var harness = new Harness(profileGate: true);
        await harness.ReadyAsync();

        await harness.Service.GetFrameAsync(harness.Caller, null, CancellationToken.None);
        await harness.ProposeAsync(Harness.Event("e1", "FESTIVAL"));

        Assert.DoesNotContain("PROFILE_INCOMPLETE", harness.Alerts.Signals);
    }

    private sealed record ExecuteCall(
        Guid TenantId,
        Guid RelationshipId,
        Guid ArtifactId,
        string Digest,
        string Status,
        Guid ApprovalEvidenceId,
        Guid ScopeEvidenceId,
        int WindowHours,
        long DecisionSpaceVersion
    );

    private sealed record RecordedAction(string ActionType, string Json, int DecisionSpaceVersion);

    private sealed class EngineProbe(List<string> log) : IRelationshipConstitutionalGateway
    {
        public Exception? ExecuteFailure { get; set; }
        public Exception? RecordFailure { get; set; }
        public List<ExecuteCall> Executed { get; } = [];
        public List<RecordedAction> Recorded { get; } = [];

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) =>
            AuthorizeAndRecordAsync(
                tenantId,
                relationshipId,
                professionalType,
                actionType,
                correlationId,
                actionParameters,
                1,
                cancellationToken
            );

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            int decisionSpaceVersion,
            CancellationToken cancellationToken
        )
        {
            if (
                actionType
                is not (
                    PublishGuardActions.GrantPublishAuthority
                    or PublishGuardActions.RevokePublishAuthority
                )
            )
                return Task.FromResult(Guid.NewGuid());
            if (RecordFailure is not null)
                return Task.FromException<Guid>(RecordFailure);
            Recorded.Add(
                new RecordedAction(
                    actionType,
                    JsonSerializer.Serialize(actionParameters),
                    decisionSpaceVersion
                )
            );
            return Task.FromResult(Guid.NewGuid());
        }

        public Task<Guid> ValidateExecuteStepAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid artifactId,
            string artifactDigest,
            string artifactStatus,
            Guid approvalEvidenceId,
            Guid scopeEvidenceId,
            int approvalWindowHours,
            long decisionSpaceVersion,
            CancellationToken cancellationToken
        )
        {
            log.Add("ce");
            Executed.Add(
                new ExecuteCall(
                    tenantId,
                    relationshipId,
                    artifactId,
                    artifactDigest,
                    artifactStatus,
                    approvalEvidenceId,
                    scopeEvidenceId,
                    approvalWindowHours,
                    decisionSpaceVersion
                )
            );
            return ExecuteFailure is null
                ? Task.FromResult(artifactId)
                : Task.FromException<Guid>(ExecuteFailure);
        }
    }

    private sealed class FakeVersions(List<string> log) : IDecisionSpaceVersions
    {
        public long? Value { get; set; } = 7;

        public long? Current(Guid tenantId, Guid relationshipId)
        {
            log.Add("version");
            return Value;
        }
    }

    private sealed class FakeLinks(List<string> log) : IApprovedArtifactLinks
    {
        public ApprovedArtifactLink? Link { get; set; }
        public bool Fails { get; set; }
        public List<(Guid ItemId, int ApprovedVersionNo)> Asked { get; } = [];

        public Task<ApprovedArtifactLink?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            CancellationToken ct
        )
        {
            log.Add("link");
            Asked.Add((itemId, approvedVersionNo));
            return Fails
                ? throw new InvalidOperationException("the link store is down")
                : Task.FromResult(Link);
        }
    }

    private sealed class FakeWindows : IApprovalWindows
    {
        public int? Hours { get; set; } = 24;

        public int? HoursFor(string artifactType) => Hours;
    }

    /// <summary>The real guard over a real in-memory approval ledger; only the engine, the link port and the window port are faked.</summary>
    private sealed class GuardRig
    {
        public List<string> Log { get; } = [];
        public EngineProbe Engine { get; }
        public FakeVersions Versions { get; }
        public FakeLinks Links { get; }
        public FakeWindows Windows { get; } = new();
        public RealWorkArtifactService Artifacts { get; }
        public RealWorkDecisionService Decisions { get; }
        public PublishEvidenceGuard Guard { get; }
        public ArtifactView Artifact { get; private set; } = null!;
        public DecisionView? Approval { get; private set; }
        public DecisionView? Scope { get; private set; }

        public GuardRig(bool enabled = true)
        {
            var ledger = new InMemoryRealWorkLedger();
            Engine = new EngineProbe(Log);
            Versions = new FakeVersions(Log);
            Links = new FakeLinks(Log);
            Artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
            Decisions = new RealWorkDecisionService(
                ledger,
                Artifacts,
                Engine,
                TimeProvider.System,
                Versions
            );
            Guard = new PublishEvidenceGuard(
                Links,
                Windows,
                Decisions,
                Engine,
                Versions,
                new PublishGuardOptions(enabled)
            );
        }

        /// <param name="approve">Records the owner's approval decision; false locks the artifact without one.</param>
        /// <param name="confirm">Records the scope confirmation.</param>
        public async Task PrepareAsync(bool approve = true, bool confirm = true)
        {
            Artifact = Artifacts.Propose(
                Harness.Tenant,
                Harness.Relationship,
                new ArtifactProposal(
                    "CONTENT",
                    JsonSerializer.SerializeToElement(new { text = "Spring offer" }),
                    "A post for the spring offer."
                )
            );
            if (approve)
                Approval = await Decisions.ApproveAsync(
                    Harness.Tenant,
                    Harness.Relationship,
                    Guid.NewGuid(),
                    "agent",
                    Artifact.ArtifactId,
                    Artifact.Digest,
                    Guid.NewGuid(),
                    7,
                    CancellationToken.None
                );
            else
                Artifacts.Lock(
                    Harness.Tenant,
                    Harness.Relationship,
                    Artifact.ArtifactId,
                    Artifact.Digest,
                    Guid.NewGuid()
                );
            if (confirm)
                Scope = await Decisions.ConfirmScopeAsync(
                    Harness.Tenant,
                    Harness.Relationship,
                    Guid.NewGuid(),
                    "agent",
                    Artifact.ArtifactId,
                    Artifact.Digest,
                    Guid.NewGuid(),
                    7,
                    CancellationToken.None
                );
            Links.Link = new ApprovedArtifactLink(
                Artifact.ArtifactId,
                Artifact.Digest,
                Artifact.ArtifactType
            );
        }
    }

    private static async Task<(Harness Harness, ItemView Content, ItemView Slot)> ScheduledAsync(
        IPublishEvidenceGuard? guard,
        bool authority = true
    )
    {
        var harness = new Harness(guard: guard);
        await harness.ReadyAsync();
        if (authority)
            await harness.Service.SetPublishAuthorityAsync(
                harness.Caller,
                true,
                CancellationToken.None
            );
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            new DateOnly(2026, 12, 5),
            null,
            CancellationToken.None
        );
        return (harness, content, slot);
    }

    [Theory]
    [InlineData("ok", true)]
    [InlineData("no-link", false)]
    [InlineData("link-store-down", false)]
    [InlineData("approval-missing", false)]
    [InlineData("scope-missing", false)]
    [InlineData("scope-stale", false)]
    [InlineData("digest-mismatch", false)]
    [InlineData("ce-deny", false)]
    [InlineData("ce-unavailable", false)]
    [InlineData("no-window", false)]
    public async Task PublishIsRefusedBeforeTheProviderCallUnlessBothEvidenceRecordsVerify(
        string scenario,
        bool published
    )
    {
        var rig = new GuardRig();
        await rig.PrepareAsync(
            approve: scenario != "approval-missing",
            confirm: scenario is not ("approval-missing" or "scope-missing")
        );
        switch (scenario)
        {
            case "no-link":
                rig.Links.Link = null;
                break;
            case "link-store-down":
                rig.Links.Fails = true;
                break;
            case "scope-stale":
                rig.Versions.Value = 8;
                break;
            case "digest-mismatch":
                rig.Links.Link = rig.Links.Link! with { ArtifactDigest = new string('0', 64) };
                break;
            case "ce-deny":
                rig.Engine.ExecuteFailure = new ConstitutionalActionDeniedException(
                    "ARTIFACT_BINDING_MISMATCH"
                );
                break;
            case "ce-unavailable":
                rig.Engine.ExecuteFailure = new HttpRequestException("the engine is down");
                break;
            case "no-window":
                rig.Windows.Hours = null;
                break;
        }
        var (harness, content, slot) = await ScheduledAsync(rig.Guard);
        rig.Log.Clear();

        if (published)
        {
            var result = await harness.Service.PublishAsync(
                harness.Caller,
                slot.ItemId,
                CancellationToken.None
            );

            Assert.Equal("PUBLISHED", result.State);
            Assert.Single(harness.Connections.Messages);
            Assert.Equal(new[] { "link", "version", "ce" }, rig.Log.Distinct());
            var asked = rig.Links.Asked.Single();
            Assert.Equal(content.ItemId, asked.ItemId);
            Assert.Equal(content.ApprovedVersionNo, asked.ApprovedVersionNo);
            var call = Assert.Single(rig.Engine.Executed);
            Assert.Equal(rig.Artifact.ArtifactId, call.ArtifactId);
            Assert.Equal(rig.Artifact.Digest, call.Digest);
            Assert.Equal("LOCKED", call.Status);
            Assert.Equal(rig.Approval!.EvidenceId, call.ApprovalEvidenceId);
            Assert.Equal(rig.Scope!.EvidenceId, call.ScopeEvidenceId);
            Assert.Equal(24, call.WindowHours);
            Assert.Equal(7, call.DecisionSpaceVersion);
            return;
        }

        var refused = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );

        Assert.Equal(PublishGuardCodes.EvidenceRefused, refused.Code);
        Assert.Empty(harness.Connections.Messages);
        var stored = (
            await harness.Service.ListAsync(harness.Caller, "SLOT", CancellationToken.None)
        ).Single();
        Assert.Equal("SCHEDULED", stored.State);
        Assert.Equal(scenario is "ce-deny" or "ce-unavailable", rig.Engine.Executed.Count == 1);
    }

    [Fact]
    public async Task TheGuardOnlyRunsAfterTheExistingPublishGuards()
    {
        var rig = new GuardRig();
        await rig.PrepareAsync();
        var (harness, _, slot) = await ScheduledAsync(rig.Guard, authority: false);
        rig.Log.Clear();

        var refused = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );

        Assert.Equal(AgentOperationCodes.PublishAuthorityMissing, refused.Code);
        Assert.Empty(rig.Log);
        Assert.Empty(harness.Connections.Messages);
    }

    [Fact]
    public async Task PublishAuthorityChangesAreRecordedAsEvidenceAndFailClosed()
    {
        var rig = new GuardRig();
        var (harness, _, slot) = await ScheduledAsync(rig.Guard, authority: false);
        async Task<bool> GrantedAsync() =>
            (
                await harness.Store.GetStateAsync(
                    Harness.Tenant,
                    Harness.Relationship,
                    Harness.Now,
                    CancellationToken.None
                )
            ).PublishAuthority;

        await harness.Service.SetPublishAuthorityAsync(
            harness.Caller,
            true,
            CancellationToken.None
        );

        var grant = Assert.Single(rig.Engine.Recorded);
        Assert.Equal(PublishGuardActions.GrantPublishAuthority, grant.ActionType);
        Assert.Equal(7, grant.DecisionSpaceVersion);
        var parameters = JsonNode.Parse(grant.Json)!;
        Assert.Equal(harness.Caller.ParticipantId, parameters["actorId"]!.GetValue<Guid>());
        Assert.True(parameters["granted"]!.GetValue<bool>());
        Assert.True(await GrantedAsync());

        foreach (
            var failure in new Exception[]
            {
                new ConstitutionalActionDeniedException("denied"),
                new HttpRequestException("the engine is down"),
            }
        )
        {
            rig.Engine.RecordFailure = failure;
            var refused = await harness.RefusedAsync(() =>
                harness.Service.SetPublishAuthorityAsync(
                    harness.Caller,
                    false,
                    CancellationToken.None
                )
            );
            Assert.Equal(PublishGuardCodes.AuthorityEvidenceRefused, refused.Code);
            Assert.True(await GrantedAsync());
        }

        rig.Engine.RecordFailure = null;
        await harness.Service.SetPublishAuthorityAsync(
            harness.Caller,
            false,
            CancellationToken.None
        );

        Assert.Equal(
            PublishGuardActions.RevokePublishAuthority,
            rig.Engine.Recorded[^1].ActionType
        );
        Assert.False(await GrantedAsync());
        var pending = await harness.RefusedAsync(() =>
            harness.Service.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );
        Assert.Equal(AgentOperationCodes.PublishAuthorityMissing, pending.Code);
        Assert.Empty(harness.Connections.Messages);
    }

    [Theory]
    [InlineData("engine-denies-the-fabricated-evidence", true)]
    [InlineData("engine-allows-it", false)]
    [InlineData("engine-denies-for-another-reason", false)]
    [InlineData("engine-unreachable", false)]
    [InlineData("guard-off", false)]
    [InlineData("no-guard", false)]
    public async Task TheSandboxLimitCannotBeLiftedUntilTheEngineVerifiesEvidence(
        string scenario,
        bool lifted
    )
    {
        var rig = new GuardRig(enabled: scenario != "guard-off");
        switch (scenario)
        {
            case "engine-denies-the-fabricated-evidence":
                rig.Engine.ExecuteFailure = new ConstitutionalActionDeniedException(
                    "EVIDENCE_NOT_FOUND"
                );
                break;
            case "engine-denies-for-another-reason":
                rig.Engine.ExecuteFailure = new ConstitutionalActionDeniedException(
                    "ARTIFACT_BINDING_MISMATCH"
                );
                break;
            case "engine-unreachable":
                rig.Engine.ExecuteFailure = new HttpRequestException("the engine is down");
                break;
        }
        var harness = new Harness(guard: scenario == "no-guard" ? null : rig.Guard);
        var lift = AgentOperationSettings.Default with { PublishSandboxOnly = false };

        if (lifted)
        {
            Assert.False(
                (
                    await harness.Service.SaveSettingsAsync("founder", lift, default)
                ).PublishSandboxOnly
            );
            Assert.False((await harness.Service.GetSettingsAsync(default)).PublishSandboxOnly);
        }
        else
        {
            var refused = await harness.RefusedAsync(() =>
                harness.Service.SaveSettingsAsync("founder", lift, CancellationToken.None)
            );
            Assert.Equal(PublishGuardCodes.EvidenceVerificationRequired, refused.Code);
            Assert.Equal("CE_EVIDENCE_VERIFICATION_REQUIRED", refused.Code);
            Assert.True((await harness.Service.GetSettingsAsync(default)).PublishSandboxOnly);
        }

        if (scenario is "guard-off" or "no-guard")
            Assert.Empty(rig.Engine.Executed);
        else
        {
            var canary = Assert.Single(rig.Engine.Executed);
            Assert.NotEqual(canary.ApprovalEvidenceId, canary.ScopeEvidenceId);
            Assert.NotEqual(Guid.Empty, canary.ApprovalEvidenceId);
            Assert.Matches("^[0-9a-f]{64}$", canary.Digest);
        }
        Assert.Empty(rig.Engine.Recorded);

        var kept = await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default,
            CancellationToken.None
        );
        Assert.True(kept.PublishSandboxOnly);
    }
}
