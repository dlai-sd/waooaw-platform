// Implements: architecture/reference/api-specs/business-platform.openapi.yaml §RelationshipCheckoutOutcome
// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-04
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R005
// Constitutional basis: C-005, C-023, C-026, C-059

using System.Security.Claims;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Autonomous;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record AdmitEmploymentRelationshipRequest(
    Guid EvaluationIntentId,
    string ProfessionalType,
    Guid ProfessionalAdmissionId,
    string ProfessionalVersion,
    Guid? CorrelationId = null,
    Guid? ClientIntentId = null,
    string? EngagementIntent = null,
    string? DisclosureVersion = null,
    string? SafeReturnTarget = null
);

public sealed record TransitionEmploymentRelationshipRequest(
    [property: JsonConverter(typeof(RelationshipStateJsonConverter))]
        EmploymentRelationshipState TargetState,
    Guid ActorParticipantId,
    [property: JsonConverter(typeof(RelationshipRoleJsonConverter))]
        RelationshipParticipantRole ActorRole,
    Guid CorrelationId,
    bool ExplicitEmergencyRelease = false,
    Guid? OriginatingStopEvidenceId = null,
    Guid? OriginatingStopCorrelationId = null,
    string? ReleaseConfirmation = null,
    string? ReleaseJustification = null
);

public sealed record StopEmploymentRelationshipRequest(Guid? CorrelationId = null);

public sealed record ReleaseEmploymentRelationshipStopRequest(
    Guid OriginatingStopEvidenceId,
    Guid OriginatingStopCorrelationId,
    string ReleaseConfirmation,
    string ReleaseJustification,
    [property: JsonConverter(typeof(RelationshipStateJsonConverter))]
        EmploymentRelationshipState TargetState,
    Guid? CorrelationId = null
);

public sealed record StartRelationshipTrialRequest(Guid? CorrelationId = null);

public sealed record PrepareRelationshipHandoffRequest(
    string TargetChannel,
    string TargetConversationId,
    string CommandPurpose,
    Guid? CorrelationId = null
);

public sealed record ActivateRelationshipHandoffRequest(
    string TargetConversationId,
    Guid? CorrelationId = null
);

public sealed record RelationshipChannelBindingResponse(
    Guid BindingId,
    string Channel,
    string ConversationId,
    string Assurance,
    string Status
);

public sealed record RelationshipHandoffResponse(
    Guid HandoffId,
    Guid RelationshipId,
    string Status,
    RelationshipChannelBindingResponse SourceBinding,
    RelationshipChannelBindingResponse TargetBinding,
    NeutralContinuityEnvelope ContinuityEnvelope,
    bool Replayed,
    Guid? ResolutionEvidenceId,
    DateTimeOffset? CommittedAt
);

public sealed record ProposeEmploymentContractRequest(
    EmploymentContractCommercialTerms CommercialTerms,
    Guid? CorrelationId = null
);

public sealed record PrepareRelationshipHireRequest(
    string BusinessName,
    string Location,
    string BusinessNature,
    string Goal,
    string SuccessMeasure,
    long BudgetCeilingInrPaise,
    IReadOnlyList<string> SelectedSkillIds,
    string AuthorityScopeConfirmation,
    Guid? CorrelationId = null
);

public sealed record AcceptEmploymentContractRequest(
    string ContractHash,
    string ScopeConfirmation,
    Guid? CorrelationId = null,
    bool? DelegatedAutonomy = null
);

public sealed record ChangeDelegatedAutonomyRequest(string Action);

public sealed record EmploymentContractResponse(
    Guid ContractId,
    int Version,
    string ContractHash,
    string State,
    EmploymentContractDocument Document,
    DateTimeOffset CreatedAt
);

public sealed record ContractAcceptanceResponse(
    Guid AcceptanceId,
    Guid ContractId,
    int ContractVersion,
    string ContractHash,
    string AuthenticationAssurance,
    Guid AcceptanceEvidenceId,
    DateTimeOffset AcceptedAt
);

public sealed record ContractJourneyResponse(
    Guid ContractId,
    int Version,
    string ContractHash,
    EmploymentContractDocument Document,
    string RelationshipState,
    string AcceptanceState,
    string PaymentState,
    string ActivationState
);

public sealed class RelationshipStateJsonConverter : JsonConverter<EmploymentRelationshipState>
{
    public override EmploymentRelationshipState Read(
        ref Utf8JsonReader reader,
        Type typeToConvert,
        JsonSerializerOptions options
    )
    {
        try
        {
            return RelationshipStateCodec.FromDatabase(
                reader.GetString()
                    ?? throw new JsonException("Relationship state must be a string.")
            );
        }
        catch (InvalidOperationException exception)
        {
            throw new JsonException("Relationship state is invalid.", exception);
        }
    }

    public override void Write(
        Utf8JsonWriter writer,
        EmploymentRelationshipState value,
        JsonSerializerOptions options
    ) => writer.WriteStringValue(RelationshipStateCodec.ToDatabase(value));
}

public sealed class RelationshipRoleJsonConverter : JsonConverter<RelationshipParticipantRole>
{
    public override RelationshipParticipantRole Read(
        ref Utf8JsonReader reader,
        Type typeToConvert,
        JsonSerializerOptions options
    )
    {
        try
        {
            return RelationshipRoleCodec.FromDatabase(
                reader.GetString() ?? throw new JsonException("Relationship role must be a string.")
            );
        }
        catch (InvalidOperationException exception)
        {
            throw new JsonException("Relationship role is invalid.", exception);
        }
    }

    public override void Write(
        Utf8JsonWriter writer,
        RelationshipParticipantRole value,
        JsonSerializerOptions options
    ) => writer.WriteStringValue(RelationshipRoleCodec.ToDatabase(value));
}

public sealed record EmploymentRelationshipResponse(
    Guid RelationshipId,
    Guid AgentInstanceId,
    Guid? ProfessionalAdmissionId,
    string ProfessionalType,
    string? ProfessionalVersion,
    DateTimeOffset AgentInstanceMintedAt,
    string State,
    int StateVersion,
    DateTimeOffset CreatedAt,
    DateTimeOffset UpdatedAt
);

public sealed record CustomerPortalDestinationResponse(
    string Surface,
    Guid? RelationshipId = null,
    string? SubjectId = null
);

public sealed record EmploymentRelationshipSummaryResponse(
    Guid RelationshipId,
    Guid AgentInstanceId,
    Guid? ProfessionalAdmissionId,
    string ProfessionalType,
    string? ProfessionalVersion,
    string ProfessionalDisplayName,
    string? AcquisitionMode,
    string LifecycleState,
    string? TrialStatus,
    string? CurrentGoalSummary,
    string UnreadState,
    string AvailabilityState,
    string CurrencyState,
    string ConfigurationState,
    int EnabledSkillCount,
    int PendingSkillCount,
    string? CurrentWorkSummary,
    string? BlockerSummary,
    string PerformanceSummary,
    string BillingSummary,
    string NextActionLabel,
    DateTimeOffset LastAuthoritativelyConfirmedAt,
    CustomerPortalDestinationResponse ResumeTarget,
    string? CommercialState = null,
    DateTimeOffset? CommercialStateUntil = null,
    DateTimeOffset? EndsAt = null,
    string? EndsKind = null
);

public sealed record EmploymentRelationshipCollectionResponse(
    string SchemaVersion,
    DateTimeOffset ProducedAt,
    string? NextCursor,
    CustomerPortalDestinationResponse? DefaultResumeTarget,
    IReadOnlyList<EmploymentRelationshipSummaryResponse> Items
);

