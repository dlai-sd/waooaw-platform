// Implements: architecture/reference/components/constitutional-engine.md §1 Evidence First Enforcer
// Implements: architecture/reference/components/constitutional-engine.md §4 Emergency Stop Handler
// Implements: adr/ADR-044-constitutional-audit-trail-sink.md §5 — audit sink write on ValidateAction
// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, CE-3 (WC215-R014, WC215-R015)
// constitutional_basis: C-001, C-007, C-023, C-024, C-027, C-059, C-076, C-078, C-085
using System.Security.Cryptography;
using System.Text.Json;
using Google.Protobuf.WellKnownTypes;
using Grpc.Core;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Logging.Abstractions;
using Temporalio.Client;
using Waooaw.ConstitutionalEngine.Data;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.EmergencyStop;
using Waooaw.ConstitutionalEngine.Evaluators;
using Waooaw.ConstitutionalEngine.Grpc;

namespace Waooaw.ConstitutionalEngine.Services;

/// <summary>
/// gRPC service implementation.
/// RecordEvidence:       WC012-03b — Evidence First Enforcer (C-023, C-007, C-027, C-085).
/// ValidateAction:       WC012-02b (prior sprint).
/// TriggerEmergencyStop: WC012-04b — Emergency Stop Handler (C-001, C-023, C-024).
/// </summary>
public sealed class ConstitutionalEngineService : ConstitutionalService.ConstitutionalServiceBase
{
    // ─── Latency budgets ────────────────────────────────────────────────────
    // C-001 / AD-001: Emergency Stop ≤ 250 ms end-to-end.
    // 100 ms allocated to this service (header: "100ms here").
    private static readonly TimeSpan EmergencyStopTimeout = TimeSpan.FromMilliseconds(100);

    // ValidateAction latency budget: target < 40 ms (ADR-001, AD-005)
    private static readonly TimeSpan ValidateActionTimeout = TimeSpan.FromSeconds(5);

    // RecordEvidence latency budget: target < 80 ms (AD-005)
    private static readonly TimeSpan RecordEvidenceTimeout = TimeSpan.FromSeconds(10);

    // CE-3 (ADR-061, C-061): the one reportable-class event this service records and acts on.
    private const string CsamDetectedAction = "CSAM_DETECTED";

    /// <summary>
    /// WC223: the trial's model step is recorded under this name when the engine's private inference listener is not deployed (Key Vault credentials).
    /// It is stop-fenced exactly like CONVERSATION_MODEL_RESERVATION, so a stopped trial never reaches the model.
    /// </summary>
    internal const string TrialModelPassReservationAction = "TRIAL_MODEL_PASS_RESERVATION";

    /// <summary>WC236-R002: a hire's advice-only profiling model step under the per-hire setup grant: its own name, stop-fenced like the trial's.</summary>
    internal const string HireProfilingPassReservationAction = "HIRE_PROFILING_PASS_RESERVATION";

    internal static bool IsStopFencedAction(string actionType) =>
        actionType
            is "CONVERSATION_EXECUTION"
                or "CONVERSATION_MODEL_RESERVATION"
                or TrialModelPassReservationAction
                or HireProfilingPassReservationAction;

    private const int CsamDetectedMaxContentBytes = 2048;

    private static readonly string[] CsamDetectedKeys =
    [
        "verdictId",
        "scannerRuleSetVersion",
        "promptDigest",
        "assetDigest",
        "verdictClass",
    ];

    // ─── Dependencies ───────────────────────────────────────────────────────
    private readonly EvaluatorRegistry _registry;
    private readonly ILogger<ConstitutionalEngineService> _logger;
    private readonly IDbContextFactory<ConstitutionalDbContext> _dbContextFactory;

    // Added in WC012-04b — optional so the 3-arg constructor used by existing
    // test helpers continues to compile unchanged (constructor compatibility rule).
    private readonly IDbContextFactory<EmergencyStopDbContext>? _emergencyStopDbContextFactory;
    private readonly ITemporalClient? _temporalClient;

    // Added in WC037-04 — optional for backwards-compatible test construction.
    private readonly IDbContextFactory<AuditSinkDbContext>? _auditSinkDbContextFactory;

    // ─── Primary constructor (6 args — DI registration) ────────────────────
    [ActivatorUtilitiesConstructor]
    public ConstitutionalEngineService(
        EvaluatorRegistry registry,
        ILogger<ConstitutionalEngineService> logger,
        IDbContextFactory<ConstitutionalDbContext> dbContextFactory,
        IDbContextFactory<EmergencyStopDbContext> emergencyStopDbContextFactory,
        ITemporalClient? temporalClient = null,
        IDbContextFactory<AuditSinkDbContext>? auditSinkDbContextFactory = null
    )
    {
        _registry = registry;
        _logger = logger;
        _dbContextFactory = dbContextFactory;
        _emergencyStopDbContextFactory = emergencyStopDbContextFactory;
        _temporalClient = temporalClient;
        _auditSinkDbContextFactory = auditSinkDbContextFactory;
    }

    // ─── Compatibility overload — 3 args (preserves existing test call-sites) ─
    // WC012-03b tests inject only the first three dependencies; Emergency Stop
    // functionality simply requires the additional factories at runtime.
    public ConstitutionalEngineService(
        EvaluatorRegistry registry,
        ILogger<ConstitutionalEngineService> logger,
        IDbContextFactory<ConstitutionalDbContext> dbContextFactory
    )
        : this(registry, logger, dbContextFactory, null!, null!, null) { }

