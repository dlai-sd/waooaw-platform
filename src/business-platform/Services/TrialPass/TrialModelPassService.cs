// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.5 and architecture/reference/components/ai-native-trial-trial-pass-proposal.md (WC220-R016, R018, R067)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §3 SD-8 (WC225-R032)
// Constitutional basis: C-001, C-023, C-059, C-063, C-078, C-101

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

public sealed class TrialModelPassException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public static class TrialModelPassCodes
{
    public const string RequestInvalid = "TRIAL_PASS_REQUEST_INVALID";
    public const string Off = "TRIAL_PASS_OFF";
    public const string LayerUnknown = "TRIAL_PASS_LAYER_UNKNOWN";
    public const string ParentUnknown = "TRIAL_PASS_PARENT_UNKNOWN";
    public const string NotTrial = "TRIAL_PASS_NOT_TRIAL";
    public const string NotEmployed = "TRIAL_PASS_NOT_EMPLOYED";
    public const string NotHireProfiling = "HIRE_PASS_NOT_PROFILING";
    public const string Stopped = "TRIAL_PASS_STOPPED";
    public const string ReservationUnproven = "TRIAL_PASS_RESERVATION_UNPROVEN";
    public const string CeilingAboveReservation = "TRIAL_PASS_CEILING_ABOVE_RESERVATION";
    public const string CeilingTooHigh = "TRIAL_PASS_CEILING_TOO_HIGH";
    public const string AlreadyUsed = "TRIAL_PASS_ALREADY_USED";
    public const string Tampered = "TRIAL_PASS_TAMPERED";
    public const string Expired = "TRIAL_PASS_EXPIRED";
    public const string Replayed = "TRIAL_PASS_REPLAYED";
    public const string CeilingExceeded = "TRIAL_PASS_CEILING_EXCEEDED";
    public const string ScopeMismatch = "TRIAL_PASS_SCOPE_MISMATCH";
    public const string LayerDigestMismatch = "TRIAL_PASS_LAYER_DIGEST_MISMATCH";
    public const string PromptTooLong = "TRIAL_PASS_PROMPT_TOO_LONG";

    /// <summary>The pass names a reasoner text that carries the owner points while the platform is not recording what the owner states.</summary>
    public const string LayerNotEnabled = "TRIAL_PASS_LAYER_NOT_ENABLED";
}

/// <summary>The settings of the pass. Everything is off or the stricter value unless the setting says otherwise.</summary>
public sealed record TrialModelPassOptions(
    bool PlannerOn,
    bool PassOn,
    long MaximumCeilingPaise,
    TimeSpan Lifetime,
    bool OwnerMemoryOn = false
)
{
    public const string MaximumKey = "TrialModelPass:MaximumCeilingPaise";
    public const long DefaultMaximumCeilingPaise = 1000;
    public static readonly TimeSpan DefaultLifetime = TimeSpan.FromSeconds(120);

    public static TrialModelPassOptions From(IConfiguration configuration) =>
        new(
            TrialPlannerSwitches.PlannerOn(configuration),
            TrialPlannerSwitches.On(configuration, TrialPlannerSwitches.ModelPassKey),
            long.TryParse(configuration[MaximumKey], out var maximum) && maximum is > 0 and <= 20000
                ? maximum
                : DefaultMaximumCeilingPaise,
            DefaultLifetime,
            MemorySwitches.On(configuration, MemorySwitches.OwnerStatements)
        );

    public bool Enabled => PlannerOn && PassOn;
}

public sealed record TrialModelPassRequest(
    Guid TenantId,
    Guid RelationshipId,
    Guid ParentMandateId,
    string ParentMandateDigest,
    string TurnId,
    Guid InvocationId,
    int StepNumber,
    string ToolRequestId,
    Guid ReservationId,
    long ReservedPaise,
    string Layer,
    string EngagementKind = TrialModelPassService.TrialKind,
    Guid? ExecutionRef = null
);

public sealed record TrialModelPassRecord(
    Guid PassId,
    Guid TenantId,
    Guid RelationshipId,
    string TurnId,
    Guid ReservationId,
    long CeilingPaise,
    string MandateDigest,
    string MandateJson,
    DateTimeOffset ExpiresAt,
    string State,
    DateTimeOffset CreatedAt,
    Guid? ConsumedExecutionId = null
)
{
    public const string Minted = "MINTED";
    public const string Consumed = "CONSUMED";
}

/// <summary>Which step of the one governed generation a pass is being asked for. Only the reserve step uses the pass up.</summary>
public enum TrialPassInferencePhase
{
    /// <summary>Read the binding: the pass is minted and in force, or already used by this same execution.</summary>
    Resolve,

    /// <summary>Reconcile: the pass is the one minted, whatever its state or age (a read that answers nothing is not a use).</summary>
    Inspect,

    /// <summary>Settle, release or reconcile: the pass was used by exactly this execution (financial steps stay possible after the pass expires).</summary>
    Settle,
}

/// <summary>What a pass proves for one generation: the stored pass, the layer it names as published now, the prompt text the provider receives, and the one digest of that text.</summary>
public sealed record TrialPassInferenceGrant(
    TrialModelPassRecord Record,
    JsonObject Mandate,
    PromptLayer Layer,
    string PromptDigest,
    string PromptText
);

