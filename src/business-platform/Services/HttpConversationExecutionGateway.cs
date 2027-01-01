// Implements: architecture/reference/components/conversation-core.md §4 Internal PR Execution Contract
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009
// Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §5.4 (WC225-R032)
// constitutional_basis: C-005, C-023, C-026, C-059, C-063, C-079

using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.FounderSwitches;

namespace Waooaw.BusinessPlatform.Services;

public interface IConversationBatchExecutionGateway
{
    Task<HttpConversationExecutionGateway.BatchExecutionReceipt> StartBatchAsync(
        Guid conversationId,
        Guid batchId,
        Guid runtimeExecutionId,
        Guid relationshipId,
        IReadOnlyList<HttpConversationExecutionGateway.BatchExecutionSource> sources,
        CancellationToken cancellationToken
    );
}

public sealed partial class HttpConversationExecutionGateway(
    IHttpClientFactory httpClientFactory,
    WorkloadIdentityClient? workloadIdentity = null,
    IDbContextFactory<ConversationStoreDbContext>? stores = null,
    ChatFieldCapture? chatFieldCapture = null,
    IConfiguration? configuration = null,
    PackageCatalogService? packageCatalog = null,
    ConversationalEmploymentService? employment = null,
    AiNativeTrial.IRegisteredBusinessReader? registeredBusiness = null,
    TrialPass.IProfessionalReasoningReservations? reasoningReservations = null,
    Context.IContextSnapshotBuilder? contextSnapshots = null,
    Binding.IEmploymentPinReader? employmentPins = null,
    Context.IHeldSkillsReader? heldSkillsReader = null,
    Context.ISkillAuthorityReader? skillAuthorityReader = null,
    TrialEndHire.ICarriedContextSource? carriedContext = null
)
    : IConversationExecutionGateway,
        IConversationExecutionEventSource,
        IConversationBatchExecutionGateway
{
    public sealed record BatchExecutionSource(
        string SchemaVersion,
        Guid MessageId,
        Guid ExecutionId,
        long Sequence,
        Guid WorkItemId,
        int WorkItemRevision,
        Guid WorkItemInvocationId,
        Guid IdempotencyKey,
        Guid EvidenceId,
        string Text,
        string Language,
        OperationalMandateV1 OperationalMandate
    );

    public sealed record BatchStartRequest(
        string SchemaVersion,
        Guid BatchId,
        int DecisionSpaceVersion,
        string Locale,
        string SourceListDigest,
        IReadOnlyList<BatchExecutionSource> Sources,
        ExecutionText Content
    );

    public sealed record BatchExecutionReceipt(
        string SchemaVersion,
        Guid BatchId,
        Guid ExecutionId,
        Guid ConversationId,
        string SourceListDigest,
        string RequestDigest,
        string State,
        bool Replayed,
        DateTimeOffset AcceptedAt
    );

    public sealed record PreparedBatchExecution(
        BatchStartRequest Request,
        string CanonicalBody,
        string SourceListDigest,
        string RequestDigest
    );

    public static PreparedBatchExecution PrepareBatchExecution(
        Guid batchId,
        IReadOnlyList<BatchExecutionSource> sources
    )
    {
        if (batchId == Guid.Empty || sources.Count is < 2 or > 3)
            throw new ConversationStateConflictException();
        var first = sources[0];
        var sourceJson = JsonSerializer.SerializeToElement(
            sources.Select(source => new
            {
                source.SchemaVersion,
                source.MessageId,
                source.ExecutionId,
                source.Sequence,
                source.WorkItemId,
                source.WorkItemRevision,
                source.WorkItemInvocationId,
                source.IdempotencyKey,
                source.EvidenceId,
                source.Text,
                source.Language,
                source.OperationalMandate.MandateId,
                source.OperationalMandate.MandateDigest,
            }),
            new JsonSerializerOptions(JsonSerializerDefaults.Web)
        );
        var sourceCanonical = AgentAdmissionCanonicalizer.Canonicalize(sourceJson);
        var sourceDigest = AgentAdmissionCanonicalizer.Digest(sourceCanonical);
        var combined = string.Join("\n", sources.Select(source => source.Text));
        var body = new BatchStartRequest(
            "1.0",
            batchId,
            first.OperationalMandate.DecisionSpaceRevision,
            first.Language,
            sourceDigest,
            sources,
            new("1.0", "TEXT", combined, first.Language)
        );
        var canonicalBody = AgentAdmissionCanonicalizer.Canonicalize(
            JsonSerializer.SerializeToElement(
                body,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
        return new(
            body,
            canonicalBody,
            sourceDigest,
            AgentAdmissionCanonicalizer.Digest(canonicalBody)
        );
    }

    public sealed record ExecutionText(
        string SchemaVersion,
        string ContentType,
        string Text,
        string Language
    );

    private sealed record InductionContext(
        int AnsweredTurns,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            string? ReplyNote = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            string? PointedPieceId = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            IReadOnlyDictionary<string, JsonElement>? PieceStates = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            string? ActiveTab = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            JsonElement? GoalState = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            IReadOnlyList<PackageUnits>? Packages = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            bool? InductionApproved = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            string? AsOf = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            string? BusinessName = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            string? BusinessType = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            long? MessageSequence = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            long? PreviousMessageSequence = null
    );

    // WC220-R027, R064: a published package as the goal calculator reads it: its code, its name and its counted units only. No price, no cost,
    // no label and no selectable maximum ever leave the Business Platform in this field.
    private sealed record PackageUnits(
        string PackageCode,
        string Name,
        IReadOnlyList<PackageUnit> Components
    );

    private sealed record PackageUnit(string ComponentId, int Quantity, string Cadence);

    private sealed record StartRequest(
        string SchemaVersion,
        Guid MessageId,
        int DecisionSpaceVersion,
        string Locale,
        OperationalMandateV1 OperationalMandate,
        ExecutionText Content,
        InductionContext? InductionContext = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            TrialPass.ReasoningReservation? ReasoningReservation = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            global::Waooaw.BusinessPlatform.Services.Binding.VersionBindingV1? Binding = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            Context.ContextSnapshot? ContextSnapshot = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            IReadOnlyList<Context.HeldSkill>? HeldSkills = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            bool? HeldSkillsUnavailable = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            DateTimeOffset? HeldSkillsAt = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            int? HeldSkillsMaxAgeSeconds = null,
        [property: System.Text.Json.Serialization.JsonIgnore(
            Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
        )]
            IReadOnlyList<Context.SkillAuthorityStatement>? SkillAuthority = null
    );

    // WC197-R009: how many questions the customer has really answered, so a Trial reply moves on only when an answer was given.
    // The first customer message only opens the conversation. Later messages count when they are answers; a greeting, a question
    // about the question, or a request for something the Trial chat does not do is answered in words and the same question is
    // asked again.
    private async Task<InductionContext?> InductionContextForAsync(
        Guid conversationId,
        Guid messageId,
        OperationalMandateV1 mandate,
        CancellationToken cancellationToken
    )
    {
        var context = await CountedInductionContextAsync(
            conversationId,
            messageId,
            cancellationToken
        );
        if (context is null || stores is null || !AiNativeTrialSwitch.IsOn(configuration))
            return context;
        var states = await PieceStatesAsync(conversationId, cancellationToken);
        // WC236-R005: a hire's first conversation starts from the profiling the trial reached, so what the owner already told is not asked again.
        if (states is null && carriedContext is not null)
            states = await carriedContext.PieceStatesAsync(
                mandate.TenantId,
                mandate.RelationshipId,
                cancellationToken
            );
        var (pointed, tab) = await PointerAsync(messageId, cancellationToken);
        var approved = AiNativeTrial.WorkspaceOutputsService.InductionIsReady(
            employment,
            mandate.TenantId,
            mandate.RelationshipId
        );
        // D16 (rule 3, observe before asking): what the customer typed at registration; a read that fails leaves both out and the agent asks.
        var registered = registeredBusiness is null
            ? null
            : await registeredBusiness.ReadAsync(messageId, cancellationToken);
        context = context with
        {
            PieceStates = states,
            PointedPieceId = pointed,
            ActiveTab = tab,
            InductionApproved = approved ? true : null,
            BusinessName = registered?.Name,
            BusinessType = registered?.Type,
        };
        // WC220 story 4: only the goal tabs carry the stored goal state and the counted package units; the induction tab stays as it was.
        if (tab is not ("GOALS" or "OPERATIONS"))
            return context;
        return context with
        {
            GoalState = await GoalStateAsync(conversationId, cancellationToken),
            Packages = await PackageUnitsAsync(mandate, cancellationToken),
            AsOf = DateTime.UtcNow.ToString(
                "yyyy-MM-dd",
                System.Globalization.CultureInfo.InvariantCulture
            ),
        };
    }

    // WC220-R061: the piece the customer pointed at, and the workspace tab the customer was on, when sending this message.
    private async Task<(string? PieceId, string? Tab)> PointerAsync(
        Guid messageId,
        CancellationToken cancellationToken
    )
    {
        await using var store = await stores!.CreateDbContextAsync(cancellationToken);
        var row = await store
            .MessagePointers.AsNoTracking()
            .Where(candidate => candidate.MessageId == messageId)
            .Select(candidate => new { candidate.PointedPieceId, candidate.ActiveTab })
            .FirstOrDefaultAsync(cancellationToken);
        return (row?.PointedPieceId, row?.ActiveTab);
    }

    // WC220-R029, R049: the goal state the agent last returned for this conversation, handed back unchanged so the next goal turn reads it.
    private async Task<JsonElement?> GoalStateAsync(
        Guid conversationId,
        CancellationToken cancellationToken
    )
    {
        await using var store = await stores!.CreateDbContextAsync(cancellationToken);
        var stored = await store
            .OutputDeclarations.AsNoTracking()
            .Where(row => row.ConversationId == conversationId && row.GoalStateJson != null)
            .OrderByDescending(row => row.DeclaredAt)
            .ThenByDescending(row => row.Sequence)
            .Select(row => row.GoalStateJson)
            .FirstOrDefaultAsync(cancellationToken);
        if (stored is null)
            return null;
        using var document = JsonDocument.Parse(stored);
        return OutputDeclarationShape.GoalStateIsValid(document.RootElement)
            ? document.RootElement.Clone()
            : null;
    }

    private const int MaximumPackages = 12;
    private const int MaximumPackageUnits = 24;

    private static readonly System.Text.RegularExpressions.Regex PackageCodePattern = new(
        "^[A-Za-z0-9_-]{1,32}$",
        System.Text.RegularExpressions.RegexOptions.CultureInvariant,
        TimeSpan.FromMilliseconds(100)
    );

    private static readonly System.Text.RegularExpressions.Regex ComponentIdPattern = new(
        "^[A-Z][A-Z0-9_]{2,63}$",
        System.Text.RegularExpressions.RegexOptions.CultureInvariant,
        TimeSpan.FromMilliseconds(100)
    );

    // WC220-R027, R064: the published packages of this agent version from the delivered package source, as counted units only. With the source
    // unconfigured or unreachable nothing is passed, and the agent then says it cannot see what the package includes (every track only watches).
    private async Task<IReadOnlyList<PackageUnits>?> PackageUnitsAsync(
        OperationalMandateV1 mandate,
        CancellationToken cancellationToken
    )
    {
        if (packageCatalog is null)
            return null;
        try
        {
            var page = await packageCatalog.ListAsync(
                mandate.TenantId,
                mandate.ActorId.ToString("D"),
                mandate.ProfessionalType,
                mandate.ProfessionalVersion,
                null,
                MaximumPackages,
                Guid.NewGuid().ToString("D"),
                cancellationToken
            );
            var units = page
                .Items.Where(item => PackageCodePattern.IsMatch(item.PackageCode))
                .Take(MaximumPackages)
                .Select(item => new PackageUnits(
                    item.PackageCode,
                    item.DisplayName.Length > 40 ? item.DisplayName[..40] : item.DisplayName,
                    item.Components.Where(component =>
                            ComponentIdPattern.IsMatch(component.ComponentId)
                            && component.Quantity >= 0
                            && component.Cadence.Length is >= 1 and <= 32
                        )
                        .Take(MaximumPackageUnits)
                        .Select(component => new PackageUnit(
                            component.ComponentId,
                            component.Quantity,
                            component.Cadence
                        ))
                        .ToList()
                ))
                .ToList();
            return units.Count == 0 ? null : units;
        }
        catch (Exception exception)
            when (exception is PackageCatalogUnavailableException or PackageCatalogCursorException)
        {
            return null;
        }
    }

    // WC220-R061: the piece states the agent last returned for this conversation, in full (value, basis, evidence reference), so the agent
    // places the next answer against what is already in place instead of counting turns, and can compare a told fact with a public page.
    // Rows written before the full map was kept fall back to the state word of each piece in the last puzzle declaration.
    private async Task<IReadOnlyDictionary<string, JsonElement>?> PieceStatesAsync(
        Guid conversationId,
        CancellationToken cancellationToken
    )
    {
        await using var store = await stores!.CreateDbContextAsync(cancellationToken);
        var rows = store
            .OutputDeclarations.AsNoTracking()
            .Where(row => row.ConversationId == conversationId);
        var stored = await rows.Where(row => row.PieceStatesJson != null)
            .OrderByDescending(row => row.DeclaredAt)
            .ThenByDescending(row => row.Sequence)
            .Select(row => row.PieceStatesJson)
            .FirstOrDefaultAsync(cancellationToken);
        if (stored is not null)
        {
            using var map = JsonDocument.Parse(stored);
            if (OutputDeclarationShape.PieceStatesAreValid(map.RootElement))
            {
                var full = map
                    .RootElement.EnumerateObject()
                    .ToDictionary(
                        piece => piece.Name,
                        piece => piece.Value.Clone(),
                        StringComparer.Ordinal
                    );
                return full.Count == 0 ? null : full;
            }
        }
        var declaration = await rows.Where(row => row.ComponentKind == "PUZZLE")
            .OrderByDescending(row => row.DeclaredAt)
            .ThenByDescending(row => row.Sequence)
            .Select(row => row.DeclarationJson)
            .FirstOrDefaultAsync(cancellationToken);
        if (declaration is null)
            return null;
        using var document = JsonDocument.Parse(declaration);
        if (
            !document.RootElement.TryGetProperty("data", out var data)
            || !data.TryGetProperty("pieces", out var pieces)
            || pieces.ValueKind != JsonValueKind.Array
        )
            return null;
        var states = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var piece in pieces.EnumerateArray())
            if (
                states.Count < 64
                && piece.TryGetProperty("pieceId", out var id)
                && id.ValueKind == JsonValueKind.String
                && id.GetString() is { Length: > 0 and <= 64 } pieceId
                && piece.TryGetProperty("state", out var state)
                && state.ValueKind == JsonValueKind.String
                && state.GetString() is { Length: > 0 and <= 16 } pieceState
            )
                states[pieceId] = JsonSerializer.SerializeToElement(pieceState);
        return states.Count == 0 ? null : states;
    }

    private async Task<InductionContext?> CountedInductionContextAsync(
        Guid conversationId,
        Guid messageId,
        CancellationToken cancellationToken
    )
    {
        if (stores is null)
            return null;
        await using var store = await stores.CreateDbContextAsync(cancellationToken);
        var customerMessages = await store
            .Messages.AsNoTracking()
            .Where(value => value.ConversationId == conversationId && value.Actor == "CUSTOMER")
            .OrderBy(value => value.Sequence)
            .Select(value => new
            {
                value.MessageId,
                value.Sequence,
                value.ContentJson,
            })
            .ToListAsync(cancellationToken);
        var position = customerMessages.FindIndex(value => value.MessageId == messageId);
        if (position < 0)
            return null;
        var texts = customerMessages
            .Select(value => ChatFieldCapture.TextOf(value.ContentJson))
            .ToList();
        var (answeredTurns, kind) = ChatIntent.Progress(texts, position);
        // WC236-R020: the message's own acceptance sequence travels with the turn, so the runtime runs the messages of a relationship in that order.
        var acceptedSequence = customerMessages[position].Sequence;
        long? previousSequence = position > 0 ? customerMessages[position - 1].Sequence : null;
        if (kind == ChatIntentKind.Answer)
            return new InductionContext(
                answeredTurns,
                MessageSequence: acceptedSequence,
                PreviousMessageSequence: previousSequence
            );
        var current = customerMessages[position];
        var field =
            kind == ChatIntentKind.Question
                ? ChatIntent.FieldNamedIn(texts[position])
                    ?? await ChatFieldCapture.AskedFieldAsync(
                        store,
                        conversationId,
                        current.Sequence,
                        cancellationToken
                    )
                : null;
        return new InductionContext(
            answeredTurns,
            ChatIntent.NoteFor(kind, field),
            MessageSequence: acceptedSequence,
            PreviousMessageSequence: previousSequence
        );
    }

    private sealed record ExecutionReceipt(
        string SchemaVersion,
        Guid ExecutionId,
        Guid ConversationId,
        Guid MessageId,
        string State,
        bool Partial,
        bool Replayed,
        DateTimeOffset AcceptedAt,
        string? CompletionReason = null,
        DateTimeOffset? UpdatedAt = null
    );

    private async Task<Binding.VersionBindingV1?> BindingForAsync(
        OperationalMandateV1 mandate,
        CancellationToken cancellationToken
    )
    {
        if (employmentPins is null)
            return null;
        try
        {
            return await employmentPins.ReadAsync(
                mandate.TenantId,
                mandate.RelationshipId,
                cancellationToken
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            // An unreadable pin is no binding: the runtime then records ADMISSION_ONLY and never an invented pin.
            return null;
        }
    }

    public async Task StartAsync(
        Guid conversationId,
        Guid executionId,
        Guid messageId,
        Guid relationshipId,
        string locale,
        IReadOnlyList<ConversationTextBlockV1> content,
        OperationalMandateV1 operationalMandate,
        Guid idempotencyKey,
        CancellationToken cancellationToken
    )
    {
        if (
            workloadIdentity is null
            || content.Count != 1
            || relationshipId != operationalMandate.RelationshipId
            || idempotencyKey != operationalMandate.IdempotencyIdentity
            || executionId == Guid.Empty
        )
            throw new ConversationExecutionUnavailableException();
        // The customer's answer to the question the agent just asked is saved to that question's field, to be confirmed.
        if (chatFieldCapture is not null && stores is not null)
            await chatFieldCapture.CaptureAsync(
                stores,
                conversationId,
                messageId,
                operationalMandate.TenantId,
                relationshipId,
                operationalMandate.ActorId,
                content[0].Text,
                cancellationToken
            );
        var runtimeExecutionId = ConversationExecutionIdentity.Create(
            operationalMandate.TenantId,
            relationshipId,
            operationalMandate.ActorId,
            conversationId,
            idempotencyKey
        );
        using var request = new HttpRequestMessage(
            HttpMethod.Post,
            $"api/v1/internal/conversations/{conversationId:D}/executions"
        );
        request.Headers.Add("Idempotency-Key", idempotencyKey.ToString("D"));
        request.Headers.Add("X-Correlation-Id", executionId.ToString("D"));
        var reservation = reasoningReservations is null
            ? null
            : await reasoningReservations.ReserveAsync(
                operationalMandate,
                runtimeExecutionId,
                cancellationToken
            );
        // SD-24: the binding and the context snapshot travel only with a turn that runs the loop; any other envelope is the delivered one and keeps its hash.
        var loopTurn =
            reservation is not null
            || TrialPass.ProfessionalLoopSwitches.On(
                configuration,
                operationalMandate.ProfessionalType
            );
        var held =
            loopTurn && heldSkillsReader is not null
                ? await heldSkillsReader.ReadAsync(operationalMandate, cancellationToken)
                : null;
        var body = new StartRequest(
            "1.0",
            messageId,
            operationalMandate.DecisionSpaceRevision,
            locale,
            operationalMandate,
            new ExecutionText("1.0", "TEXT", content[0].Text, content[0].Language ?? locale),
            await InductionContextForAsync(
                conversationId,
                messageId,
                operationalMandate,
                cancellationToken
            ),
            // WC225-R032: present only while the professional's loop switch is on and billing holds the allowance; absent, the envelope is the delivered one.
            reservation,
            loopTurn ? await BindingForAsync(operationalMandate, cancellationToken) : null,
            loopTurn && contextSnapshots is not null
                ? await contextSnapshots.BuildAsync(operationalMandate, cancellationToken)
                : null,
            held?.Skills,
            held is { Unavailable: true } ? true : null,
            held?.At,
            held?.At is null ? null : Context.ContextSnapshotBuilder.MaximumAgeSeconds,
            // WC232 G1: the per-skill authority the platform already holds, only on a loop turn; absent, the envelope is the delivered one.
            loopTurn && skillAuthorityReader is not null
                ? await skillAuthorityReader.ReadAsync(operationalMandate, cancellationToken)
                : null
        );
        var canonicalBody = AgentAdmissionCanonicalizer.Canonicalize(
            JsonSerializer.SerializeToElement(
                body,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
        try
        {
            request.Content = new StringContent(canonicalBody, Encoding.UTF8, "application/json");
            SignRequest(
                request,
                new ConversationExecutionCallerV1(
                    operationalMandate.TenantId,
                    operationalMandate.RelationshipId,
                    operationalMandate.ActorId,
                    operationalMandate.ActorRole,
                    operationalMandate.ConstitutionalDecisionRef,
                    runtimeExecutionId
                ),
                conversationId,
                messageId,
                executionId,
                idempotencyKey,
                "/api/v1/internal/conversations/{conversationId}/executions",
                "startConversationExecution",
                AgentAdmissionCanonicalizer.Digest(canonicalBody)["sha256:".Length..]
            );
            await SendCommandAsync(
                request,
                runtimeExecutionId,
                conversationId,
                messageId,
                cancelling: false,
                cancellationToken
            );
        }
        catch (Exception dispatchError)
            when (body.ReasoningReservation is not null && reasoningReservations is not null)
        {
            // Only a dispatch that provably never reached the runtime gives the allowance back. After an ambiguous failure the run may exist and complete, so the
            // hold stays and the turn's close settles or releases it once from the original reservation; the release never hides the failure.
            if (!DispatchMayHaveReachedRuntime(dispatchError))
                await reasoningReservations.ReleaseAsync(
                    operationalMandate,
                    runtimeExecutionId,
                    CancellationToken.None
                );
            throw;
        }
    }

    private static bool DispatchMayHaveReachedRuntime(Exception error) =>
        error switch
        {
            ConversationStoppedException => false,
            ConversationExecutionUnavailableException
            {
                Reason: ConversationRefusalReason.RuntimeRefused
            } => false,
            ConversationExecutionUnavailableException
            or HttpRequestException
            or OperationCanceledException => true,
            _ => false,
        };

    public async Task<BatchExecutionReceipt> StartBatchAsync(
        Guid conversationId,
        Guid batchId,
        Guid runtimeExecutionId,
        Guid relationshipId,
        IReadOnlyList<BatchExecutionSource> sources,
        CancellationToken cancellationToken
    )
    {
        if (
            workloadIdentity is null
            || conversationId == Guid.Empty
            || batchId == Guid.Empty
            || runtimeExecutionId == Guid.Empty
            || sources.Count is < 2 or > 3
            || sources.Any(source =>
                source.OperationalMandate.RelationshipId != relationshipId
                || source.IdempotencyKey != source.OperationalMandate.IdempotencyIdentity
            )
        )
            throw new ConversationExecutionUnavailableException();
        var first = sources[0];
        var prepared = PrepareBatchExecution(batchId, sources);
        using var request = new HttpRequestMessage(
            HttpMethod.Post,
            $"api/v1/internal/conversations/{conversationId:D}/batch-executions"
        );
        request.Headers.Add("Idempotency-Key", batchId.ToString("D"));
        request.Headers.Add("X-Correlation-Id", runtimeExecutionId.ToString("D"));
        request.Content = new StringContent(
            prepared.CanonicalBody,
            Encoding.UTF8,
            "application/json"
        );
        SignRequest(
            request,
            new(
                first.OperationalMandate.TenantId,
                relationshipId,
                first.OperationalMandate.ActorId,
                first.OperationalMandate.ActorRole,
                first.OperationalMandate.ConstitutionalDecisionRef,
                runtimeExecutionId
            ),
            conversationId,
            first.MessageId,
            runtimeExecutionId,
            batchId,
            "/api/v1/internal/conversations/{conversationId}/batch-executions",
            "startConversationBatchExecution",
            prepared.RequestDigest["sha256:".Length..]
        );
        var client = httpClientFactory.CreateClient("ConversationProfessionalRuntime");
        if (client.BaseAddress?.Scheme != Uri.UriSchemeHttps)
            throw new ConversationExecutionUnavailableException();
        try
        {
            using var response = await client.SendAsync(
                request,
                HttpCompletionOption.ResponseHeadersRead,
                cancellationToken
            );
            if (response.StatusCode == System.Net.HttpStatusCode.Locked)
                throw new ConversationStoppedException();
            if (
                response.StatusCode
                is not (System.Net.HttpStatusCode.Accepted or System.Net.HttpStatusCode.OK)
            )
                throw new ConversationExecutionUnavailableException();
            var receipt = await response.Content.ReadFromJsonAsync<BatchExecutionReceipt>(
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
                {
                    RespectRequiredConstructorParameters = true,
                },
                cancellationToken
            );
            if (
                receipt is null
                || receipt.SchemaVersion != "1.0"
                || receipt.BatchId != batchId
                || receipt.ExecutionId != runtimeExecutionId
                || receipt.ConversationId != conversationId
                || !string.Equals(
                    receipt.SourceListDigest,
                    prepared.SourceListDigest,
                    StringComparison.Ordinal
                )
                || !string.Equals(
                    receipt.RequestDigest,
                    prepared.RequestDigest,
                    StringComparison.Ordinal
                )
                || receipt.State != "ACCEPTED"
                || receipt.AcceptedAt == default
                || (response.StatusCode == System.Net.HttpStatusCode.OK) != receipt.Replayed
            )
                throw new ConversationExecutionUnavailableException();
            return receipt;
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            throw new ConversationExecutionUnavailableException();
        }
        catch (HttpRequestException)
        {
            throw new ConversationExecutionUnavailableException();
        }
        catch (JsonException)
        {
            throw new ConversationExecutionUnavailableException();
        }
    }

    // WC-221 C-03: a 409 carrying one of these runtime problem codes is a deterministic refusal of this request, not an outage.
    private static readonly string[] RuntimeRefusalCodes =
    [
        "EXECUTION_MANDATE_INVALID",
        "EXECUTION_IDEMPOTENCY_CONFLICT",
        "EXECUTION_DECISION_SPACE_STALE",
    ];

    internal static async Task<bool> IsRuntimeRefusalAsync(
        HttpResponseMessage response,
        CancellationToken cancellationToken
    )
    {
        if (response.StatusCode != System.Net.HttpStatusCode.Conflict)
            return false;
        try
        {
            await using var stream = await response.Content.ReadAsStreamAsync(cancellationToken);
            var buffer = new byte[4096];
            var length = 0;
            int count;
            while (
                length < buffer.Length
                && (count = await stream.ReadAsync(buffer.AsMemory(length), cancellationToken)) > 0
            )
                length += count;
            using var document = JsonDocument.Parse(buffer.AsMemory(0, length));
            return document.RootElement.ValueKind == JsonValueKind.Object
                && document.RootElement.TryGetProperty("code", out var code)
                && code.ValueKind == JsonValueKind.String
                && RuntimeRefusalCodes.Contains(code.GetString()!, StringComparer.Ordinal);
        }
        catch (Exception exception) when (exception is IOException or JsonException)
        {
            return false;
        }
    }

    private async Task<ExecutionReceipt> SendCommandAsync(
        HttpRequestMessage request,
        Guid runtimeExecutionId,
        Guid conversationId,
        Guid messageId,
        bool cancelling,
        CancellationToken cancellationToken
    )
    {
        var client = httpClientFactory.CreateClient("ConversationProfessionalRuntime");
        if (client.BaseAddress?.Scheme != Uri.UriSchemeHttps)
            throw new ConversationExecutionUnavailableException();
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        deadline.CancelAfter(
            client.Timeout == Timeout.InfiniteTimeSpan ? TimeSpan.FromSeconds(10) : client.Timeout
        );
        try
        {
            using var response = await client.SendAsync(
                request,
                HttpCompletionOption.ResponseHeadersRead,
                deadline.Token
            );
            if (response.StatusCode == System.Net.HttpStatusCode.Locked)
                throw new ConversationStoppedException();
            if (
                response.StatusCode
                is not (System.Net.HttpStatusCode.Accepted or System.Net.HttpStatusCode.OK)
            )
            {
                if (!cancelling && await IsRuntimeRefusalAsync(response, deadline.Token))
                    throw new ConversationExecutionUnavailableException(
                        ConversationRefusalReason.RuntimeRefused
                    );
                throw new ConversationExecutionUnavailableException();
            }
            using var body = new MemoryStream();
            await using var stream = await response.Content.ReadAsStreamAsync(deadline.Token);
            var buffer = new byte[4096];
            int count;
            while ((count = await stream.ReadAsync(buffer, deadline.Token)) > 0)
            {
                if (body.Length + count > 16_384)
                    throw new ConversationExecutionUnavailableException();
                body.Write(buffer, 0, count);
            }
            using var document = JsonDocument.Parse(body.ToArray());
            if (
                document.RootElement.ValueKind != JsonValueKind.Object
                || document
                    .RootElement.EnumerateObject()
                    .Select(value => value.Name)
                    .Distinct(StringComparer.OrdinalIgnoreCase)
                    .Count() != document.RootElement.EnumerateObject().Count()
            )
                throw new ConversationExecutionUnavailableException();
            var receipt = document.RootElement.Deserialize<ExecutionReceipt>(
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
                {
                    RespectRequiredConstructorParameters = true,
                }
            );
            if (
                receipt is null
                || receipt.SchemaVersion != "1.0"
                || receipt.ExecutionId != runtimeExecutionId
                || receipt.ConversationId != conversationId
                || receipt.MessageId != messageId
                || receipt.AcceptedAt == default
                || receipt.UpdatedAt < receipt.AcceptedAt
                || (response.StatusCode == System.Net.HttpStatusCode.OK && !receipt.Replayed)
                || (
                    response.StatusCode == System.Net.HttpStatusCode.Accepted
                    && (
                        receipt.Replayed
                        || (
                            !cancelling
                            && (
                                receipt.State != "ACCEPTED"
                                || receipt.Partial
                                || receipt.CompletionReason is not null
                            )
                        )
                        || (cancelling && receipt.State != "CANCELLED")
                    )
                )
                || receipt.State
                    is not (
                        "ACCEPTED"
                        or "QUEUED"
                        or "RUNNING"
                        or "COMPLETED"
                        or "FAILED"
                        or "CANCELLED"
                        or "STOPPED"
                        or "UNRESOLVED"
                    )
            )
                throw new ConversationExecutionUnavailableException();
            var terminal = receipt.State is "COMPLETED" or "FAILED" or "CANCELLED" or "STOPPED";
            if (
                (
                    terminal
                    && receipt.CompletionReason
                        != (
                            receipt.State switch
                            {
                                "COMPLETED" => "COMPLETE",
                                "FAILED" => "PARTIAL_FAILURE",
                                "CANCELLED" => "CANCELLED",
                                _ => "EMERGENCY_STOPPED",
                            }
                        )
                ) || (!terminal && receipt.CompletionReason is not null)
            )
                throw new ConversationExecutionUnavailableException();
            if (cancelling && !terminal)
                throw new ConversationExecutionUnavailableException();
            if (receipt.State == "STOPPED")
                throw new ConversationStoppedException();
            return receipt;
        }
        catch (Exception exception)
            when (exception is HttpRequestException or IOException or JsonException
                || (
                    exception is OperationCanceledException
                    && !cancellationToken.IsCancellationRequested
                )
            )
        {
            throw new ConversationExecutionUnavailableException();
        }
    }

    public async Task<ConversationExecutionStatusV1> CancelAsync(
        Guid conversationId,
        Guid executionId,
        Guid messageId,
        ConversationExecutionCallerV1 caller,
        Guid idempotencyKey,
        CancellationToken cancellationToken
    )
    {
        if (
            workloadIdentity is null
            || caller.RuntimeExecutionId == Guid.Empty
            || caller.ActorId == Guid.Empty
            || caller.TenantId == Guid.Empty
            || caller.RelationshipId == Guid.Empty
            || string.IsNullOrWhiteSpace(caller.ActorRole)
            || string.IsNullOrWhiteSpace(caller.ConstitutionalDecisionRef)
        )
            throw new ConversationExecutionUnavailableException();
        using var request = new HttpRequestMessage(
            HttpMethod.Delete,
            $"api/v1/internal/conversations/{conversationId:D}/executions/{caller.RuntimeExecutionId:D}"
        );
        request.Headers.Add("Idempotency-Key", idempotencyKey.ToString("D"));
        request.Headers.Add("X-Correlation-Id", executionId.ToString("D"));
        SignRequest(
            request,
            caller,
            conversationId,
            messageId,
            executionId,
            idempotencyKey,
            "/api/v1/internal/conversations/{conversationId}/executions/{executionId}",
            "cancelConversationExecutionInternal",
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
        var receipt = await SendCommandAsync(
            request,
            caller.RuntimeExecutionId,
            conversationId,
            messageId,
            cancelling: true,
            cancellationToken
        );
        return new(
            "1.0",
            executionId,
            receipt.State,
            receipt.Partial,
            receipt.CompletionReason,
            receipt.UpdatedAt ?? receipt.AcceptedAt
        );
    }

    private void SignRequest(
        HttpRequestMessage request,
        ConversationExecutionCallerV1 caller,
        Guid conversationId,
        Guid messageId,
        Guid correlationId,
        Guid idempotencyKey,
        string route,
        string operation,
        string requestDigest,
        string? cursor = null
    )
    {
        var identity = workloadIdentity ?? throw new ConversationExecutionUnavailableException();
        if (!identity.IsAvailable)
            throw new ConversationExecutionUnavailableException();
        var versions = new Dictionary<string, string>
        {
            ["constitutional_decision"] = caller.ConstitutionalDecisionRef,
            ["message"] = messageId.ToString("D"),
        };
        if (cursor is not null)
            versions["cursor"] = cursor;
        request.Headers.Authorization = new AuthenticationHeaderValue(
            "Bearer",
            identity.Sign(
                new DelegatedRequestContext(
                    caller.ActorId.ToString("D"),
                    caller.ActorRole,
                    caller.TenantId.ToString("D"),
                    caller.RelationshipId.ToString("D"),
                    operation,
                    conversationId.ToString("D"),
                    caller.RuntimeExecutionId.ToString("D"),
                    idempotencyKey.ToString("D"),
                    versions,
                    correlationId.ToString("D")
                ),
                identity.GetAudience("professional-runtime"),
                request.Method.Method,
                route,
                operation,
                1,
                requestDigest,
                DateTimeOffset.UtcNow
            )
        );
    }
}
