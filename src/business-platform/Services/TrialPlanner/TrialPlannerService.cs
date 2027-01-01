// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4, 6.5, 6.7, 6.11, 6.13 (WC220-R016, R020, R025, R052, R054)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Observation;

namespace Waooaw.BusinessPlatform.Services.TrialPlanner;

public sealed class TrialPlannerException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public static class TrialPlannerOps
{
    public const string FactGet = "FACT_GET";
    public const string FactPut = "FACT_PUT";
    public const string TurnAppend = "TURN_APPEND";
    public const string TurnGet = "TURN_GET";
    public const string LargeCount = "LARGE_COUNT";
    public const string SkillHeld = "SKILL_HELD";
    public const string StopState = "STOP_STATE";

    /// <summary>WC236-R020: the durable per-relationship turn lease (acquire or release), held by the execution that runs the turn.</summary>
    public const string TurnLease = "TURN_LEASE";

    public static readonly IReadOnlySet<string> All = new HashSet<string>(
        [FactGet, FactPut, TurnAppend, TurnGet, LargeCount, SkillHeld, StopState, TurnLease],
        StringComparer.Ordinal
    );
}

public sealed record TrialPlannerCall(
    Guid TenantId,
    Guid RelationshipId,
    string Op,
    string? Key,
    JsonElement? Value,
    JsonElement? Record,
    Guid? RunId,
    int? StepIndex,
    string? Day,
    IReadOnlyList<string> Skills,
    string? Holder = null,
    int? LeaseSeconds = null,
    bool Release = false,
    long? Sequence = null,
    long? PreviousSequence = null,
    int? GraceSeconds = null,
    bool Terminal = true
);

/// <summary>Reads a call from the wire. Anything outside the closed shape is refused, and a turn record that carries a text key is never stored.</summary>
public static partial class TrialPlannerParser
{
    public const string RequestInvalid = "TRIAL_PLANNER_REQUEST_INVALID";
    public const string RecordHasText = "PLANNER_RECORD_TEXT_KEY";
    public const int MaximumValueCharacters = 3500;
    public const int MaximumRecordCharacters = 15000;

    private static readonly IReadOnlySet<string> Allowed = new HashSet<string>(
        [
            "schemaVersion",
            "tenantId",
            "relationshipId",
            "op",
            "key",
            "value",
            "record",
            "runId",
            "stepIndex",
            "day",
            "skills",
            "holder",
            "leaseSeconds",
            "release",
            "sequence",
            "previousSequence",
            "graceSeconds",
            "terminal",
        ],
        StringComparer.Ordinal
    );

    private static readonly IReadOnlySet<string> ForbiddenRecordKeys = new HashSet<string>(
        ["text", "message", "completion", "prompt"],
        StringComparer.OrdinalIgnoreCase
    );

    [GeneratedRegex("^[a-z][a-z0-9_.:-]{1,95}$")]
    private static partial Regex KeyPattern();