/// <summary>
/// The domain (L3) prompt layer an employed engagement pinned at hire, or null when it pinned none. A retired layer is still served to the
/// engagement that pinned it; a pin whose digest no longer matches the stored layer is refused, never served.
/// </summary>
public interface IDomainLayerSource
{
    Task<PromptLayer?> FindPinnedL3Async(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

public sealed record TrialModelPassIssued(
    Guid PassId,
    JsonObject Mandate,
    long CeilingPaise,
    DateTimeOffset ExpiresAt
);

public sealed record TrialPassParent(JsonObject Mandate, bool RelationshipStopped);

/// <summary>The parent mandate the trial turn carries: the TRIAL_ADVISORY mandate Business Platform resolved for the turn.</summary>
public interface ITrialPassParents
{
    Task<TrialPassParent?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid mandateId,
        CancellationToken ct
    );
}

/// <summary>The published prompt layer a pass may name. Only the planner's own layer pin is ever asked for.</summary>
public interface ITrialPassLayers
{
    Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct);
}

/// <summary>Whether a spend reservation really exists for this relationship, and how many paise it holds. Null is no such reservation.</summary>
public interface ITrialReservationProof
{
    Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    );
}

/// <summary>WC236: the same proof, asked of the relationship's per-hire setup grant account instead of its trial account.</summary>
public interface IHireReservationProof : ITrialReservationProof { }

/// <summary>For hosts with no billing client: no hire pass can be minted.</summary>
public sealed class UnconfiguredHireReservationProof : IHireReservationProof
{
    public Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    ) => Task.FromResult<long?>(null);
}

/// <summary>For tests and hosts with no billing client: no pass can be minted, because the pass never relies on the caller's word for a reservation.</summary>
public sealed class UnconfiguredTrialReservationProof : ITrialReservationProof
{
    public Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    ) => Task.FromResult<long?>(null);
}

public interface ITrialModelPassStore
{
    Task<TrialModelPassRecord?> FindByTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        string turnId,
        CancellationToken ct
    );

    Task<TrialModelPassRecord?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        CancellationToken ct
    );

    /// <summary>False when a pass for this turn already exists.</summary>
    Task<bool> TryAddAsync(TrialModelPassRecord record, CancellationToken ct);

    /// <summary>Marks the pass used, once: false for a pass that is not minted, is expired, or was already used.</summary>
    Task<bool> TryConsumeAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        DateTimeOffset now,
        CancellationToken ct
    );

    /// <summary>Marks the pass used by one generation execution, once, in one statement: false for a pass that is not minted, is expired, or was already used.</summary>
    Task<bool> TryConsumeForExecutionAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        Guid executionId,
        DateTimeOffset now,
        CancellationToken ct
    );
}

