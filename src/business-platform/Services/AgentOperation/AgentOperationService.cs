// Implements: work-contracts/WC-174-agent-operation-modes-calendar-and-dma-journey.md WC174-R002, R005, R006, R007, R013, R014, R015, R017, R018, R020, R021, R030, R031, R032, R036
// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R015
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R015
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R028, WC213-R030, WC213-R031, WC213-R046, WC213-R067
// Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R029, WC215-R030, WC215-R042, WC215-R044, WC215-R045
// Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R024, WC215-R025, WC215-R026, WC215-R027, WC215-R028, WC215-R031, WC215-R032, WC215-R034, WC215-R036, WC215-R038
// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R046, WC216-R047, WC216-R049 (the slot proposal, publish-due and the decider role check)
// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R002, WC217-R007, WC217-R009, WC217-R014, WC217-R015 (the Instagram post goes through the publish pipeline; the Facebook text path is unchanged)
// Constitutional basis: C-001, C-005, C-023, C-059, C-061, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

public sealed record ItemView(
    Guid ItemId,
    string Kind,
    string? Layer,
    string? LevelId,
    Guid? ParentId,
    string Title,
    string? Body,
    DateOnly? StartDate,
    DateOnly? EndDate,
    string State,
    string AuthorState,
    int VersionNo,
    int ApprovedVersionNo,
    bool IsApproved,
    bool IsSuggestion,
    string Origin,
    string? SourceRef,
    string? Reason,
    double? Confidence,
    string? PlatformId,
    string? ComponentId,
    JsonElement Payload,
    DateTimeOffset UpdatedAt,
    string UpdatedChannel = OperationPlanRules.WebChannel,
    ApprovalSteps? Steps = null
);

public sealed record NextStep(
    string ModeId,
    string TextKey,
    string Text,
    string PrimaryLabel,
    string Command,
    string? Target
);

public sealed record ModeReadiness(
    string ModeId,
    string State,
    int Done,
    int Total,
    string Line,
    NextStep? Next
);

public sealed record ModeView(ExperienceMode Mode, ModeReadiness Readiness);

public sealed record LayerView(
    string LayerId,
    string LabelKey,
    string Label,
    bool Sensitive,
    bool On,
    bool Custom
);

public sealed record PlatformView(
    string PlatformId,
    string LabelKey,
    string Label,
    string Connector,
    string Presence,
    bool CanConnect,
    Guid? ConnectionId,
    string? AccountName,
    string Note
);

public sealed record ChatAllowanceView(int Allowed, int Used, int Remaining, bool Reached);

public sealed record LimitView(
    string ComponentId,
    string Label,
    int? Remaining,
    int Committed,
    bool Known
);

public sealed record GoalSkillView(string SkillId, string State, ItemView? Goal);

/// <summary>One entry of the shared profile field list, as the screens read it.</summary>
public sealed record ProfileFieldView(
    string FieldId,
    string Label,
    string Group,
    bool Required,
    bool Sensitive,
    string? AgentRef,
    string Why = "",
    string Example = ""
);

public sealed record OperationFrame(
    string SchemaVersion,
    bool ModesDeclared,
    IReadOnlyList<ModeView> Modes,
    IReadOnlyList<LayerView> Layers,
    IReadOnlyList<ExperiencePlanLevel> PlanLevels,
    IReadOnlyList<PlatformView> Platforms,
    IReadOnlyList<string> Views,
    string? LastMode,
    string? LastSurface,
    bool TourSeen,
    NextStep? Next,
    ChatAllowanceView Chats,
    bool PublishAuthority,
    bool Stopped,
    DateTimeOffset GeneratedAt,
    IReadOnlyList<GoalSkillView> GoalSkills,
    IReadOnlyList<string> ApprovalModes,
    IReadOnlyList<ProfileFieldView> ProfileFields,
    SavedMaturity? Maturity = null
);

public sealed record CalendarView(
    string SchemaVersion,
    DateOnly From,
    DateOnly To,
    IReadOnlyList<ItemView> Entries,
    IReadOnlyList<LayerView> Layers,
    IReadOnlyList<LimitView> Limits,
    string EvidenceState,
    DateTimeOffset? SourceFreshness
);

public sealed record PlanTreeView(
    string SchemaVersion,
    IReadOnlyList<ExperiencePlanLevel> Levels,
    IReadOnlyList<ItemView> Nodes
);

public sealed record OperationContext(
    string SchemaVersion,
    string? Mode,
    string? View,
    ItemView? Selected,
    NextStep? Gap,
    ChatAllowanceView Chats,
    IReadOnlyList<LimitView> Limits,
    int PendingSuggestions,
    int CustomerOwned
);

public sealed record CreateItemRequest(
    string Kind,
    string? Layer,
    string? LevelId,
    Guid? ParentId,
    string Title,
    string? Body,
    DateOnly? StartDate,
    DateOnly? EndDate,
    string? PlatformId,
    string? ComponentId,
    string? Route,
    string? FieldId = null
);

public sealed record EditItemRequest(
    string? Title,
    string? Body,
    DateOnly? StartDate,
    DateOnly? EndDate,
    int ExpectedVersion
);

public sealed record GoalRequest(
    string Baseline,
    string Target,
    string EvidenceSource,
    string Cadence,
    string AuthorityState
);

public sealed record ShareDay(
    DateOnly Day,
    int Asked,
    int Accepted,
    int Tool,
    double? AssistantShare
);

public sealed record ShareView(
    string SchemaVersion,
    IReadOnlyList<ShareDay> Days,
    int RelationshipsCounted,
    double? AssistantShare
);

public sealed record AttentionRow(
    string RelationshipRef,
    string Metric,
    int Total,
    DateOnly LastDay
);