    [GeneratedRegex("^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
    private static partial Regex DayPattern();

    [GeneratedRegex("^[A-Z][A-Z0-9_]{1,63}$")]
    private static partial Regex SkillPattern();

    public static TrialPlannerCall Parse(JsonElement body)
    {
        if (body.ValueKind != JsonValueKind.Object)
            throw new TrialPlannerException(RequestInvalid);
        foreach (var property in body.EnumerateObject())
            if (!Allowed.Contains(property.Name))
                throw new TrialPlannerException(RequestInvalid);
        if (Text(body, "schemaVersion") != "1.0")
            throw new TrialPlannerException(RequestInvalid);
        if (
            !Guid.TryParse(Text(body, "tenantId"), out var tenantId)
            || !Guid.TryParse(Text(body, "relationshipId"), out var relationshipId)
            || tenantId == Guid.Empty
            || relationshipId == Guid.Empty
        )
            throw new TrialPlannerException(RequestInvalid);
        var op = Text(body, "op") ?? "";
        if (!TrialPlannerOps.All.Contains(op))
            throw new TrialPlannerException(RequestInvalid);
        var key = Text(body, "key");
        var day = Text(body, "day");
        JsonElement? value = body.TryGetProperty("value", out var rawValue) ? rawValue : null;
        JsonElement? record = body.TryGetProperty("record", out var rawRecord) ? rawRecord : null;
        Guid? runId = Guid.TryParse(Text(body, "runId"), out var run) ? run : null;
        int? step =
            body.TryGetProperty("stepIndex", out var rawStep)
            && rawStep.ValueKind == JsonValueKind.Number
            && rawStep.TryGetInt32(out var index)
                ? index
                : null;
        var skills = new List<string>();
        if (body.TryGetProperty("skills", out var rawSkills))
        {
            if (
                rawSkills.ValueKind != JsonValueKind.Array
                || rawSkills.GetArrayLength() is 0 or > 16
            )
                throw new TrialPlannerException(RequestInvalid);
            foreach (var skill in rawSkills.EnumerateArray())
            {
                if (
                    skill.ValueKind != JsonValueKind.String
                    || !SkillPattern().IsMatch(skill.GetString() ?? "")
                )
                    throw new TrialPlannerException(RequestInvalid);
                skills.Add(skill.GetString()!);
            }
        }
        if (key is not null && !KeyPattern().IsMatch(key))
            throw new TrialPlannerException(RequestInvalid);
        if (day is not null && !DayPattern().IsMatch(day))
            throw new TrialPlannerException(RequestInvalid);
        if (step is < 0 or > 11)
            throw new TrialPlannerException(RequestInvalid);
        var holder = Text(body, "holder");
        if (holder is not null && !KeyPattern().IsMatch(holder))
            throw new TrialPlannerException(RequestInvalid);
        int? leaseSeconds =
            body.TryGetProperty("leaseSeconds", out var rawLease)
            && rawLease.ValueKind == JsonValueKind.Number
            && rawLease.TryGetInt32(out var seconds)
                ? seconds
                : null;
        if (leaseSeconds is < 1 or > 300)
            throw new TrialPlannerException(RequestInvalid);
        var release =
            body.TryGetProperty("release", out var rawRelease)
            && rawRelease.ValueKind == JsonValueKind.True;
        if (
            op == TrialPlannerOps.TurnLease
            && (holder is null || (!release && leaseSeconds is null))
        )
            throw new TrialPlannerException(RequestInvalid);
        long? sequence = LongField(body, "sequence");
        long? previousSequence = LongField(body, "previousSequence");
        int? graceSeconds = LongField(body, "graceSeconds") is { } grace
            ? (int)Math.Clamp(grace, 0, 3600)
            : null;
        var terminal = !(
            body.TryGetProperty("terminal", out var rawTerminal)
            && rawTerminal.ValueKind == JsonValueKind.False
        );
        Require(op, key, value, record, runId, step, day, skills);
        if (value is { } stored && stored.GetRawText().Length > MaximumValueCharacters)
            throw new TrialPlannerException(RequestInvalid);
        if (record is { } turn)
        {
            if (
                turn.ValueKind != JsonValueKind.Object
                || turn.GetRawText().Length > MaximumRecordCharacters
            )
                throw new TrialPlannerException(RequestInvalid);
            if (HasText(turn))
                throw new TrialPlannerException(RecordHasText);
        }
        return new TrialPlannerCall(
            tenantId,
            relationshipId,
            op,
            key,
            value,
            record,
            runId,
            step,
            day,
            skills,
            holder,
            leaseSeconds,
            release,
            sequence,
            previousSequence,
            graceSeconds,
            terminal
        );
    }

    private static long? LongField(JsonElement body, string name) =>
        body.TryGetProperty(name, out var raw)
        && raw.ValueKind == JsonValueKind.Number
        && raw.TryGetInt64(out var number)
        && number >= 0
            ? number
            : null;

    private static void Require(
        string op,
        string? key,
        JsonElement? value,
        JsonElement? record,
        Guid? run,
        int? step,
        string? day,
        List<string> skills
    )
    {
        var ok = op switch
        {
            TrialPlannerOps.FactGet => key is not null,
            TrialPlannerOps.FactPut => key is not null && value is not null,
            TrialPlannerOps.TurnAppend => record is not null
                && run is not null
                && step is not null
                && day is not null,
            TrialPlannerOps.TurnGet => run is not null && step is not null,
            TrialPlannerOps.LargeCount => day is not null,
            TrialPlannerOps.SkillHeld => skills.Count > 0,
            TrialPlannerOps.StopState => true,
            TrialPlannerOps.TurnLease => true,
            _ => false,
        };
        if (!ok)
            throw new TrialPlannerException(RequestInvalid);
    }

    private static bool HasText(JsonElement element)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Object:
                foreach (var property in element.EnumerateObject())
                    if (ForbiddenRecordKeys.Contains(property.Name) || HasText(property.Value))
                        return true;
                return false;
            case JsonValueKind.Array:
                return element.EnumerateArray().Any(HasText);
            default:
                return false;
        }
    }

