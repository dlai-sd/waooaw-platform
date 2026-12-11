// Implements: architecture/reference/product/ae01-solution-contract.md § Failure Contract
// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Files to change 5 (WC215-R041)
// constitutional_basis: C-023, C-059, C-070

using System.Text.Json;
using Grpc.Core;
using Grpc.Net.Client;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.ConstitutionalEngine.Grpc;

namespace Waooaw.BusinessPlatform.Services;

public interface IRelationshipConstitutionalGateway
{
    Task<Guid> AuthorizeAndRecordAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid correlationId,
        object actionParameters,
        CancellationToken cancellationToken
    );
    Task<Guid> AuthorizeAndRecordAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid correlationId,
        object actionParameters,
        int decisionSpaceVersion,
        CancellationToken cancellationToken
    ) =>
        AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            professionalType,
            actionType,
            correlationId,
            actionParameters,
            cancellationToken
        );

    /// <summary>
    /// Asks the engine whether an execute step may run under one locked, approved and scope-confirmed artifact. Records
    /// no evidence. Returns the artifact id on allow and throws <see cref="ConstitutionalActionDeniedException"/> on any
    /// other decision. A gateway that does not implement it refuses.
    /// </summary>
    Task<Guid> ValidateExecuteStepAsync(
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
    ) =>
        Task.FromException<Guid>(
            new ConstitutionalActionDeniedException("EXECUTE_STEP_NOT_SUPPORTED")
        );

    /// <summary>
    /// The same step with the required closed <c>operation</c> of the admitted set (WC217-R017, U11). A gateway that does not implement
    /// it refuses.
    /// </summary>
    Task<Guid> ValidateExecuteStepAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string artifactDigest,
        string artifactStatus,
        Guid approvalEvidenceId,
        Guid scopeEvidenceId,
        int approvalWindowHours,
        long decisionSpaceVersion,
        string operation,
        CancellationToken cancellationToken
    ) =>
        Task.FromException<Guid>(
            new ConstitutionalActionDeniedException("EXECUTE_STEP_NOT_SUPPORTED")
        );
}

public sealed class ConstitutionalActionDeniedException(string reason) : Exception(reason);

/// <summary>Records an action that already happened (state Executed), without asking for approval.</summary>
public interface IReplyEvidenceGateway
{
    Task<Guid> RecordExecutedAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid actionInstanceId,
        object executedContent,
        CancellationToken cancellationToken
    );
}