public sealed record CreateMyAgentsSelectionRequest(string OutcomeKind);

public sealed record ConsumeMyAgentsSelectionRequest(string Handle);

public sealed record MyAgentsSelectionResponse(string Handle, DateTimeOffset ExpiresAt);

public sealed record ConsumedMyAgentsSelectionResponse(Guid RelationshipId, string OutcomeKind);

public sealed record RelationshipTimelineEntryResponse(
    int StateVersion,
    string? FromState,
    string ToState,
    Guid ActorParticipantId,
    string ActorRole,
    Guid CorrelationId,
    Guid EvidenceId,
    DateTimeOffset OccurredAt
);

[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/employment/relationships")]
public sealed class EmploymentRelationshipsController : ControllerBase
{
    private readonly EmploymentRelationshipService _service;
    private readonly CustomerEngagementAdmissionService? _customerEngagementAdmission;
    private readonly RelationshipTrialService? _trials;
    private readonly EmploymentContractService? _contracts;
    private readonly EmploymentContractAcceptanceService? _contractAcceptances;
    private readonly RelationshipPaymentService? _payments;
    private readonly ActivationWorkflowDispatchService? _activationDispatch;
    private readonly ChannelContinuityService? _continuity;
    private readonly RelationshipEmergencyStopService? _emergencyStops;
    private readonly RelationshipConfigurationService? _configuration;
    private readonly IProfessionalCatalog? _professionalCatalog;
    private readonly TrialHireLinkService? _trialHire;
    private readonly IConfiguration? _appSettings;

    public EmploymentRelationshipsController(
        EmploymentRelationshipService service,
        RelationshipTrialService? trials = null,
        EmploymentContractService? contracts = null,
        EmploymentContractAcceptanceService? contractAcceptances = null,
        RelationshipPaymentService? payments = null,
        ActivationWorkflowDispatchService? activationDispatch = null,
        ChannelContinuityService? continuity = null,
        RelationshipEmergencyStopService? emergencyStops = null,
        RelationshipConfigurationService? configuration = null,
        IProfessionalCatalog? professionalCatalog = null,
        MyAgentsSelectionService? selections = null,
        CustomerEngagementAdmissionService? customerEngagementAdmission = null,
        CustomerBillingService? commercial = null,
        TrialHireLinkService? trialHire = null,
        IConfiguration? appSettings = null,
        DelegatedAutonomyService? delegation = null
    )
    {
        _delegation = delegation;
        _service = service;
        _trialHire = trialHire;
        _appSettings = appSettings;
        _commercial = commercial;
        _customerEngagementAdmission = customerEngagementAdmission;
        _trials = trials;
        _contracts = contracts;
        _contractAcceptances = contractAcceptances;
        _payments = payments;
        _activationDispatch = activationDispatch;
        _continuity = continuity;
        _emergencyStops = emergencyStops;
        _configuration = configuration;
        _professionalCatalog = professionalCatalog;
        _selections = selections;
    }

    private readonly MyAgentsSelectionService? _selections;
    private readonly DelegatedAutonomyService? _delegation;
    private readonly CustomerBillingService? _commercial;

    [HttpGet]
    [CustomerIdentityRoute(requiresMembership: true)]
    public async Task<IActionResult> ListAsync(
        [FromQuery] string? cursor,
        [FromQuery] int limit = 20,
        CancellationToken cancellationToken = default
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Unauthorized();
        if (
            limit is < 1 or > 100
            || Request.Query.Keys.Any(key => key is not "cursor" and not "limit")
            || Request.Query.ContainsKey("cursor")
                && (cursor is null || cursor.Length is < 16 or > 2048)
        )
            return Problem(
                statusCode: StatusCodes.Status400BadRequest,
                title: "Invalid pagination",
                detail: "limit must be between 1 and 100."
            );

        try
        {
            var page = await _service.ListAuthorizedAsync(
                tenantId,
                participantId,
                cursor,
                limit,
                cancellationToken
            );
            var statuses = _trials is null
                ? new Dictionary<Guid, string>()
                : await _trials.GetAuthoritativeStatusesAsync(
                    tenantId,
                    page.Items.Select(item => item.Relationship.RelationshipId).ToArray(),
                    cancellationToken
                );
            var trialEnds = _trials is null
                ? new Dictionary<Guid, DateTimeOffset>()
                : await _trials.GetTrialEndDatesAsync(
                    tenantId,
                    page.Items.Select(item => item.Relationship.RelationshipId).ToArray(),
                    cancellationToken
                );
            var lifecycles = await CommercialLifecyclesAsync(
                tenantId,
                participantId,
                page.Items.Select(item => item.Relationship),
                cancellationToken
            );
            var items = page
                .Items.Select(item =>
                    ToPortalSummary(
                        item.Relationship,
                        _professionalCatalog
                            ?.GetDisclosure(item.Relationship.ProfessionalType)
                            ?.DisplayName
                            ?? item.Relationship.ProfessionalType,
                        item.CurrentGoalSummary,
                        statuses.TryGetValue(item.Relationship.RelationshipId, out var status)
                            ? status
                            : item.TrialStatus,
                        item.EnabledSkillCount,
                        item.PendingSkillCount,
                        lifecycles.GetValueOrDefault(item.Relationship.RelationshipId),
                        trialEnds.TryGetValue(item.Relationship.RelationshipId, out var trialEnd)
                            ? trialEnd
                            : null
                    )
                )
                .ToArray();
            return Ok(
                new EmploymentRelationshipCollectionResponse(
                    "1.0.0",
                    DateTimeOffset.UtcNow,
                    page.NextCursor,
                    items.FirstOrDefault()?.ResumeTarget,
                    items
                )
            );
        }
        catch (ArgumentException)
        {
            return new ObjectResult(
                new
                {
                    type = "https://waooaw.com/problems/relationship-workspace-not-accessible",
                    title = "The relationship workspace is not accessible",
                    status = StatusCodes.Status404NotFound,
                    code = "RELATIONSHIP_WORKSPACE_NOT_ACCESSIBLE",
                    correlationId = Guid.NewGuid(),
                }
            )
            {
                StatusCode = StatusCodes.Status404NotFound,
                ContentTypes = { "application/problem+json" },
            };
        }
    }

    [HttpPost("{relationshipId:guid}/selection-flash")]
    [CustomerIdentityRoute(requiresMembership: true)]
    public async Task<IActionResult> CreateSelectionFlashAsync(
        Guid relationshipId,
        [FromBody] CreateMyAgentsSelectionRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Unauthorized();
        if (_selections is null)
            return Problem(statusCode: 503, title: "Selection handoff unavailable");
        try
        {
            var result = await _selections.CreateAsync(
                tenantId,
                participantId,
                relationshipId,
                request.OutcomeKind,
                cancellationToken
            );
            return Ok(new MyAgentsSelectionResponse(result.Handle, result.ExpiresAt));
        }
        catch (ArgumentException exception)
        {
            return ValidationProblem(exception.Message);
        }
        catch (InvalidOperationException)
        {
            return Problem(
                statusCode: StatusCodes.Status409Conflict,
                title: "Relationship outcome is not authoritative",
                extensions: new Dictionary<string, object?>
                {
                    ["code"] = "RELATIONSHIP_OUTCOME_NOT_AUTHORITATIVE",
                }
            );
        }
    }

    [HttpPost("selection-flash/consume")]
    [CustomerIdentityRoute(requiresMembership: true)]
    public async Task<IActionResult> ConsumeSelectionFlashAsync(
        [FromBody] ConsumeMyAgentsSelectionRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Unauthorized();
        if (
            request.Handle.Length != 64
            || request.Handle.Any(character =>
                character is not (>= '0' and <= '9') and not (>= 'a' and <= 'f')
            )
        )
            return ValidationProblem("Selection handle is invalid.");
        if (_selections is null)
            return NoContent();
        var result = await _selections.ConsumeAsync(
            tenantId,
            participantId,
            request.Handle,
            cancellationToken
        );
        return result is null
            ? NoContent()
            : Ok(new ConsumedMyAgentsSelectionResponse(result.RelationshipId, result.OutcomeKind));
    }

    [HttpPost]
    [CustomerIdentityRoute(requiresMembership: true)]
    public async Task<IActionResult> AdmitAsync(
        [FromBody] AdmitEmploymentRelationshipRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
        {
            return Forbid();
        }

        try
        {
            if (request.ClientIntentId.HasValue)
            {
                var admissionIdempotencyKey = Request.Headers.TryGetValue(
                    "Idempotency-Key",
                    out var idempotencyKey
                )
                    ? idempotencyKey.ToString()
                    : request.ClientIntentId.Value.ToString("D");
                if (
                    _customerEngagementAdmission is null
                    || request.EngagementIntent is not ("TRIAL" or "HIRE")
                    || string.IsNullOrWhiteSpace(request.DisclosureVersion)
                    || request.DisclosureVersion.Length > 128
                    || request.SafeReturnTarget?.Length > 512
                    || admissionIdempotencyKey.Length is < 16 or > 128
                )
                    return ValidationProblem("Customer engagement admission fields are invalid.");
                var canonicalHash = Convert.ToHexStringLower(
                    System.Security.Cryptography.SHA256.HashData(
                        System.Text.Encoding.UTF8.GetBytes(
                            JsonSerializer.Serialize(
                                new
                                {
                                    request.ClientIntentId,
                                    request.EngagementIntent,
                                    request.ProfessionalType,
                                    request.ProfessionalAdmissionId,
                                    request.ProfessionalVersion,
                                    request.DisclosureVersion,
                                    request.SafeReturnTarget,
                                }
                            )
                        )
                    )
                );
                Response.Headers.CacheControl = "no-store";
                var outcome = await _customerEngagementAdmission.AdmitAsync(
                    tenantId,
                    participantId,
                    request.ClientIntentId.Value,
                    admissionIdempotencyKey,
                    canonicalHash,
                    request.EngagementIntent,
                    request.ProfessionalType,
                    request.ProfessionalAdmissionId,
                    request.ProfessionalVersion,
                    request.DisclosureVersion,
                    request.CorrelationId ?? Guid.NewGuid(),
                    cancellationToken
                );
                return outcome.Replayed
                    ? Ok(outcome)
                    : CreatedAtAction(
                        nameof(GetAsync),
                        new { relationshipId = outcome.RelationshipId },
                        outcome
                    );
            }
            var result = await _service.AdmitAsync(
                tenantId,
                participantId,
                request.EvaluationIntentId,
                request.ProfessionalType,
                request.ProfessionalAdmissionId,
                request.ProfessionalVersion,
                request.CorrelationId ?? Guid.NewGuid(),
                cancellationToken
            );
            var response = ToResponse(result.Relationship);
            return result.Created
                ? CreatedAtAction(
                    nameof(GetAsync),
                    new { relationshipId = response.RelationshipId },
                    response
                )
                : Ok(response);
        }
        catch (ArgumentException exception)
        {
            return ValidationProblem(exception.Message);
        }
        catch (ProfessionalAdmissionBindingException exception)
        {
            return Conflict(
                new { error = "PROFESSIONAL_ADMISSION_BINDING_INVALID", detail = exception.Message }
            );
        }
        catch (CustomerEngagementAdmissionConflictException)
        {
            return Conflict(
                new
                {
                    error = "CUSTOMER_ENGAGEMENT_ADMISSION_CONFLICT",
                    detail = "The replay identifiers were already used with different admission material.",
                }
            );
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: StatusCodes.Status403Forbidden,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(
                statusCode: StatusCodes.Status503ServiceUnavailable,
                title: "Constitutional evidence unavailable"
            );
        }
    }

    [HttpGet("{relationshipId:guid}")]
    public async Task<IActionResult> GetAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId))
        {
            return Forbid();
        }

        var relationship = await _service.GetAsync(tenantId, relationshipId, cancellationToken);
        return relationship is null ? NotFound() : Ok(ToResponse(relationship));
    }

    [HttpGet("{relationshipId:guid}/timeline")]
    public async Task<IActionResult> GetTimelineAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId))
        {
            return Forbid();
        }

        if (await _service.GetAsync(tenantId, relationshipId, cancellationToken) is null)
        {
            return NotFound();
        }

        var timeline = await _service.GetTimelineAsync(tenantId, relationshipId, cancellationToken);
        return Ok(
            timeline.Select(value => new RelationshipTimelineEntryResponse(
                value.StateVersion,
                value.FromState.HasValue
                    ? RelationshipStateCodec.ToDatabase(value.FromState.Value)
                    : null,
                RelationshipStateCodec.ToDatabase(value.ToState),
                value.ActorParticipantId,
                RelationshipRoleCodec.ToDatabase(value.ActorRole),
                value.CorrelationId,
                value.EvidenceId,
                value.OccurredAt
            ))
        );
    }

    [HttpPost("{relationshipId:guid}/handoffs")]
    public async Task<IActionResult> PrepareHandoffAsync(
        Guid relationshipId,
        [FromHeader(Name = "Idempotency-Key")] string idempotencyKey,
        [FromBody] PrepareRelationshipHandoffRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetContinuityIdentity(out var identity))
            return Forbid();
        if (_continuity is null)
            return Problem(statusCode: 503, title: "Channel continuity unavailable");
        if (!Guid.TryParse(idempotencyKey, out var parsedIdempotencyKey))
            return ValidationProblem("Idempotency-Key must be a UUID.");

        try
        {
            var handoff = await _continuity.PrepareAsync(
                tenantId,
                relationshipId,
                identity,
                new PrepareChannelHandoff(
                    request.TargetChannel,
                    request.TargetConversationId,
                    request.CommandPurpose,
                    request.CorrelationId ?? Guid.NewGuid(),
                    parsedIdempotencyKey
                ),
                cancellationToken
            );
            return handoff.Replayed
                ? Ok(ToHandoffResponse(handoff))
                : StatusCode(201, ToHandoffResponse(handoff));
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (ArgumentException exception)
        {
            return ValidationProblem(exception.Message);
        }
        catch (ChannelContinuityLockedException exception)
        {
            return Problem(
                statusCode: 423,
                title: "Relationship is stopped",
                detail: exception.Message
            );
        }
        catch (ChannelContinuityConflictException exception)
        {
            return Conflict(new { error = "HANDOFF_CONFLICT", detail = exception.Message });
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Channel handoff remains unresolved");
        }
    }

    [HttpPost("{relationshipId:guid}/handoffs/{handoffId:guid}/activate")]
    public async Task<IActionResult> ActivateHandoffAsync(
        Guid relationshipId,
        Guid handoffId,
        [FromHeader(Name = "Idempotency-Key")] string idempotencyKey,
        [FromBody] ActivateRelationshipHandoffRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetContinuityIdentity(out var identity))
            return Forbid();
        if (_continuity is null)
            return Problem(statusCode: 503, title: "Channel continuity unavailable");
        if (!Guid.TryParse(idempotencyKey, out var parsedIdempotencyKey))
            return ValidationProblem("Idempotency-Key must be a UUID.");
        if (!TryGetContinuityEnvelope(out var envelope))
            return Forbid();

        try
        {
            var handoff = await _continuity.ActivateAsync(
                tenantId,
                relationshipId,
                handoffId,
                identity,
                new ActivateChannelHandoff(
                    request.TargetConversationId,
                    request.CorrelationId ?? Guid.NewGuid(),
                    parsedIdempotencyKey,
                    envelope
                ),
                cancellationToken
            );
            return Ok(ToHandoffResponse(handoff));
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (ChannelContinuityLockedException exception)
        {
            return Problem(
                statusCode: 423,
                title: "Relationship is stopped",
                detail: exception.Message
            );
        }
        catch (ChannelContinuityConflictException exception)
        {
            return Conflict(new { error = "HANDOFF_CONFLICT", detail = exception.Message });
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Target authentication denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Channel handoff remains unresolved");
        }
    }

    [Authorize(Policy = "InternalService")]
    [HttpPost("{relationshipId:guid}/transitions")]
    public async Task<IActionResult> TransitionAsync(
        Guid relationshipId,
        [FromBody] TransitionEmploymentRelationshipRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId))
        {
            return Forbid();
        }

        try
        {
            var relationship = await _service.TransitionAsync(
                tenantId,
                relationshipId,
                request.ActorParticipantId,
                request.ActorRole,
                request.TargetState,
                request.CorrelationId,
                request.ExplicitEmergencyRelease,
                cancellationToken,
                BuildEmergencyReleaseAuthorization(request)
            );
            return relationship is null ? NotFound() : Ok(ToResponse(relationship));
        }
        catch (IllegalRelationshipTransitionException exception)
        {
            return Conflict(
                new { error = "ILLEGAL_RELATIONSHIP_TRANSITION", detail = exception.Message }
            );
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: StatusCodes.Status403Forbidden,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (DbUpdateConcurrencyException)
        {
            return Conflict(new { error = "RELATIONSHIP_VERSION_CONFLICT" });
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(
                statusCode: StatusCodes.Status503ServiceUnavailable,
                title: "Constitutional evidence unavailable"
            );
        }
    }

    [HttpPost("{relationshipId:guid}/emergency-stop")]
    public async Task<IActionResult> StopAsync(
        Guid relationshipId,
        [FromBody] StopEmploymentRelationshipRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_emergencyStops is null)
            return Problem(statusCode: 503, title: "Emergency Stop unavailable");
        var actorRole = await _service.GetActiveRoleAsync(
            tenantId,
            relationshipId,
            participantId,
            cancellationToken
        );
        if (actorRole is null)
            return NotFound();
        var current = await _service.GetAsync(tenantId, relationshipId, cancellationToken);
        if (current is null)
            return NotFound();
        if (current.State == EmploymentRelationshipState.StoppedEmergency)
            return Ok(ToResponse(current));
        try
        {
            var stopped = await _emergencyStops.StopAsync(
                tenantId,
                relationshipId,
                participantId,
                actorRole.Value,
                request.CorrelationId ?? Guid.NewGuid(),
                cancellationToken
            );
            return Ok(ToResponse(stopped!));
        }
        catch (IllegalRelationshipTransitionException exception)
        {
            return Conflict(
                new { error = "ILLEGAL_RELATIONSHIP_TRANSITION", detail = exception.Message }
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Emergency Stop remains unresolved");
        }
    }

    [HttpPost("{relationshipId:guid}/emergency-stop/release")]
    public async Task<IActionResult> ReleaseStopAsync(
        Guid relationshipId,
        [FromBody] ReleaseEmploymentRelationshipStopRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        try
        {
            var assurance = GetContractPortalAssurance();
            var released = await _service.TransitionAsync(
                tenantId,
                relationshipId,
                participantId,
                RelationshipParticipantRole.Employer,
                request.TargetState,
                request.CorrelationId ?? Guid.NewGuid(),
                true,
                cancellationToken,
                new EmergencyStopReleaseAuthorization(
                    assurance.IsKeycloakPortal,
                    User.FindFirstValue("authentication_assurance") ?? string.Empty,
                    assurance.AuthenticatedAt,
                    request.OriginatingStopEvidenceId,
                    request.OriginatingStopCorrelationId,
                    request.ReleaseConfirmation,
                    request.ReleaseJustification
                )
            );
            return released is null ? NotFound() : Ok(ToResponse(released));
        }
        catch (IllegalRelationshipTransitionException exception)
        {
            return Conflict(
                new { error = "ILLEGAL_RELATIONSHIP_TRANSITION", detail = exception.Message }
            );
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Emergency Stop release denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Emergency Stop remains active");
        }
    }

    [HttpPost("{relationshipId:guid}/trial")]
    public async Task<IActionResult> StartTrialAsync(
        Guid relationshipId,
        [FromBody] StartRelationshipTrialRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_trials is null)
            return Problem(statusCode: 503, title: "Trial owners unavailable");
        try
        {
            return Ok(
                await _trials.StartAsync(
                    tenantId,
                    relationshipId,
                    participantId,
                    request.CorrelationId ?? Guid.NewGuid(),
                    cancellationToken,
                    TrialIdentityHash.FromClaims(User)
                )
            );
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (IllegalRelationshipTransitionException exception)
        {
            return Conflict(
                new { error = "ILLEGAL_RELATIONSHIP_TRANSITION", detail = exception.Message }
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(
                statusCode: 503,
                title: "Trial owner outcome unresolved",
                detail: exception.Message
            );
        }
    }

    [HttpPost("{relationshipId:guid}/hire-setup")]
    public async Task<IActionResult> PrepareHireAsync(
        Guid relationshipId,
        [FromBody] PrepareRelationshipHireRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_configuration is null || _contracts is null || _professionalCatalog is null)
            return Problem(statusCode: 503, title: "Hire setup unavailable");
        if (
            request.AuthorityScopeConfirmation != "CONFIRM_AUTHORITY_SCOPE"
            || string.IsNullOrWhiteSpace(request.BusinessName)
            || request.BusinessName.Length > 160
            || string.IsNullOrWhiteSpace(request.Location)
            || request.Location.Length > 200
            || string.IsNullOrWhiteSpace(request.BusinessNature)
            || request.BusinessNature.Length > 1000
            || string.IsNullOrWhiteSpace(request.Goal)
            || request.Goal.Length > 1000
            || string.IsNullOrWhiteSpace(request.SuccessMeasure)
            || request.SuccessMeasure.Length > 500
            || request.BudgetCeilingInrPaise < 0
            || request.SelectedSkillIds is null
        )
            return ValidationProblem(
                "Hire setup fields and explicit authority confirmation are required."
            );

        try
        {
            var relationship = await _service.GetAsync(tenantId, relationshipId, cancellationToken);
            if (relationship is null)
                return NotFound();
            var correlationId = request.CorrelationId ?? Guid.NewGuid();
            await _service.EnsureHireEmployerRoleAsync(
                tenantId,
                relationshipId,
                participantId,
                correlationId,
                cancellationToken
            );
            var participantRole = await _service.GetActiveRoleAsync(
                tenantId,
                relationshipId,
                participantId,
                cancellationToken
            );
            if (
                relationship.State == EmploymentRelationshipState.ContractPendingAcceptance
                && string.Equals(relationship.AcquisitionMode, "HIRE", StringComparison.Ordinal)
                && participantRole == RelationshipParticipantRole.Employer
            )
            {
                var existing = await _contracts.GetLatestAsync(
                    tenantId,
                    relationshipId,
                    cancellationToken
                );
                return existing is null
                    ? Conflict(new { error = "HIRE_SETUP_INCOMPLETE" })
                    : Ok(ToContractResponse(existing));
            }
            if (
                relationship.State != EmploymentRelationshipState.Configuring
                || !string.Equals(relationship.AcquisitionMode, "HIRE", StringComparison.Ordinal)
                || participantRole != RelationshipParticipantRole.Employer
            )
                return Conflict(new { error = "HIRE_SETUP_STATE_CONFLICT" });

            var disclosure = _professionalCatalog.GetDisclosure(relationship.ProfessionalType);
            if (
                disclosure is null
                || !string.Equals(
                    disclosure.ProjectionVersion,
                    relationship.ProfessionalVersion,
                    StringComparison.Ordinal
                )
            )
                return Conflict(new { error = "PROFESSIONAL_DISCLOSURE_STALE" });
            var quotedTerms = await _contracts.GetQuotedTermsAsync(
                tenantId,
                relationshipId,
                cancellationToken
            );
            if (quotedTerms is null)
                return Conflict(new { error = "HIRE_QUOTE_UNAVAILABLE" });
            var selectedSkillIds = request
                .SelectedSkillIds.Select(value => value.Trim().ToUpperInvariant())
                .Where(value => value.Length > 0)
                .Distinct(StringComparer.Ordinal)
                .ToArray();
            var disclosedSkillIds = disclosure
                .Skills.Select(value => value.SkillId)
                .ToHashSet(StringComparer.Ordinal);
            if (
                selectedSkillIds.Length == 0
                || selectedSkillIds.Any(value => !disclosedSkillIds.Contains(value))
            )
                return ValidationProblem("Select one or more disclosed professional capabilities.");

            foreach (
                var context in new[]
                {
                    (Field: "NAME", Value: request.BusinessName),
                    (Field: "LOCATION", Value: request.Location),
                    (Field: "BUSINESS_NATURE", Value: request.BusinessNature),
                }
            )
            {
                await _configuration.ConfirmContextAsync(
                    tenantId,
                    relationshipId,
                    participantId,
                    context.Field,
                    JsonSerializer.SerializeToElement(context.Value.Trim()),
                    "CUSTOMER_CONFIRMED",
                    1m,
                    null,
                    correlationId,
                    cancellationToken
                );
            }
            // WC220-R057, FR-15: a hire that comes from a trial keeps the proposed plan goal PROPOSED until the owner's confirmation turn
            // after payment; the delivered hire setup accepts it here. Skills, Decision Space and the contract proceed as delivered.
            var goalWaitsForPayment =
                _trialHire is not null
                && TrialEndHireSwitches.On(_appSettings, TrialEndHireSwitches.EndHireKey)
                && await _trialHire.IsTrialHireAsync(tenantId, relationshipId, cancellationToken);
            var (goalEvidence, goalStatus) = HirePlanDigest.SetupGoalMarks(goalWaitsForPayment);
            var goal = await _configuration.SaveGoalAsync(
                tenantId,
                relationshipId,
                request.Goal,
                null,
                request.SuccessMeasure,
                null,
                goalEvidence,
                goalStatus,
                cancellationToken
            );
            foreach (var skillId in selectedSkillIds)
            {
                await _configuration.SaveSkillAsync(
                    tenantId,
                    relationshipId,
                    skillId,
                    disclosure.ProjectionVersion,
                    goal.GoalId,
                    "CONSTRAINED",
                    "APPLICABLE",
                    null,
                    "ACCEPTED",
                    cancellationToken
                );
            }
            await _configuration.CreateDecisionSpaceAsync(
                tenantId,
                relationshipId,
                participantId,
                request.BudgetCeilingInrPaise,
                disclosure.AuthorityNeeds,
                ["Customer Emergency Stop", "Budget ceiling reached"],
                2,
                [],
                correlationId,
                cancellationToken
            );
            var composition = await _contracts.ComposeAsync(
                tenantId,
                relationshipId,
                participantId,
                quotedTerms,
                cancellationToken
            );
            await _service.TransitionAsync(
                tenantId,
                relationshipId,
                participantId,
                RelationshipParticipantRole.Employer,
                EmploymentRelationshipState.ContractPendingAcceptance,
                correlationId,
                false,
                cancellationToken
            );
            return Ok(ToContractResponse(composition));
        }
        catch (ArgumentException exception)
        {
            return ValidationProblem(exception.Message);
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (InvalidOperationException exception)
        {
            return Conflict(new { error = "HIRE_SETUP_INCOMPLETE", detail = exception.Message });
        }
    }

    [HttpPost("{relationshipId:guid}/contracts")]
    public async Task<IActionResult> ProposeContractAsync(
        Guid relationshipId,
        [FromBody] ProposeEmploymentContractRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_contracts is null)
            return Problem(statusCode: 503, title: "Contract composition unavailable");

        try
        {
            // The price of a Hire is the locked quote; the client may restate it but never change it.
            var quotedTerms = await _contracts.GetQuotedTermsAsync(
                tenantId,
                relationshipId,
                cancellationToken
            );
            if (quotedTerms is null)
                return Conflict(new { error = "HIRE_QUOTE_UNAVAILABLE" });
            var offered = request.CommercialTerms;
            if (
                !string.Equals(
                    offered.Currency,
                    quotedTerms.Currency,
                    StringComparison.OrdinalIgnoreCase
                )
                || offered.GrossAmountInrPaise != quotedTerms.GrossAmountInrPaise
                || offered.GstAmountInrPaise != quotedTerms.GstAmountInrPaise
                || !string.Equals(
                    offered.Cadence,
                    quotedTerms.Cadence,
                    StringComparison.OrdinalIgnoreCase
                )
                || !string.Equals(
                    offered.BundleTier,
                    quotedTerms.BundleTier,
                    StringComparison.Ordinal
                )
                || !string.Equals(
                    offered.QuoteVersion,
                    quotedTerms.QuoteVersion,
                    StringComparison.Ordinal
                )
            )
                return Problem(
                    statusCode: StatusCodes.Status409Conflict,
                    title: "Contract terms conflict",
                    detail: "Commercial terms must match the quote accepted for this Hire."
                );
            var composition = await _contracts.ComposeAsync(
                tenantId,
                relationshipId,
                participantId,
                quotedTerms,
                cancellationToken
            );
            var relationship = await _service.GetAsync(tenantId, relationshipId, cancellationToken);
            if (relationship is null)
                return NotFound();
            if (relationship.State == EmploymentRelationshipState.Configuring)
            {
                await _service.TransitionAsync(
                    tenantId,
                    relationshipId,
                    participantId,
                    RelationshipParticipantRole.Employer,
                    EmploymentRelationshipState.ContractPendingAcceptance,
                    request.CorrelationId ?? Guid.NewGuid(),
                    false,
                    cancellationToken
                );
            }
            else if (relationship.State != EmploymentRelationshipState.ContractPendingAcceptance)
            {
                return Conflict(new { error = "CONTRACT_PROPOSAL_STATE_CONFLICT" });
            }

            var response = ToContractResponse(composition);
            return composition.Created
                ? CreatedAtAction(nameof(ProposeContractAsync), new { relationshipId }, response)
                : Ok(response);
        }
        catch (ArgumentException exception)
        {
            return Problem(
                statusCode: StatusCodes.Status409Conflict,
                title: "Contract terms conflict",
                detail: exception.Message
            );
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (IllegalRelationshipTransitionException exception)
        {
            return Conflict(
                new { error = "ILLEGAL_RELATIONSHIP_TRANSITION", detail = exception.Message }
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Contract proposal unresolved");
        }
    }

    [HttpGet("{relationshipId:guid}/contract-journey")]
    public async Task<IActionResult> GetContractJourneyAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_contracts is null)
            return Problem(statusCode: 503, title: "Contract projection unavailable");
        var relationship = await _service.GetAsync(tenantId, relationshipId, cancellationToken);
        if (
            relationship is null
            || !await _service.IsActiveParticipantAsync(
                tenantId,
                relationshipId,
                participantId,
                cancellationToken
            )
        )
            return NotFound();
        var contract = await _contracts.GetLatestAsync(tenantId, relationshipId, cancellationToken);
        if (contract is null)
            return NoContent();
        var accepted = relationship.AcceptedContractId == contract.Contract.ContractId;
        return Ok(
            new ContractJourneyResponse(
                contract.Contract.ContractId,
                contract.Contract.Version,
                contract.Contract.ContractHash,
                contract.Document,
                RelationshipStateCodec.ToDatabase(relationship.State),
                accepted ? "ACCEPTED" : "PENDING",
                relationship.State >= EmploymentRelationshipState.ActivationPending
                    ? "CAPTURED"
                    : "NOT_STARTED",
                relationship.State == EmploymentRelationshipState.Active ? "ACTIVE"
                    : relationship.State == EmploymentRelationshipState.ActivationPending
                        ? "PENDING"
                    : "NOT_STARTED"
            )
        );
    }

    [HttpGet("{relationshipId:guid}/delegated-autonomy")]
    public async Task<IActionResult> GetDelegatedAutonomyAsync(
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_delegation is null)
            return Problem(statusCode: 503, title: "Delegated autonomy unavailable");
        if (!await IsEmployerAsync(tenantId, relationshipId, participantId, cancellationToken))
            return NotFound();
        return Ok(
            await _delegation.StatusAsync(
                new AutonomousScope(tenantId, relationshipId),
                cancellationToken
            )
        );
    }

    [HttpPost("{relationshipId:guid}/delegated-autonomy")]
    public async Task<IActionResult> ChangeDelegatedAutonomyAsync(
        Guid relationshipId,
        [FromBody] ChangeDelegatedAutonomyRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_delegation is null)
            return Problem(statusCode: 503, title: "Delegated autonomy unavailable");
        if (!await IsEmployerAsync(tenantId, relationshipId, participantId, cancellationToken))
            return NotFound();
        try
        {
            return Ok(
                await _delegation.ChangeAsync(
                    new AutonomousScope(tenantId, relationshipId),
                    participantId,
                    request.Action,
                    cancellationToken
                )
            );
        }
        catch (DelegationConflictException exception)
        {
            return Conflict(new { error = exception.Code });
        }
    }

    private async Task<bool> IsEmployerAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        CancellationToken cancellationToken
    ) =>
        await _service.GetActiveRoleAsync(
            tenantId,
            relationshipId,
            participantId,
            cancellationToken
        ) == RelationshipParticipantRole.Employer;

    [HttpPost("{relationshipId:guid}/contracts/{version:int}/accept")]
    public async Task<IActionResult> AcceptContractAsync(
        Guid relationshipId,
        int version,
        [FromBody] AcceptEmploymentContractRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_contractAcceptances is null || _contracts is null)
            return Problem(statusCode: 503, title: "Contract acceptance unavailable");

        try
        {
            var contract = await _contracts.GetByVersionAsync(
                tenantId,
                relationshipId,
                version,
                cancellationToken
            );
            if (contract is null)
                return NotFound();
            var result = await _contractAcceptances.AcceptAsync(
                tenantId,
                relationshipId,
                participantId,
                contract.ContractId,
                version,
                request.ContractHash,
                request.ScopeConfirmation,
                GetContractPortalAssurance(),
                request.CorrelationId ?? Guid.NewGuid(),
                cancellationToken
            );
            // Delegated autonomy is captured only when the customer explicitly chose it while accepting; silence and a default never grant it. A retried
            // acceptance records nothing twice.
            if (request.DelegatedAutonomy == true)
            {
                if (_delegation is null)
                    return Problem(statusCode: 503, title: "Delegated autonomy unavailable");
                await _delegation.CaptureAtAcceptanceAsync(
                    new AutonomousScope(tenantId, relationshipId),
                    participantId,
                    $"contract-acceptance:{result.Acceptance.AcceptanceId:D}",
                    cancellationToken
                );
            }
            var response = ToAcceptanceResponse(result.Acceptance);
            return result.Created
                ? StatusCode(StatusCodes.Status201Created, response)
                : Ok(response);
        }
        catch (ContractStepUpRequiredException exception)
        {
            return Problem(
                statusCode: 403,
                title: "IDENTITY_STEP_UP_REQUIRED",
                detail: exception.Message
            );
        }
        catch (ContractScopeConfirmationRequiredException exception)
        {
            return ValidationProblem(exception.Message);
        }
        catch (ContractIdentityMismatchException)
        {
            return NotFound();
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (IllegalRelationshipTransitionException exception)
        {
            return Conflict(
                new { error = "ILLEGAL_RELATIONSHIP_TRANSITION", detail = exception.Message }
            );
        }
        catch (DbUpdateConcurrencyException)
        {
            return Conflict(new { error = "RELATIONSHIP_VERSION_CONFLICT" });
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Constitutional evidence unavailable");
        }
    }

    [HttpGet("{relationshipId:guid}/contracts/{version:int}/payments/onboarding-order")]
    public async Task<IActionResult> GetOnboardingPaymentOrderAsync(
        Guid relationshipId,
        int version,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_payments is null)
            return Problem(statusCode: 503, title: "Payment owner unavailable");

        try
        {
            var outcome = await _payments.GetCurrentCheckoutAsync(
                tenantId,
                relationshipId,
                participantId,
                version,
                cancellationToken
            );
            return outcome is null ? NoContent() : Ok(outcome);
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Payment owner outcome unresolved");
        }
    }

    [HttpGet("{relationshipId:guid}/checkout-intents/{checkoutIntentId:guid}")]
    public async Task<IActionResult> GetCheckoutIntentAsync(
        Guid relationshipId,
        Guid checkoutIntentId,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_payments is null)
            return Problem(statusCode: 503, title: "Payment owner unavailable");

        try
        {
            return Ok(
                await _payments.GetCheckoutIntentAsync(
                    tenantId,
                    relationshipId,
                    participantId,
                    checkoutIntentId,
                    cancellationToken
                )
            );
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Payment owner outcome unresolved");
        }
    }

    [HttpPost("{relationshipId:guid}/contracts/{version:int}/payments/onboarding-order")]
    public async Task<IActionResult> CreateOnboardingPaymentOrderAsync(
        Guid relationshipId,
        int version,
        [FromHeader(Name = "Idempotency-Key")] Guid? idempotencyKey,
        [FromBody] CheckoutProceedRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_payments is null)
            return Problem(statusCode: 503, title: "Payment owner unavailable");
        if (!idempotencyKey.HasValue)
            return ValidationProblem("Idempotency-Key is required.");

        try
        {
            return Ok(
                await _payments.CreateCheckoutAsync(
                    tenantId,
                    relationshipId,
                    participantId,
                    version,
                    idempotencyKey.Value,
                    request,
                    GetContractPortalAssurance(),
                    Guid.NewGuid(),
                    cancellationToken
                )
            );
        }
        catch (PaymentStepUpRequiredException exception)
        {
            return Problem(
                statusCode: 403,
                title: "IDENTITY_STEP_UP_REQUIRED",
                detail: exception.Message
            );
        }
        catch (PaymentConsentRequiredException exception)
        {
            return ValidationProblem(exception.Message);
        }
        catch (PaymentOrderingException)
        {
            return Conflict(new { error = "ACCEPTED_CONTRACT_REQUIRED" });
        }
        catch (PurchaseNotReadyException)
        {
            return Conflict(
                new
                {
                    error = "PURCHASE_NOT_READY",
                    detail = PurchaseNotReadyException.CustomerMessage,
                }
            );
        }
        catch (PaymentItemizationMismatchException exception)
        {
            return Conflict(
                new { error = "CONTRACT_PAYMENT_ITEMIZATION_MISMATCH", detail = exception.Message }
            );
        }
        catch (KeyNotFoundException)
        {
            return NotFound();
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Payment owner outcome unresolved");
        }
    }

    [HttpPost("{relationshipId:guid}/activation")]
    public async Task<IActionResult> StartPaidActivationAsync(
        Guid relationshipId,
        [FromBody] StartPaidActivationRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!TryGetTenantId(out var tenantId) || !TryGetParticipantId(out var participantId))
            return Forbid();
        if (_activationDispatch is null)
            return Problem(statusCode: 503, title: "Activation workflow unavailable");

        try
        {
            return Ok(
                await _activationDispatch.StartAsync(
                    tenantId,
                    relationshipId,
                    participantId,
                    request,
                    GetContractPortalAssurance(),
                    cancellationToken
                )
            );
        }
        catch (PaymentStepUpRequiredException exception)
        {
            return Problem(
                statusCode: 403,
                title: "IDENTITY_STEP_UP_REQUIRED",
                detail: exception.Message
            );
        }
        catch (ConstitutionalActionDeniedException exception)
        {
            return Problem(
                statusCode: 403,
                title: "Constitutional authorization denied",
                detail: exception.Message
            );
        }
        catch (ActivationEligibilityException exception)
        {
            return Conflict(new { error = "ACTIVATION_NOT_ELIGIBLE", detail = exception.Message });
        }
        catch (ActivationConflictException exception)
        {
            return Conflict(
                new { error = "ACTIVATION_MATERIAL_CONFLICT", detail = exception.Message }
            );
        }
        catch (ActivationOwnerUnavailableException exception)
        {
            return Problem(
                statusCode: 503,
                title: "Activation remains unresolved",
                detail: exception.Message
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Problem(statusCode: 503, title: "Activation remains unresolved");
        }
    }

    private bool TryGetTenantId(out Guid tenantId)
    {
        tenantId = default;
        return HttpContext.Items.TryGetValue(
                TenantIsolationMiddleware.TenantIdItemKey,
                out var value
            )
            && value is string text
            && Guid.TryParse(text, out tenantId);
    }

    private bool TryGetParticipantId(out Guid participantId) =>
        CustomerParticipant.TryGetId(HttpContext, out participantId);

    /// <summary>Billing's pause and end are not relationship transitions, so My Agents asks billing; a billing outage leaves the relationship state as it was.</summary>
    private async Task<IReadOnlyDictionary<Guid, CommercialLifecycle>> CommercialLifecyclesAsync(
        Guid tenantId,
        Guid participantId,
        IEnumerable<EmploymentRelationship> relationships,
        CancellationToken cancellationToken
    )
    {
        var running = relationships
            .Where(item =>
                item.State
                    is EmploymentRelationshipState.Active
                        or EmploymentRelationshipState.Paused
            )
            .Select(item => item.RelationshipId)
            .ToArray();
        if (_commercial is null || running.Length == 0)
            return new Dictionary<Guid, CommercialLifecycle>();
        var correlation = Guid.TryParse(
            Request.Headers["X-Correlation-ID"].FirstOrDefault(),
            out var supplied
        )
            ? supplied.ToString("D")
            : Guid.NewGuid().ToString("D");
        var subject = User.FindFirstValue("sub") ?? participantId.ToString("D");
        try
        {
            return await _commercial.CommercialLifecyclesAsync(
                new CustomerBillingAccess(tenantId, participantId, subject, correlation),
                running,
                cancellationToken
            );
        }
        catch (Exception exception)
            when (exception is HttpRequestException or InvalidOperationException)
        {
            return new Dictionary<Guid, CommercialLifecycle>();
        }
    }

    private bool TryGetContinuityIdentity(out ChannelContinuityIdentity identity)
    {
        identity = default!;
        if (
            !TryGetParticipantId(out var participantId)
            || User.FindFirstValue("channel") is not { Length: > 0 } channel
            || User.FindFirstValue("conversation_id") is not { Length: > 0 } conversationId
            || User.FindFirstValue("external_subject_hash")
                is not { Length: 64 } externalSubjectHash
            || User.FindFirstValue("authentication_assurance") is not { Length: > 0 } assurance
            || User.FindFirstValue("auth_time") is not string authTime
            || !long.TryParse(authTime, out var authenticatedAt)
        )
        {
            return false;
        }

        identity = new ChannelContinuityIdentity(
            participantId,
            channel.ToUpperInvariant(),
            conversationId,
            externalSubjectHash,
            assurance.ToUpperInvariant(),
            DateTimeOffset.FromUnixTimeSeconds(authenticatedAt)
        );
        return true;
    }

    private bool TryGetContinuityEnvelope(out NeutralContinuityEnvelope envelope)
    {
        envelope = default!;
        var value = User.FindFirstValue("continuity_envelope");
        if (string.IsNullOrWhiteSpace(value))
            return false;
        try
        {
            envelope = JsonSerializer.Deserialize<NeutralContinuityEnvelope>(
                value,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )!;
            return envelope is not null;
        }
        catch (JsonException)
        {
            return false;
        }
    }

    private static RelationshipHandoffResponse ToHandoffResponse(ChannelHandoffResult handoff) =>
        new(
            handoff.HandoffId,
            handoff.RelationshipId,
            handoff.Status,
            ToBindingResponse(handoff.SourceBinding),
            ToBindingResponse(handoff.TargetBinding),
            handoff.ContinuityEnvelope,
            handoff.Replayed,
            handoff.ResolutionEvidenceId,
            handoff.CommittedAt
        );

    private static RelationshipChannelBindingResponse ToBindingResponse(ChannelBinding binding) =>
        new(
            binding.BindingId,
            binding.Channel,
            binding.ConversationId,
            binding.AssuranceLevel,
            binding.Status
        );

    private ContractPortalAssurance GetContractPortalAssurance()
    {
        var hasPortalContext =
            !User.HasClaim("client_type", "service")
            && !string.Equals(
                User.FindFirstValue("identity_provider"),
                "whatsapp",
                StringComparison.OrdinalIgnoreCase
            );
        var authenticatedAt =
            User.FindFirstValue("auth_time") is string value
            && long.TryParse(value, out var timestamp)
                ? DateTimeOffset.FromUnixTimeSeconds(timestamp)
                : DateTimeOffset.MinValue;
        return new ContractPortalAssurance(hasPortalContext, authenticatedAt);
    }

    private EmergencyStopReleaseAuthorization? BuildEmergencyReleaseAuthorization(
        TransitionEmploymentRelationshipRequest request
    )
    {
        if (
            !request.ExplicitEmergencyRelease
            || request.OriginatingStopEvidenceId is null
            || request.OriginatingStopCorrelationId is null
            || request.ReleaseConfirmation is null
            || request.ReleaseJustification is null
        )
        {
            return null;
        }
        var assurance = GetContractPortalAssurance();
        return new EmergencyStopReleaseAuthorization(
            assurance.IsKeycloakPortal,
            User.FindFirstValue("authentication_assurance") ?? string.Empty,
            assurance.AuthenticatedAt,
            request.OriginatingStopEvidenceId.Value,
            request.OriginatingStopCorrelationId.Value,
            request.ReleaseConfirmation,
            request.ReleaseJustification
        );
    }

    private static EmploymentContractResponse ToContractResponse(
        EmploymentContractComposition composition
    ) =>
        new(
            composition.Contract.ContractId,
            composition.Contract.Version,
            composition.Contract.ContractHash,
            composition.Contract.State,
            composition.Document,
            composition.Contract.CreatedAt
        );

    private static ContractAcceptanceResponse ToAcceptanceResponse(ContractAcceptance acceptance) =>
        new(
            acceptance.AcceptanceId,
            acceptance.ContractId,
            acceptance.ContractVersion,
            acceptance.ContractHash,
            acceptance.AuthenticationAssurance,
            acceptance.AcceptanceEvidenceId,
            acceptance.AcceptedAt
        );

    private static EmploymentRelationshipResponse ToResponse(EmploymentRelationship relationship) =>
        new(
            relationship.RelationshipId,
            relationship.AgentInstanceId,
            relationship.ProfessionalAdmissionId,
            relationship.ProfessionalType,
            relationship.ProfessionalVersion,
            relationship.AgentInstanceMintedAt,
            RelationshipStateCodec.ToDatabase(relationship.State),
            relationship.StateVersion,
            relationship.CreatedAt,
            relationship.UpdatedAt
        );

    private static EmploymentRelationshipSummaryResponse ToPortalSummary(
        EmploymentRelationship relationship,
        string professionalDisplayName,
        string? currentGoalSummary,
        string? trialStatus,
        int enabledSkillCount,
        int pendingSkillCount,
        CommercialLifecycle? commercial = null,
        DateTimeOffset? trialEndsAt = null
    )
    {
        // WC197-R005: the Trial's recorded end, or the end of a Hire billing reports as ending; never computed from the clock.
        DateTimeOffset? endsAt = null;
        string? endsKind = null;
        if (
            relationship.State == EmploymentRelationshipState.TrialActive
            && trialEndsAt is not null
        )
        {
            endsAt = trialEndsAt;
            endsKind = "TRIAL";
        }
        else if (commercial is { State: CommercialLifecycle.Ending, Until: not null })
        {
            endsAt = commercial.Until;
            endsKind = "HIRE_ENDING";
        }
        var availability = relationship.State switch
        {
            EmploymentRelationshipState.Paused => "PAUSED",
            EmploymentRelationshipState.StoppedEmergency => "STOPPED",
            EmploymentRelationshipState.Terminated => "UNAVAILABLE",
            _ when commercial?.State == CommercialLifecycle.Paused => "PAUSED",
            _ => "AVAILABLE",
        };
        var resumeSurface = relationship.State switch
        {
            EmploymentRelationshipState.Discovered
            or EmploymentRelationshipState.Interviewing
            or EmploymentRelationshipState.TrialActive => "CONVERSATION",
            EmploymentRelationshipState.Configuring => "CONFIGURATION",
            EmploymentRelationshipState.Active
            or EmploymentRelationshipState.Paused
            or EmploymentRelationshipState.StoppedEmergency => "WORK",
            _ => "CONFIGURATION",
        };
        var unreadState = relationship.State
            is EmploymentRelationshipState.StoppedEmergency
                or EmploymentRelationshipState.ContractPendingAcceptance
                or EmploymentRelationshipState.ContractAcceptedPendingPayment
                or EmploymentRelationshipState.ActivationPending
            ? "ACTION_REQUIRED"
            : "NONE";
        var configurationState = relationship.State switch
        {
            EmploymentRelationshipState.Discovered or EmploymentRelationshipState.Interviewing =>
                "NOT_STARTED",
            EmploymentRelationshipState.TrialActive or EmploymentRelationshipState.Configuring =>
                "IN_PROGRESS",
            EmploymentRelationshipState.StoppedEmergency => "BLOCKED",
            _ => "COMPLETE",
        };
        var nextActionLabel = resumeSurface switch
        {
            "CONVERSATION" => relationship.State == EmploymentRelationshipState.Discovered
                ? "Interview agent"
                : "Open conversation",
            "CONFIGURATION" => relationship.State
            == EmploymentRelationshipState.ContractPendingAcceptance
                ? "Review contract"
                : "Continue setup",
            "WORK" => relationship.State == EmploymentRelationshipState.StoppedEmergency
                ? "Review stopped agent"
                : "View work",
            _ => "Open agent",
        };
        var blockerSummary = relationship.State switch
        {
            EmploymentRelationshipState.StoppedEmergency => "Emergency Stop is active.",
            EmploymentRelationshipState.ContractPendingAcceptance => "Contract review is required.",
            EmploymentRelationshipState.ContractAcceptedPendingPayment =>
                "Payment is required before activation.",
            EmploymentRelationshipState.ActivationPending => "Activation confirmation is pending.",
            _ when trialStatus == "UNRESOLVED" => "Trial owner confirmation is unresolved.",
            _ => null,
        };
        return new EmploymentRelationshipSummaryResponse(
            relationship.RelationshipId,
            relationship.AgentInstanceId,
            relationship.ProfessionalAdmissionId,
            relationship.ProfessionalType,
            relationship.ProfessionalVersion,
            professionalDisplayName,
            relationship.AcquisitionMode,
            RelationshipStateCodec.ToDatabase(relationship.State),
            trialStatus,
            currentGoalSummary,
            unreadState,
            availability,
            "UNKNOWN",
            configurationState,
            enabledSkillCount,
            pendingSkillCount,
            relationship.State == EmploymentRelationshipState.Active
                ? "Live work details are available in the workspace."
                : null,
            blockerSummary,
            "No evidenced performance summary is available yet.",
            BillingSummaryOf(commercial),
            nextActionLabel,
            relationship.UpdatedAt,
            new CustomerPortalDestinationResponse(resumeSurface, relationship.RelationshipId),
            commercial?.State,
            commercial?.Until,
            endsAt,
            endsKind
        );
    }

    private static string BillingSummaryOf(CommercialLifecycle? commercial)
    {
        if (commercial is null)
            return "No current billing amount is available in this summary.";
        var until =
            commercial.Until?.UtcDateTime.ToString(
                "d MMMM yyyy",
                System.Globalization.CultureInfo.InvariantCulture
            ) ?? "a date billing will confirm";
        return commercial.State == CommercialLifecycle.Paused
            ? $"Paused until {until}."
            : $"Ending on {until}.";
    }
}