/// <summary>
/// A trial-only model pass: the one thing that lets the trial planner think with the model inside the trial's own 200 rupees. It is minted only while
/// the Founder switches trial_planner_enabled and trial_model_pass_enabled are both on, for a relationship in a live trial, for one turn, for the
/// planner's own prompt layer, with the paise the planner has already reserved as its ceiling and a short life. It carries the same mandate digest as
/// the mandates Business Platform resolves for a conversation, is stored once per turn, and is accepted once: a second use, an expired or altered pass
/// and a call above the ceiling are all refused. AI Runtime still verifies it here before it reserves and before it generates.
/// </summary>
public sealed class TrialModelPassService(
    Func<TrialModelPassOptions> optionsSource,
    ITrialPassParents parents,
    ITrialPassLayers layers,
    ITrialReservationProof reservations,
    ITrialModelPassStore store,
    TimeProvider clock,
    IEmployedReservationProof? employedReservations = null,
    IDomainLayerSource? domainLayers = null,
    IActiveGoalCheck? activeGoals = null,
    IHireReservationProof? hireReservations = null
)
{
    // Read on every call, so a Founder switch turned off stops the next mint or check.
    private TrialModelPassOptions options => optionsSource();

    /// <summary>The longest system prompt the AI Runtime accepts; a composed prompt past it is refused, never cut.</summary>
    public const int MaximumPromptLength = 32_000;
    public const string ReasonerLayerName = "professional_reasoner";

    /// <summary>
    /// The text the provider receives for a pass. Only the employed reasoner's pass is composed: the engagement's pinned domain (L3) expertise
    /// comes first and the reasoner's own (L4) instructions follow, joined as the prompt composer joins layers. With no L3 pinned, or for any
    /// other layer (the guard classifier, the trial planner), the text is the named layer's own, so a profession without a domain layer is unchanged.
    /// </summary>
    private async Task<string> PromptTextAsync(
        Guid tenantId,
        Guid relationshipId,
        PromptLayer layer,
        (string Name, int Version) named,
        bool employed,
        CancellationToken ct
    )
    {
        if (!employed || named.Name != ReasonerLayerName || domainLayers is null)
            return layer.Text;
        var domain = await domainLayers.FindPinnedL3Async(tenantId, relationshipId, ct);
        if (domain is null)
            return layer.Text;
        var composed = domain.Text + "\n\n" + layer.Text;
        if (composed.Length > MaximumPromptLength)
            throw new TrialModelPassException(TrialModelPassCodes.PromptTooLong);
        return composed;
    }

    public const string LayerName = "skill_trial_planner";
    public const int LayerVersion = 1;
    public const string LayerPin = "skill_trial_planner@1";

    // WC222-R001: the one other layer a pass may name is the read-only free-text reader's. Each pin carries its own name and version; any other pin is refused.
    public const string ReaderLayerName = "skill_trial_reader";
    public const int ReaderLayerVersion = 1;
    public const string ReaderLayerPin = "skill_trial_reader@1";

    // WC223-R002: version 2 adds the model's pick of the next piece to ask. Version 1 stays accepted so a rollback is a setting change.
    public const int ReaderLayerVersion2 = 2;
    public const string ReaderLayerPin2 = "skill_trial_reader@2";

    // WC235-R005: the reply composer's layer, the third layer a trial pass may name. It writes the owner's reply from the agent's draft; it never decides.
    public const string ComposerLayerName = "skill_trial_composer";
    public const int ComposerLayerVersion = 1;
    public const string ComposerLayerPin = "skill_trial_composer@1";

    private static readonly IReadOnlyDictionary<string, (string Name, int Version)> AllowedLayers =
        new Dictionary<string, (string Name, int Version)>(StringComparer.Ordinal)
        {
            [ComposerLayerPin] = (ComposerLayerName, ComposerLayerVersion),
            [LayerPin] = (LayerName, LayerVersion),
            [ReaderLayerPin] = (ReaderLayerName, ReaderLayerVersion),
            [ReaderLayerPin2] = (ReaderLayerName, ReaderLayerVersion2),
        };

    // WC225-R032: an employed professional's reasoning loop is the same pass under the same scrubbed kind, with its own two prompt layers and purpose.
    public const string TrialKind = "TRIAL";
    public const string EmployedKind = "EMPLOYED";

    // WC236-R002/R003: a hire's advice-only profiling turn. It uses the trial's layers and model policy but is its own kind: its parent is the hire advisory
    // mandate (Active, Live, not stopped), its reservation is proven on the relationship's per-hire setup grant, and it is recorded under its own action name.
    public const string HireProfilingKind = "HIRE_PROFILING";
    public const string HirePurpose = "HIRE_PROFILING_THINKING";
    public const string ReasonerLayerPin = "professional_reasoner@1";
    public const string GuardLayerPin = "professional_guard@1";
    public const string EmployedPurpose = "PROFESSIONAL_REASONING";

    // WC-227: the lean reasoner (6) and the same text with the owner points (7), and the revised guard (5), are named like the reader's version 2: each pin carries
    // its own name and version, the earlier pins stay accepted so a rollback is a setting change, and a layer is served only once it is published.
    public const string ReasonerLayerPin6 = "professional_reasoner@6";
    public const string ReasonerOwnerPointsLayerPin7 = "professional_reasoner@7";
    public const string GuardLayerPin5 = "professional_guard@5";

    // WC-228: the goal-led reasoner (10) and its guard (6) are served only to a relationship that holds an active, owner-confirmed goal in the platform's own records.
    public const string ReasonerGoalLayerPin10 = "professional_reasoner@10";
    public const string GuardGoalLayerPin6 = "professional_guard@6";

    // WC-228 A3: guard 7 is 6 with the difference between a promise and a hedged recommendation or a division of effort. Same refusal rule; 6 stays accepted so a rollback is a setting change.
    public const string GuardGoalLayerPin7 = "professional_guard@7";

    // WC-228 C7 corrections (F1 to F3): the goal-led reasoner 11 keeps the same guard and the same refusal rule; 10 stays accepted so a rollback is a setting change.
    public const string ReasonerGoalLayerPin11 = "professional_reasoner@11";

    // WC-228 expertise: reasoner 12 reads the `expertise` member of the request (admitted skill guidance, advice only). Same guard, same refusal rule; 10 and 11 stay accepted.
    public const string ReasonerGoalLayerPin12 = "professional_reasoner@12";

    // WC-228 E0: reasoner 13 is 12 with the owner points restored for a goal-led relationship, exact refusal notes and exact key spellings. Same guard; 10 to 12 stay accepted.
    public const string ReasonerGoalLayerPin13 = "professional_reasoner@13";

    // WC-228 direction 22845: reasoner 14 is 13 simplified (concern and objectives first, expertise by judgement, skills as capabilities, advice never waits for an action). Same guard; 10 to 13 stay accepted.
    public const string ReasonerGoalLayerPin14 = "professional_reasoner@14";

    // WC-228 direction 22858: reasoner 15 is 14 with the owner's concern answered from what is already held (including what the owner reported) before any work is proposed, future recommendations kept apart from proposals, and schemaVersion always stated. Same guard; 10 to 14 stay accepted.
    public const string ReasonerGoalLayerPin15 = "professional_reasoner@15";

    private static readonly IReadOnlySet<string> GoalLedPins = new HashSet<string>(
        [
            ReasonerGoalLayerPin10,
            ReasonerGoalLayerPin11,
            ReasonerGoalLayerPin12,
            ReasonerGoalLayerPin13,
            ReasonerGoalLayerPin14,
            ReasonerGoalLayerPin15,
            GuardGoalLayerPin6,
            GuardGoalLayerPin7,
        ],
        StringComparer.Ordinal
    );

    private static readonly IReadOnlyDictionary<string, (string Name, int Version)> EmployedLayers =
        new Dictionary<string, (string Name, int Version)>(StringComparer.Ordinal)
        {
            [ReasonerLayerPin] = ("professional_reasoner", 1),
            [GuardLayerPin] = ("professional_guard", 1),
            [ReasonerLayerPin6] = ("professional_reasoner", 6),
            [ReasonerOwnerPointsLayerPin7] = ("professional_reasoner", 7),
            [GuardLayerPin5] = ("professional_guard", 5),
            [ReasonerGoalLayerPin10] = ("professional_reasoner", 10),
            [ReasonerGoalLayerPin11] = ("professional_reasoner", 11),
            [ReasonerGoalLayerPin12] = ("professional_reasoner", 12),
            [ReasonerGoalLayerPin13] = ("professional_reasoner", 13),
            [ReasonerGoalLayerPin14] = ("professional_reasoner", 14),
            [ReasonerGoalLayerPin15] = ("professional_reasoner", 15),
            [GuardGoalLayerPin6] = ("professional_guard", 6),
            [GuardGoalLayerPin7] = ("professional_guard", 7),
        };

    private static IReadOnlyDictionary<string, (string Name, int Version)> LayersFor(
        bool employed
    ) => employed ? EmployedLayers : AllowedLayers;

    public const string GovernedAction = "llm.complete";
    public const string Purpose = "TRIAL_PLANNER_THINKING";
    public const string Kind = "SKILL_COMPLETION";

    public async Task<TrialModelPassIssued> MintAsync(
        TrialModelPassRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            throw new TrialModelPassException(TrialModelPassCodes.Off);
        if (request.EngagementKind is not (TrialKind or EmployedKind or HireProfilingKind))
            throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);
        var employed = request.EngagementKind == EmployedKind;
        var hire = request.EngagementKind == HireProfilingKind;
        if (!LayersFor(employed).TryGetValue(request.Layer, out var wanted))
            throw new TrialModelPassException(TrialModelPassCodes.LayerUnknown);
        // The text that carries the owner points is served only while the platform records what the owner states: the two can never disagree.
        if (employed && request.Layer == ReasonerOwnerPointsLayerPin7 && !options.OwnerMemoryOn)
            throw new TrialModelPassException(TrialModelPassCodes.LayerNotEnabled);
        // The goal-led layers are served only where this relationship holds an active owner-confirmed goal, read from the platform's own records; with no way to
        // check, they are not served.
        if (
            employed
            && GoalLedPins.Contains(request.Layer)
            && (
                activeGoals is null
                || !await activeGoals.HasActiveGoalAsync(
                    request.TenantId,
                    request.RelationshipId,
                    ct
                )
            )
        )
            throw new TrialModelPassException(TrialModelPassCodes.LayerNotEnabled);
        if (request.ReservedPaise <= 0 || request.StepNumber is < 1 or > 12)
            throw new TrialModelPassException(TrialModelPassCodes.RequestInvalid);
        var now = clock.GetUtcNow();

        var existing = await store.FindByTurnAsync(
            request.TenantId,
            request.RelationshipId,
            request.TurnId,
            ct
        );
        if (existing is not null)
        {
            // The same turn asking again gets the same live pass back; a used or expired one is never reissued.
            if (
                existing.State != TrialModelPassRecord.Minted
                || existing.ExpiresAt <= now
                || existing.ReservationId != request.ReservationId
            )
                throw new TrialModelPassException(TrialModelPassCodes.AlreadyUsed);
            return Issued(existing);
        }

        var parent =
            await parents.FindAsync(
                request.TenantId,
                request.RelationshipId,
                request.ParentMandateId,
                ct
            ) ?? throw new TrialModelPassException(TrialModelPassCodes.ParentUnknown);
        if (Text(parent.Mandate, "mandateDigest") != request.ParentMandateDigest)
            throw new TrialModelPassException(TrialModelPassCodes.ParentUnknown);
        if (parent.RelationshipStopped || parent.Mandate["stopped"]?.GetValue<bool>() != false)
            throw new TrialModelPassException(TrialModelPassCodes.Stopped);
        var advisoryParent = IsHireAdvisory(parent.Mandate);
        if (
            Text(parent.Mandate, "relationshipLifecycle") != LifecycleFor(employed || hire)
            || Text(parent.Mandate, "engagementMode") != ModeFor(employed || hire)
            // The hire's advice-only envelope is minted only under the hire kind, and the hire kind only under it: the employed allowance and the
            // setup grant are never interchangeable.
            || (hire && !advisoryParent)
            || (employed && advisoryParent)
        )
            throw new TrialModelPassException(
                hire
                    ? TrialModelPassCodes.NotHireProfiling
                    : employed
                        ? TrialModelPassCodes.NotEmployed
                        : TrialModelPassCodes.NotTrial
            );

        var layer =
            await layers.FindAsync(wanted.Name, wanted.Version, ct)
            ?? throw new TrialModelPassException(TrialModelPassCodes.LayerUnknown);
        if (layer.Status != "PUBLISHED")
            throw new TrialModelPassException(TrialModelPassCodes.LayerUnknown);

        var held =
            await HeldAsync(request, parent, employed, hire, ct)
            ?? throw new TrialModelPassException(TrialModelPassCodes.ReservationUnproven);
        if (request.ReservedPaise > held)
            throw new TrialModelPassException(TrialModelPassCodes.CeilingAboveReservation);
        if (request.ReservedPaise > options.MaximumCeilingPaise)
            throw new TrialModelPassException(TrialModelPassCodes.CeilingTooHigh);

        var passId = InferenceKindAdmission.NameBased(
            $"waooaw:trial-pass:{request.RelationshipId:D}:{request.TurnId}"
        );
        var expires = now + options.Lifetime;
        var promptText = await PromptTextAsync(
            request.TenantId,
            request.RelationshipId,
            layer,
            wanted,
            employed,
            ct
        );
        var mandate = Build(
            request,
            parent.Mandate,
            promptText,
            passId,
            expires,
            now,
            wanted,
            employed,
            hire
        );
        var record = new TrialModelPassRecord(
            passId,
            request.TenantId,
            request.RelationshipId,
            request.TurnId,
            request.ReservationId,
            request.ReservedPaise,
            Text(mandate, "mandateDigest")!,
            mandate.ToJsonString(),
            expires,
            TrialModelPassRecord.Minted,
            now
        );
        if (!await store.TryAddAsync(record, ct))
            throw new TrialModelPassException(TrialModelPassCodes.AlreadyUsed);
        return Issued(record);
    }

    /// <summary>What AI Runtime asks before it reserves (consume false) and as it dispatches (consume true): the pass is exactly the one issued, in force, in scope and not above its ceiling.</summary>
    public async Task VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        JsonObject presented,
        long requestedPaise,
        bool consume,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            throw new TrialModelPassException(TrialModelPassCodes.Off);
        var now = clock.GetUtcNow();
        if (
            presented["trialPass"] is not JsonObject terms
            || !Guid.TryParse(Text(presented, "mandateId"), out var passId)
            || Text(presented, "mandateDigest") != DigestOf(presented)
        )
            throw new TrialModelPassException(TrialModelPassCodes.Tampered);
        var record =
            await store.FindAsync(tenantId, relationshipId, passId, ct)
            ?? throw new TrialModelPassException(TrialModelPassCodes.Tampered);
        if (
            record.MandateDigest != Text(presented, "mandateDigest")
            || Text(presented, "tenantId") != tenantId.ToString("D")
            || Text(presented, "relationshipId") != relationshipId.ToString("D")
        )
            throw new TrialModelPassException(TrialModelPassCodes.Tampered);
        var operation = presented["conversationOperation"] as JsonObject;
        if (
            Text(operation, "kind") != Kind
            || Text(operation, "governedAction") != GovernedAction
            || Text(terms, "layer") is not { } pin
            || !LayersFor(Text(terms, "engagementKind") == EmployedKind)
                .TryGetValue(pin, out var named)
            || (
                Text(terms, "engagementKind") == EmployedKind
                && Text(presented, "operationalPurpose") != EmployedPurpose
            )
            || (
                Text(terms, "engagementKind") == HireProfilingKind
                && Text(presented, "operationalPurpose") != HirePurpose
            )
            || Text(operation?["promptPolicy"] as JsonObject, "ref") != named.Name
            || presented["permittedActions"] is not JsonArray { Count: 1 } actions
            || actions[0]?.GetValue<string>() != GovernedAction
        )
            throw new TrialModelPassException(TrialModelPassCodes.ScopeMismatch);
        if (record.ExpiresAt <= now)
            throw new TrialModelPassException(TrialModelPassCodes.Expired);
        if (requestedPaise > record.CeilingPaise || requestedPaise < 0)
            throw new TrialModelPassException(TrialModelPassCodes.CeilingExceeded);
        if (record.State != TrialModelPassRecord.Minted)
            throw new TrialModelPassException(TrialModelPassCodes.Replayed);
        if (consume && !await store.TryConsumeAsync(tenantId, relationshipId, passId, now, ct))
            throw new TrialModelPassException(TrialModelPassCodes.Replayed);
    }

    /// <summary>
    /// The prompt wrapper the pass's layer is sent under. The one prompt digest of a pass layer (the value in the pass, in the binding and
    /// recomputed by AI Runtime's provider before it sends the prompt) is the digest of the artifact {schemaVersion, systemPrompt, wrapper} with this wrapper.
    /// </summary>
    public const string PromptWrapper = "RAW_SYSTEM_DOUBLE_NEWLINE";

    public const string ModelPolicyRef = "trial-planner-model";
    public const string ModelPolicyVersion = "1";

    /// <summary>The digest of the layer's prompt artifact: sha256 of the compact, key-sorted JSON AI Runtime's canonical() writes for the same artifact.</summary>
    public static string ArtifactDigest(string systemPrompt) =>
        Digest(ArtifactCanonical(systemPrompt));

    /// <summary>Written by hand so that every character is written as Python's json.dumps(sort_keys, compact, ensure_ascii=False) writes it, whatever the encoder default.</summary>
    internal static string ArtifactCanonical(string systemPrompt)
    {
        var builder = new StringBuilder("{\"schemaVersion\":\"1.0\",\"systemPrompt\":\"");
        foreach (var character in systemPrompt)
        {
            switch (character)
            {
                case '"':
                    builder.Append("\\\"");
                    break;
                case '\\':
                    builder.Append("\\\\");
                    break;
                case '\n':
                    builder.Append("\\n");
                    break;
                case '\r':
                    builder.Append("\\r");
                    break;
                case '\t':
                    builder.Append("\\t");
                    break;
                case '\b':
                    builder.Append("\\b");
                    break;
                case '\f':
                    builder.Append("\\f");
                    break;
                case < ' ':
                    builder.Append("\\u").Append(((int)character).ToString("x4"));
                    break;
                default:
                    builder.Append(character);
                    break;
            }
        }
        return builder.Append("\",\"wrapper\":\"").Append(PromptWrapper).Append("\"}").ToString();
    }

    /// <summary>
    /// A pass as sufficient authority for one governed generation, and nothing else: the pass is read from its own store row (never from what the caller
    /// presented), must be the one minted (same digest, tenant, relationship and scope), must name a layer that is still published whose prompt digest is
    /// the one in the pass, and must be unexpired. Resolve also accepts a pass already used by this same execution; settle needs exactly that.
    /// </summary>
    public async Task<TrialPassInferenceGrant> AuthorizeInferenceAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        string presentedDigest,
        Guid executionId,
        TrialPassInferencePhase phase,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            throw new TrialModelPassException(TrialModelPassCodes.Off);
        var now = clock.GetUtcNow();
        var record =
            await store.FindAsync(tenantId, relationshipId, passId, ct)
            ?? throw new TrialModelPassException(TrialModelPassCodes.Tampered);
        if (
            record.MandateDigest != presentedDigest
            || JsonNode.Parse(record.MandateJson) is not JsonObject stored
            || Text(stored, "mandateDigest") != record.MandateDigest
            || DigestOf(stored) != record.MandateDigest
            || Text(stored, "tenantId") != tenantId.ToString("D")
            || Text(stored, "relationshipId") != relationshipId.ToString("D")
            || Text(stored, "mandateId") != passId.ToString("D")
            || stored["stopped"]?.GetValue<bool>() != false
            || stored["trialPass"] is not JsonObject terms
            || Text(stored, "relationshipLifecycle")
                != LifecycleFor(IsLive(Text(terms, "engagementKind")))
            || Text(stored, "engagementMode") != ModeFor(IsLive(Text(terms, "engagementKind")))
            || (Text(terms, "engagementKind") == HireProfilingKind && !IsHireAdvisory(stored))
            || terms["ceilingPaise"]?.GetValue<long>() != record.CeilingPaise
            || Text(terms, "reservationId") != record.ReservationId.ToString("D")
        )
            throw new TrialModelPassException(TrialModelPassCodes.Tampered);
        var operation = stored["conversationOperation"] as JsonObject;
        var policy = operation?["promptPolicy"] as JsonObject;
        var model = operation?["modelPolicy"] as JsonObject;
        if (
            Text(operation, "kind") != Kind
            || Text(operation, "governedAction") != GovernedAction
            || Text(terms, "layer") is not { } pin
            || !LayersFor(Text(terms, "engagementKind") == EmployedKind)
                .TryGetValue(pin, out var named)
            || (
                Text(terms, "engagementKind") == EmployedKind
                && Text(stored, "operationalPurpose") != EmployedPurpose
            )
            || (
                Text(terms, "engagementKind") == HireProfilingKind
                && Text(stored, "operationalPurpose") != HirePurpose
            )
            || Text(policy, "ref") != named.Name
            || Text(policy, "version") != named.Version.ToString()
            || Text(model, "ref") != ModelPolicyRef
            || Text(model, "version") != ModelPolicyVersion
            || Text(model, "digest") != Digest($"{ModelPolicyRef}@{ModelPolicyVersion}")
            || stored["permittedActions"] is not JsonArray { Count: 1 } actions
            || actions[0]?.GetValue<string>() != GovernedAction
        )
            throw new TrialModelPassException(TrialModelPassCodes.ScopeMismatch);
        var layer = await layers.FindAsync(named.Name, named.Version, ct);
        if (layer is null || layer.Status != "PUBLISHED")
            throw new TrialModelPassException(TrialModelPassCodes.LayerUnknown);
        var promptText = await PromptTextAsync(
            tenantId,
            relationshipId,
            layer,
            named,
            Text(terms, "engagementKind") == EmployedKind,
            ct
        );
        var promptDigest = ArtifactDigest(promptText);
        if (Text(policy, "digest") != promptDigest || Text(stored, "promptDigest") != promptDigest)
            throw new TrialModelPassException(TrialModelPassCodes.LayerDigestMismatch);
        var usedHere =
            record.State == TrialModelPassRecord.Consumed
            && record.ConsumedExecutionId == executionId;
        if (phase == TrialPassInferencePhase.Settle)
        {
            if (!usedHere)
                throw new TrialModelPassException(TrialModelPassCodes.Replayed);
        }
        else if (phase == TrialPassInferencePhase.Resolve)
        {
            if (record.ExpiresAt <= now)
                throw new TrialModelPassException(TrialModelPassCodes.Expired);
            if (record.State != TrialModelPassRecord.Minted && !usedHere)
                throw new TrialModelPassException(TrialModelPassCodes.Replayed);
        }
        return new TrialPassInferenceGrant(record, stored, layer, promptDigest, promptText);
    }

    /// <summary>Uses the pass up for one execution, atomically: of two callers at most one wins, and a pass used before, or expired, never does.</summary>
    public async Task ConsumeForInferenceAsync(
        TrialPassInferenceGrant grant,
        Guid executionId,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            throw new TrialModelPassException(TrialModelPassCodes.Off);
        var now = clock.GetUtcNow();
        if (grant.Record.ExpiresAt <= now)
            throw new TrialModelPassException(TrialModelPassCodes.Expired);
        if (
            !await store.TryConsumeForExecutionAsync(
                grant.Record.TenantId,
                grant.Record.RelationshipId,
                grant.Record.PassId,
                executionId,
                now,
                ct
            )
        )
            throw new TrialModelPassException(TrialModelPassCodes.Replayed);
    }

    private static string LifecycleFor(bool employed) => employed ? "ACTIVE" : "TRIAL_ACTIVE";

    /// <summary>Employed and hire-profiling passes both rest on a live, active relationship; the trial pass on a trial.</summary>
    private static bool IsLive(string? kind) => kind is EmployedKind or HireProfilingKind;

    /// <summary>The hire's advice-only envelope is named by the budget reference the resolver signs into it (the same prefix the runtime recognises).</summary>
    internal static bool IsHireAdvisory(JsonObject mandate) =>
        Text(mandate, "budgetAllowanceRef")
            ?.StartsWith(
                OperationalMandateResolver.HireAdvisoryBudgetPrefix,
                StringComparison.Ordinal
            ) == true;

    private async Task<long?> HeldAsync(
        TrialModelPassRequest request,
        TrialPassParent parent,
        bool employed,
        bool hire,
        CancellationToken ct
    )
    {
        if (hire)
            return hireReservations is null
                ? null
                : await hireReservations.HeldPaiseAsync(
                    request.TenantId,
                    request.RelationshipId,
                    request.ReservationId,
                    ct
                );
        if (!employed)
            return await reservations.HeldPaiseAsync(
                request.TenantId,
                request.RelationshipId,
                request.ReservationId,
                ct
            );
        return employedReservations is null || request.ExecutionRef is not { } executionRef
            ? null
            : await employedReservations.HeldPaiseAsync(
                request.TenantId,
                request.RelationshipId,
                request.ReservationId,
                parent.Mandate,
                executionRef,
                ct
            );
    }

    private static string ModeFor(bool employed) => employed ? "LIVE" : "TRIAL";

    private static TrialModelPassIssued Issued(TrialModelPassRecord record) =>
        new(
            record.PassId,
            JsonNode.Parse(record.MandateJson)!.AsObject(),
            record.CeilingPaise,
            record.ExpiresAt
        );

    private static JsonObject Build(
        TrialModelPassRequest request,
        JsonObject parent,
        string promptText,
        Guid passId,
        DateTimeOffset expires,
        DateTimeOffset now,
        (string Name, int Version) wanted,
        bool employed,
        bool hire = false
    )
    {
        var mandate = (JsonObject)parent.DeepClone();
        var identity = InferenceKindAdmission.NameBased(
            $"waooaw:skill-completion:{request.InvocationId:D}:{request.StepNumber}:{request.ToolRequestId}"
        );
        mandate["mandateId"] = passId.ToString("D");
        mandate["idempotencyIdentity"] = identity.ToString("D");
        mandate["operationalPurpose"] = employed
            ? EmployedPurpose
            : hire
                ? HirePurpose
                : Purpose;
        mandate["permittedActions"] = new JsonArray(GovernedAction);
        mandate["exclusions"] = new JsonArray();
        mandate["promptVersion"] = wanted.Version.ToString();
        var promptDigest = ArtifactDigest(promptText);
        mandate["promptDigest"] = promptDigest;
        mandate["deadline"] = expires.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'");
        mandate["billingReservationRef"] = request.ReservationId.ToString("D");
        mandate["conversationOperation"] = new JsonObject
        {
            ["kind"] = Kind,
            ["governedAction"] = GovernedAction,
            ["inputSchemaDigest"] = Text(mandate, "inputSchemaDigest"),
            ["outputSchemaDigest"] = Text(mandate, "outputSchemaDigest"),
            ["promptPolicy"] = new JsonObject
            {
                ["ref"] = wanted.Name,
                ["version"] = wanted.Version.ToString(),
                ["digest"] = promptDigest,
            },
            ["modelPolicy"] = new JsonObject
            {
                ["ref"] = "trial-planner-model",
                ["version"] = "1",
                ["digest"] = Digest("trial-planner-model@1"),
            },
        };
        var terms = new JsonObject
        {
            ["layer"] = request.Layer,
            ["turnId"] = request.TurnId,
            ["reservationId"] = request.ReservationId.ToString("D"),
            ["ceilingPaise"] = request.ReservedPaise,
            ["parentMandateId"] = request.ParentMandateId.ToString("D"),
            ["parentMandateDigest"] = request.ParentMandateDigest,
            ["issuedAt"] = now.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'"),
        };
        // Only an employed pass names its kind, so a trial pass keeps exactly the digest it always had.
        if (employed)
            terms["engagementKind"] = EmployedKind;
        else if (hire)
            terms["engagementKind"] = HireProfilingKind;
        mandate["trialPass"] = terms;
        mandate["mandateDigest"] = string.Empty;
        mandate["mandateDigest"] = DigestOf(mandate);
        return mandate;
    }

    /// <summary>The digest of a mandate with its own digest left out: sorted names, compact form, the deadline to the second, as the delivered mandates are digested.</summary>
    public static string DigestOf(JsonObject mandate)
    {
        var copy = (JsonObject)mandate.DeepClone();
        copy.Remove("mandateDigest");
        using var document = JsonDocument.Parse(copy.ToJsonString());
        var builder = new StringBuilder("{");
        var separator = string.Empty;
        foreach (
            var property in document
                .RootElement.EnumerateObject()
                .OrderBy(value => value.Name, StringComparer.Ordinal)
        )
        {
            builder
                .Append(separator)
                .Append(JsonSerializer.Serialize(property.Name))
                .Append(':')
                .Append(Canonical(property.Value));
            separator = ",";
        }
        return Digest(builder.Append('}').ToString());
    }

    private static string Canonical(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Object)
            return "{"
                + string.Join(
                    ",",
                    element
                        .EnumerateObject()
                        .OrderBy(value => value.Name, StringComparer.Ordinal)
                        .Select(value =>
                            JsonSerializer.Serialize(value.Name) + ":" + Canonical(value.Value)
                        )
                )
                + "}";
        if (element.ValueKind == JsonValueKind.Array)
            return "[" + string.Join(",", element.EnumerateArray().Select(Canonical)) + "]";
        return element.GetRawText();
    }

    private static string Digest(string value) =>
        $"sha256:{Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value))).ToLowerInvariant()}";

    private static string? Text(JsonObject? node, string name) =>
        node is not null && node[name] is JsonValue value && value.TryGetValue<string>(out var text)
            ? text
            : null;
}