public sealed class RelationshipConstitutionalGateway
    : IRelationshipConstitutionalGateway,
        IReplyEvidenceGateway
{
    private const string RealWorkExecuteStep = "REAL_WORK_EXECUTE_STEP";
    private static readonly TimeSpan ConstitutionalTimeout = TimeSpan.FromSeconds(5);

    private readonly IConfiguration _configuration;
    private readonly ILogger<RelationshipConstitutionalGateway> _logger;

    public RelationshipConstitutionalGateway(
        IConfiguration configuration,
        ILogger<RelationshipConstitutionalGateway> logger
    )
    {
        _configuration = configuration;
        _logger = logger;
    }

    public async Task<Guid> AuthorizeAndRecordAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid correlationId,
        object actionParameters,
        CancellationToken cancellationToken
    ) =>
        await AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            professionalType,
            actionType,
            correlationId,
            actionParameters,
            1,
            cancellationToken
        );

    public async Task<Guid> AuthorizeAndRecordAsync(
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
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeout.CancelAfter(ConstitutionalTimeout);

        var endpoint =
            _configuration["ConstitutionalEngine:GrpcUrl"]
            ?? throw new InvalidOperationException(
                "ConstitutionalEngine:GrpcUrl is not configured."
            );
        using var channel = GrpcChannel.ForAddress(endpoint);
        var client = new ConstitutionalService.ConstitutionalServiceClient(channel);
        var headers = new Metadata { { "x-tenant-id", tenantId.ToString("D") } };
        var parametersJson = JsonSerializer.Serialize(actionParameters);

        try
        {
            var validation = await client.ValidateActionAsync(
                new ValidateActionRequest
                {
                    ContractId = relationshipId.ToString("D"),
                    ActionType = actionType,
                    ActionParameters = parametersJson,
                    DecisionSpaceVersion = decisionSpaceVersion,
                    ApprovalType = ApprovalType.CustomerExplicit,
                    DcmCategory = DcmCategory.DeterministicRequired,
                },
                headers,
                cancellationToken: timeout.Token
            );

            if (validation.Decision != ValidationDecision.Allow)
            {
                throw new ConstitutionalActionDeniedException(
                    string.IsNullOrWhiteSpace(validation.Reason)
                        ? $"Constitutional Engine returned {validation.Decision}."
                        : validation.Reason
                );
            }

            var evidence = await client.RecordEvidenceAsync(
                new RecordEvidenceRequest
                {
                    ActionInstanceId = correlationId.ToString("D"),
                    ContractId = relationshipId.ToString("D"),
                    ProfessionalId = professionalType,
                    ActionType = actionType,
                    State = EvidenceState.Approved,
                    ProposedContent = parametersJson,
                    DecisionSpaceVersion = decisionSpaceVersion,
                    ConstitutionalBasis = string.IsNullOrWhiteSpace(validation.ConstitutionalBasis)
                        ? "C-023; C-059; GOAL-005-D03"
                        : validation.ConstitutionalBasis,
                },
                headers,
                cancellationToken: timeout.Token
            );

            if (!Guid.TryParse(evidence.EvidenceRecordId, out var evidenceId))
            {
                throw new InvalidOperationException(
                    "Constitutional Engine returned an invalid evidence identifier."
                );
            }

            return evidenceId;
        }
        catch (ConstitutionalActionDeniedException)
        {
            throw;
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Constitutional authorization failed for relationship {RelationshipId}, action {ActionType}, correlation {CorrelationId}",
                relationshipId,
                actionType,
                correlationId
            );
            throw;
        }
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
    ) =>
        ValidateExecuteStepCoreAsync(
            tenantId,
            relationshipId,
            artifactId,
            artifactDigest,
            artifactStatus,
            approvalEvidenceId,
            scopeEvidenceId,
            approvalWindowHours,
            decisionSpaceVersion,
            null,
            cancellationToken
        );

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
        string operation,
        CancellationToken cancellationToken
    ) =>
        ValidateExecuteStepCoreAsync(
            tenantId,
            relationshipId,
            artifactId,
            artifactDigest,
            artifactStatus,
            approvalEvidenceId,
            scopeEvidenceId,
            approvalWindowHours,
            decisionSpaceVersion,
            operation,
            cancellationToken
        );

    private async Task<Guid> ValidateExecuteStepCoreAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string artifactDigest,
        string artifactStatus,
        Guid approvalEvidenceId,
        Guid scopeEvidenceId,
        int approvalWindowHours,
        long decisionSpaceVersion,
        string? operation,
        CancellationToken cancellationToken
    )
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeout.CancelAfter(ConstitutionalTimeout);

        var endpoint =
            _configuration["ConstitutionalEngine:GrpcUrl"]
            ?? throw new InvalidOperationException(
                "ConstitutionalEngine:GrpcUrl is not configured."
            );
        using var channel = GrpcChannel.ForAddress(endpoint);
        var client = new ConstitutionalService.ConstitutionalServiceClient(channel);
        var headers = new Metadata { { "x-tenant-id", tenantId.ToString("D") } };
        var parametersJson = operation is null
            ? JsonSerializer.Serialize(
                new
                {
                    artifactId,
                    artifactDigest,
                    artifactStatus,
                    approvalEvidenceId,
                    scopeEvidenceId,
                    approvalWindowHours,
                }
            )
            : JsonSerializer.Serialize(
                new
                {
                    artifactId,
                    artifactDigest,
                    artifactStatus,
                    approvalEvidenceId,
                    scopeEvidenceId,
                    approvalWindowHours,
                    operation,
                }
            );

        try
        {
            var validation = await client.ValidateActionAsync(
                new ValidateActionRequest
                {
                    ContractId = relationshipId.ToString("D"),
                    ActionType = RealWorkExecuteStep,
                    ActionParameters = parametersJson,
                    DecisionSpaceVersion = checked((int)decisionSpaceVersion),
                    // CustomerExplicit is reserved for the human acts; an execute step runs inside what they approved.
                    ApprovalType = ApprovalType.CalendarAuthorized,
                    DcmCategory = DcmCategory.DeterministicRequired,
                },
                headers,
                cancellationToken: timeout.Token
            );

            if (validation.Decision != ValidationDecision.Allow)
            {
                throw new ConstitutionalActionDeniedException(
                    string.IsNullOrWhiteSpace(validation.Reason)
                        ? $"Constitutional Engine returned {validation.Decision}."
                        : validation.Reason
                );
            }

            return artifactId;
        }
        catch (ConstitutionalActionDeniedException)
        {
            throw;
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Constitutional execute-step check failed for relationship {RelationshipId}, artifact {ArtifactId}",
                relationshipId,
                artifactId
            );
            throw;
        }
    }

    public async Task<Guid> RecordExecutedAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid actionInstanceId,
        object executedContent,
        CancellationToken cancellationToken
    )
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeout.CancelAfter(ConstitutionalTimeout);
        var endpoint =
            _configuration["ConstitutionalEngine:GrpcUrl"]
            ?? throw new InvalidOperationException(
                "ConstitutionalEngine:GrpcUrl is not configured."
            );
        using var channel = GrpcChannel.ForAddress(endpoint);
        var client = new ConstitutionalService.ConstitutionalServiceClient(channel);
        var headers = new Metadata { { "x-tenant-id", tenantId.ToString("D") } };
        var content = JsonSerializer.Serialize(executedContent);
        // The engine is idempotent on (action instance id, state), so a retry returns the same record.
        var evidence = await client.RecordEvidenceAsync(
            new RecordEvidenceRequest
            {
                ActionInstanceId = actionInstanceId.ToString("D"),
                ContractId = relationshipId.ToString("D"),
                ProfessionalId = professionalType,
                ActionType = actionType,
                State = EvidenceState.Executed,
                ProposedContent = content,
                ExecutedContent = content,
                DecisionSpaceVersion = 1,
                ConstitutionalBasis = "C-023; C-059; C-063",
            },
            headers,
            cancellationToken: timeout.Token
        );
        return Guid.TryParse(evidence.EvidenceRecordId, out var evidenceId)
            ? evidenceId
            : throw new InvalidOperationException(
                "Constitutional Engine returned an invalid evidence identifier."
            );
    }
}
