// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md SD-26 (operator turn trace, R059)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.TrialPlanner;

namespace Waooaw.BusinessPlatform.Services.ProfessionalTrace;

/// <summary>The ten answers an operator needs about one professional turn, as identifiers, enumerations and digests only. Nothing the customer wrote is ever part of it.</summary>
public sealed record ProfessionalTurnTrace(
    string SchemaVersion,
    string TurnRef,
    int Steps,
    int StepIndex,
    TraceVersion ProfessionalVersion,
    TraceAdapter AdapterAndSkillVersions,
    TraceModelRoute ModelRoute,
    IReadOnlyList<string> ContextReferences,
    TraceDecision ProposedDecision,
    string? CeVerdict,
    TraceReservation WbeReservationAndMetering,
    TraceExecution Executed,
    string? Verification,
    TraceReason Reason,
    IReadOnlyList<TraceLayer>? PromptLayers = null,
    int? StopBoundaryIndex = null,
    IReadOnlyList<TraceVerdict>? VerifierVerdicts = null,
    IReadOnlyList<TraceStep>? ExecutedSteps = null,
    TraceBinding? Binding = null
);

/// <summary>
/// The binding in force for the turn (WC236-R013): which of the eleven version-binding elements the record names and which it leaves unbound,
/// so an operator can tell an activation defect (an element the admission should have supplied is unbound) from an expertise defect.
/// </summary>
public sealed record TraceBinding(
    string? BindingCompleteness,
    IReadOnlyList<string> BoundElements,
    IReadOnlyList<string> UnboundElements,
    string? PolicyVersion,
    string? ModelProfile,
    string? ContextSchemaVersion,
    int PromptLayerPinCount,
    int DomainBlockPinCount
);

/// <summary>One step of the turn as the runtime recorded it: its own index, action, capability, the tools it ran and its outcome, as identifiers only.</summary>
public sealed record TraceStep(
    int StepIndex,
    string? Action,
    string? CapabilityId,
    IReadOnlyList<string> ToolsCalled,
    string? CeVerdict,
    string? Outcome
);

/// <summary>A prompt layer the version binding pinned: its name, version and digest, never its text.</summary>
public sealed record TraceLayer(string? Name, string? Version, string? Digest);

/// <summary>The verdict slot of one executed step: the verdict, the evidence ids and the digest of the note, never the note.</summary>
public sealed record TraceVerdict(
    int StepIndex,
    string? Verdict,
    IReadOnlyList<string> EvidenceRefs,
    string? NoteDigest,
    string? ClaimRef = null,
    string? ExecutionRef = null
);

public sealed record TraceVersion(string? TypeId, string? Version, string? BindingCompleteness);

public sealed record TraceAdapter(
    string? AdapterDigest,
    string? ManifestDigest,
    IReadOnlyList<string> SkillVersions
);

public sealed record TraceModelRoute(string? Provider, string? Model);

public sealed record TraceDecision(string? Action, string? ProposalDigest, string? RequestDigest);

public sealed record TraceReservation(string? Id, long EstimatePaise, long SettledPaise);

public sealed record TraceExecution(string? Action, IReadOnlyList<string> ToolsCalled);

public sealed record TraceReason(
    string? Outcome,
    bool GateAccepted,
    IReadOnlyList<string> Refusals
);

/// <summary>
/// Assembles the trace of one turn from the turn record the Professional Runtime stored through the planner-state route (<c>waooaw.turn-record/v1</c>), for exactly
/// one tenant and one relationship. Every value is copied only when it has the shape of an identifier, so no free text can ever pass through.
/// </summary>
public sealed partial class ProfessionalTurnTraceService(ITrialPlannerStore store)
{
    public const string Schema = "waooaw.professional-turn-trace/v1";
    private const int MaximumSteps = 12;

    [GeneratedRegex(@"^[A-Za-z0-9_.:@/=+\-]{1,200}$")]
    private static partial Regex Identifier();