/// <summary>In memory, for tests and for a host without the table: the same once-only rules.</summary>
public sealed class InMemoryTrialModelPassStore : ITrialModelPassStore
{
    private readonly object _gate = new();
    private readonly Dictionary<Guid, TrialModelPassRecord> _passes = [];

    public Task<TrialModelPassRecord?> FindByTurnAsync(
        Guid tenantId,
        Guid relationshipId,
        string turnId,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _passes.Values.FirstOrDefault(pass =>
                    pass.TenantId == tenantId
                    && pass.RelationshipId == relationshipId
                    && pass.TurnId == turnId
                )
            );
    }

    public Task<TrialModelPassRecord?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _passes.TryGetValue(passId, out var pass)
                && pass.TenantId == tenantId
                && pass.RelationshipId == relationshipId
                    ? pass
                    : null
            );
    }

    public Task<bool> TryAddAsync(TrialModelPassRecord record, CancellationToken ct)
    {
        lock (_gate)
        {
            if (
                _passes.Values.Any(pass =>
                    pass.RelationshipId == record.RelationshipId && pass.TurnId == record.TurnId
                ) || _passes.ContainsKey(record.PassId)
            )
                return Task.FromResult(false);
            _passes[record.PassId] = record;
            return Task.FromResult(true);
        }
    }

    public Task<bool> TryConsumeAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            if (
                !_passes.TryGetValue(passId, out var pass)
                || pass.TenantId != tenantId
                || pass.RelationshipId != relationshipId
                || pass.State != TrialModelPassRecord.Minted
                || pass.ExpiresAt <= now
            )
                return Task.FromResult(false);
            _passes[passId] = pass with { State = TrialModelPassRecord.Consumed };
            return Task.FromResult(true);
        }
    }

    public Task<bool> TryConsumeForExecutionAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid passId,
        Guid executionId,
        DateTimeOffset now,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            if (
                !_passes.TryGetValue(passId, out var pass)
                || pass.TenantId != tenantId
                || pass.RelationshipId != relationshipId
                || pass.State != TrialModelPassRecord.Minted
                || pass.ExpiresAt <= now
            )
                return Task.FromResult(false);
            _passes[passId] = pass with
            {
                State = TrialModelPassRecord.Consumed,
                ConsumedExecutionId = executionId,
            };
            return Task.FromResult(true);
        }
    }
}