public sealed class AgentOperationService(
    IAgentOperationStore store,
    IOperationRelationshipSource relationships,
    IOperationPackageLimits limits,
    ICustomerConnectionInterface connections,
    IOperationAlertSink alerts,
    TimeProvider clock,
    bool requireProfileFirst = true,
    IOperationConversationNotice? notices = null,
    IProposalGovernance? governance = null,
    IPublishEvidenceGuard? guard = null,
    ApprovalArtifactService? approvals = null,
    SchedulerOptions? scheduler = null,
    IPublicationService? publication = null,
    ICurrentProposalSchemas? schemas = null
)
{
    public const string SchemaVersion = "1.0";

    /// <summary>What an agent may not add to the customer's calendar or plan until the business profile is complete (WC195-R015).</summary>
    private static readonly IReadOnlySet<string> ProfileGatedKinds = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        OperationVocabulary.Kinds.PlanNode,
        OperationVocabulary.Kinds.Content,
        OperationVocabulary.Kinds.Slot,
        OperationVocabulary.Kinds.Event,
        OperationVocabulary.Kinds.Placeholder,
        OperationVocabulary.Kinds.Goal,
        OperationVocabulary.Kinds.Digest,
    };

    private static readonly JsonElement EmptyPayload = JsonDocument.Parse("{}").RootElement.Clone();
    private static readonly IReadOnlySet<string> Cadences = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        "DAILY",
        "WEEKLY",
        "MONTHLY",
        "TWO_MONTHLY",
        "QUARTERLY",
    };

    private DateTimeOffset Now => clock.GetUtcNow();
    private DateOnly Today => DateOnly.FromDateTime(clock.GetUtcNow().UtcDateTime);

    public static Guid Derive(Guid relationshipId, string purpose, string key)
    {
        var hash = SHA256.HashData(Encoding.UTF8.GetBytes($"{relationshipId:N}|{purpose}|{key}"));
        return new Guid(hash.AsSpan(0, 16));
    }

    public static ItemView View(OperationItem item) =>
        new(
            item.ItemId,
            item.Kind,
            item.Layer,
            item.LevelId,
            item.ParentId,
            item.Title,
            item.Body,
            item.StartDate,
            item.EndDate,
            item.State,
            item.AuthorState,
            item.VersionNo,
            item.ApprovedVersionNo,
            item.IsApproved,
            IsSuggestion(item),
            item.Origin,
            item.SourceRef,
            item.Reason,
            item.Confidence,
            item.PlatformId,
            item.ComponentId,
            item.Payload,
            item.UpdatedAt,
            OperationPlanRules.ChannelOf(item.UpdatedBy)
        );

    /// <summary>A suggestion is an agent's proposal the customer has not accepted; it is shown and never applied (MD8).</summary>
    public static bool IsSuggestion(OperationItem item) =>
        item.Origin == OperationVocabulary.Origins.Agent
        && item.AuthorState == OperationVocabulary.AuthorStates.AgentSuggested
        && item.State
            is OperationVocabulary.States.Suggested
                or OperationVocabulary.States.Proposed
                or OperationVocabulary.States.Inferred;

    // ───────────────────────── reads ─────────────────────────

    /// <summary>
    /// A proposal prepared under a payload schema the professional no longer declares cannot be approved, scheduled or published as it is: it must be prepared again (a new
    /// proposal restamps it and goes through approval again). Held pending work is not changed. An item with no pin, or a professional that declares no schema for the kind,
    /// is not checked: unknown is never read as a change.
    /// </summary>
    private void RefuseChangedPin(OperationItem item)
    {
        if (schemas is null || ProposalPin.Read(item.Payload) is not { } pin)
            return;
        if (schemas.DigestsFor(item.Kind) is { } current && !current.Contains(pin.SchemaDigest))
            throw new AgentOperationException(
                409,
                AgentOperationCodes.PinChanged,
                "This was prepared under an earlier version of the professional's format, so it needs to be prepared again before it can be approved, scheduled or published."
            );
    }

    /// <summary>A paused relationship produces, schedules and publishes nothing new until it resumes (CT-E02); the owner can still decide and read.</summary>
    private static void RefuseWhilePaused(OperationRelationship relationship)
    {
        if (relationship.Paused)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Paused,
                "This relationship is paused, so nothing new is produced, scheduled or published until it resumes."
            );
    }

    private async Task<(
        OperationRelationship Relationship,
        ExperienceDeclaration Declaration
    )> LoadAsync(OperationCaller caller, CancellationToken ct)
    {
        var relationship =
            await relationships.GetAsync(caller, ct)
            ?? throw new AgentOperationException(
                404,
                AgentOperationCodes.NotFound,
                "The relationship was not found."
            );
        return (relationship, relationship.Declaration ?? EmptyDeclaration);
    }

    private static readonly ExperienceDeclaration EmptyDeclaration = new(
        "0",
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        new Dictionary<string, IReadOnlyList<string>>()
    );

    private async Task<IReadOnlyList<ConnectionFacts>> ConnectionsAsync(
        Guid tenantId,
        CancellationToken ct
    )
    {
        try
        {
            return await connections.ListAsync(tenantId, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return [];
        }
    }

    public async Task<OperationFrame> GetFrameAsync(
        OperationCaller caller,
        string? mode,
        CancellationToken ct
    )
    {
        var (relationship, declaration) = await LoadAsync(caller, ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        var settings = await store.GetSettingsAsync(ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var platforms = BuildPlatforms(
            declaration,
            items,
            await ConnectionsAsync(caller.TenantId, ct),
            settings
        );
        var readiness = OperationVocabulary
            .ModeIds.Select(id => ReadinessOf(id, declaration, items, platforms))
            .ToArray();
        if (
            requireProfileFirst
            && !relationship.Stopped
            && HasInduct(declaration)
            && readiness.First(value => value.ModeId == "INDUCT").State != "READY"
        )
            await RaiseProfileIncompleteAsync(caller, ct);
        var modes = declaration
            .Modes.Select(item => new ModeView(
                item,
                readiness.First(value => value.ModeId == item.ModeId)
            ))
            .ToArray();
        var focus =
            mode is not null && OperationVocabulary.ModeIds.Contains(mode)
                ? readiness.First(value => value.ModeId == mode)
                : readiness.FirstOrDefault(value => value.State != "READY") ?? readiness[^1];
        return new OperationFrame(
            SchemaVersion,
            declaration.Modes.Count > 0,
            modes,
            BuildLayers(declaration, state),
            declaration.PlanLevels,
            platforms,
            declaration.Views,
            state.LastMode,
            state.LastSurface,
            state.TourSeen,
            focus.Next,
            ChatsOf(settings, relationship, state),
            state.PublishAuthority,
            relationship.Stopped,
            Now,
            declaration
                .Cadence.Select(cadence => cadence.SkillId)
                .Distinct()
                .Select(skill =>
                {
                    var goal = items.FirstOrDefault(item =>
                        item.Kind == OperationVocabulary.Kinds.Goal && GoalSkill(item) == skill
                    );
                    return new GoalSkillView(
                        skill,
                        goal?.State ?? "NOT_SET",
                        goal is null ? null : View(goal)
                    );
                })
                .ToArray(),
            declaration.ApprovalModes.Select(mode => mode.Mode).ToArray(),
            ProfileFieldCatalog
                .Fields.Select(field => new ProfileFieldView(
                    field.FieldId,
                    field.Label,
                    field.Group,
                    field.Required,
                    field.Sensitive,
                    field.AgentRef,
                    ProfileFieldGuidance.Of(field.FieldId)?.Why ?? "",
                    ProfileFieldGuidance.Of(field.FieldId)?.Example ?? ""
                ))
                .ToArray(),
            state.Maturity
        );
    }

    private static bool HasInduct(ExperienceDeclaration declaration) =>
        declaration.Modes.Any(mode => mode.ModeId == "INDUCT");

    /// <summary>One in-app alert per relationship per UTC day while the business profile is incomplete (WC195-R015). The policy folds repeats by its dedup key.</summary>
    private async Task RaiseProfileIncompleteAsync(OperationCaller caller, CancellationToken ct) =>
        await alerts.RaiseAsync(
            caller.TenantId,
            caller.RelationshipId,
            "PROFILE_INCOMPLETE",
            "INFO",
            $"{Today:yyyy-MM-dd}",
            "I need to know your business before I can plan. Please approve your business profile.",
            ct,
            "RELATIONSHIP",
            "INDUCT"
        );

    public const string PlanAwaitingApprovalSignal = "PLAN_AWAITING_APPROVAL";

    /// <summary>One plain message per UTC day in the shared conversation while proposals are refused for the profile (WC196-R006).</summary>
    private async Task PostProfileNoticeAsync(OperationCaller caller, CancellationToken ct)
    {
        if (notices is null)
            return;
        await notices.PostOnceAsync(
            caller.TenantId,
            caller.RelationshipId,
            "I am waiting for your business profile before I can plan. Please confirm it in the workbench, or send STATUS here to see what is missing.",
            $"profile-gate:{Today:yyyy-MM-dd}",
            ct
        );
    }

    /// <summary>The one bounded reading of the plan that both channels and the agent share (WC196-R001, R002).</summary>
    public async Task<OperationPlanSnapshot> GetPlanSnapshotAsync(
        OperationCaller caller,
        CancellationToken ct
    )
    {
        var (relationship, declaration) = await LoadAsync(caller, ct);
        if (declaration.Modes.Count == 0)
            return OperationPlanSnapshot.Unavailable;
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var profileReady = true;
        if (requireProfileFirst && HasInduct(declaration))
        {
            var platforms = BuildPlatforms(
                declaration,
                items,
                await ConnectionsAsync(caller.TenantId, ct),
                await store.GetSettingsAsync(ct)
            );
            profileReady = ReadinessOf("INDUCT", declaration, items, platforms).State == "READY";
        }
        return OperationPlanRules.Build(items, profileReady, relationship.Stopped);
    }

    /// <summary>The plan item a channel number names, or null. A number never moves, so it never names another item (WC196-R008).</summary>
    public async Task<PlanSnapshotItem?> FindPlanItemAsync(
        OperationCaller caller,
        int number,
        CancellationToken ct
    )
    {
        await LoadAsync(caller, ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var numbers = OperationPlanRules.Number(items);
        var item = items.FirstOrDefault(value =>
            numbers.TryGetValue(value.ItemId, out var position) && position == number
        );
        return item is null
            ? null
            : new PlanSnapshotItem(
                number,
                item.ItemId,
                item.Kind,
                OperationPlanRules.Clip(item.Title, OperationPlanRules.TitleLimit),
                OperationPlanRules.Clip(item.Body, OperationPlanRules.HeadLimit),
                item.VersionNo,
                item.State,
                OperationPlanRules.IsWaiting(item),
                OperationPlanRules.ChannelOf(item.UpdatedBy)
            );
    }

    private static ChatAllowanceView ChatsOf(
        AgentOperationSettings settings,
        OperationRelationship relationship,
        RelationshipOperationState state
    )
    {
        var allowed = settings.AllowanceFor(relationship.ProfessionalType);
        var remaining = Math.Max(0, allowed - state.ChatsUsed);
        return new ChatAllowanceView(allowed, state.ChatsUsed, remaining, remaining == 0);
    }

    private static IReadOnlyList<LayerView> BuildLayers(
        ExperienceDeclaration declaration,
        RelationshipOperationState state
    )
    {
        var layers = declaration
            .EventLayers.Select(layer => new LayerView(
                layer.LayerId,
                layer.LabelKey,
                layer.Label,
                layer.Sensitive,
                state.Layers.TryGetValue(layer.LayerId, out var on)
                    ? on
                    : layer.DefaultOn && !layer.Sensitive,
                false
            ))
            .ToList();
        layers.AddRange(
            state.CustomLayers.Select(layer => new LayerView(
                layer.LayerId,
                "LAYER_CUSTOM",
                layer.Label,
                false,
                !state.Layers.TryGetValue(layer.LayerId, out var on) || on,
                true
            ))
        );
        return layers;
    }

    private static bool LayerOn(
        ExperienceDeclaration declaration,
        RelationshipOperationState state,
        string layerId
    ) =>
        BuildLayers(declaration, state).FirstOrDefault(layer => layer.LayerId == layerId)?.On
        == true;

    private static bool LayerKnown(
        ExperienceDeclaration declaration,
        RelationshipOperationState state,
        string layerId
    ) => BuildLayers(declaration, state).Any(layer => layer.LayerId == layerId);

    private static IReadOnlyList<PlatformView> BuildPlatforms(
        ExperienceDeclaration declaration,
        IReadOnlyList<OperationItem> items,
        IReadOnlyList<ConnectionFacts> facts,
        AgentOperationSettings settings
    ) =>
        declaration
            .Platforms.Select(platform =>
            {
                var answer = items.FirstOrDefault(item =>
                    item.Kind == OperationVocabulary.Kinds.Presence
                    && item.PlatformId == platform.PlatformId
                );
                var connection =
                    platform.Connector == "NONE"
                        ? null
                        : facts.FirstOrDefault(fact => fact.Connector == platform.Connector);
                var connectable =
                    platform.Connector == "META_FACEBOOK"
                    || (platform.Connector == "META_INSTAGRAM" && settings.InstagramConnectEnabled);
                string presence;
                if (connection is not null)
                    presence =
                        connection.Status == "CONNECTED"
                            ? OperationVocabulary.Presence.ConnectedTested
                            : OperationVocabulary.Presence.NeedsRepair;
                else if (answer is null)
                    presence = OperationVocabulary.Presence.Unanswered;
                else if (
                    answer.State
                    is OperationVocabulary.Presence.NotPresent
                        or OperationVocabulary.Presence.PublicOnly
                )
                    presence = answer.State;
                else
                    presence = connectable
                        ? OperationVocabulary.Presence.Present
                        : OperationVocabulary.Presence.NotYetConnectable;
                var note = presence switch
                {
                    OperationVocabulary.Presence.NotYetConnectable =>
                        "WAOOAW cannot connect to this one yet. Public information is read instead.",
                    OperationVocabulary.Presence.NeedsRepair =>
                        "The connection needs to be renewed.",
                    OperationVocabulary.Presence.ConnectedTested => "Connected and tested.",
                    OperationVocabulary.Presence.Present when connectable =>
                        "You can connect it, and WAOOAW will test it.",
                    OperationVocabulary.Presence.Unanswered => "Is your business on this platform?",
                    _ => string.Empty,
                };
                return new PlatformView(
                    platform.PlatformId,
                    platform.LabelKey,
                    platform.Label,
                    platform.Connector,
                    presence,
                    connectable
                        && (
                            presence
                            is OperationVocabulary.Presence.Present
                                or OperationVocabulary.Presence.NeedsRepair
                                or OperationVocabulary.Presence.PublicOnly
                        ),
                    connection?.ConnectionId,
                    connection?.AccountName,
                    note
                );
            })
            .ToArray();

    private static ModeReadiness ReadinessOf(
        string modeId,
        ExperienceDeclaration declaration,
        IReadOnlyList<OperationItem> items,
        IReadOnlyList<PlatformView> platforms
    )
    {
        var visible = items
            .Where(item => item.State != OperationVocabulary.States.Hidden)
            .ToArray();
        switch (modeId)
        {
            case "INDUCT":
            {
                var labels = visible
                    .Where(item => item.Kind == OperationVocabulary.Kinds.ProfileLabel)
                    .ToArray();
                var confirmed = labels.Count(item =>
                    item.State == OperationVocabulary.States.Confirmed
                );
                var answered = platforms.Count(platform =>
                    platform.Presence != OperationVocabulary.Presence.Unanswered
                );
                // The one shared list decides what the profile still needs: every required field has a line, then every line is confirmed.
                var requiredFields = ProfileFieldCatalog
                    .Fields.Where(field => field.Required)
                    .ToArray();
                var requiredConfirmed = requiredFields.Count(field =>
                    labels.Any(item =>
                        item.State == OperationVocabulary.States.Confirmed
                        && ProfileFieldCatalog.FieldOf(item.Payload)?.FieldId == field.FieldId
                    )
                );
                var total = requiredFields.Length + platforms.Count;
                var done = requiredConfirmed + answered;
                var line = $"{done} of {total} items confirmed";
                if (labels.Length == 0)
                    return new ModeReadiness(
                        modeId,
                        "NOT_STARTED",
                        done,
                        total,
                        total == 0 ? "Nothing to confirm yet" : line,
                        Step(
                            modeId,
                            "OP_NEXT_START_CONVERSATION",
                            "Tell me about your business.",
                            "Start",
                            "OPEN_CONVERSATION",
                            null
                        )
                    );
                if (confirmed < labels.Length)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        done,
                        total,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_CONFIRM_PROFILE",
                            "Confirm what I understood about your business.",
                            "Confirm profile",
                            "CONFIRM_LABELS",
                            null
                        )
                    );
                var unanswered = platforms.FirstOrDefault(platform =>
                    platform.Presence == OperationVocabulary.Presence.Unanswered
                );
                var missingField = requiredFields.FirstOrDefault(field =>
                    !labels.Any(item =>
                        ProfileFieldCatalog.FieldOf(item.Payload)?.FieldId == field.FieldId
                    )
                );
                if (missingField is not null)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        done,
                        total,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_ANSWER_FIELD",
                            $"Tell me about your {missingField.Label.ToLowerInvariant()}.",
                            "Answer",
                            "OPEN_CONVERSATION",
                            missingField.FieldId
                        )
                    );
                if (unanswered is not null)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        done,
                        total,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_ANSWER_PLATFORM",
                            $"Tell me whether you are on {unanswered.Label}.",
                            "Answer",
                            "ANSWER_PLATFORM",
                            unanswered.PlatformId
                        )
                    );
                return new ModeReadiness(modeId, "READY", done, total, line, null);
            }
            case "GOALS":
            {
                var skills = declaration
                    .Cadence.Select(cadence => cadence.SkillId)
                    .Distinct()
                    .ToArray();
                var goals = visible
                    .Where(item => item.Kind == OperationVocabulary.Kinds.Goal)
                    .ToArray();
                var done = skills.Count(skill =>
                    goals.Any(goal =>
                        GoalSkill(goal) == skill
                        && goal.State == OperationVocabulary.States.Confirmed
                    )
                );
                var line = $"{done} of {skills.Length} goals set";
                if (skills.Length == 0)
                    return new ModeReadiness(modeId, "NOT_STARTED", 0, 0, "No goals to set", null);
                var pending = goals.FirstOrDefault(goal =>
                    goal.State
                        is OperationVocabulary.States.PendingConfirmation
                            or OperationVocabulary.States.Proposed
                );
                if (pending is not null)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        done,
                        skills.Length,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_CONFIRM_GOAL",
                            "Confirm this goal.",
                            "Confirm goal",
                            "CONFIRM_GOAL",
                            GoalSkill(pending)
                        )
                    );
                var next = skills.FirstOrDefault(skill =>
                    !goals.Any(goal =>
                        GoalSkill(goal) == skill
                        && goal.State == OperationVocabulary.States.Confirmed
                    )
                );
                if (next is not null)
                    return new ModeReadiness(
                        modeId,
                        done == 0 ? "NOT_STARTED" : "IN_PROGRESS",
                        done,
                        skills.Length,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_SET_GOAL",
                            "Set the next goal.",
                            "Set goal",
                            "SET_GOAL",
                            next
                        )
                    );
                var nodes = visible
                    .Where(item => item.Kind == OperationVocabulary.Kinds.PlanNode)
                    .ToArray();
                if (nodes.Length == 0 || !nodes.Any(node => node.IsApproved))
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        done,
                        skills.Length,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_PLAN_MONTH",
                            "Plan your month on the calendar.",
                            "Plan month",
                            "OPEN_PLAN",
                            null
                        )
                    );
                return new ModeReadiness(modeId, "READY", done, skills.Length, line, null);
            }
            default:
            {
                var content = visible
                    .Where(item => item.Kind == OperationVocabulary.Kinds.Content)
                    .ToArray();
                var pending = content
                    .Where(item =>
                        !item.IsApproved && item.State != OperationVocabulary.States.Rejected
                    )
                    .ToArray();
                var slots = visible
                    .Where(item => item.Kind == OperationVocabulary.Kinds.Slot)
                    .ToArray();
                var scheduled = slots.Count(item =>
                    item.State == OperationVocabulary.States.Scheduled
                );
                var published = slots.Count(item =>
                    item.State == OperationVocabulary.States.Published
                );
                var line =
                    $"{pending.Length} to approve · {scheduled} scheduled · {published} published";
                var unscheduled = content.FirstOrDefault(item =>
                    item.IsApproved
                    && !slots.Any(slot =>
                        slot.ParentId == item.ItemId
                        && slot.State
                            is OperationVocabulary.States.Scheduled
                                or OperationVocabulary.States.Published
                    )
                );
                if (pending.Length > 0)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        published,
                        pending.Length + published,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_APPROVE",
                            $"Approve {pending.Length} item{(pending.Length == 1 ? string.Empty : "s")}.",
                            "Approve",
                            "OPEN_APPROVALS",
                            pending[0].ItemId.ToString("D")
                        )
                    );
                if (unscheduled is not null)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        published,
                        content.Length,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_SCHEDULE",
                            "Schedule your approved post.",
                            "Schedule",
                            "OPEN_SCHEDULE",
                            unscheduled.ItemId.ToString("D")
                        )
                    );
                if (scheduled > 0)
                    return new ModeReadiness(
                        modeId,
                        "IN_PROGRESS",
                        published,
                        scheduled + published,
                        line,
                        Step(
                            modeId,
                            "OP_NEXT_PUBLISH",
                            $"Publish {scheduled} approved post{(scheduled == 1 ? string.Empty : "s")}.",
                            "Publish",
                            "OPEN_PUBLISHED",
                            null
                        )
                    );
                if (published == 0 && content.Length == 0)
                    return new ModeReadiness(modeId, "NOT_STARTED", 0, 0, line, null);
                return new ModeReadiness(
                    modeId,
                    "READY",
                    published,
                    published,
                    line,
                    Step(
                        modeId,
                        "OP_NEXT_RESULTS",
                        "See how your goals are going.",
                        "See results",
                        "OPEN_RESULTS",
                        null
                    )
                );
            }
        }
    }

    private static NextStep Step(
        string modeId,
        string key,
        string text,
        string label,
        string command,
        string? target
    ) => new(modeId, key, text, label, command, target);

    private static string? GoalSkill(OperationItem goal) =>
        goal.Payload.ValueKind == JsonValueKind.Object
        && goal.Payload.TryGetProperty("skillId", out var skill)
        && skill.ValueKind == JsonValueKind.String
            ? skill.GetString()
            : null;

    public async Task<IReadOnlyList<ItemView>> ListAsync(
        OperationCaller caller,
        string? kind,
        CancellationToken ct
    )
    {
        await LoadAsync(caller, ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var selected = items.Where(item => kind is null || item.Kind == kind).ToArray();
        if (approvals is not { Enabled: true })
            return selected.Select(View).ToArray();
        // C12: the card shows two labelled steps, so an approved item carries the state of both.
        var views = new List<ItemView>(selected.Length);
        foreach (var item in selected)
            views.Add(
                item.IsApproved && OperationVocabulary.Kinds.Approvable.Contains(item.Kind)
                    ? View(item) with
                    {
                        Steps = await approvals.StepsAsync(
                            caller.TenantId,
                            caller.RelationshipId,
                            item.ItemId,
                            item.ApprovedVersionNo,
                            ct
                        ),
                    }
                    : View(item)
            );
        return views;
    }

    public async Task<IReadOnlyList<ItemView>> VersionsAsync(
        OperationCaller caller,
        Guid itemId,
        CancellationToken ct
    )
    {
        await LoadAsync(caller, ct);
        return (await store.VersionsAsync(caller.TenantId, caller.RelationshipId, itemId, ct))
            .Select(View)
            .ToArray();
    }

    public async Task<CalendarView> GetCalendarAsync(
        OperationCaller caller,
        DateOnly from,
        DateOnly to,
        bool includeHidden,
        CancellationToken ct
    )
    {
        if (to < from || to.DayNumber - from.DayNumber > 400)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "The date range is not valid."
            );
        var (_, declaration) = await LoadAsync(caller, ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var layers = BuildLayers(declaration, state);
        var entries = items
            .Where(item => OperationVocabulary.Kinds.Calendar.Contains(item.Kind))
            .Where(item => includeHidden || item.State != OperationVocabulary.States.Hidden)
            .Where(item =>
                item.StartDate is null
                || (item.StartDate <= to && (item.EndDate ?? item.StartDate) >= from)
            )
            .Where(item =>
                item.Kind != OperationVocabulary.Kinds.Event
                || item.Origin == OperationVocabulary.Origins.Customer
                || item.Layer is null
                || layers.FirstOrDefault(layer => layer.LayerId == item.Layer)?.On == true
            )
            .OrderBy(item => item.StartDate ?? DateOnly.MaxValue)
            .ThenBy(item => item.Kind, StringComparer.Ordinal)
            .ThenBy(item => item.ItemId)
            .Select(View)
            .ToArray();
        return new CalendarView(
            SchemaVersion,
            from,
            to,
            entries,
            layers,
            await LimitsAsync(caller, declaration, items, ct),
            entries.Any(entry => entry.IsSuggestion)
                ? "AGENT_SUGGESTED_PRESENT"
                : "CUSTOMER_AND_APPROVED",
            items.Count == 0 ? null : items.Max(item => item.UpdatedAt)
        );
    }

    private async Task<IReadOnlyList<LimitView>> LimitsAsync(
        OperationCaller caller,
        ExperienceDeclaration declaration,
        IReadOnlyList<OperationItem> items,
        CancellationToken ct
    )
    {
        var remaining = await limits.RemainingAsync(caller, ct);
        return declaration
            .Components.Where(component => component.Kind is "COUNTED" or "SELECTED" or "CAPACITY")
            .Select(component =>
            {
                var committed = items.Count(item =>
                    item.ComponentId == component.ComponentId
                    && item.Kind is OperationVocabulary.Kinds.Slot
                    && item.State == OperationVocabulary.States.Scheduled
                );
                var known = remaining is not null && remaining.ContainsKey(component.ComponentId);
                return new LimitView(
                    component.ComponentId,
                    component.Label,
                    known ? remaining![component.ComponentId] : null,
                    committed,
                    known
                );
            })
            .ToArray();
    }

    public async Task<PlanTreeView> GetPlanTreeAsync(OperationCaller caller, CancellationToken ct)
    {
        var (_, declaration) = await LoadAsync(caller, ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        return new PlanTreeView(
            SchemaVersion,
            declaration.PlanLevels,
            items
                .Where(item =>
                    item.Kind == OperationVocabulary.Kinds.PlanNode
                    && item.State != OperationVocabulary.States.Hidden
                )
                .OrderBy(item => LevelIndex(declaration, item.LevelId))
                .ThenBy(item => item.StartDate ?? DateOnly.MaxValue)
                .Select(View)
                .ToArray()
        );
    }

    private static int LevelIndex(ExperienceDeclaration declaration, string? levelId) =>
        levelId is null
            ? -1
            : declaration.PlanLevels.ToList().FindIndex(level => level.LevelId == levelId);

    public async Task<OperationContext> GetContextAsync(
        OperationCaller caller,
        string? mode,
        string? view,
        Guid? selectedItemId,
        CancellationToken ct
    )
    {
        var frame = await GetFrameAsync(caller, mode, ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var selected = selectedItemId is null
            ? null
            : items.FirstOrDefault(item => item.ItemId == selectedItemId);
        var (_, declaration) = await LoadAsync(caller, ct);
        return new OperationContext(
            SchemaVersion,
            mode ?? frame.LastMode,
            view,
            selected is null ? null : View(selected),
            frame.Next,
            frame.Chats,
            await LimitsAsync(caller, declaration, items, ct),
            items.Count(IsSuggestion),
            items.Count(item => item.AuthorState == OperationVocabulary.AuthorStates.CustomerOwned)
        );
    }

    // ───────────────────────── state commands ─────────────────────────

    public async Task SetModeAsync(
        OperationCaller caller,
        string modeId,
        string? surface,
        CancellationToken ct
    )
    {
        if (
            !OperationVocabulary.ModeIds.Contains(modeId)
            || (surface is not null && surface.Length > 64)
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That mode is not available."
            );
        await LoadAsync(caller, ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        await store.SaveStateAsync(
            state with
            {
                LastMode = modeId,
                LastSurface = surface,
                UpdatedAt = Now,
            },
            ct
        );
    }

    public async Task MarkTourSeenAsync(OperationCaller caller, CancellationToken ct)
    {
        await LoadAsync(caller, ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        await store.SaveStateAsync(state with { TourSeen = true, UpdatedAt = Now }, ct);
    }

    /// <summary>Keeps the rating the customer ran, as run, so it is still there after sign-out. The newest one replaces the last.</summary>
    public async Task<SavedMaturity> SaveMaturityAsync(
        OperationCaller caller,
        SavedMaturity rating,
        CancellationToken ct
    )
    {
        if (
            rating.State is not ("PUBLISHED" or "IN_PROGRESS")
            || rating.AuditScore is < 0 or > 10
            || rating.DisplayLevel is < 1 or > 10
            || !System.Text.RegularExpressions.Regex.IsMatch(
                rating.Coverage ?? "",
                @"^\d{1,2}/\d{1,2}$"
            )
            || rating.Rows is null
            || rating.Rows.Count is 0 or > 12
            || rating.Rows.Any(row =>
                string.IsNullOrWhiteSpace(row.Id)
                || row.Id.Length > 40
                || string.IsNullOrWhiteSpace(row.Label)
                || row.Label.Length > 80
                || row.Score is < 1 or > 10
                || row.Evidence is null
                || row.Evidence.Count > 6
                || row.Evidence.Any(line => line is null || line.Length > 240)
            )
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That rating could not be saved."
            );
        await LoadAsync(caller, ct);
        var saved = rating with { AssessedAt = Now };
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        await store.SaveStateAsync(state with { Maturity = saved, UpdatedAt = Now }, ct);
        return saved;
    }

    public async Task SetLayerAsync(
        OperationCaller caller,
        string layerId,
        bool on,
        string route,
        CancellationToken ct
    )
    {
        var (_, declaration) = await LoadAsync(caller, ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        if (!LayerKnown(declaration, state, layerId))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.UnknownLayer,
                "That layer is not available."
            );
        var layers = new Dictionary<string, bool>(state.Layers, StringComparer.Ordinal)
        {
            [layerId] = on,
        };
        await store.SaveStateAsync(state with { Layers = layers, UpdatedAt = Now }, ct);
        await CountRouteAsync(caller, route, ct);
    }

    public async Task<LayerView> AddCustomLayerAsync(
        OperationCaller caller,
        string label,
        Guid key,
        CancellationToken ct
    )
    {
        if (!OperationVocabulary.IsPlainText(label, 40))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Use plain words, up to 40 characters."
            );
        await LoadAsync(caller, ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        var layerId =
            "CUSTOM_"
            + Derive(caller.RelationshipId, "layer", key.ToString("N"))
                .ToString("N")[..12]
                .ToUpperInvariant();
        if (state.CustomLayers.Any(layer => layer.LayerId == layerId))
            return new LayerView(layerId, "LAYER_CUSTOM", label, false, true, true);
        if (state.CustomLayers.Count >= OperationVocabulary.MaximumCustomLayers)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.LimitReached,
                "You have reached the number of layers you can add."
            );
        await store.SaveStateAsync(
            state with
            {
                CustomLayers = [.. state.CustomLayers, new CustomLayer(layerId, label)],
                UpdatedAt = Now,
            },
            ct
        );
        return new LayerView(layerId, "LAYER_CUSTOM", label, false, true, true);
    }

    public async Task SetPublishAuthorityAsync(
        OperationCaller caller,
        bool granted,
        CancellationToken ct
    )
    {
        var (relationship, _) = await LoadAsync(caller, ct);
        // The evidence is recorded first, so a denial or an outage leaves the stored authority as it was.
        if (guard is { Enabled: true })
        {
            try
            {
                await guard.RecordPublishAuthorityAsync(
                    caller.TenantId,
                    caller.RelationshipId,
                    relationship.ProfessionalType,
                    caller.ParticipantId,
                    granted,
                    null,
                    ct
                );
            }
            catch (Exception) when (!ct.IsCancellationRequested)
            {
                throw new AgentOperationException(
                    409,
                    PublishGuardCodes.AuthorityEvidenceRefused,
                    "The change to publishing permission could not be recorded, so nothing changed. Try again."
                );
            }
        }
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        await store.SaveStateAsync(state with { PublishAuthority = granted, UpdatedAt = Now }, ct);
    }

    // ───────────────────────── item commands ─────────────────────────

    private async Task CountRouteAsync(OperationCaller caller, string route, CancellationToken ct)
    {
        if (!OperationVocabulary.Routes.All.Contains(route))
            return;
        await store.CountAsync(
            Today,
            OperationMetrics.RefOf(caller.RelationshipId),
            OperationMetrics.ForRoute(route),
            1,
            ct
        );
    }

    private static string NormalizeRoute(string? route, string fallback) =>
        route is not null && OperationVocabulary.Routes.All.Contains(route) ? route : fallback;

    private async Task<OperationItem> SaveNextAsync(
        OperationItem current,
        Func<OperationItem, OperationItem> change,
        string actor,
        CancellationToken ct
    )
    {
        var next = change(current) with
        {
            VersionNo = current.VersionNo + 1,
            UpdatedAt = Now,
            UpdatedBy = actor,
        };
        if (!await store.UpdateAsync(next, current.VersionNo, ct))
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Conflict,
                "This changed while you were working. Reload and try again."
            );
        return next;
    }

    private async Task<OperationItem> RequireAsync(
        OperationCaller caller,
        Guid itemId,
        CancellationToken ct
    ) =>
        await store.GetAsync(caller.TenantId, caller.RelationshipId, itemId, ct)
        ?? throw new AgentOperationException(
            404,
            AgentOperationCodes.NotFound,
            "That item was not found."
        );

    private static void RequireText(string? value, int maximum, string what)
    {
        if (!OperationVocabulary.IsPlainText(value, maximum))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                $"{what} must be plain words, up to {maximum} characters."
            );
    }

    public async Task<ItemView> CreateItemAsync(
        OperationCaller caller,
        Guid key,
        CreateItemRequest request,
        CancellationToken ct
    )
    {
        var (relationship, declaration) = await LoadAsync(caller, ct);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped."
            );
        if (!OperationVocabulary.Kinds.CustomerCreatable.Contains(request.Kind))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That kind of item cannot be added."
            );
        RequireText(request.Title, OperationVocabulary.MaximumTitleLength, "The title");
        if (request.Body is not null)
            RequireText(request.Body, OperationVocabulary.MaximumBodyLength, "The text");
        if (request.EndDate < request.StartDate)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "The end date is before the start date."
            );
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        if (request.Layer is not null && !LayerKnown(declaration, state, request.Layer))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.UnknownLayer,
                "That layer is not available."
            );
        if (
            request.PlatformId is not null
            && !declaration.Platforms.Any(platform => platform.PlatformId == request.PlatformId)
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That platform is not available."
            );
        if (
            request.ComponentId is not null
            && !declaration.Components.Any(component =>
                component.ComponentId == request.ComponentId
            )
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That package item is not available."
            );
        if (request.Kind == OperationVocabulary.Kinds.PlanNode)
            ValidatePlanNode(
                declaration,
                items,
                request.LevelId,
                request.ParentId,
                requireApprovedParent: false
            );
        if (request.Kind == OperationVocabulary.Kinds.Slot)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Use Schedule to place an approved post on the calendar."
            );
        if (request.Kind == OperationVocabulary.Kinds.Event && request.StartDate is null)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "An event needs a date."
            );

        ProfileField? field = null;
        if (request.FieldId is not null)
        {
            field =
                request.Kind == OperationVocabulary.Kinds.ProfileLabel
                    ? ProfileFieldCatalog.ById(request.FieldId)
                    : null;
            if (field is null)
                throw new AgentOperationException(
                    400,
                    AgentOperationCodes.Invalid,
                    "That field is not available."
                );
            // One line per field: giving it again corrects the line, which then waits for confirmation again.
            var line = items.FirstOrDefault(value =>
                value.Kind == OperationVocabulary.Kinds.ProfileLabel
                && value.State != OperationVocabulary.States.Hidden
                && ProfileFieldCatalog.FieldOf(value.Payload)?.FieldId == field.FieldId
            );
            if (line is not null)
            {
                // The same answer arriving again (a retried message) changes nothing.
                if (
                    line.Title == request.Title.Trim()
                    && line.State == OperationVocabulary.States.Inferred
                )
                    return View(line);
                return View(
                    await SaveNextAsync(
                        line,
                        value =>
                            value with
                            {
                                Title = request.Title.Trim(),
                                State = OperationVocabulary.States.Inferred,
                                Payload = ProfileFieldCatalog.PayloadFor(field),
                            },
                        caller.Actor,
                        ct
                    )
                );
            }
        }

        var itemId = Derive(caller.RelationshipId, "create", key.ToString("N"));
        var existing = await store.GetAsync(caller.TenantId, caller.RelationshipId, itemId, ct);
        if (existing is not null)
            return View(existing);
        var now = Now;
        var item = new OperationItem(
            caller.TenantId,
            caller.RelationshipId,
            itemId,
            request.Kind,
            request.Layer,
            request.LevelId,
            request.ParentId,
            request.Title.Trim(),
            request.Body?.Trim(),
            request.StartDate,
            request.EndDate,
            request.Kind switch
            {
                OperationVocabulary.Kinds.Event => OperationVocabulary.States.CustomerAdded,
                // Like an agent's label, a line the customer adds still waits for their own confirmation.
                OperationVocabulary.Kinds.ProfileLabel => OperationVocabulary.States.Inferred,
                _ => OperationVocabulary.States.Draft,
            },
            OperationVocabulary.AuthorStates.CustomerOwned,
            1,
            0,
            OperationVocabulary.Origins.Customer,
            null,
            null,
            null,
            request.PlatformId,
            request.ComponentId,
            field is null ? EmptyPayload : ProfileFieldCatalog.PayloadFor(field),
            now,
            now,
            caller.Actor
        );
        if (await store.InsertAsync(item, ct))
            await CountRouteAsync(
                caller,
                NormalizeRoute(request.Route, OperationVocabulary.Routes.Tool),
                ct
            );
        return View(item);
    }

    private static void ValidatePlanNode(
        ExperienceDeclaration declaration,
        IReadOnlyList<OperationItem> items,
        string? levelId,
        Guid? parentId,
        bool requireApprovedParent
    )
    {
        var index = LevelIndex(declaration, levelId);
        if (index < 0)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That plan level is not available."
            );
        if (index == 0)
        {
            if (parentId is not null)
                throw new AgentOperationException(
                    400,
                    AgentOperationCodes.Invalid,
                    "The first level has no parent."
                );
            return;
        }
        var parent = parentId is null
            ? null
            : items.FirstOrDefault(item => item.ItemId == parentId);
        if (
            parent is null
            || parent.Kind != OperationVocabulary.Kinds.PlanNode
            || LevelIndex(declaration, parent.LevelId) != index - 1
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Choose a parent from the level above."
            );
        if (requireApprovedParent && !parent.IsApproved)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ParentNotApproved,
                "Approve the level above first."
            );
    }

    public async Task<ItemView> AcceptAsync(
        OperationCaller caller,
        Guid itemId,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (!IsSuggestion(item))
            return View(item);
        var target =
            item.Kind == OperationVocabulary.Kinds.ProfileLabel
                ? OperationVocabulary.States.Confirmed
                : OperationVocabulary.States.Accepted;
        var saved = await SaveNextAsync(
            item,
            value => value with { State = target },
            caller.Actor,
            ct
        );
        await CountRouteAsync(
            caller,
            NormalizeRoute(route, OperationVocabulary.Routes.Accepted),
            ct
        );
        return View(saved);
    }

    public async Task<ItemView> HideAsync(
        OperationCaller caller,
        Guid itemId,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (item.State == OperationVocabulary.States.Hidden)
            return View(item);
        var saved = await SaveNextAsync(
            item,
            value => value with { State = OperationVocabulary.States.Hidden },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(saved);
    }

    public async Task<ItemView> RestoreAsync(
        OperationCaller caller,
        Guid itemId,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (item.State != OperationVocabulary.States.Hidden)
            return View(item);
        var previous = (
            await store.VersionsAsync(caller.TenantId, caller.RelationshipId, itemId, ct)
        ).LastOrDefault(version => version.State != OperationVocabulary.States.Hidden);
        var target = previous?.State ?? OperationVocabulary.States.Accepted;
        return View(
            await SaveNextAsync(item, value => value with { State = target }, caller.Actor, ct)
        );
    }

    public async Task<ItemView> EditAsync(
        OperationCaller caller,
        Guid itemId,
        EditItemRequest request,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (request.ExpectedVersion != item.VersionNo)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Conflict,
                "This changed while you were working. Reload and try again."
            );
        if (request.Title is not null)
            RequireText(request.Title, OperationVocabulary.MaximumTitleLength, "The title");
        if (request.Body is not null)
            RequireText(request.Body, OperationVocabulary.MaximumBodyLength, "The text");
        var startDate = request.StartDate ?? item.StartDate;
        var endDate = request.EndDate ?? item.EndDate;
        if (endDate < startDate)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "The end date is before the start date."
            );
        var saved = await SaveNextAsync(
            item,
            value =>
                value with
                {
                    Title = request.Title?.Trim() ?? value.Title,
                    Body = request.Body?.Trim() ?? value.Body,
                    StartDate = startDate,
                    EndDate = endDate,
                    AuthorState =
                        value.AuthorState == OperationVocabulary.AuthorStates.CustomerOwned
                            ? OperationVocabulary.AuthorStates.CustomerOwned
                            : OperationVocabulary.AuthorStates.CustomerEdited,
                    // A change after approval is a new version that needs its own approval (R017).
                    State =
                        value.IsApproved || IsSuggestion(value)
                            ? OperationVocabulary.States.Proposed
                            : value.State,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(saved);
    }

    public async Task<ItemView> HandOverAsync(
        OperationCaller caller,
        Guid itemId,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (item.AuthorState == OperationVocabulary.AuthorStates.CustomerOwned)
            return View(item);
        var saved = await SaveNextAsync(
            item,
            value =>
                value with
                {
                    AuthorState = OperationVocabulary.AuthorStates.CustomerOwned,
                    State = IsSuggestion(value) ? OperationVocabulary.States.Proposed : value.State,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Asked), ct);
        return View(saved);
    }

    public async Task<ItemView> TakeBackAsync(
        OperationCaller caller,
        Guid itemId,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (item.AuthorState != OperationVocabulary.AuthorStates.CustomerOwned)
            return View(item);
        var saved = await SaveNextAsync(
            item,
            value => value with { AuthorState = OperationVocabulary.AuthorStates.CustomerEdited },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Asked), ct);
        return View(saved);
    }

    /// <summary>Undo writes the previous version as a new version. Nothing is deleted.</summary>
    public async Task<ItemView> UndoAsync(OperationCaller caller, Guid itemId, CancellationToken ct)
    {
        var item = await RequireAsync(caller, itemId, ct);
        var versions = await store.VersionsAsync(
            caller.TenantId,
            caller.RelationshipId,
            itemId,
            ct
        );
        if (versions.Count < 2)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "There is nothing to undo."
            );
        var previous = versions[^2];
        // Undo never reapplies an approval that the later change withdrew.
        var saved = await SaveNextAsync(
            item,
            _ => previous with { ApprovedVersionNo = item.ApprovedVersionNo },
            caller.Actor,
            ct
        );
        return View(saved);
    }

    public async Task<ItemView> ApproveAsync(
        OperationCaller caller,
        Guid itemId,
        int exactVersion,
        string? route,
        CancellationToken ct
    )
    {
        RequireHumanDecider(caller);
        var (relationship, _) = await LoadAsync(caller, ct);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped."
            );
        var item = await RequireAsync(caller, itemId, ct);
        if (!OperationVocabulary.Kinds.Approvable.Contains(item.Kind))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That item is not approved this way."
            );
        if (exactVersion != item.VersionNo)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Conflict,
                "That is not the version you are looking at. Reload and approve again."
            );
        if (item.IsApproved)
            return View(item);
        RefuseChangedPin(item);
        if (
            item.Kind == OperationVocabulary.Kinds.Content
            && item.Origin == OperationVocabulary.Origins.Agent
            && !ReviewChecksPassed(item.Payload)
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "The checks on this draft have not all passed."
            );
        if (approvals is { Enabled: true })
            await RecordApprovalArtifactAsync(caller, relationship, item, ct);
        var saved = await SaveNextAsync(
            item,
            value =>
                value with
                {
                    State = OperationVocabulary.States.Approved,
                    AuthorState = OperationVocabulary.AuthorStates.ApprovedVersion,
                    ApprovedVersionNo = value.VersionNo + 1,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(saved);
    }

    // ───────────────────────── approval artifact and the scope act (WC-215) ─────────────────────────

    /// <summary>
    /// WC214-R127: membership is not authority. Only the client's owner or its one named delegate approves or confirms, a person and never
    /// the system, whatever the guard switch says.
    /// </summary>
    private static void RequireHumanDecider(OperationCaller caller)
    {
        if (!WorkbenchAudiences.MayDecide(caller.Audience) || caller.ParticipantId == Guid.Empty)
            throw new AgentOperationException(
                403,
                AgentOperationCodes.ActNotPermitted,
                "Only the owner or the named delegate can do this."
            );
    }

    private static ApprovalActor ActorOf(
        OperationCaller caller,
        OperationRelationship relationship
    ) =>
        new(
            caller.TenantId,
            caller.RelationshipId,
            caller.ParticipantId,
            caller.Audience,
            relationship.ProfessionalType
        );

    /// <summary>
    /// Act 1 of the owner's approval (C1 to C4, C11): the artifact of the exact approved row, its link and the APPROVAL evidence are
    /// recorded before the item is saved as approved. If the engine fails, the item stays unapproved and trying again reuses the same
    /// artifact and command ids, so the approval is never half shown.
    /// </summary>
    private async Task RecordApprovalArtifactAsync(
        OperationCaller caller,
        OperationRelationship relationship,
        OperationItem item,
        CancellationToken ct
    )
    {
        try
        {
            await approvals!.RecordApprovalAsync(
                ActorOf(caller, relationship),
                new ApprovedItemFacts(
                    item.ItemId,
                    item.Kind,
                    item.Title,
                    item.Body,
                    item.PlatformId,
                    item.Payload,
                    item.VersionNo + 1
                ),
                ct
            );
        }
        catch (RealWorkConflictException failure)
        {
            throw Refused(failure);
        }
        catch (ConstitutionalActionDeniedException)
        {
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "The platform's checks did not accept this approval. Nothing was approved."
            );
        }
        catch (Exception exception)
            when (exception is not (AgentOperationException or OperationCanceledException))
        {
            throw new AgentOperationException(
                503,
                AgentOperationCodes.ApprovalBeingRecorded,
                "Your approval is being recorded and is not final yet. Nothing was approved; try again."
            );
        }
    }

    private static AgentOperationException Refused(RealWorkConflictException failure) =>
        failure.Code switch
        {
            ApprovalActCodes.ActorNotPermitted => new(
                403,
                AgentOperationCodes.ActNotPermitted,
                "Only the owner or the named delegate can do this."
            ),
            ApprovalActCodes.ScopeTargetChanged => new(
                409,
                AgentOperationCodes.ScopeTargetChanged,
                "The account or the day changed since this was confirmed. Confirm it again."
            ),
            ApprovalActCodes.KindNotEnabled => new(
                409,
                AgentOperationCodes.NotEnabled,
                "That kind of item is not enabled yet."
            ),
            "REAL_WORK_APPROVAL_REQUIRED_FIRST" => new(
                409,
                AgentOperationCodes.NotApproved,
                "Approve this exact version first."
            ),
            _ => new(
                409,
                failure.Code,
                "The approval record for this exact version could not be completed."
            ),
        };

    private static int ScheduledVersionOf(OperationItem slot) =>
        slot.Payload.ValueKind == JsonValueKind.Object
        && slot.Payload.TryGetProperty("contentVersion", out var version)
        && version.TryGetInt32(out var number)
            ? number
            : -1;

    /// <summary>
    /// Act 2 (C1, C4, C5): the owner or the named delegate confirms this approved version for this platform, account and day. It is its
    /// own record and never comes from the standing publishing permission or from a system actor.
    /// </summary>
    public async Task<ItemView> ConfirmScopeAsync(
        OperationCaller caller,
        Guid slotId,
        string? route,
        CancellationToken ct
    )
    {
        if (approvals is not { Enabled: true })
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ScopeNotEnabled,
                "Confirming where and when this publishes is not available yet."
            );
        RequireHumanDecider(caller);
        var (relationship, declaration) = await LoadAsync(caller, ct);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped, so nothing can be confirmed."
            );
        RefuseWhilePaused(relationship);
        var slot = await RequireAsync(caller, slotId, ct);
        if (
            slot.Kind != OperationVocabulary.Kinds.Slot
            || slot.State != OperationVocabulary.States.Scheduled
            || slot.StartDate is not { } day
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That is not a scheduled post."
            );
        var content = await RequireAsync(caller, slot.ParentId ?? Guid.Empty, ct);
        RefuseChangedPin(content);
        var scheduledVersion = ScheduledVersionOf(slot);
        if (!content.IsApproved || content.ApprovedVersionNo != scheduledVersion)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "Approve this exact version before confirming it."
            );
        // A cross-post is two items: an item written for one platform is never confirmed for another.
        if (content.PlatformId is not null && content.PlatformId != slot.PlatformId)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ScopeTargetChanged,
                "This was approved for another platform. Approve it for this one."
            );
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var settings = await store.GetSettingsAsync(ct);
        var facts = await ConnectionsAsync(caller.TenantId, ct);
        var platform = BuildPlatforms(declaration, items, facts, settings)
            .FirstOrDefault(value => value.PlatformId == slot.PlatformId);
        if (
            platform is null
            || platform.Presence != OperationVocabulary.Presence.ConnectedTested
            || platform.ConnectionId is null
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotConnected,
                $"Connect {platform?.Label ?? "the platform"} first.",
                "INDUCT"
            );
        var account = facts.First(fact => fact.ConnectionId == platform.ConnectionId).AccountId;
        DecisionView decision;
        try
        {
            decision = await approvals.ConfirmScopeAsync(
                ActorOf(caller, relationship),
                new ScopeTarget(
                    content.ItemId,
                    scheduledVersion,
                    slot.ItemId,
                    platform.PlatformId,
                    account,
                    day,
                    slot.EndDate ?? day
                ),
                ct
            );
        }
        catch (RealWorkConflictException failure)
        {
            throw Refused(failure);
        }
        catch (ConstitutionalActionDeniedException)
        {
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "The platform's checks did not accept this confirmation. Nothing was confirmed."
            );
        }
        catch (Exception exception)
            when (exception is not (AgentOperationException or OperationCanceledException))
        {
            throw new AgentOperationException(
                503,
                AgentOperationCodes.ApprovalBeingRecorded,
                "Your confirmation is being recorded and is not final yet. Nothing was confirmed; try again."
            );
        }
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(slot) with { Steps = new ApprovalSteps(true, decision.Scope, null) };
    }

    /// <summary>
    /// C6: a batch from the digest is one confirmation per slot, each with its own record and its own refusal; one refused slot never
    /// stops or covers another.
    /// </summary>
    public async Task<ScopeBatchOutcome> ConfirmScopeBatchAsync(
        OperationCaller caller,
        IReadOnlyList<Guid> slotIds,
        string? route,
        CancellationToken ct
    )
    {
        if (slotIds.Count is 0 or > OperationVocabulary.MaximumProposalsPerCall)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                $"Confirm from 1 to {OperationVocabulary.MaximumProposalsPerCall} posts at a time."
            );
        var confirmed = new List<ItemView>();
        var refused = new List<ProposalRefusal>();
        foreach (var slotId in slotIds.Distinct())
            try
            {
                confirmed.Add(await ConfirmScopeAsync(caller, slotId, route, ct));
            }
            catch (AgentOperationException failure)
            {
                refused.Add(new ProposalRefusal(slotId.ToString("N"), failure.Code));
            }
        return new ScopeBatchOutcome(confirmed, refused);
    }

    /// <summary>
    /// C9: an approval, or a scope confirmation, older than its window no longer stands. The item goes back to "needs approval" (the same
    /// state a later edit gives) and its old evidence is kept. Returns true when it moved.
    /// </summary>
    public async Task<bool> ReturnExpiredApprovalAsync(
        OperationCaller caller,
        Guid contentId,
        CancellationToken ct
    )
    {
        if (approvals is not { Enabled: true })
            return false;
        var content = await RequireAsync(caller, contentId, ct);
        RefuseChangedPin(content);
        if (!content.IsApproved)
            return false;
        var steps = await approvals.StepsAsync(
            caller.TenantId,
            caller.RelationshipId,
            content.ItemId,
            content.ApprovedVersionNo,
            ct
        );
        if (steps.Blocked is not ("APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED"))
            return false;
        await SaveNextAsync(
            content,
            value =>
                value with
                {
                    State = OperationVocabulary.States.Proposed,
                    AuthorState = OperationVocabulary.AuthorStates.CustomerEdited,
                },
            caller.Actor,
            ct
        );
        return true;
    }

    /// <summary>
    /// C5 at dispatch: a reconnect to another account or a slot moved out of the confirmed window gives <c>SCOPE_TARGET_CHANGED</c> and
    /// needs a fresh owner act; an expired approval returns the item to "needs approval". Call it right after the evidence guard's verdict
    /// and before the provider call; with the switch off it does nothing.
    /// </summary>
    public async Task RequireScopeTargetAsync(
        OperationCaller caller,
        OperationItem slot,
        OperationItem content,
        string accountId,
        CancellationToken ct
    )
    {
        if (approvals is not { Enabled: true } || slot.StartDate is not { } day)
            return;
        var verdict = await approvals.CheckScopeTargetAsync(
            caller.TenantId,
            caller.RelationshipId,
            content.ItemId,
            content.ApprovedVersionNo,
            slot.PlatformId ?? "",
            accountId,
            day,
            ct
        );
        if (verdict.Unchanged)
            return;
        if (verdict.Reason is "APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED")
        {
            await ReturnExpiredApprovalAsync(caller, content.ItemId, ct);
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "This post needs your approval again. Nothing was published."
            );
        }
        if (verdict.Reason == ApprovalActCodes.ScopeTargetChanged)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ScopeTargetChanged,
                "The account or the day changed since you confirmed this. Confirm it again. Nothing was published."
            );
        throw new AgentOperationException(
            409,
            verdict.Reason ?? AgentOperationCodes.NotApproved,
            "This post is not confirmed to publish yet. Nothing was published."
        );
    }

    public async Task<ItemView> RejectAsync(
        OperationCaller caller,
        Guid itemId,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (item.State == OperationVocabulary.States.Rejected)
            return View(item);
        var saved = await SaveNextAsync(
            item,
            value =>
                value with
                {
                    State = OperationVocabulary.States.Rejected,
                    AuthorState =
                        value.AuthorState == OperationVocabulary.AuthorStates.ApprovedVersion
                            ? OperationVocabulary.AuthorStates.CustomerEdited
                            : value.AuthorState,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(saved);
    }

    public async Task<ItemView> MoveAsync(
        OperationCaller caller,
        Guid itemId,
        DateOnly start,
        DateOnly? end,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (!OperationVocabulary.Kinds.Calendar.Contains(item.Kind) || end < start)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That item cannot be moved there."
            );
        if (
            item.Kind == OperationVocabulary.Kinds.Slot
            && item.State != OperationVocabulary.States.Scheduled
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Conflict,
                "A published post cannot be moved."
            );
        if (item.StartDate == start && item.EndDate == end)
            return View(item);
        // A move follows the approval rule of the item: an approved version that moves needs approval again.
        var saved = await SaveNextAsync(
            item,
            value =>
                value with
                {
                    StartDate = start,
                    EndDate = end,
                    AuthorState =
                        value.AuthorState == OperationVocabulary.AuthorStates.CustomerOwned
                            ? value.AuthorState
                            : OperationVocabulary.AuthorStates.CustomerEdited,
                    State =
                        value.IsApproved && value.Kind != OperationVocabulary.Kinds.Slot
                            ? OperationVocabulary.States.Proposed
                            : value.State,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(saved);
    }

    private static bool ReviewChecksPassed(JsonElement payload) =>
        payload.ValueKind == JsonValueKind.Object
        && payload.TryGetProperty("reviewChecks", out var checks)
        && checks.ValueKind == JsonValueKind.Array
        && checks.GetArrayLength() > 0
        && checks
            .EnumerateArray()
            .All(check =>
                check.ValueKind == JsonValueKind.Object
                && check.TryGetProperty("passed", out var passed)
                && passed.ValueKind == JsonValueKind.True
            );

    // ───────────────────────── profile, platforms, goals ─────────────────────────

    public async Task<ItemView> ConfirmLabelAsync(
        OperationCaller caller,
        Guid itemId,
        string? correctedTitle,
        string? route,
        CancellationToken ct
    )
    {
        var item = await RequireAsync(caller, itemId, ct);
        if (item.Kind != OperationVocabulary.Kinds.ProfileLabel)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That is not a profile label."
            );
        if (correctedTitle is not null)
            RequireText(correctedTitle, OperationVocabulary.MaximumTitleLength, "The label");
        var corrected = correctedTitle is not null && correctedTitle.Trim() != item.Title;
        if (item.State == OperationVocabulary.States.Confirmed && !corrected)
            return View(item);
        var wasSuggestion = IsSuggestion(item);
        var saved = await SaveNextAsync(
            item,
            value =>
                value with
                {
                    Title = corrected ? correctedTitle!.Trim() : value.Title,
                    State = OperationVocabulary.States.Confirmed,
                    AuthorState =
                        corrected || !wasSuggestion
                            ? OperationVocabulary.AuthorStates.CustomerEdited
                            : value.AuthorState,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(
            caller,
            NormalizeRoute(
                route,
                wasSuggestion && !corrected
                    ? OperationVocabulary.Routes.Accepted
                    : OperationVocabulary.Routes.Tool
            ),
            ct
        );
        return View(saved);
    }

    public async Task<PlatformView> AnswerPlatformAsync(
        OperationCaller caller,
        string platformId,
        string answer,
        string? route,
        CancellationToken ct
    )
    {
        var (_, declaration) = await LoadAsync(caller, ct);
        var platform =
            declaration.Platforms.FirstOrDefault(value => value.PlatformId == platformId)
            ?? throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That platform is not available."
            );
        if (!OperationVocabulary.Presence.CustomerAnswers.Contains(answer))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Answer present, not present or public only."
            );
        var itemId = Derive(caller.RelationshipId, "presence", platformId);
        var existing = await store.GetAsync(caller.TenantId, caller.RelationshipId, itemId, ct);
        if (existing is null)
        {
            var now = Now;
            await store.InsertAsync(
                new OperationItem(
                    caller.TenantId,
                    caller.RelationshipId,
                    itemId,
                    OperationVocabulary.Kinds.Presence,
                    null,
                    null,
                    null,
                    platform.Label,
                    null,
                    null,
                    null,
                    answer,
                    OperationVocabulary.AuthorStates.CustomerOwned,
                    1,
                    0,
                    OperationVocabulary.Origins.Customer,
                    null,
                    null,
                    null,
                    platformId,
                    null,
                    EmptyPayload,
                    now,
                    now,
                    caller.Actor
                ),
                ct
            );
            await CountRouteAsync(
                caller,
                NormalizeRoute(route, OperationVocabulary.Routes.Asked),
                ct
            );
        }
        else if (existing.State != answer)
        {
            await SaveNextAsync(existing, value => value with { State = answer }, caller.Actor, ct);
            await CountRouteAsync(
                caller,
                NormalizeRoute(route, OperationVocabulary.Routes.Asked),
                ct
            );
        }
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var settings = await store.GetSettingsAsync(ct);
        return BuildPlatforms(
                declaration,
                items,
                await ConnectionsAsync(caller.TenantId, ct),
                settings
            )
            .First(value => value.PlatformId == platformId);
    }

    /// <summary>Reads the connection again through the one interface; a connection that needs repair raises an alert once.</summary>
    public async Task<PlatformView> TestPlatformAsync(
        OperationCaller caller,
        string platformId,
        CancellationToken ct
    )
    {
        var (_, declaration) = await LoadAsync(caller, ct);
        if (!declaration.Platforms.Any(value => value.PlatformId == platformId))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That platform is not available."
            );
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var settings = await store.GetSettingsAsync(ct);
        var view = BuildPlatforms(
                declaration,
                items,
                await ConnectionsAsync(caller.TenantId, ct),
                settings
            )
            .First(value => value.PlatformId == platformId);
        if (view.Presence == OperationVocabulary.Presence.NeedsRepair)
            await RaiseRepairAsync(caller.TenantId, caller.RelationshipId, platformId, ct);
        return view;
    }

    private async Task RaiseRepairAsync(
        Guid tenantId,
        Guid relationshipId,
        string platformId,
        CancellationToken ct
    )
    {
        await store.CountAsync(
            Today,
            OperationMetrics.RefOf(relationshipId),
            OperationMetrics.ConnectionRepair,
            1,
            ct
        );
        await alerts.RaiseAsync(
            tenantId,
            relationshipId,
            "CONNECTION_NEEDS_REPAIR",
            "HIGH",
            $"repair-{platformId}-{Today:yyyyMMdd}",
            "A connected account needs to be renewed before anything more can be published.",
            ct
        );
    }

    public async Task<ItemView> SetGoalAsync(
        OperationCaller caller,
        string skillId,
        GoalRequest request,
        string? route,
        CancellationToken ct
    )
    {
        var (_, declaration) = await LoadAsync(caller, ct);
        ValidateGoal(declaration, skillId, request);
        var itemId = Derive(caller.RelationshipId, "goal", skillId);
        var payload = GoalPayload(skillId, request);
        var existing = await store.GetAsync(caller.TenantId, caller.RelationshipId, itemId, ct);
        var now = Now;
        if (existing is null)
        {
            var item = new OperationItem(
                caller.TenantId,
                caller.RelationshipId,
                itemId,
                OperationVocabulary.Kinds.Goal,
                null,
                null,
                null,
                $"Goal: {skillId}",
                null,
                null,
                null,
                OperationVocabulary.States.Confirmed,
                OperationVocabulary.AuthorStates.CustomerEdited,
                1,
                0,
                OperationVocabulary.Origins.Customer,
                request.EvidenceSource,
                null,
                null,
                null,
                null,
                payload,
                now,
                now,
                caller.Actor
            );
            await store.InsertAsync(item, ct);
            await CountRouteAsync(
                caller,
                NormalizeRoute(route, OperationVocabulary.Routes.Tool),
                ct
            );
            return View(item);
        }
        var saved = await SaveNextAsync(
            existing,
            value =>
                value with
                {
                    Payload = payload,
                    State = OperationVocabulary.States.Confirmed,
                    AuthorState = OperationVocabulary.AuthorStates.CustomerEdited,
                    SourceRef = request.EvidenceSource,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, NormalizeRoute(route, OperationVocabulary.Routes.Tool), ct);
        return View(saved);
    }

    private static void ValidateGoal(
        ExperienceDeclaration declaration,
        string skillId,
        GoalRequest request
    )
    {
        if (!declaration.Cadence.Any(cadence => cadence.SkillId == skillId))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That skill is not available."
            );
        RequireText(request.Baseline, 160, "The baseline");
        RequireText(request.Target, 160, "The target");
        RequireText(request.EvidenceSource, 160, "The evidence source");
        if (!Cadences.Contains(request.Cadence))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Choose how often this goal is reviewed."
            );
        if (!declaration.ApprovalModes.Any(mode => mode.Mode == request.AuthorityState))
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That approval level is not available."
            );
    }

    private static JsonElement GoalPayload(string skillId, GoalRequest request) =>
        JsonSerializer.SerializeToElement(
            new
            {
                skillId,
                baseline = request.Baseline.Trim(),
                target = request.Target.Trim(),
                evidenceSource = request.EvidenceSource.Trim(),
                cadence = request.Cadence,
                authorityState = request.AuthorityState,
            }
        );

    /// <summary>Confirms an agent's goal proposal (new, or a revision held as pending); nothing applies before this.</summary>
    public async Task<ItemView> ConfirmGoalAsync(
        OperationCaller caller,
        string skillId,
        bool accept,
        string? route,
        CancellationToken ct
    )
    {
        var item =
            await store.GetAsync(
                caller.TenantId,
                caller.RelationshipId,
                Derive(caller.RelationshipId, "goal", skillId),
                ct
            )
            ?? throw new AgentOperationException(
                404,
                AgentOperationCodes.NotFound,
                "That goal was not found."
            );
        if (
            item.State
            is not (
                OperationVocabulary.States.PendingConfirmation
                or OperationVocabulary.States.Proposed
            )
        )
            return View(item);
        var pending =
            item.Payload.ValueKind == JsonValueKind.Object
            && item.Payload.TryGetProperty("pending", out var value)
                ? value
                : (JsonElement?)null;
        var saved = await SaveNextAsync(
            item,
            current =>
                current with
                {
                    Payload =
                        accept && pending is { } applied
                            ? applied
                            : WithoutPending(current.Payload),
                    State =
                        accept || current.State == OperationVocabulary.States.PendingConfirmation
                            ? OperationVocabulary.States.Confirmed
                            : OperationVocabulary.States.Rejected,
                    AuthorState = accept
                        ? OperationVocabulary.AuthorStates.CustomerEdited
                        : current.AuthorState,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(
            caller,
            NormalizeRoute(route, OperationVocabulary.Routes.Accepted),
            ct
        );
        return View(saved);
    }

    private static JsonElement WithoutPending(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object)
            return payload;
        var copy = payload
            .EnumerateObject()
            .Where(property => property.Name != "pending")
            .ToDictionary(property => property.Name, property => property.Value);
        return JsonSerializer.SerializeToElement(copy);
    }

    /// <summary>Accepting a digest turns its goal changes into the next goal versions (WC174-R021).</summary>
    public async Task<ItemView> DecideDigestAsync(
        OperationCaller caller,
        Guid digestId,
        bool accept,
        CancellationToken ct
    )
    {
        var digest = await RequireAsync(caller, digestId, ct);
        if (digest.Kind != OperationVocabulary.Kinds.Digest)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That is not a digest."
            );
        if (
            digest.State
            is OperationVocabulary.States.Accepted
                or OperationVocabulary.States.Rejected
        )
            return View(digest);
        if (
            accept
            && digest.Payload.ValueKind == JsonValueKind.Object
            && digest.Payload.TryGetProperty("goalChanges", out var changes)
            && changes.ValueKind == JsonValueKind.Array
        )
        {
            var (_, declaration) = await LoadAsync(caller, ct);
            foreach (var change in changes.EnumerateArray())
            {
                var skill = change.TryGetProperty("skillId", out var s) ? s.GetString() : null;
                var target = change.TryGetProperty("target", out var t) ? t.GetString() : null;
                if (
                    skill is null
                    || target is null
                    || !declaration.Cadence.Any(cadence => cadence.SkillId == skill)
                )
                    continue;
                var goal = await store.GetAsync(
                    caller.TenantId,
                    caller.RelationshipId,
                    Derive(caller.RelationshipId, "goal", skill),
                    ct
                );
                if (goal is null || goal.Payload.ValueKind != JsonValueKind.Object)
                    continue;
                var request = new GoalRequest(
                    goal.Payload.GetProperty("baseline") is { ValueKind: JsonValueKind.String } text
                        ? text.GetString() ?? string.Empty
                        : goal.Payload.GetProperty("baseline").GetRawText(),
                    target,
                    goal.Payload.GetProperty("evidenceSource").GetString() ?? string.Empty,
                    goal.Payload.GetProperty("cadence").GetString() ?? string.Empty,
                    goal.Payload.GetProperty("authorityState").GetString() ?? string.Empty
                );
                ValidateGoal(declaration, skill, request);
                await SaveNextAsync(
                    goal,
                    value =>
                        value with
                        {
                            Payload = GoalPayload(skill, request),
                            State = OperationVocabulary.States.Confirmed,
                        },
                    caller.Actor,
                    ct
                );
            }
        }
        var saved = await SaveNextAsync(
            digest,
            value =>
                value with
                {
                    State = accept
                        ? OperationVocabulary.States.Accepted
                        : OperationVocabulary.States.Rejected,
                },
            caller.Actor,
            ct
        );
        await CountRouteAsync(caller, OperationVocabulary.Routes.Accepted, ct);
        return View(saved);
    }

    // ───────────────────────── scheduling and publishing ─────────────────────────

    private static ExperienceModeGate? GateFor(ExperienceDeclaration declaration, string action) =>
        declaration
            .Modes.SelectMany(mode => mode.Gates)
            .FirstOrDefault(gate => gate.Action == action);

    private void RequireGate(
        ExperienceDeclaration declaration,
        string action,
        IReadOnlyList<OperationItem> items,
        IReadOnlyList<PlatformView> platforms
    )
    {
        var gate = GateFor(declaration, action);
        if (gate is null)
            return;
        var readiness = ReadinessOf(gate.RequiresMode, declaration, items, platforms);
        if (readiness.State != "READY")
            throw new AgentOperationException(
                409,
                AgentOperationCodes.GateBlocked,
                $"Finish this first: {readiness.Next?.Text ?? readiness.Line}",
                gate.RequiresMode
            );
    }

    public async Task<ItemView> ScheduleAsync(
        OperationCaller caller,
        Guid key,
        Guid contentId,
        string platformId,
        DateOnly date,
        string? route,
        CancellationToken ct
    )
    {
        var (relationship, declaration) = await LoadAsync(caller, ct);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped, so nothing can be scheduled."
            );
        RefuseWhilePaused(relationship);
        var content = await RequireAsync(caller, contentId, ct);
        if (content.Kind != OperationVocabulary.Kinds.Content || !content.IsApproved)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "Approve this exact version before scheduling it."
            );
        if (approvals is { Enabled: true })
        {
            // C11: not schedulable until the artifact link and the APPROVAL evidence exist; C9: an expired approval is back to "needs approval".
            if (await ReturnExpiredApprovalAsync(caller, content.ItemId, ct))
                throw new AgentOperationException(
                    409,
                    AgentOperationCodes.NotApproved,
                    "This approval has expired. Approve this exact version again."
                );
            if (
                await approvals.FindLinkAsync(
                    caller.TenantId,
                    caller.RelationshipId,
                    content.ItemId,
                    content.ApprovedVersionNo,
                    ct
                )
                is null
            )
                throw new AgentOperationException(
                    409,
                    AgentOperationCodes.NotApproved,
                    "The approval for this exact version is not recorded yet. Approve it again."
                );
        }
        if (date < Today)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Choose today or a later day."
            );
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var settings = await store.GetSettingsAsync(ct);
        var platforms = BuildPlatforms(
            declaration,
            items,
            await ConnectionsAsync(caller.TenantId, ct),
            settings
        );
        RequireGate(declaration, OperationVocabulary.Gates.Schedule, items, platforms);
        var platform =
            platforms.FirstOrDefault(value => value.PlatformId == platformId)
            ?? throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That platform is not available."
            );
        if (platform.Presence != OperationVocabulary.Presence.ConnectedTested)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotConnected,
                $"Connect {platform.Label} first. It is tested before anything is scheduled.",
                "INDUCT"
            );
        var slotId = Derive(caller.RelationshipId, "slot", key.ToString("N"));
        var existing = await store.GetAsync(caller.TenantId, caller.RelationshipId, slotId, ct);
        if (existing is not null)
            return View(existing);
        if (content.ComponentId is not null)
        {
            var remaining = await limits.RemainingAsync(caller, ct);
            var committed = items.Count(item =>
                item.Kind == OperationVocabulary.Kinds.Slot
                && item.ComponentId == content.ComponentId
                && item.State == OperationVocabulary.States.Scheduled
            );
            if (
                remaining is null
                || !remaining.TryGetValue(content.ComponentId, out var left)
                || left - committed < 1
            )
                throw new AgentOperationException(
                    409,
                    AgentOperationCodes.LimitReached,
                    "Your package has no posts left to schedule."
                );
        }
        var now = Now;
        var slot = new OperationItem(
            caller.TenantId,
            caller.RelationshipId,
            slotId,
            OperationVocabulary.Kinds.Slot,
            content.Layer,
            null,
            content.ItemId,
            content.Title,
            null,
            date,
            null,
            OperationVocabulary.States.Scheduled,
            OperationVocabulary.AuthorStates.CustomerOwned,
            1,
            0,
            OperationVocabulary.Origins.Customer,
            null,
            null,
            null,
            platformId,
            content.ComponentId,
            JsonSerializer.SerializeToElement(new { contentVersion = content.ApprovedVersionNo }),
            now,
            now,
            caller.Actor
        );
        if (await store.InsertAsync(slot, ct))
            await CountRouteAsync(
                caller,
                NormalizeRoute(route, OperationVocabulary.Routes.Tool),
                ct
            );
        return View(slot);
    }

    public Task<ItemView> PublishAsync(OperationCaller caller, Guid slotId, CancellationToken ct) =>
        PublishCoreAsync(caller, slotId, false, ct);

    /// <summary>
    /// The one publish path, for the owner's click and for the scheduler's publish-due alike. <paramref name="requireConfirmed"/> makes
    /// the confirmed scope (the APPROVAL and the SCOPE_CONFIRMATION of this exact version, for this account and day) a condition before
    /// the provider call; a slot a system actor proposed always needs it (WC216-R046, R047).
    /// </summary>
    private async Task<ItemView> PublishCoreAsync(
        OperationCaller caller,
        Guid slotId,
        bool requireConfirmed,
        CancellationToken ct
    )
    {
        var (relationship, declaration) = await LoadAsync(caller, ct);
        var slot = await RequireAsync(caller, slotId, ct);
        if (slot.Kind != OperationVocabulary.Kinds.Slot)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That is not a scheduled post."
            );
        if (slot.State == OperationVocabulary.States.Published)
            return View(slot);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped, so nothing is published."
            );
        RefuseWhilePaused(relationship);
        var content = await RequireAsync(caller, slot.ParentId ?? Guid.Empty, ct);
        RefuseChangedPin(content);
        var scheduledVersion =
            slot.Payload.TryGetProperty("contentVersion", out var version)
            && version.TryGetInt32(out var number)
                ? number
                : -1;
        // Published means the exact version the customer approved and scheduled, nothing newer, nothing else.
        if (!content.IsApproved || content.ApprovedVersionNo != scheduledVersion)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "This post changed after you approved it. Approve the new version."
            );
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        if (!state.PublishAuthority)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.PublishAuthorityMissing,
                "Give WAOOAW permission to publish for you first."
            );
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var settings = await store.GetSettingsAsync(ct);
        var facts = await ConnectionsAsync(caller.TenantId, ct);
        var platforms = BuildPlatforms(declaration, items, facts, settings);
        RequireGate(declaration, OperationVocabulary.Gates.Publish, items, platforms);
        var platform = platforms.First(value => value.PlatformId == slot.PlatformId);
        if (
            platform.Presence != OperationVocabulary.Presence.ConnectedTested
            || platform.ConnectionId is null
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotConnected,
                $"Connect {platform.Label} first.",
                "INDUCT"
            );
        var connection = facts.First(fact => fact.ConnectionId == platform.ConnectionId);
        // WC-217: an Instagram post runs the whole publish pipeline (idempotency, the seven checks, the sandbox guard, the container steps).
        // Every other platform keeps the path below exactly as it was.
        if (publication is { Enabled: true } && platform.Connector == "META_INSTAGRAM")
            return await PublishInstagramAsync(
                caller,
                slot,
                content,
                scheduledVersion,
                platform,
                connection,
                ct
            );
        if (
            settings.PublishSandboxOnly
            && !settings.SandboxAccountIds.Contains(connection.AccountId, StringComparer.Ordinal)
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.SandboxOnly,
                "Publishing is limited to test accounts in this environment."
            );
        if (requireConfirmed || IsSlotProposal(slot))
            await RequireConfirmedScopeAsync(caller, slot, content, connection.AccountId, ct);
        if (guard is { Enabled: true })
        {
            var verdict = await guard.VerifyAsync(
                caller.TenantId,
                caller.RelationshipId,
                content.ItemId,
                scheduledVersion,
                null,
                ct
            );
            if (!verdict.Allowed)
            {
                if (verdict.Reason is "APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED")
                    await ReturnExpiredApprovalAsync(caller, content.ItemId, ct);
                throw new AgentOperationException(
                    409,
                    PublishGuardCodes.EvidenceRefused,
                    "This post cannot be published yet: the approval record for this exact version could not be verified. Nothing was published."
                );
            }
            await RequireScopeTargetAsync(caller, slot, content, connection.AccountId, ct);
        }
        try
        {
            var post = await connections.PublishAsync(
                caller.TenantId,
                caller.ParticipantId,
                platform.ConnectionId.Value,
                content.Body ?? content.Title,
                $"Approved version {content.ApprovedVersionNo}",
                ct
            );
            var saved = await SaveNextAsync(
                slot,
                value =>
                    value with
                    {
                        State = OperationVocabulary.States.Published,
                        Payload = JsonSerializer.SerializeToElement(
                            new
                            {
                                contentVersion = scheduledVersion,
                                providerPostId = post.ProviderPostId,
                                publishedAt = post.PublishedAt,
                            }
                        ),
                    },
                caller.Actor,
                ct
            );
            await store.CountAsync(
                Today,
                OperationMetrics.RefOf(caller.RelationshipId),
                OperationMetrics.Published,
                1,
                ct
            );
            return View(saved);
        }
        catch (ConnectionNeedsRepairException)
        {
            await SaveNextAsync(
                slot,
                value => value with { State = OperationVocabulary.States.PublishFailed },
                caller.Actor,
                ct
            );
            await store.CountAsync(
                Today,
                OperationMetrics.RefOf(caller.RelationshipId),
                OperationMetrics.PublishFailed,
                1,
                ct
            );
            await RaiseRepairAsync(caller.TenantId, caller.RelationshipId, platform.PlatformId, ct);
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotConnected,
                $"{platform.Label} needs to be reconnected. Nothing was published.",
                "INDUCT"
            );
        }
        catch (Exception exception)
            when (exception is not (AgentOperationException or OperationCanceledException))
        {
            await SaveNextAsync(
                slot,
                value => value with { State = OperationVocabulary.States.PublishFailed },
                caller.Actor,
                ct
            );
            await store.CountAsync(
                Today,
                OperationMetrics.RefOf(caller.RelationshipId),
                OperationMetrics.PublishFailed,
                1,
                ct
            );
            await alerts.RaiseAsync(
                caller.TenantId,
                caller.RelationshipId,
                "PUBLISH_FAILED",
                "HIGH",
                $"publish-{slotId:N}",
                "A scheduled post could not be published.",
                ct
            );
            throw new AgentOperationException(
                502,
                AgentOperationCodes.Conflict,
                "The post could not be published. Nothing was posted; you can try again."
            );
        }
    }

    /// <summary>
    /// The Instagram post through the publish pipeline. The pipeline owns idempotency, the checks and the provider steps; this method only
    /// turns its receipt into the owner's item: a post becomes <c>PUBLISHED</c>, a provider refusal <c>PUBLISH_FAILED</c>, and everything
    /// else (blocked, stopped, waiting, an expired connection) leaves the item approved and scheduled with the reason in plain words.
    /// </summary>
    private async Task<ItemView> PublishInstagramAsync(
        OperationCaller caller,
        OperationItem slot,
        OperationItem content,
        int scheduledVersion,
        PlatformView platform,
        ConnectionFacts connection,
        CancellationToken ct
    )
    {
        PublicationOutcome outcome;
        try
        {
            outcome = await publication!.PublishInstagramAsync(
                new PublicationCommand(
                    caller.TenantId,
                    caller.RelationshipId,
                    caller.ParticipantId,
                    content.ItemId,
                    slot.ItemId,
                    scheduledVersion,
                    platform.PlatformId,
                    slot.StartDate ?? Today,
                    connection.AccountId,
                    content.Body ?? content.Title,
                    content.Payload
                ),
                ct
            );
        }
        catch (Exception exception)
            when (exception is not (AgentOperationException or OperationCanceledException))
        {
            await alerts.RaiseAsync(
                caller.TenantId,
                caller.RelationshipId,
                "PUBLISH_FAILED",
                "HIGH",
                $"publish-{slot.ItemId:N}",
                "A scheduled post could not be published.",
                ct
            );
            throw new AgentOperationException(
                502,
                AgentOperationCodes.Conflict,
                "The post could not be published. Nothing was posted; you can try again."
            );
        }
        if (outcome.Receipt.State == PublicationStates.Published)
        {
            var saved = await SaveNextAsync(
                slot,
                value =>
                    value with
                    {
                        State = OperationVocabulary.States.Published,
                        Payload = JsonSerializer.SerializeToElement(
                            new
                            {
                                contentVersion = scheduledVersion,
                                providerPostId = outcome.Receipt.PublicationRef,
                                publishedAt = outcome.Receipt.VerifiedAt ?? Now,
                                receiptDigest = outcome.Receipt.ReceiptDigest,
                            }
                        ),
                    },
                caller.Actor,
                ct
            );
            await store.CountAsync(
                Today,
                OperationMetrics.RefOf(caller.RelationshipId),
                OperationMetrics.Published,
                1,
                ct
            );
            return View(saved);
        }
        throw await InstagramRefusalAsync(caller, slot, content, platform, outcome, ct);
    }

    private async Task<AgentOperationException> InstagramRefusalAsync(
        OperationCaller caller,
        OperationItem slot,
        OperationItem content,
        PlatformView platform,
        PublicationOutcome outcome,
        CancellationToken ct
    )
    {
        var code = outcome.Receipt.Code;
        if (code is PublicationCodes.CredentialExpired)
        {
            // Not retried; the item stays approved and waiting while the owner reconnects on the provider's own screen.
            await RaiseRepairAsync(caller.TenantId, caller.RelationshipId, platform.PlatformId, ct);
            return new AgentOperationException(
                409,
                AgentOperationCodes.NotConnected,
                $"{platform.Label} needs to be reconnected. Nothing was published.",
                "INDUCT"
            );
        }
        if (outcome.ItemState == PublicationItemStates.PublishFailed)
        {
            await SaveNextAsync(
                slot,
                value => value with { State = OperationVocabulary.States.PublishFailed },
                caller.Actor,
                ct
            );
            await store.CountAsync(
                Today,
                OperationMetrics.RefOf(caller.RelationshipId),
                OperationMetrics.PublishFailed,
                1,
                ct
            );
            await alerts.RaiseAsync(
                caller.TenantId,
                caller.RelationshipId,
                "PUBLISH_FAILED",
                "HIGH",
                $"publish-{slot.ItemId:N}",
                "A scheduled post could not be published.",
                ct
            );
            // A provider refusal of the content goes back for a rewrite and a new check; nothing was spent.
            return new AgentOperationException(
                409,
                code == MetaPublishCodes.ContentRejected
                    ? "OPERATION_PUBLISH_CONTENT_REJECTED"
                    : AgentOperationCodes.Conflict,
                outcome.RewriteReason
                    ?? outcome.OwnerMessage
                    ?? "The post could not be published. Nothing was posted."
            );
        }
        if (code is "APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED")
            await ReturnExpiredApprovalAsync(caller, content.ItemId, ct);
        (string Refusal, string? NextMode) mapped = code switch
        {
            PublicationCodes.NotApproved or PublicationCodes.DigestMismatch => (
                AgentOperationCodes.NotApproved,
                null
            ),
            PublicationCodes.SandboxOnly => (AgentOperationCodes.SandboxOnly, null),
            PublicationCodes.PublishAuthorityMissing => (
                AgentOperationCodes.PublishAuthorityMissing,
                null
            ),
            PublicationCodes.ScopeTargetChanged => (AgentOperationCodes.ScopeTargetChanged, null),
            PublicationCodes.Stopped
            or PublicationCodes.KillSwitch
            or PublicationCodes.KillSwitchUnknown => (AgentOperationCodes.Stopped, null),
            PublicationCodes.NeedsConnection
            or PublicationCodes.NeedsRepair
            or PublicationCodes.AccountUnsupported
            or PublicationCodes.ScopeMissing => (AgentOperationCodes.NotConnected, "INDUCT"),
            PublicationCodes.PolicyBlocked => (AgentOperationCodes.GateBlocked, null),
            PublicationCodes.IdempotencyConflict or PublicationCodes.NotConfigured => (
                AgentOperationCodes.Conflict,
                null
            ),
            _ when outcome.Receipt.State
                    is PublicationStates.Reconciling
                        or PublicationStates.OutcomeUnknown => (
                "OPERATION_PUBLISH_RECONCILING",
                null
            ),
            _ => (PublishGuardCodes.EvidenceRefused, null),
        };
        return new AgentOperationException(
            409,
            mapped.Refusal,
            outcome.OwnerMessage
                ?? (
                    mapped.Refusal == PublishGuardCodes.EvidenceRefused
                        ? "This post cannot be published yet: the approval record for this exact version could not be verified. Nothing was published."
                        : "This post is not published yet. Nothing was posted twice."
                ),
            mapped.NextMode
        );
    }

    // ───────────────────────── the scheduler: slot proposals and publish-due (WC-216) ─────────────────────────

    private static bool IsSlotProposal(OperationItem slot) =>
        slot.Payload.ValueKind == JsonValueKind.Object
        && slot.Payload.TryGetProperty("slotProposal", out var flag)
        && flag.ValueKind == JsonValueKind.True;

    private void RequireScheduler()
    {
        if (scheduler is not { Enabled: true })
            throw new AgentOperationException(
                404,
                AgentOperationCodes.NotEnabled,
                "The scheduler is not available yet."
            );
    }

    private static void RequireSystemActor(OperationCaller caller)
    {
        if (!SchedulerActor.Is(caller))
            throw new AgentOperationException(
                403,
                AgentOperationCodes.ActNotPermitted,
                "Only the scheduler can do this."
            );
    }

    /// <summary>
    /// Both records of the exact approved version must stand for this account and day before the provider is called: the APPROVAL and
    /// the SCOPE_CONFIRMATION. Nothing here writes either; an expired or missing one is a refusal, never a repair.
    /// </summary>
    private async Task RequireConfirmedScopeAsync(
        OperationCaller caller,
        OperationItem slot,
        OperationItem content,
        string accountId,
        CancellationToken ct
    )
    {
        if (approvals is not { Enabled: true })
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ScopeNotEnabled,
                "Confirming where and when this publishes is not available yet."
            );
        var verdict = await approvals.CheckScopeTargetAsync(
            caller.TenantId,
            caller.RelationshipId,
            content.ItemId,
            content.ApprovedVersionNo,
            slot.PlatformId ?? "",
            accountId,
            slot.StartDate ?? Today,
            ct
        );
        if (verdict.Unchanged)
            return;
        throw verdict.Reason switch
        {
            PublishGuardReasons.LinkMissing or "APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED" =>
                new AgentOperationException(
                    409,
                    AgentOperationCodes.NotApproved,
                    "This post needs the owner's approval again. Nothing was published."
                ),
            ApprovalActCodes.ScopeTargetChanged => new AgentOperationException(
                409,
                AgentOperationCodes.ScopeTargetChanged,
                "The account or the day changed since this was confirmed. Confirm it again. Nothing was published."
            ),
            _ => new AgentOperationException(
                409,
                SlotProposalCodes.NotConfirmed,
                "This post is not confirmed to publish yet. Nothing was published."
            ),
        };
    }

    /// <summary>
    /// The planner's slot (pack K K2) written by the scheduler as a proposal on the owner's calendar. It is not publishable until the owner
    /// or the named delegate confirms it with the scope act (singly or in a batch), and the owner can move it first. The scheduler can
    /// only write this slot: it never creates the APPROVAL or the SCOPE_CONFIRMATION. The same approved version and platform give the
    /// same slot, so a repeat of the proposal never moves what the owner has already moved.
    /// </summary>
    public async Task<ItemView> ProposeSlotAsync(
        OperationCaller caller,
        SlotProposal proposal,
        CancellationToken ct
    )
    {
        RequireScheduler();
        RequireSystemActor(caller);
        if (
            proposal.PlannerReason is not null
            && !SlotPlannerReasons.All.Contains(proposal.PlannerReason)
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That is not a reason the planner gives."
            );
        // A slot nobody can confirm is not written.
        if (approvals is not { Enabled: true })
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ScopeNotEnabled,
                "Confirming where and when this publishes is not available yet."
            );
        var (relationship, declaration) = await LoadAsync(caller, ct);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped, so nothing can be scheduled."
            );
        RefuseWhilePaused(relationship);
        var content = await RequireAsync(caller, proposal.ContentId, ct);
        if (
            content.Kind != OperationVocabulary.Kinds.Content
            || !content.IsApproved
            || content.ApprovedVersionNo != proposal.ContentVersion
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "Only the exact version the owner approved is planned."
            );
        // A cross-post is two items: an item approved for one platform is never planned for another.
        if (content.PlatformId is not null && content.PlatformId != proposal.PlatformId)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ScopeTargetChanged,
                "This was approved for another platform."
            );
        if (
            await approvals.FindLinkAsync(
                caller.TenantId,
                caller.RelationshipId,
                content.ItemId,
                content.ApprovedVersionNo,
                ct
            )
            is null
        )
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "The approval for this exact version is not recorded yet."
            );
        var steps = await approvals.StepsAsync(
            caller.TenantId,
            caller.RelationshipId,
            content.ItemId,
            content.ApprovedVersionNo,
            ct
        );
        if (steps.Blocked is "APPROVAL_EXPIRED" or "SCOPE_CONFIRMATION_EXPIRED")
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotApproved,
                "This approval has expired."
            );
        if (proposal.Date < Today)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "Choose today or a later day."
            );
        var items = await store.ListAsync(caller.TenantId, caller.RelationshipId, ct);
        var settings = await store.GetSettingsAsync(ct);
        var platforms = BuildPlatforms(
            declaration,
            items,
            await ConnectionsAsync(caller.TenantId, ct),
            settings
        );
        RequireGate(declaration, OperationVocabulary.Gates.Schedule, items, platforms);
        var platform =
            platforms.FirstOrDefault(value => value.PlatformId == proposal.PlatformId)
            ?? throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "That platform is not available."
            );
        if (platform.Presence != OperationVocabulary.Presence.ConnectedTested)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.NotConnected,
                $"Connect {platform.Label} first. It is tested before anything is scheduled.",
                "INDUCT"
            );
        var slotId = Derive(
            caller.RelationshipId,
            "slot-proposal",
            $"{content.ItemId:N}:{content.ApprovedVersionNo}:{proposal.PlatformId}"
        );
        var existing = await store.GetAsync(caller.TenantId, caller.RelationshipId, slotId, ct);
        if (existing is not null)
            return View(existing);
        if (content.ComponentId is not null)
        {
            var remaining = await limits.RemainingAsync(caller, ct);
            var committed = items.Count(item =>
                item.Kind == OperationVocabulary.Kinds.Slot
                && item.ComponentId == content.ComponentId
                && item.State == OperationVocabulary.States.Scheduled
            );
            if (
                remaining is null
                || !remaining.TryGetValue(content.ComponentId, out var left)
                || left - committed < 1
            )
                throw new AgentOperationException(
                    409,
                    AgentOperationCodes.LimitReached,
                    "The package has no posts left to schedule."
                );
        }
        var now = Now;
        var slot = new OperationItem(
            caller.TenantId,
            caller.RelationshipId,
            slotId,
            OperationVocabulary.Kinds.Slot,
            content.Layer,
            null,
            content.ItemId,
            content.Title,
            null,
            proposal.Date,
            null,
            OperationVocabulary.States.Scheduled,
            OperationVocabulary.AuthorStates.AgentSuggested,
            1,
            0,
            OperationVocabulary.Origins.Agent,
            null,
            (proposal.PlannerReason is null or SlotPlannerReasons.None)
                ? null
                : $"Moved by the planner: {proposal.PlannerReason}",
            null,
            proposal.PlatformId,
            content.ComponentId,
            JsonSerializer.SerializeToElement(
                new
                {
                    contentVersion = content.ApprovedVersionNo,
                    slotProposal = true,
                    proposedBy = caller.Actor,
                    plannerReason = proposal.PlannerReason ?? SlotPlannerReasons.None,
                }
            ),
            now,
            now,
            caller.Actor
        );
        if (!await store.InsertAsync(slot, ct))
            return View(
                await store.GetAsync(caller.TenantId, caller.RelationshipId, slotId, ct) ?? slot
            );
        return View(slot);
    }

    /// <summary>
    /// The scheduler's trigger at the slot (pack K section 2a): the same publish as the owner's click, run as the system actor. Every refusal
    /// of that path applies, and the slot must already carry the APPROVAL and the SCOPE_CONFIRMATION of exactly <paramref name="version"/>.
    /// <paramref name="itemId"/> names the slot, or the approved item that has exactly one scheduled slot for that version. A refusal is
    /// a typed result, not an error, and nothing was posted.
    /// </summary>
    public async Task<PublishDueResult> PublishDueAsync(
        OperationCaller caller,
        Guid itemId,
        int version,
        CancellationToken ct
    )
    {
        RequireScheduler();
        RequireSystemActor(caller);
        try
        {
            var item = await RequireAsync(caller, itemId, ct);
            var slot = item;
            if (item.Kind == OperationVocabulary.Kinds.Content)
            {
                var slots = (await store.ListAsync(caller.TenantId, caller.RelationshipId, ct))
                    .Where(value =>
                        value.Kind == OperationVocabulary.Kinds.Slot
                        && value.ParentId == item.ItemId
                        && value.State == OperationVocabulary.States.Scheduled
                        && ScheduledVersionOf(value) == version
                    )
                    .ToArray();
                slot =
                    slots.Length == 1
                        ? slots[0]
                        : throw new AgentOperationException(
                            409,
                            AgentOperationCodes.NotFound,
                            "There is not exactly one scheduled post for that version."
                        );
            }
            if (slot.Kind != OperationVocabulary.Kinds.Slot)
                throw new AgentOperationException(
                    400,
                    AgentOperationCodes.Invalid,
                    "That is not a scheduled post."
                );
            if (ScheduledVersionOf(slot) != version)
                throw new AgentOperationException(
                    409,
                    AgentOperationCodes.NotApproved,
                    "This post changed after it was approved."
                );
            // The slot's authorised window opens on its date, the same date comparison the schedule itself was accepted under: nothing is dispatched before it (G-34). Nothing here
            // changes what happens after it: approval validity and the reconciliation of a late dispatch stay exactly as they were.
            if (slot.StartDate is { } opens && Today < opens)
                throw new AgentOperationException(
                    409,
                    AgentOperationCodes.SlotNotDue,
                    "This post is not due yet, so nothing was published."
                );
            var published = await PublishCoreAsync(caller, slot.ItemId, true, ct);
            return new PublishDueResult(
                PublishDueResult.Published,
                null,
                published.Payload.ValueKind == JsonValueKind.Object
                && published.Payload.TryGetProperty("providerPostId", out var receipt)
                && receipt.ValueKind == JsonValueKind.String
                    ? receipt.GetString()
                    : null
            );
        }
        catch (AgentOperationException failure)
        {
            return new PublishDueResult(
                PublishDueResult.Refused,
                PublishDueCodes.Of(failure),
                null
            );
        }
    }

    // ───────────────────────── agent proposals ─────────────────────────

    /// <summary>
    /// Stores what an agent proposed as suggestions. Nothing is applied: a suggestion waits for the customer. A proposal
    /// is refused, with its reason, when it would reach a layer the customer has off, touch an item the customer owns,
    /// skip an unapproved level, carry failed review checks or read a source the Founder has not allowed. Until the
    /// business profile is complete (INDUCT ready) plans, drafts, slots, events, placeholders, goals and digests are refused
    /// with the gate code; profile labels, presence, findings and notes are still accepted (WC195-R015).
    /// </summary>
    public async Task<ProposalOutcome> ProposeAsync(
        OperationCaller caller,
        IReadOnlyList<OperationProposal> proposals,
        CancellationToken ct
    )
    {
        if (proposals.Count is 0 or > OperationVocabulary.MaximumProposalsPerCall)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "A call carries between 1 and 100 proposals."
            );
        var (relationship, declaration) = await LoadAsync(caller, ct);
        if (relationship.Stopped)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.Stopped,
                "This relationship is stopped."
            );
        RefuseWhilePaused(relationship);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        var settings = await store.GetSettingsAsync(ct);
        var items = (await store.ListAsync(caller.TenantId, caller.RelationshipId, ct)).ToList();
        var refused = new List<ProposalRefusal>();
        var stored = 0;
        var ledgerStored = 0;
        var profileIncomplete = false;
        if (
            requireProfileFirst
            && HasInduct(declaration)
            && proposals.Any(proposal => ProfileGatedKinds.Contains(proposal.Kind))
        )
        {
            var platforms = BuildPlatforms(
                declaration,
                items,
                await ConnectionsAsync(caller.TenantId, ct),
                settings
            );
            profileIncomplete =
                ReadinessOf("INDUCT", declaration, items, platforms).State != "READY";
            if (profileIncomplete)
            {
                await RaiseProfileIncompleteAsync(caller, ct);
                await PostProfileNoticeAsync(caller, ct);
            }
        }
        foreach (var proposal in proposals)
        {
            // WC213-R046: a prediction or lesson belongs to the improvement ledger. It is never stored as an item, so it can never reach the calendar.
            // With the ledger off the kind stays unknown to the intake and is refused as invalid, as before.
            if (
                governance is { LedgerEnabled: true }
                && OperationVocabulary.Kinds.LedgerRouted.Contains(proposal.Kind)
            )
            {
                var ledgerCode = await governance.RecordLedgerKindAsync(caller, proposal, ct);
                if (ledgerCode is null)
                {
                    stored++;
                    ledgerStored++;
                }
                else
                    refused.Add(new ProposalRefusal(proposal.ProposalKey, ledgerCode));
                continue;
            }
            if (profileIncomplete && ProfileGatedKinds.Contains(proposal.Kind))
            {
                refused.Add(
                    new ProposalRefusal(proposal.ProposalKey, AgentOperationCodes.GateBlocked)
                );
                continue;
            }
            // WC213-R028, R030, R031: with the memory switch on, provenance and a goal's baseline are required before anything is stored.
            if (
                governance is { ProvenanceRequired: true }
                && ProposalProvenanceRules.Check(proposal) is { } provenanceCode
            )
            {
                refused.Add(new ProposalRefusal(proposal.ProposalKey, provenanceCode));
                continue;
            }
            var code = Validate(
                proposal,
                caller.RelationshipId,
                declaration,
                state,
                settings,
                items
            );
            if (code is not null)
            {
                refused.Add(new ProposalRefusal(proposal.ProposalKey, code));
                continue;
            }
            var itemId =
                proposal.Kind == OperationVocabulary.Kinds.Goal
                    ? Derive(caller.RelationshipId, "goal", GoalSkillOf(proposal)!)
                    : Derive(
                        caller.RelationshipId,
                        "proposal",
                        $"{proposal.Kind}:{proposal.ProposalKey}"
                    );
            var existing = items.FirstOrDefault(item => item.ItemId == itemId);
            if (existing is not null)
            {
                if (proposal.Kind == OperationVocabulary.Kinds.Goal)
                {
                    stored += await ProposeGoalRevisionAsync(existing, proposal, ct);
                    continue;
                }
                if (!IsSuggestion(existing))
                {
                    refused.Add(
                        new ProposalRefusal(proposal.ProposalKey, AgentOperationCodes.CustomerOwned)
                    );
                    continue;
                }
            }
            var parentId =
                proposal.ParentProposalKey is null ? (Guid?)null
                : Guid.TryParse(proposal.ParentProposalKey, out var existingParent) ? existingParent
                : Derive(
                    caller.RelationshipId,
                    "proposal",
                    $"{OperationVocabulary.Kinds.PlanNode}:{proposal.ParentProposalKey}"
                );
            var now = Now;
            var payload = ProposalPin.Stamp(
                proposal.Payload ?? EmptyPayload,
                proposal.SkillVersion,
                proposal.SchemaDigest
            );
            var item = new OperationItem(
                caller.TenantId,
                caller.RelationshipId,
                itemId,
                proposal.Kind,
                proposal.Layer,
                proposal.LevelId,
                parentId,
                proposal.Title.Trim(),
                proposal.Body?.Trim(),
                proposal.StartDate,
                proposal.EndDate,
                proposal.Kind switch
                {
                    OperationVocabulary.Kinds.Event => OperationVocabulary.States.Suggested,
                    OperationVocabulary.Kinds.ProfileLabel => OperationVocabulary.States.Inferred,
                    _ => OperationVocabulary.States.Proposed,
                },
                OperationVocabulary.AuthorStates.AgentSuggested,
                1,
                0,
                OperationVocabulary.Origins.Agent,
                proposal.SourceRef,
                proposal.Reason,
                proposal.Confidence,
                proposal.PlatformId,
                proposal.ComponentId,
                payload,
                now,
                now,
                "AGENT"
            );
            if (existing is null)
            {
                if (!await store.InsertAsync(item, ct))
                    continue;
                items.Add(item);
            }
            else
            {
                var revised = item with
                {
                    VersionNo = existing.VersionNo + 1,
                    CreatedAt = existing.CreatedAt,
                };
                if (!await store.UpdateAsync(revised, existing.VersionNo, ct))
                    continue;
                items.Remove(existing);
                items.Add(revised);
            }
            stored++;
            if (proposal.Kind == OperationVocabulary.Kinds.Digest)
                await RaiseBehindPaceAsync(caller, payload, ct);
        }
        if (stored - ledgerStored > 0 && items.Any(OperationPlanRules.IsWaiting))
            await alerts.RaiseAsync(
                caller.TenantId,
                caller.RelationshipId,
                PlanAwaitingApprovalSignal,
                "HIGH",
                $"{Today:yyyy-MM-dd}",
                "Your plan has items waiting for your approval.",
                ct,
                "RELATIONSHIP",
                "OPERATIONS"
            );
        return new ProposalOutcome(stored, refused);
    }

    private async Task<int> ProposeGoalRevisionAsync(
        OperationItem existing,
        OperationProposal proposal,
        CancellationToken ct
    )
    {
        // A confirmed goal is the customer's; a revision is held as pending until the customer confirms it.
        if (
            existing.State
            is OperationVocabulary.States.PendingConfirmation
                or OperationVocabulary.States.Proposed
        )
            return 0;
        var fields = existing
            .Payload.EnumerateObject()
            .Where(property => property.Name != "pending")
            .ToDictionary(property => property.Name, property => property.Value);
        fields["pending"] = proposal.Payload!.Value;
        await SaveNextAsync(
            existing,
            value =>
                value with
                {
                    Payload = JsonSerializer.SerializeToElement(fields),
                    State = OperationVocabulary.States.PendingConfirmation,
                },
            "AGENT",
            ct
        );
        return 1;
    }

    private static string? GoalSkillOf(OperationProposal proposal) =>
        proposal.Payload is { ValueKind: JsonValueKind.Object } payload
        && payload.TryGetProperty("skillId", out var skill)
        && skill.ValueKind == JsonValueKind.String
            ? skill.GetString()
            : null;

    private static string? Validate(
        OperationProposal proposal,
        Guid relationshipId,
        ExperienceDeclaration declaration,
        RelationshipOperationState state,
        AgentOperationSettings settings,
        IReadOnlyList<OperationItem> items
    )
    {
        Guid? ParentIdOf(string? key) =>
            key is null ? null
            : Guid.TryParse(key, out var existing) ? existing
            : Derive(relationshipId, "proposal", $"{OperationVocabulary.Kinds.PlanNode}:{key}");

        if (
            !OperationVocabulary.Kinds.AgentProposable.Contains(proposal.Kind)
            || !OperationVocabulary.IsPlainText(proposal.ProposalKey, 120)
            || !OperationVocabulary.IsPlainText(
                proposal.Title,
                OperationVocabulary.MaximumTitleLength
            )
            || (
                proposal.Body is not null
                && !OperationVocabulary.IsPlainText(
                    proposal.Body,
                    OperationVocabulary.MaximumBodyLength
                )
            )
            || (
                proposal.Reason is not null
                && !OperationVocabulary.IsPlainText(proposal.Reason, 400)
            )
            || (
                proposal.SourceRef is not null
                && !OperationVocabulary.IsPlainText(proposal.SourceRef, 400)
            )
            || proposal.Confidence is < 0 or > 1
            || proposal.EndDate < proposal.StartDate
        )
            return AgentOperationCodes.Invalid;
        if (proposal.Layer is not null)
        {
            if (!LayerKnown(declaration, state, proposal.Layer))
                return AgentOperationCodes.UnknownLayer;
            // Nothing is suggested on a layer the customer has off, and a sensitive layer starts off (MD4, C-061).
            if (!LayerOn(declaration, state, proposal.Layer))
                return AgentOperationCodes.LayerOff;
        }
        if (
            proposal.PlatformId is not null
            && !declaration.Platforms.Any(platform => platform.PlatformId == proposal.PlatformId)
        )
            return AgentOperationCodes.Invalid;
        if (
            proposal.ComponentId is not null
            && !declaration.Components.Any(component =>
                component.ComponentId == proposal.ComponentId
            )
        )
            return AgentOperationCodes.Invalid;
        switch (proposal.Kind)
        {
            case OperationVocabulary.Kinds.Event:
                if (
                    proposal.Layer is null
                    || proposal.StartDate is null
                    || proposal.SourceRef is null
                    || proposal.Reason is null
                    || proposal.Confidence is null
                )
                    return AgentOperationCodes.Invalid;
                break;
            case OperationVocabulary.Kinds.PlanNode:
            {
                var index = LevelIndex(declaration, proposal.LevelId);
                if (index < 0)
                    return AgentOperationCodes.Invalid;
                if (index > 0)
                {
                    var parentId = ParentIdOf(proposal.ParentProposalKey);
                    var parent = parentId is null
                        ? null
                        : items.FirstOrDefault(item =>
                            item.Kind == OperationVocabulary.Kinds.PlanNode
                            && item.ItemId == parentId
                        );
                    if (parent is null || LevelIndex(declaration, parent.LevelId) != index - 1)
                        return AgentOperationCodes.Invalid;
                    if (!parent.IsApproved)
                        return AgentOperationCodes.ParentNotApproved;
                }
                break;
            }
            case OperationVocabulary.Kinds.Content:
                if (
                    proposal.PlatformId is null
                    || !ReviewChecksPassed(proposal.Payload ?? EmptyPayload)
                )
                    return "OPERATION_REVIEW_CHECKS_FAILED";
                break;
            case OperationVocabulary.Kinds.Finding:
                if (proposal.SourceRef is null || proposal.Reason is null)
                    return AgentOperationCodes.Invalid;
                if (
                    proposal.Payload is { ValueKind: JsonValueKind.Object } findingPayload
                    && findingPayload.TryGetProperty("basis", out var basis)
                    && basis.GetString() == "REGISTRY"
                    && !settings.RegistryReadsEnabled
                )
                    return AgentOperationCodes.NotEnabled;
                break;
            case OperationVocabulary.Kinds.Goal:
                if (
                    GoalSkillOf(proposal) is not { } skill
                    || !declaration.Cadence.Any(cadence => cadence.SkillId == skill)
                )
                    return AgentOperationCodes.Invalid;
                break;
        }
        return null;
    }

    private async Task RaiseBehindPaceAsync(
        OperationCaller caller,
        JsonElement payload,
        CancellationToken ct
    )
    {
        if (
            payload.ValueKind != JsonValueKind.Object
            || !payload.TryGetProperty("behindPace", out var behind)
            || behind.ValueKind != JsonValueKind.Array
        )
            return;
        foreach (
            var skill in behind
                .EnumerateArray()
                .Where(value => value.ValueKind == JsonValueKind.String)
                .Select(value => value.GetString()!)
                .Take(8)
        )
            await alerts.RaiseAsync(
                caller.TenantId,
                caller.RelationshipId,
                "GOAL_BEHIND_PACE",
                "WARNING",
                $"pace-{skill}-{Today:yyyyMM}",
                "A goal is behind pace this month.",
                ct
            );
    }

    // ───────────────────────── conversation allowance ─────────────────────────

    /// <summary>Counts one chat against the package allowance. At the limit it says so plainly and counts nothing.</summary>
    public async Task<ChatAllowanceView> RecordChatAsync(
        OperationCaller caller,
        CancellationToken ct
    )
    {
        var (relationship, _) = await LoadAsync(caller, ct);
        var settings = await store.GetSettingsAsync(ct);
        var state = await store.GetStateAsync(caller.TenantId, caller.RelationshipId, Now, ct);
        var current = ChatsOf(settings, relationship, state);
        if (current.Reached)
            throw new AgentOperationException(
                409,
                AgentOperationCodes.ChatLimitReached,
                "You have used all the conversations in your package for now. Your work and approvals are still available."
            );
        state = state with { ChatsUsed = state.ChatsUsed + 1, UpdatedAt = Now };
        await store.SaveStateAsync(state, ct);
        var after = ChatsOf(settings, relationship, state);
        if (after.Remaining * 10 <= after.Allowed && current.Remaining * 10 > current.Allowed)
            await alerts.RaiseAsync(
                caller.TenantId,
                caller.RelationshipId,
                "CHAT_ALLOWANCE_LOW",
                "WARNING",
                $"chats-{Today:yyyyMM}",
                "Your conversation allowance is nearly used.",
                ct
            );
        return after;
    }

    // ───────────────────────── Founder settings and measures ─────────────────────────

    public Task<AgentOperationSettings> GetSettingsAsync(CancellationToken ct) =>
        store.GetSettingsAsync(ct);

    public async Task<AgentOperationSettings> SaveSettingsAsync(
        string actor,
        AgentOperationSettings settings,
        CancellationToken ct
    )
    {
        if (
            settings.ChatAllowanceDefault is < 1 or > OperationVocabulary.MaximumChatAllowance
            || settings.ChatAllowanceByProfessionalType.Count > 50
            || settings.ChatAllowanceByProfessionalType.Any(pair =>
                !OperationVocabulary.IsPlainText(pair.Key, 100)
                || pair.Value is < 1 or > OperationVocabulary.MaximumChatAllowance
            )
            || settings.SandboxAccountIds.Count > 20
            || settings.SandboxAccountIds.Any(id => !OperationVocabulary.IsPlainText(id, 100))
        )
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "The conversation allowance must be a whole number from 1 to 1,000,000."
            );
        // The sandbox limit is lifted only after the engine is seen refusing evidence that does not exist (CE-2 canary).
        if (
            !settings.PublishSandboxOnly
            && !(guard is { Enabled: true } && await guard.CanaryDeniesFabricatedEvidenceAsync(ct))
        )
            throw new AgentOperationException(
                409,
                PublishGuardCodes.EvidenceVerificationRequired,
                "Publishing stays limited to test accounts until the Constitutional Engine is proven to verify approval evidence."
            );
        await store.SaveSettingsAsync(settings, actor, ct);
        return settings;
    }

    public async Task<ShareView> GetShareAsync(DateOnly from, DateOnly to, CancellationToken ct)
    {
        if (to < from || to.DayNumber - from.DayNumber > 366)
            throw new AgentOperationException(
                400,
                AgentOperationCodes.Invalid,
                "The date range is not valid."
            );
        var counters = await store.CountersAsync(from, to, ct);
        var routes = counters
            .Where(counter => counter.Metric.StartsWith("ROUTE_", StringComparison.Ordinal))
            .ToArray();
        static double? Share(int asked, int accepted, int tool) =>
            asked + accepted + tool == 0
                ? null
                : Math.Round((double)(asked + accepted) / (asked + accepted + tool), 4);
        var days = routes
            .GroupBy(counter => counter.Day)
            .OrderBy(group => group.Key)
            .Select(group =>
            {
                var asked = group
                    .Where(counter => counter.Metric == OperationMetrics.RouteAsked)
                    .Sum(counter => counter.Count);
                var accepted = group
                    .Where(counter => counter.Metric == OperationMetrics.RouteAccepted)
                    .Sum(counter => counter.Count);
                var tool = group
                    .Where(counter => counter.Metric == OperationMetrics.RouteTool)
                    .Sum(counter => counter.Count);
                return new ShareDay(group.Key, asked, accepted, tool, Share(asked, accepted, tool));
            })
            .ToArray();
        return new ShareView(
            SchemaVersion,
            days,
            routes.Select(counter => counter.RelationshipRef).Distinct().Count(),
            Share(
                days.Sum(day => day.Asked),
                days.Sum(day => day.Accepted),
                days.Sum(day => day.Tool)
            )
        );
    }

    public async Task<IReadOnlyList<AttentionRow>> GetAttentionAsync(
        DateOnly from,
        DateOnly to,
        CancellationToken ct
    ) =>
        (await store.CountersAsync(from, to, ct))
            .Where(counter =>
                counter.Metric
                    is OperationMetrics.PublishFailed
                        or OperationMetrics.ConnectionRepair
            )
            .GroupBy(counter => (counter.RelationshipRef, counter.Metric))
            .Select(group => new AttentionRow(
                group.Key.RelationshipRef,
                group.Key.Metric,
                group.Sum(counter => counter.Count),
                group.Max(counter => counter.Day)
            ))
            .OrderByDescending(row => row.LastDay)
            .ToArray();
}