    public async Task<ProfessionalTurnTrace?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid turnRef,
        CancellationToken ct
    )
    {
        JsonElement? last = null;
        var steps = 0;
        var lastIndex = 0;
        int? stopIndex = null;
        List<TraceVerdict> verdicts = [];
        List<TraceLayer> layers = [];
        List<TraceStep> executed = [];
        for (var index = 0; index < MaximumSteps; index++)
        {
            if (
                await store.GetTurnAsync(tenantId, relationshipId, turnRef, index, ct)
                is not { } record
            )
                break;
            last = record;
            lastIndex = index;
            steps++;
            executed.Add(
                new TraceStep(
                    index,
                    Text(record, "action"),
                    Text(Child(record, "capability"), "capabilityId"),
                    ToolNames(record),
                    Text(record, "ceVerdict"),
                    Text(record, "outcome")
                )
            );
            if (layers.Count == 0)
                layers = Layers(Child(record, "binding")).ToList();
            if (StopReasons.Contains(Text(record, "outcome") ?? "") && stopIndex is null)
                stopIndex = index;
            if (Child(record, "verdict") is { } slot)
                verdicts.Add(
                    new TraceVerdict(
                        index,
                        Text(slot, "verdict"),
                        Texts(slot, "evidenceRefs"),
                        Text(slot, "noteDigest"),
                        Text(slot, "claimRef"),
                        Text(slot, "executionRef")
                    )
                );
        }
        return last is { } turn
            ? Assemble(turn, turnRef, steps, lastIndex) with
            {
                StopBoundaryIndex = stopIndex,
                PromptLayers = layers,
                VerifierVerdicts = verdicts,
                ExecutedSteps = executed,
                Binding = BindingOf(Child(last, "binding")),
            }
            : null;
    }

    private static readonly string[] BindingElements =
    [
        "professionalTypeId",
        "professionalVersion",
        "admissionContentDigest",
        "artifactDigest",
        "policyVersion",
        "promptLayerPins",
        "domainBlockPins",
        "contextSchemaVersion",
        "toolRegistryDigest",
        "modelProfile",
        "costPolicyVersion",
    ];

    private static TraceBinding BindingOf(JsonElement? binding)
    {
        bool Bound(string name) =>
            binding is { ValueKind: JsonValueKind.Object } parent
            && parent.TryGetProperty(name, out var value)
            && value.ValueKind switch
            {
                JsonValueKind.String => Text(binding, name) is not null,
                JsonValueKind.Array => value.GetArrayLength() > 0,
                JsonValueKind.Object => true,
                _ => false,
            };
        int Count(string name) =>
            binding is { ValueKind: JsonValueKind.Object } parent
            && parent.TryGetProperty(name, out var value)
            && value.ValueKind == JsonValueKind.Array
                ? value.GetArrayLength()
                : 0;
        return new TraceBinding(
            Text(binding, "bindingCompleteness"),
            BindingElements.Where(Bound).ToArray(),
            BindingElements.Where(name => !Bound(name)).ToArray(),
            Text(binding, "policyVersion"),
            Text(binding, "modelProfile"),
            Text(binding, "contextSchemaVersion"),
            Count("promptLayerPins"),
            Count("domainBlockPins")
        );
    }

    /// <summary>The tool names a step ran: a recorded tool is a name or an object whose <c>tool</c> is the name; anything else is dropped.</summary>
    private static IReadOnlyList<string> ToolNames(JsonElement record) =>
        record.ValueKind == JsonValueKind.Object
        && record.TryGetProperty("toolsCalled", out var tools)
        && tools.ValueKind == JsonValueKind.Array
            ? tools
                .EnumerateArray()
                .Select(item =>
                    item.ValueKind == JsonValueKind.String ? item.GetString()
                    : item.ValueKind == JsonValueKind.Object
                    && item.TryGetProperty("tool", out var name)
                    && name.ValueKind == JsonValueKind.String
                        ? name.GetString()
                    : null
                )
                .OfType<string>()
                .Where(Safe)
                .Take(64)
                .ToArray()
            : [];

    private static readonly HashSet<string> StopReasons =
    [
        "EMERGENCY_STOP",
        "KILL_SWITCH",
        "PLANNER_SWITCH_OFF",
        "STOP_UNKNOWN",
    ];

    private static IReadOnlyList<TraceLayer> Layers(JsonElement? binding) =>
        binding is { ValueKind: JsonValueKind.Object } parent
        && parent.TryGetProperty("promptLayerPins", out var pins)
        && pins.ValueKind == JsonValueKind.Array
            ? pins.EnumerateArray()
                .Where(pin => pin.ValueKind == JsonValueKind.Object)
                .Select(pin => new TraceLayer(
                    Text(pin, "name"),
                    Text(pin, "version"),
                    Text(pin, "digest")
                ))
                .Where(layer =>
                    layer.Name is not null && layer.Version is not null && layer.Digest is not null
                )
                .Take(16)
                .ToArray()
            : [];

    private static ProfessionalTurnTrace Assemble(
        JsonElement turn,
        Guid turnRef,
        int steps,
        int index
    )
    {
        var binding = Child(turn, "binding");
        var gate = Child(turn, "gate");
        var route = Child(turn, "modelRoute");
        var reservation = Child(turn, "reservation");
        var action = Text(turn, "action");
        return new ProfessionalTurnTrace(
            Schema,
            turnRef.ToString("D"),
            steps,
            index,
            new TraceVersion(
                Text(turn, "typeId"),
                Text(turn, "version"),
                Text(binding, "bindingCompleteness")
            ),
            new TraceAdapter(
                Text(turn, "adapterDigest"),
                Text(turn, "manifestDigest"),
                Texts(turn, "skillVersions")
            ),
            new TraceModelRoute(Text(route, "provider"), Text(route, "model")),
            Texts(turn, "saw"),
            new TraceDecision(action, Text(turn, "proposalDigest"), Text(turn, "requestDigest")),
            Text(turn, "ceVerdict"),
            new TraceReservation(
                Text(reservation, "id"),
                Number(reservation, "estimatePaise"),
                Number(reservation, "settledPaise")
            ),
            new TraceExecution(action, ToolNames(turn)),
            Text(turn, "verification"),
            new TraceReason(
                Text(turn, "outcome"),
                gate is { } accepted
                    && accepted.TryGetProperty("accepted", out var flag)
                    && flag.ValueKind == JsonValueKind.True,
                Texts(gate, "refusals")
            )
        );
    }

    private static bool Safe(string text) =>
        Identifier().IsMatch(text) && !Email().IsMatch(text) && !Phone().IsMatch(text);

    [GeneratedRegex(@"^[^@]+@[^@]+\.[A-Za-z]{2,}$")]
    private static partial Regex Email();

    [GeneratedRegex(@"^\+?[0-9\-]{8,}$")]
    private static partial Regex Phone();

    private static JsonElement? Child(JsonElement? node, string name) =>
        node is { ValueKind: JsonValueKind.Object } parent
        && parent.TryGetProperty(name, out var child)
        && child.ValueKind == JsonValueKind.Object
            ? child
            : null;

    private static string? Text(JsonElement? node, string name) =>
        node is { ValueKind: JsonValueKind.Object } parent
        && parent.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
        && value.GetString() is { } text
        && Safe(text)
            ? text
            : null;

    private static long Number(JsonElement? node, string name) =>
        node is { ValueKind: JsonValueKind.Object } parent
        && parent.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetInt64(out var number)
            ? number
            : 0;

    private static IReadOnlyList<string> Texts(JsonElement? node, string name) =>
        node is { ValueKind: JsonValueKind.Object } parent
        && parent.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Array
            ? value
                .EnumerateArray()
                .Where(item => item.ValueKind == JsonValueKind.String)
                .Select(item => item.GetString()!)
                .Where(Safe)
                .Take(64)
                .ToArray()
            : [];
}