    private static string? Text(JsonElement body, string name) =>
        body.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>
/// Told about a turn record before it is stored (WC231-R009: which ledger figures the turn showed the owner). A failure fails the append, so the runtime's
/// retry repeats both; a recorder must therefore be idempotent.
/// </summary>
public interface ITurnCitationRecorder
{
    Task RecordAsync(
        Guid tenantId,
        Guid relationshipId,
        JsonElement turnRecord,
        CancellationToken ct
    );
}

/// <summary>
/// The one entry for the planner's state, its trajectory and the skill kill switch read. The kill switch answer is exact: an unreadable
/// switch is an error the caller must treat as a stop, never a silent "not held".
/// </summary>
public sealed class TrialPlannerService(
    ITrialPlannerStore store,
    IKillSwitchStore killSwitch,
    ITurnCitationRecorder? citations = null,
    IEffectiveStopReader? stops = null
)
{
    public async Task<object> RunAsync(TrialPlannerCall call, CancellationToken ct)
    {
        switch (call.Op)
        {
            case TrialPlannerOps.StopState:
                // Without a reader the answer is unknown, and unknown is an error the planner turns into a stop.
                if (stops is null)
                    throw new TrialPlannerException(TrialPlannerParser.RequestInvalid);
                return new
                {
                    stopped = await stops.IsStoppedAsync(call.TenantId, call.RelationshipId, ct),
                };
            case TrialPlannerOps.FactGet:
            {
                var value = await store.GetFactAsync(
                    call.TenantId,
                    call.RelationshipId,
                    call.Key!,
                    ct
                );
                return new { found = value is not null, value };
            }
            case TrialPlannerOps.FactPut:
                await store.PutFactAsync(
                    call.TenantId,
                    call.RelationshipId,
                    call.Key!,
                    call.Value!.Value,
                    ct
                );
                return new { ok = true };
            case TrialPlannerOps.TurnAppend:
            {
                var large = IsLarge(call.Record!.Value);
                if (citations is not null)
                    await citations.RecordAsync(
                        call.TenantId,
                        call.RelationshipId,
                        call.Record!.Value,
                        ct
                    );
                var appended = await store.AppendTurnAsync(
                    call.TenantId,
                    call.RelationshipId,
                    call.RunId!.Value,
                    call.StepIndex!.Value,
                    call.Day!,
                    large,
                    call.Record!.Value,
                    ct
                );
                return new { appended };
            }
            case TrialPlannerOps.TurnGet:
            {
                var record = await store.GetTurnAsync(
                    call.TenantId,
                    call.RelationshipId,
                    call.RunId!.Value,
                    call.StepIndex!.Value,
                    ct
                );
                return new { found = record is not null, record };
            }
            case TrialPlannerOps.LargeCount:
                return new
                {
                    count = await store.CountLargeMomentsAsync(
                        call.TenantId,
                        call.RelationshipId,
                        call.Day!,
                        ct
                    ),
                };
            case TrialPlannerOps.SkillHeld:
            {
                foreach (var skill in call.Skills)
                    if (await killSwitch.IsHeldAsync(skill, call.RelationshipId, ct))
                        return new { held = true };
                return new { held = false };
            }
            case TrialPlannerOps.TurnLease:
            {
                if (call.Release)
                {
                    await store.ReleaseLeaseAsync(
                        call.TenantId,
                        call.RelationshipId,
                        call.Holder!,
                        call.Terminal,
                        ct
                    );
                    return new { released = true };
                }
                var gate = await store.AcquireLeaseAsync(
                    call.TenantId,
                    call.RelationshipId,
                    call.Holder!,
                    TimeSpan.FromSeconds(call.LeaseSeconds!.Value),
                    call.Sequence,
                    call.PreviousSequence,
                    TimeSpan.FromSeconds(call.GraceSeconds ?? 120),
                    ct
                );
                return new { granted = gate == TurnGate.Granted, reason = gate.ToString() };
            }
            default:
                throw new TrialPlannerException(TrialPlannerParser.RequestInvalid);
        }
    }

    private static bool IsLarge(JsonElement record) =>
        record.TryGetProperty("delightMoment", out var moment)
        && moment.ValueKind == JsonValueKind.Object
        && moment.TryGetProperty("size", out var size)
        && size.ValueKind == JsonValueKind.String
        && size.GetString() == "LARGE";
}