    // ═══════════════════════════════════════════════════════════════════════
    // §1  Evidence First Enforcer — RecordEvidence
    // C-023: Write to Constitutional Audit Ledger BEFORE returning OK.
    // C-007 / C-027: Append-only; no UPDATE or DELETE ever issued.
    // C-085: Idempotent on (IdempotencyKey, TenantId).
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<RecordEvidenceResponse> RecordEvidence(
        RecordEvidenceRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;

        if (string.IsNullOrWhiteSpace(rawTenantId))
        {
            _logger.LogWarning(
                "RecordEvidence rejected: x-tenant-id metadata absent. "
                    + "ActionInstanceId={ActionInstanceId} ActionType={ActionType}",
                req.ActionInstanceId,
                req.ActionType
            );

            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id gRPC metadata is required (C-005: tenant isolation)."
                )
            );
        }

        if (!Guid.TryParse(rawTenantId, out var tenantGuid))
        {
            _logger.LogWarning(
                "RecordEvidence rejected: x-tenant-id is not a valid UUID. "
                    + "TenantIdRaw={TenantIdRaw} ActionInstanceId={ActionInstanceId}",
                rawTenantId,
                req.ActionInstanceId
            );

            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id must be a valid UUID in canonical format (C-005)."
                )
            );
        }

        if (string.IsNullOrWhiteSpace(req.ConstitutionalBasis))
        {
            _logger.LogWarning(
                "RecordEvidence rejected: constitutional_basis empty. "
                    + "ActionInstanceId={ActionInstanceId} ActionType={ActionType}",
                req.ActionInstanceId,
                req.ActionType
            );

            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "constitutional_basis must not be empty (C-023; AD-008)."
                )
            );
        }

        if (string.IsNullOrWhiteSpace(req.ActionInstanceId))
        {
            _logger.LogWarning(
                "RecordEvidence rejected: ActionInstanceId empty. ActionType={ActionType}",
                req.ActionType
            );

            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "action_instance_id must not be empty (C-023)."
                )
            );
        }

        if (
            !Guid.TryParse(req.ActionInstanceId, out var actionInstanceId)
            || !Guid.TryParse(req.ContractId, out var contractId)
            || string.IsNullOrWhiteSpace(req.ProfessionalId)
            || req.State == EvidenceState.Unspecified
        )
        {
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "action_instance_id, contract_id, professional_id, and state must identify canonical evidence values."
                )
            );
        }

        // CE-3 (WC215-R015): a reportable-class event is validated before anything is stored or halted.
        var isCsamDetected = string.Equals(
            req.ActionType,
            CsamDetectedAction,
            StringComparison.Ordinal
        );
        if (isCsamDetected && !IsValidCsamDetected(req))
        {
            // The content is never logged: it names a verdict about prohibited material.
            _logger.LogWarning(
                "RecordEvidence rejected: malformed CSAM_DETECTED event. ActionInstanceId={ActionInstanceId}",
                req.ActionInstanceId
            );
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "CSAM_DETECTED needs state EXECUTED, a C-061 constitutional basis and only the whitelisted content of at most 2 KB."
                )
            );
        }

        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.CancellationToken);
        cts.CancelAfter(RecordEvidenceTimeout);

        try
        {
            await using var db = await _dbContextFactory.CreateDbContextAsync(cts.Token);
            await using var transaction = await BeginTenantTransactionAsync(
                db,
                tenantGuid,
                cts.Token
            );
            var evidenceState = (EvidenceRecordState)(int)req.State;

            // C-085: Idempotency — include State so each state transition gets its own row
            // (C-027 append-only: Proposed + Executed are different ledger entries).
            var existing = await db.Set<EvidenceRecord>()
                .FirstOrDefaultAsync(
                    e =>
                        e.ActionInstanceId == actionInstanceId
                        && e.State == evidenceState
                        && e.TenantId == tenantGuid,
                    cts.Token
                );

            if (existing is not null)
            {
                _logger.LogInformation(
                    "RecordEvidence idempotent hit. IdempotencyKey={Key} TenantId={TenantId}",
                    req.ActionInstanceId,
                    tenantGuid
                );

                return new RecordEvidenceResponse
                {
                    EvidenceRecordId = existing.Id.ToString(),
                    RecordedAt = Timestamp.FromDateTimeOffset(existing.CreatedAt),
                };
            }

            var record = new EvidenceRecord
            {
                Id = Guid.NewGuid(),
                TenantId = tenantGuid,
                ContractId = contractId,
                ProfessionalId = CanonicalGuid(req.ProfessionalId),
                ActionInstanceId = actionInstanceId,
                ActionType = req.ActionType,
                State = evidenceState,
                ProposedContent = req.HasProposedContent ? req.ProposedContent : null,
                ExecutedContent = req.HasExecutedContent ? req.ExecutedContent : null,
                IsScopeBoundary = req.IsScopeBoundary,
                ScopeBoundaryName = req.HasScopeBoundaryName ? req.ScopeBoundaryName : null,
                ScopeBoundaryAcknowledgment = req.HasScopeBoundaryAcknowledgment
                    ? req.ScopeBoundaryAcknowledgment
                    : null,
                DecisionSpaceVersion = req.DecisionSpaceVersion,
                ConstitutionalBasis = req.ConstitutionalBasis,
                CreatedAt = DateTimeOffset.UtcNow,
            };

            await db.Set<EvidenceRecord>().AddAsync(record, cts.Token);
            await db.SaveChangesAsync(cts.Token);
            // CE-3: the halt joins the evidence row's transaction, so a reportable event never exists without its stop.
            if (isCsamDetected)
                await HaltRelationshipAsync(db, tenantGuid, contractId, cts.Token);
            if (transaction is not null)
                await transaction.CommitAsync(cts.Token);
            if (isCsamDetected)
                await WriteAuditSinkRecordAsync(
                    new ValidateActionRequest
                    {
                        ContractId = req.ContractId,
                        ActionType = CsamDetectedAction,
                        ActionParameters = req.ExecutedContent,
                    },
                    rawTenantId,
                    "EXECUTED",
                    "C-061; C-023",
                    cts.Token
                );

            _logger.LogInformation(
                "RecordEvidence persisted. RecordId={RecordId} TenantId={TenantId} ActionType={ActionType}",
                record.Id,
                tenantGuid,
                req.ActionType
            );

            return new RecordEvidenceResponse
            {
                EvidenceRecordId = record.Id.ToString(),
                RecordedAt = Timestamp.FromDateTimeOffset(record.CreatedAt),
            };
        }
        catch (RpcException)
        {
            throw;
        }
        catch (OperationCanceledException)
            when (cts.IsCancellationRequested && !ctx.CancellationToken.IsCancellationRequested)
        {
            _logger.LogError(
                "RecordEvidence exceeded latency budget {BudgetMs}ms. "
                    + "ActionInstanceId={ActionInstanceId}",
                RecordEvidenceTimeout.TotalMilliseconds,
                req.ActionInstanceId
            );
            throw new RpcException(
                new Status(
                    StatusCode.DeadlineExceeded,
                    $"RecordEvidence exceeded {RecordEvidenceTimeout.TotalMilliseconds}ms latency budget."
                )
            );
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "RecordEvidence failed. ActionInstanceId={ActionInstanceId} TenantId={TenantId}",
                req.ActionInstanceId,
                tenantGuid
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // §2  PAAS Boundary Validator — ValidateAction
    // C-003: Authority licensed — validates action is within Decision Space.
    // AD-005: ValidateAction target < 40 ms.
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<ValidateActionResponse> ValidateAction(
        ValidateActionRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;

        if (string.IsNullOrWhiteSpace(rawTenantId))
        {
            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id gRPC metadata is required (C-005: tenant isolation)."
                )
            );
        }

        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.CancellationToken);
        cts.CancelAfter(ValidateActionTimeout);

        try
        {
            var evalCtx = EvaluationContext.FromRequest(req, rawTenantId);
            if (IsStopFencedAction(req.ActionType))
            {
                if (
                    _emergencyStopDbContextFactory is null
                    || !Guid.TryParse(rawTenantId, out var tenant)
                )
                    throw new RpcException(
                        new Status(
                            StatusCode.Unavailable,
                            "Conversation Stop authority is unavailable."
                        )
                    );
                using var parameters = System.Text.Json.JsonDocument.Parse(req.ActionParameters);
                if (
                    parameters.RootElement.ValueKind != System.Text.Json.JsonValueKind.Object
                    || !parameters.RootElement.TryGetProperty(
                        "relationship_id",
                        out var relationship
                    )
                    || relationship.ValueKind != System.Text.Json.JsonValueKind.String
                    || !Guid.TryParse(relationship.GetString(), out var relationshipId)
                )
                    throw new RpcException(
                        new Status(
                            StatusCode.InvalidArgument,
                            "Conversation relationship must be a UUID."
                        )
                    );
                if (
                    req.ActionType
                        is "CONVERSATION_MODEL_RESERVATION"
                            or TrialModelPassReservationAction
                            or HireProfilingPassReservationAction
                    && req.ContractId != relationshipId.ToString("D")
                )
                    throw new RpcException(
                        new Status(
                            StatusCode.InvalidArgument,
                            "Inference relationship does not match its contract."
                        )
                    );
                await using var stopDb = await _emergencyStopDbContextFactory.CreateDbContextAsync(
                    cts.Token
                );
                if (stopDb.Database.IsRelational())
                {
                    await using var transaction = await stopDb.Database.BeginTransactionAsync(
                        cts.Token
                    );
                    await stopDb.Database.ExecuteSqlInterpolatedAsync(
                        $"SELECT set_config('app.current_tenant_id', {tenant.ToString("D")}, true)",
                        cts.Token
                    );
                    var stopped = await stopDb
                        .Database.SqlQuery<int>(
                            $"SELECT 1 AS \"Value\" WHERE EXISTS (SELECT 1 FROM constitutional.employment_dispatch_stops f WHERE f.tenant_id = {tenant} AND f.relationship_ref = {relationshipId.ToString("D")}) AND NOT EXISTS (SELECT 1 FROM business.employment_effective_stop_states v WHERE v.tenant_id = {tenant} AND v.relationship_ref = {relationshipId.ToString("D")} AND v.effective_state = 'RELEASED' AND v.state_version = (SELECT max(m.state_version) FROM business.employment_effective_stop_states m WHERE m.tenant_id = v.tenant_id AND m.relationship_ref = v.relationship_ref))"
                        )
                        .AnyAsync(cts.Token);
                    if (stopped)
                    {
                        await WriteAuditSinkRecordAsync(
                            req,
                            rawTenantId,
                            "DENIED",
                            "C-001",
                            cts.Token
                        );
                        return new ValidateActionResponse
                        {
                            Decision = ValidationDecision.Deny,
                            ConstitutionalBasis = "C-001",
                            Reason = "Emergency Stop is active.",
                        };
                    }
                }
            }
            var results = await _registry.EvaluateAllAsync(evalCtx, cts.Token);

            // Any Deny verdict overrides; Escalate is returned if no Deny but escalation needed.
            var firstDeny = results.FirstOrDefault(r => r.Verdict == EvaluationVerdict.Deny);
            var firstEscalate = results.FirstOrDefault(r =>
                r.Verdict == EvaluationVerdict.Escalate
            );

            if (firstDeny is not null)
            {
                _logger.LogInformation(
                    "ValidateAction DENY. ContractId={ContractId} ClaimId={ClaimId} Reason={Reason}",
                    req.ContractId,
                    firstDeny.ClaimId,
                    firstDeny.Reason
                );

                await WriteAuditSinkRecordAsync(
                    req,
                    rawTenantId,
                    "DENIED",
                    firstDeny.ClaimId,
                    cts.Token
                );

                return new ValidateActionResponse
                {
                    Decision = ValidationDecision.Deny,
                    ConstitutionalBasis = firstDeny.ClaimId,
                    Reason = firstDeny.Reason,
                };
            }

            if (firstEscalate is not null)
            {
                _logger.LogInformation(
                    "ValidateAction ESCALATE. ContractId={ContractId} ClaimId={ClaimId} Reason={Reason}",
                    req.ContractId,
                    firstEscalate.ClaimId,
                    firstEscalate.Reason
                );

                await WriteAuditSinkRecordAsync(
                    req,
                    rawTenantId,
                    "ESCALATED",
                    firstEscalate.ClaimId,
                    cts.Token
                );

                return new ValidateActionResponse
                {
                    Decision = ValidationDecision.Escalate,
                    ConstitutionalBasis = firstEscalate.ClaimId,
                    Reason = firstEscalate.Reason,
                };
            }

            _logger.LogInformation(
                "ValidateAction ALLOW. ContractId={ContractId} ActionType={ActionType}",
                req.ContractId,
                req.ActionType
            );

            await WriteAuditSinkRecordAsync(
                req,
                rawTenantId,
                "AUTHORIZED",
                "C-003; C-041",
                cts.Token
            );

            return new ValidateActionResponse
            {
                Decision = ValidationDecision.Allow,
                ConstitutionalBasis = "C-003; C-041",
                Reason = "Action is within the approved Decision Space.",
            };
        }
        catch (RpcException)
        {
            throw;
        }
        catch (System.Text.Json.JsonException ex) when (IsStopFencedAction(req.ActionType))
        {
            _logger.LogWarning(
                ex,
                "Conversation authorization rejected malformed action parameters."
            );
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "Conversation action parameters must be valid JSON."
                )
            );
        }
        catch (OperationCanceledException)
            when (cts.IsCancellationRequested && !ctx.CancellationToken.IsCancellationRequested)
        {
            _logger.LogError(
                "ValidateAction exceeded latency budget {BudgetMs}ms. ContractId={ContractId}",
                ValidateActionTimeout.TotalMilliseconds,
                req.ContractId
            );
            throw new RpcException(
                new Status(
                    StatusCode.DeadlineExceeded,
                    $"ValidateAction exceeded {ValidateActionTimeout.TotalMilliseconds}ms latency budget."
                )
            );
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "ValidateAction failed. ContractId={ContractId} ActionType={ActionType}",
                req.ContractId,
                req.ActionType
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // §3  Authority License Manager — GrantAuthorityLicense
    // C-003: Authority earned through evidence.
    // C-023: Write before returning.
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<GrantAuthorityResponse> GrantAuthorityLicense(
        GrantAuthorityRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;

        if (
            string.IsNullOrWhiteSpace(rawTenantId)
            || !Guid.TryParse(rawTenantId, out var tenantGuid)
        )
        {
            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id gRPC metadata is required and must be a valid UUID (C-005)."
                )
            );
        }

        if (req.EvidenceIds.Count == 0)
        {
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "At least one evidence_id is required for authority grant (C-003)."
                )
            );
        }

        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.CancellationToken);
        cts.CancelAfter(RecordEvidenceTimeout);

        try
        {
            var licenseId = Guid.NewGuid();
            var recordedAt = DateTimeOffset.UtcNow;

            await using var db = await _dbContextFactory.CreateDbContextAsync(cts.Token);
            await using var transaction = await BeginTenantTransactionAsync(
                db,
                tenantGuid,
                cts.Token
            );

            var record = new EvidenceRecord
            {
                Id = licenseId,
                TenantId = tenantGuid,
                ContractId = CanonicalGuid(req.ContractId),
                ProfessionalId = CanonicalGuid(req.GrantedBy),
                ActionInstanceId = licenseId,
                ActionType = "AUTHORITY_GRANT",
                State = EvidenceRecordState.Executed,
                ExecutedContent = JsonSerializer.Serialize(
                    new
                    {
                        contractId = req.ContractId,
                        newAuthorityLevel = req.NewAuthorityLevel,
                        grantedBy = req.GrantedBy,
                        evidenceIds = req.EvidenceIds.ToArray(),
                    }
                ),
                DecisionSpaceVersion = 1,
                ConstitutionalBasis = req.ConstitutionalBasis,
                CreatedAt = recordedAt,
            };

            await db.Set<EvidenceRecord>().AddAsync(record, cts.Token);
            await db.SaveChangesAsync(cts.Token);
            if (transaction is not null)
                await transaction.CommitAsync(cts.Token);

            _logger.LogInformation(
                "GrantAuthorityLicense persisted. LicenseId={LicenseId} ContractId={ContractId} Level={Level}",
                licenseId,
                req.ContractId,
                req.NewAuthorityLevel
            );

            return new GrantAuthorityResponse
            {
                LicenseId = licenseId.ToString(),
                RecordedAt = Timestamp.FromDateTimeOffset(recordedAt),
            };
        }
        catch (RpcException)
        {
            throw;
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "GrantAuthorityLicense failed. ContractId={ContractId}",
                req.ContractId
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // §3  Authority License Manager — RevokeAuthorityLicense
    // C-003: Authority restriction recorded in Constitutional Audit Ledger.
    // C-023: Write before returning.
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<RevokeAuthorityResponse> RevokeAuthorityLicense(
        RevokeAuthorityRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;

        if (
            string.IsNullOrWhiteSpace(rawTenantId)
            || !Guid.TryParse(rawTenantId, out var tenantGuid)
        )
        {
            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id gRPC metadata is required and must be a valid UUID (C-005)."
                )
            );
        }

        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.CancellationToken);
        cts.CancelAfter(RecordEvidenceTimeout);

        try
        {
            var licenseId = Guid.NewGuid();
            var recordedAt = DateTimeOffset.UtcNow;

            await using var db = await _dbContextFactory.CreateDbContextAsync(cts.Token);
            await using var transaction = await BeginTenantTransactionAsync(
                db,
                tenantGuid,
                cts.Token
            );

            var record = new EvidenceRecord
            {
                Id = licenseId,
                TenantId = tenantGuid,
                ContractId = CanonicalGuid(req.ContractId),
                ProfessionalId = CanonicalGuid(req.RevokedBy),
                ActionInstanceId = licenseId,
                ActionType = "AUTHORITY_REVOKE",
                State = EvidenceRecordState.Executed,
                ExecutedContent = JsonSerializer.Serialize(
                    new
                    {
                        contractId = req.ContractId,
                        newAuthorityLevel = req.NewAuthorityLevel,
                        revokedBy = req.RevokedBy,
                        reason = req.Reason,
                    }
                ),
                DecisionSpaceVersion = 1,
                ConstitutionalBasis = req.ConstitutionalBasis,
                CreatedAt = recordedAt,
            };

            await db.Set<EvidenceRecord>().AddAsync(record, cts.Token);
            await db.SaveChangesAsync(cts.Token);
            if (transaction is not null)
                await transaction.CommitAsync(cts.Token);

            _logger.LogInformation(
                "RevokeAuthorityLicense persisted. LicenseId={LicenseId} ContractId={ContractId} Level={Level}",
                licenseId,
                req.ContractId,
                req.NewAuthorityLevel
            );

            return new RevokeAuthorityResponse
            {
                LicenseId = licenseId.ToString(),
                RecordedAt = Timestamp.FromDateTimeOffset(recordedAt),
            };
        }
        catch (RpcException)
        {
            throw;
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "RevokeAuthorityLicense failed. ContractId={ContractId}",
                req.ContractId
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // §  EvaluatePolicy
    // AD-008: Every permission decision must name its constitutional basis.
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<EvaluatePolicyResponse> EvaluatePolicy(
        EvaluatePolicyRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;

        if (string.IsNullOrWhiteSpace(rawTenantId))
        {
            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id gRPC metadata is required (C-005)."
                )
            );
        }

        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.CancellationToken);
        cts.CancelAfter(ValidateActionTimeout);

        try
        {
            // Build a minimal EvaluationContext from the policy request fields.
            var evalCtx = new EvaluationContext(
                req.ContractId,
                req.ActionType,
                req.ActionContext,
                0,
                rawTenantId,
                null,
                0L,
                0L,
                0L,
                string.Empty
            );

            var results = await _registry.EvaluateAllAsync(evalCtx, cts.Token);

            var firstDeny = results.FirstOrDefault(r => r.Verdict == EvaluationVerdict.Deny);
            var firstEscalate = results.FirstOrDefault(r =>
                r.Verdict == EvaluationVerdict.Escalate
            );

            if (firstDeny is not null)
            {
                return new EvaluatePolicyResponse
                {
                    Decision = PolicyDecision.Deny,
                    ConstitutionalBasis = firstDeny.ClaimId,
                    Rationale = firstDeny.Reason,
                };
            }

            if (firstEscalate is not null)
            {
                return new EvaluatePolicyResponse
                {
                    Decision = PolicyDecision.Escalate,
                    ConstitutionalBasis = firstEscalate.ClaimId,
                    Rationale = firstEscalate.Reason,
                };
            }

            return new EvaluatePolicyResponse
            {
                Decision = PolicyDecision.Permit,
                ConstitutionalBasis = "C-003; AD-008",
                Rationale = "Action evaluated against all active claims — no violation found.",
            };
        }
        catch (RpcException)
        {
            throw;
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "EvaluatePolicy failed. ContractId={ContractId} ActionType={ActionType}",
                req.ContractId,
                req.ActionType
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // §4  Emergency Stop Handler — TriggerEmergencyStop
    // C-001: ≤ 250 ms guaranteed — this service: 100 ms (AD-001 budget allocation).
    // C-024: Architectural floor — must always be honoured, no override.
    // C-023: Write EmergencyStopEvent to DB FIRST before signalling Temporal.
    //
    // Sequence (WC012-04b):
    //   1. Validate tenant metadata.
    //   2. Write EmergencyStopEvent to EmergencyStopDbContext (Evidence First, C-023).
    //   3. Signal Temporal workflow for each affected session (ADR-018).
    //   4. Return EmergencyStopResponse with persisted record ID + affected sessions.
    //
    // If Temporal signal fails for a session, the failure is logged (C-082 ERROR HANDLING
    // RULE 1) but does NOT abort the overall stop — the DB record is the constitutional
    // source of truth. Downstream workers poll for ABANDONED state.
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<EmergencyStopResponse> TriggerEmergencyStop(
        EmergencyStopRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;

        if (string.IsNullOrWhiteSpace(rawTenantId))
        {
            _logger.LogWarning(
                "TriggerEmergencyStop rejected: x-tenant-id metadata absent. ContractId={ContractId}",
                req.ContractId
            );
            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id gRPC metadata is required (C-005: tenant isolation)."
                )
            );
        }

        if (!Guid.TryParse(rawTenantId, out var tenantGuid))
        {
            _logger.LogWarning(
                "TriggerEmergencyStop rejected: x-tenant-id is not a valid UUID. "
                    + "TenantIdRaw={TenantIdRaw} ContractId={ContractId}",
                rawTenantId,
                req.ContractId
            );
            throw new RpcException(
                new Status(
                    StatusCode.Unauthenticated,
                    "x-tenant-id must be a valid UUID in canonical format (C-005)."
                )
            );
        }

        if (!Guid.TryParse(req.ContractId, out var contractGuid))
        {
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "contract_id must be a valid UUID in canonical format."
                )
            );
        }

        if (string.IsNullOrWhiteSpace(req.StoppedBy))
        {
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "stopped_by must not be empty (C-024: actor identity required for Emergency Stop)."
                )
            );
        }

        // C-001: Emergency Stop MUST complete within 100 ms (this service's share of the
        // 250 ms end-to-end budget — see EmergencyStopTimeout constant above).
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.CancellationToken);
        cts.CancelAfter(EmergencyStopTimeout);

        try
        {
            var triggeredAt = DateTimeOffset.UtcNow;
            var stopEventId = Guid.NewGuid();
            var affectedSessions = req.ActiveSessionIds.ToList();

            // ── Step 1: Write EmergencyStopEvent to DB FIRST (C-023 Evidence First) ──
            // The constitutional record must exist before any signal is issued.
            // If the DB write fails, the Emergency Stop is constitutionally unrecorded;
            // we surface that as gRPC INTERNAL so the caller does NOT confirm the stop.

            if (_emergencyStopDbContextFactory is null)
            {
                // Configuration error: factory not injected (only acceptable in narrow test
                // harnesses that do not exercise Emergency Stop). Fail loudly.
                _logger.LogError(
                    "TriggerEmergencyStop: EmergencyStopDbContextFactory is null. "
                        + "This is a DI misconfiguration. ContractId={ContractId}",
                    req.ContractId
                );
                throw new RpcException(
                    new Status(
                        StatusCode.Internal,
                        "Emergency Stop DB context factory is not configured (DI misconfiguration)."
                    )
                );
            }

            var stopEvent = new EmergencyStopEvent
            {
                Id = stopEventId,
                TenantId = tenantGuid,
                ContractId = contractGuid,
                InitiatedByUserId = req.StoppedBy,
                AffectedSessionIds = affectedSessions.ToArray(),
                TriggeredAt = triggeredAt,
                TemporalSignalledAt = null, // set after Temporal signal completes
                StopSource = "CUSTOMER_INITIATED",
            };

            await using var emergencyDb = await _emergencyStopDbContextFactory.CreateDbContextAsync(
                cts.Token
            );

            if (emergencyDb.Database.IsRelational())
            {
                await using var transaction = await emergencyDb.Database.BeginTransactionAsync(
                    cts.Token
                );
                await emergencyDb.Database.ExecuteSqlInterpolatedAsync(
                    $"SELECT set_config('app.current_tenant_id', {tenantGuid.ToString("D")}, true)",
                    cts.Token
                );
                await emergencyDb.Database.ExecuteSqlInterpolatedAsync(
                    $"SELECT ai_runtime.lock_employment_dispatch({tenantGuid}, {contractGuid.ToString("D")})",
                    cts.Token
                );
                await emergencyDb.Database.ExecuteSqlInterpolatedAsync(
                    $"INSERT INTO constitutional.employment_dispatch_stops (tenant_id, relationship_ref) VALUES ({tenantGuid}, {contractGuid.ToString("D")}) ON CONFLICT DO NOTHING",
                    cts.Token
                );
                // WC-236: the stop is also recorded as the relationship's newest effective state, so a stop after a release is in force again.
                await emergencyDb.Database.ExecuteSqlInterpolatedAsync(
                    $"SELECT business.record_employment_stop_state({tenantGuid}, {contractGuid.ToString("D")}, 'STOPPED', {stopEventId.ToString("D")}, NULL)",
                    cts.Token
                );
                await emergencyDb.Set<EmergencyStopEvent>().AddAsync(stopEvent, cts.Token);
                await emergencyDb.SaveChangesAsync(cts.Token);
                await transaction.CommitAsync(cts.Token);
            }
            else
            {
                await emergencyDb.Set<EmergencyStopEvent>().AddAsync(stopEvent, cts.Token);
                await emergencyDb.SaveChangesAsync(cts.Token);
            }

            _logger.LogInformation(
                "TriggerEmergencyStop: EmergencyStopEvent persisted. "
                    + "StopEventId={StopEventId} ContractId={ContractId} SessionCount={SessionCount}",
                stopEventId,
                req.ContractId,
                affectedSessions.Count
            );

            // ── Step 2: Signal Temporal to halt each affected session (ADR-018) ──
            // Temporal signal failures are tolerated — DB record is source of truth.
            // Each failure is logged (C-082: never swallow silently).
            var temporalSignalledAt = default(DateTimeOffset?);
            var pendingSessions = new List<string>();

            if (_temporalClient is not null && affectedSessions.Count > 0)
            {
                var allSignalsDelivered = true;
                foreach (var sessionId in affectedSessions)
                {
                    try
                    {
                        var handle = _temporalClient.GetWorkflowHandle(sessionId);
                        await handle.SignalAsync("EmergencyStop", Array.Empty<object>());
                    }
                    catch (Temporalio.Exceptions.RpcException ex)
                        when (ex.Code == Temporalio.Exceptions.RpcException.StatusCode.NotFound)
                    {
                        _logger.LogInformation(
                            "Emergency Stop target has no active workflow; durable dispatch fence remains latched. StopEventId={StopEventId} SessionId={SessionId}",
                            stopEventId,
                            sessionId
                        );
                    }
                    catch (Exception ex)
                    {
                        allSignalsDelivered = false;
                        pendingSessions.Add(sessionId);
                        // C-082 ERROR HANDLING RULE 1: log; do not swallow silently.
                        _logger.LogError(
                            ex,
                            "TriggerEmergencyStop: Temporal signal failed for session. "
                                + "SessionId={SessionId} StopEventId={StopEventId} ContractId={ContractId}",
                            sessionId,
                            stopEventId,
                            req.ContractId
                        );
                    }
                }

                if (allSignalsDelivered)
                {
                    temporalSignalledAt = DateTimeOffset.UtcNow;
                }
            }
            else if (_temporalClient is null)
            {
                pendingSessions.AddRange(affectedSessions);
                _logger.LogWarning(
                    "TriggerEmergencyStop: ITemporalClient is null; Temporal signals skipped. "
                        + "StopEventId={StopEventId} ContractId={ContractId}",
                    stopEventId,
                    req.ContractId
                );
            }

            // ── Step 3: Update TemporalSignalledAt on persisted record (best-effort) ──
            // This is NOT a constitutional obligation but aids audit observability.
            // Failure here must NOT abort the stop — we log and continue.
            if (temporalSignalledAt.HasValue)
            {
                try
                {
                    stopEvent.TemporalSignalledAt = temporalSignalledAt;
                    if (emergencyDb.Database.IsRelational())
                    {
                        await using var transaction =
                            await emergencyDb.Database.BeginTransactionAsync(cts.Token);
                        await emergencyDb.Database.ExecuteSqlInterpolatedAsync(
                            $"SELECT set_config('app.current_tenant_id', {tenantGuid.ToString("D")}, true)",
                            cts.Token
                        );
                        await emergencyDb.SaveChangesAsync(cts.Token);
                        await transaction.CommitAsync(cts.Token);
                    }
                    else
                        await emergencyDb.SaveChangesAsync(CancellationToken.None);
                }
                catch (Exception ex)
                {
                    _logger.LogError(
                        ex,
                        "TriggerEmergencyStop: failed to persist TemporalSignalledAt. "
                            + "StopEventId={StopEventId} ContractId={ContractId}",
                        stopEventId,
                        req.ContractId
                    );
                    // Non-fatal: constitutional record already written in Step 1.
                }
            }

            _logger.LogInformation(
                "TriggerEmergencyStop completed. StopEventId={StopEventId} ContractId={ContractId} "
                    + "AffectedSessions={AffectedSessions} ElapsedMs={ElapsedMs}",
                stopEventId,
                req.ContractId,
                string.Join(",", affectedSessions),
                (DateTimeOffset.UtcNow - triggeredAt).TotalMilliseconds
            );

            // Format: "EMERGENCY_STOP:<uuid>" per evidence-schema.md specification.
            return new EmergencyStopResponse
            {
                EmergencyStopRecordId = $"EMERGENCY_STOP:{stopEventId}",
                AffectedSessions = { affectedSessions },
                PendingSessions = { pendingSessions },
                RecordedAt = Timestamp.FromDateTimeOffset(triggeredAt),
            };
        }
        catch (RpcException)
        {
            throw;
        }
        catch (OperationCanceledException)
            when (cts.IsCancellationRequested && !ctx.CancellationToken.IsCancellationRequested)
        {
            // C-001: exceeded Emergency Stop latency budget.
            _logger.LogError(
                "TriggerEmergencyStop exceeded latency budget {BudgetMs}ms. ContractId={ContractId}",
                EmergencyStopTimeout.TotalMilliseconds,
                req.ContractId
            );
            throw new RpcException(
                new Status(
                    StatusCode.DeadlineExceeded,
                    $"Emergency Stop exceeded {EmergencyStopTimeout.TotalMilliseconds}ms latency budget (C-001, AD-001)."
                )
            );
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "TriggerEmergencyStop failed. ContractId={ContractId} StoppedBy={StoppedBy}",
                req.ContractId,
                req.StoppedBy
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // §5  DPDPA Right-to-Erasure — RecordErasure
    // C-078: personal data must be erasable; audit proof must be preserved.
    // ADR-044 §4: set erasure_status = 'PAYLOAD_PURGED' for all tenant records.
    // Note: this updates erasure metadata only — it does NOT delete proof rows.
    // ═══════════════════════════════════════════════════════════════════════
    public override async Task<QueryEvidenceRecordsResponse> QueryEvidenceRecords(
        QueryEvidenceRecordsRequest req,
        ServerCallContext ctx
    )
    {
        var rawTenantId = ctx.RequestHeaders.GetValue("x-tenant-id") ?? string.Empty;
        if (!Guid.TryParse(rawTenantId, out var tenantId))
            throw new RpcException(
                new Status(StatusCode.Unauthenticated, "Valid x-tenant-id metadata is required.")
            );
        if (
            req.EvidenceRecordIds.Count is 0 or > 100
            || req.PageSize is < 0 or > 100
            || req.HasPageCursor
        )
            throw new RpcException(
                new Status(StatusCode.InvalidArgument, "Evidence query shape is invalid.")
            );
        if (_auditSinkDbContextFactory is null)
            throw new RpcException(
                new Status(StatusCode.Unavailable, "Audit evidence is unavailable.")
            );

        var orderedIds = new List<Guid>(req.EvidenceRecordIds.Count);
        foreach (var value in req.EvidenceRecordIds)
        {
            if (!Guid.TryParse(value, out var id))
                throw new RpcException(
                    new Status(StatusCode.InvalidArgument, "Evidence identifiers must be UUIDs.")
                );
            orderedIds.Add(id);
        }
        var pageSize = req.PageSize == 0 ? 50 : req.PageSize;
        await using var db = await _auditSinkDbContextFactory.CreateDbContextAsync(
            ctx.CancellationToken
        );
        var records = await db
            .EvidenceRecords.AsNoTracking()
            .Where(value => value.TenantId == tenantId && orderedIds.Contains(value.Id))
            .ToDictionaryAsync(value => value.Id, ctx.CancellationToken);
        var response = new QueryEvidenceRecordsResponse();
        foreach (var id in orderedIds.Take(pageSize))
        {
            if (!records.TryGetValue(id, out var record))
                continue;
            var visible = new CustomerVisibleEvidenceRecord
            {
                EvidenceRecordId = record.Id.ToString("D"),
                DecisionId = record.DecisionId,
                AgentId = record.AgentId,
                AgentInstanceId = record.AgentInstanceId,
                ActionType = record.ActionType,
                ExecutionStatus = record.ExecutionStatus,
                EvidenceHash = record.EvidenceHash,
                RecordedAt = Timestamp.FromDateTimeOffset(record.RecordedAt),
                ErasureStatus = record.ErasureStatus,
            };
            if (record.ToolName is not null)
                visible.ToolName = record.ToolName;
            if (record.ArgsHash is not null)
                visible.ArgsHash = record.ArgsHash;
            if (record.PayloadRefId.HasValue && record.ErasureStatus == "NONE")
                visible.PayloadRefId = record.PayloadRefId.Value.ToString("D");
            if (record.ErasureTimestamp.HasValue)
                visible.ErasureTimestamp = Timestamp.FromDateTimeOffset(
                    record.ErasureTimestamp.Value
                );
            visible.ConstitutionalBasis.AddRange(record.ConstitutionalBasis);
            response.Records.Add(visible);
        }
        return response;
    }

    public override async Task<RecordErasureResponse> RecordErasure(
        RecordErasureRequest req,
        ServerCallContext ctx
    )
    {
        if (
            string.IsNullOrWhiteSpace(req.TenantId)
            || !Guid.TryParse(req.TenantId, out var tenantGuid)
        )
        {
            throw new RpcException(
                new Status(StatusCode.InvalidArgument, "tenant_id must be a valid UUID (C-078).")
            );
        }

        if (string.IsNullOrWhiteSpace(req.ErasureOrderId))
        {
            throw new RpcException(
                new Status(
                    StatusCode.InvalidArgument,
                    "erasure_order_id must not be empty (C-078)."
                )
            );
        }

        if (_auditSinkDbContextFactory is null)
        {
            _logger.LogWarning(
                "RecordErasure: AuditSinkDbContextFactory is null; skipping (test mode)."
            );
            return new RecordErasureResponse { RecordsUpdated = 0, Success = true };
        }

        try
        {
            await using var db = await _auditSinkDbContextFactory.CreateDbContextAsync(
                ctx.CancellationToken
            );

            var records = await db
                .EvidenceRecords.Where(r => r.TenantId == tenantGuid && r.ErasureStatus == "NONE")
                .ToListAsync(ctx.CancellationToken);

            var erasureTs = DateTimeOffset.UtcNow;
            foreach (var record in records)
            {
                record.ErasureStatus = "PAYLOAD_PURGED";
                record.ErasureTimestamp = erasureTs;
            }

            await db.SaveChangesAsync(ctx.CancellationToken);

            _logger.LogInformation(
                "RecordErasure complete. TenantId={TenantId} ErasureOrderId={ErasureOrderId} Records={Count}",
                tenantGuid,
                req.ErasureOrderId,
                records.Count
            );

            return new RecordErasureResponse { RecordsUpdated = records.Count, Success = true };
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "RecordErasure failed. TenantId={TenantId} ErasureOrderId={ErasureOrderId}",
                req.TenantId,
                req.ErasureOrderId
            );
            throw new RpcException(new Status(StatusCode.Internal, ex.Message));
        }
    }

    // ─── Private helpers ─────────────────────────────────────────────────────

    // CE-3: whitelisted content only. Anything else is refused before it is stored (the content is never echoed).
    private static bool IsValidCsamDetected(RecordEvidenceRequest req)
    {
        if (
            req.State != EvidenceState.Executed
            || !req.HasExecutedContent
            || req.IsScopeBoundary
            || req.HasScopeBoundaryName
            || req.HasScopeBoundaryAcknowledgment
            || !req
                .ConstitutionalBasis.Split(
                    new[] { ';', ',', ' ' },
                    StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries
                )
                .Contains("C-061", StringComparer.Ordinal)
            || System.Text.Encoding.UTF8.GetByteCount(req.ExecutedContent)
                > CsamDetectedMaxContentBytes
            || (
                req.HasProposedContent
                && !string.Equals(
                    req.ProposedContent,
                    req.ExecutedContent,
                    StringComparison.Ordinal
                )
            )
        )
            return false;

        try
        {
            using var document = JsonDocument.Parse(req.ExecutedContent);
            if (document.RootElement.ValueKind != JsonValueKind.Object)
                return false;
            var values = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (var property in document.RootElement.EnumerateObject())
            {
                if (
                    !CsamDetectedKeys.Contains(property.Name, StringComparer.Ordinal)
                    || property.Value.ValueKind != JsonValueKind.String
                    || !values.TryAdd(property.Name, property.Value.GetString() ?? string.Empty)
                )
                    return false;
            }

            return values.TryGetValue("verdictId", out var verdictId)
                && Guid.TryParse(verdictId, out var verdict)
                && verdict != Guid.Empty
                && values.TryGetValue("scannerRuleSetVersion", out var ruleSet)
                && ruleSet.Length is >= 1 and <= 64
                && values.TryGetValue("promptDigest", out var prompt)
                && IsLowerHexDigest(prompt)
                && (!values.TryGetValue("assetDigest", out var asset) || IsLowerHexDigest(asset))
                && values.TryGetValue("verdictClass", out var verdictClass)
                && string.Equals(verdictClass, "REPORTABLE", StringComparison.Ordinal);
        }
        catch (JsonException)
        {
            return false;
        }
    }

    private static bool IsLowerHexDigest(string value) =>
        value.Length == 64
        && value.All(character => character is (>= '0' and <= '9') or (>= 'a' and <= 'f'));

    // CE-3: the per-relationship dispatch stop, by the statements TriggerEmergencyStop uses. On a relational store they
    // run in the evidence row's own transaction; the in-memory test provider has no such table, so it records the stop
    // event the way TriggerEmergencyStop does there.
    private async Task HaltRelationshipAsync(
        ConstitutionalDbContext db,
        Guid tenantId,
        Guid contractId,
        CancellationToken ct
    )
    {
        const string stoppedBy = "constitutional-engine:CSAM_DETECTED";
        var triggeredAt = DateTimeOffset.UtcNow;
        var stopEventId = Guid.NewGuid();
        var noSessions = Array.Empty<string>();
        if (db.Database.IsRelational())
        {
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"SELECT ai_runtime.lock_employment_dispatch({tenantId}, {contractId.ToString("D")})",
                ct
            );
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"INSERT INTO constitutional.employment_dispatch_stops (tenant_id, relationship_ref) VALUES ({tenantId}, {contractId.ToString("D")}) ON CONFLICT DO NOTHING",
                ct
            );
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"SELECT business.record_employment_stop_state({tenantId}, {contractId.ToString("D")}, 'STOPPED', {stopEventId.ToString("D")}, NULL)",
                ct
            );
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"INSERT INTO constitutional.emergency_stop_events (id, tenant_id, contract_id, initiated_by_user_id, affected_session_ids, triggered_at, temporal_signalled_at, stop_source) VALUES ({stopEventId}, {tenantId}, {contractId}, {stoppedBy}, {noSessions}, {triggeredAt}, NULL, {CsamDetectedAction})",
                ct
            );
            return;
        }

        if (_emergencyStopDbContextFactory is null)
            throw new InvalidOperationException(
                "Emergency Stop DB context factory is not configured (DI misconfiguration)."
            );
        await using var stopDb = await _emergencyStopDbContextFactory.CreateDbContextAsync(ct);
        await stopDb
            .Set<EmergencyStopEvent>()
            .AddAsync(
                new EmergencyStopEvent
                {
                    Id = stopEventId,
                    TenantId = tenantId,
                    ContractId = contractId,
                    InitiatedByUserId = stoppedBy,
                    AffectedSessionIds = noSessions,
                    TriggeredAt = triggeredAt,
                    StopSource = CsamDetectedAction,
                },
                ct
            );
        await stopDb.SaveChangesAsync(ct);
    }

    // ADR-044 §5: write one audit_sink evidence record for every ValidateAction decision.
    private async Task WriteAuditSinkRecordAsync(
        ValidateActionRequest req,
        string rawTenantId,
        string executionStatus,
        string constitutionalBasis,
        CancellationToken ct
    )
    {
        if (_auditSinkDbContextFactory is null)
        {
            // C-059: misconfiguration in production — must be visible in logs.
            _logger.LogWarning(
                "WriteAuditSinkRecord SKIPPED: AuditSinkDbContextFactory is null. "
                    + "ContractId={ContractId} ActionType={ActionType} — configure AuditSink connection string.",
                req.ContractId,
                req.ActionType
            );
            return;
        }

        try
        {
            var argsHash = ComputeSha256(req.ActionParameters);
            // "DEC-{13-digit-ms}-{32-hex}" ≈ 50 chars — within VARCHAR(64)
            var decisionId =
                $"DEC-{DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}-{Guid.NewGuid():N}";
            var tenantGuid = Guid.Parse(rawTenantId);
            var recordedAt = DateTimeOffset.UtcNow;
            var basis = constitutionalBasis.Split(';', StringSplitOptions.TrimEntries);

            // Compute evidence_hash over canonical fields before record creation.
            var evidenceHash = ComputeSha256(
                JsonSerializer.Serialize(
                    new
                    {
                        decisionId,
                        tenantId = tenantGuid,
                        actionType = req.ActionType,
                        executionStatus,
                        recordedAt,
                    }
                )
            );

            var sinkRecord = new AuditSinkEvidenceRecord
            {
                Id = Guid.NewGuid(),
                DecisionId = decisionId,
                TenantId = tenantGuid,
                AgentId = req.ContractId,
                AgentInstanceId = req.ContractId,
                ActionType = req.ActionType,
                ToolName = null,
                ArgsHash = argsHash,
                ExecutionStatus = executionStatus,
                ConstitutionalBasis = basis,
                EvidenceHash = evidenceHash,
                RecordedAt = recordedAt,
                ErasureStatus = "NONE",
            };

            await using var db = await _auditSinkDbContextFactory.CreateDbContextAsync(ct);
            await db.EvidenceRecords.AddAsync(sinkRecord, ct);
            await db.SaveChangesAsync(ct);
        }
        catch (Exception ex)
        {
            // C-059: log audit write failure — do not suppress
            _logger.LogError(
                ex,
                "WriteAuditSinkRecord failed. ContractId={ContractId} ActionType={ActionType}",
                req.ContractId,
                req.ActionType
            );
            throw; // re-raise: C-059 audit write failure must surface
        }
    }

    private static string ComputeSha256(string input)
    {
        var bytes = System.Text.Encoding.UTF8.GetBytes(input ?? string.Empty);
        return Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    }

    private static Guid CanonicalGuid(string value)
    {
        if (Guid.TryParse(value, out var parsed))
            return parsed;
        var digest = SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(value));
        return new Guid(digest.AsSpan(0, 16));
    }

    private static async Task<IDbContextTransaction?> BeginTenantTransactionAsync(
        ConstitutionalDbContext db,
        Guid tenantId,
        CancellationToken cancellationToken
    )
    {
        if (!db.Database.IsRelational())
            return null;
        var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT pg_catalog.set_config('app.tenant_id', {tenantId.ToString("D")}, true), pg_catalog.set_config('app.current_tenant_id', {tenantId.ToString("D")}, true)",
            cancellationToken
        );
        return transaction;
    }
}
