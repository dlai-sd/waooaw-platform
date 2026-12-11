// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, CE-1 and CE-2 end to end (WC215-R013)
// Constitutional basis: C-005, C-023, C-059, C-063

using System.Text.Json;
using Grpc.Core;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.ConstitutionalEngine.Data;
using Waooaw.ConstitutionalEngine.Evaluators;
using Waooaw.ConstitutionalEngine.Grpc;
using Waooaw.ConstitutionalEngine.Services;
using Waooaw.ConstitutionalEngine.Tests.Evaluators;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.Services;

/// <summary>
/// The whole path: the real RecordEvidence writes the two decision records with the exact JSON the Business Platform
/// sends, then the real ValidateAction runs the full evaluator registry as Program.cs registers it, with both CE flags on.
/// </summary>
public sealed class ArtifactBindingServiceTests
{
    private const string Professional = "DIGITAL_MARKETING";
    private static readonly string Digest = new('c', 64);

    private sealed class Factory(DbContextOptions<ConstitutionalDbContext> options)
        : IDbContextFactory<ConstitutionalDbContext>
    {
        public ConstitutionalDbContext CreateDbContext() => new(options);
    }

    private static ConstitutionalEngineService BuildService()
    {
        var factory = new Factory(
            new DbContextOptionsBuilder<ConstitutionalDbContext>()
                .UseInMemoryDatabase(Guid.NewGuid().ToString())
                .Options
        );
        var flags = Options.Create(
            new ArtifactBindingOptions { StrictDecisions = true, VerifyEvidence = true }
        );
        IClaimEvaluator[] evaluators =
        [
            new C041ToolAuthorizationEvaluator(NullLogger<C041ToolAuthorizationEvaluator>.Instance),
            new C043BudgetCeilingEvaluator(NullLogger<C043BudgetCeilingEvaluator>.Instance),
            new C048NonExploitationEvaluator(NullLogger<C048NonExploitationEvaluator>.Instance),
            new C049HonestLimitationEvaluator(NullLogger<C049HonestLimitationEvaluator>.Instance),
            new C062AiSecurityEvaluator(NullLogger<C062AiSecurityEvaluator>.Instance),
            new AgentAdmissionTransitionEvaluator(),
            new ArtifactBindingEvaluator(flags, TimeProvider.System, new EfEvidenceLookup(factory)),
            new RelationshipAdmissionEvaluator(),
        ];
        return new ConstitutionalEngineService(
            new EvaluatorRegistry(evaluators, NullLogger<EvaluatorRegistry>.Instance),
            NullLogger<ConstitutionalEngineService>.Instance,
            factory
        );
    }

    private static async Task<Guid> RecordDecision(
        ConstitutionalEngineService service,
        ServerCallContext context,
        Guid contract,
        string actionType,
        object parameters
    )
    {
        var response = await service.RecordEvidence(
            new RecordEvidenceRequest
            {
                ActionInstanceId = Guid.NewGuid().ToString("D"),
                ContractId = contract.ToString("D"),
                ProfessionalId = Professional,
                ActionType = actionType,
                State = EvidenceState.Approved,
                ProposedContent = JsonSerializer.Serialize(parameters),
                DecisionSpaceVersion = 1,
                ConstitutionalBasis = "C-003; C-041",
            },
            context
        );
        return Guid.Parse(response.EvidenceRecordId);
    }

    private static Task<ValidateActionResponse> Validate(
        ConstitutionalEngineService service,
        ServerCallContext context,
        Guid contract,
        string actionType,
        object parameters,
        ApprovalType approval,
        DcmCategory category
    ) =>
        service.ValidateAction(
            new ValidateActionRequest
            {
                ContractId = contract.ToString("D"),
                ActionType = actionType,
                ActionParameters = JsonSerializer.Serialize(parameters),
                DecisionSpaceVersion = 1,
                ApprovalType = approval,
                DcmCategory = category,
            },
            context
        );

    [Fact]
    public async Task AGenuineApprovedAndConfirmedPairIsAllowedEndToEnd()
    {
        var service = BuildService();
        var tenant = Guid.NewGuid();
        var contract = Guid.NewGuid();
        var artifact = Guid.NewGuid();
        var actor = Guid.NewGuid();
        var context = FakeServerCallContext.Create(tenant.ToString("D"));
        var approvalParameters = new
        {
            relationshipId = contract,
            artifactId = artifact,
            artifactDigest = Digest,
            artifactType = "POST",
            artifactVersion = 1,
            actorId = actor,
        };
        var scopeParameters = new
        {
            relationshipId = contract,
            artifactId = artifact,
            artifactDigest = Digest,
            artifactType = "POST",
            decisionSpaceVersion = 1,
            actorId = actor,
        };

        foreach (
            var (action, parameters) in new (string, object)[]
            {
                ("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION", approvalParameters),
                ("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY", scopeParameters),
            }
        )
        {
            var decision = await Validate(
                service,
                context,
                contract,
                action,
                parameters,
                ApprovalType.CustomerExplicit,
                DcmCategory.DeterministicRequired
            );
            Assert.Equal(ValidationDecision.Allow, decision.Decision);
        }

        var approvalId = await RecordDecision(
            service,
            context,
            contract,
            "EMPLOYMENT_ACCEPT_ARTIFACT_VERSION",
            approvalParameters
        );
        var scopeId = await RecordDecision(
            service,
            context,
            contract,
            "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY",
            scopeParameters
        );

        object Step(string digest) =>
            new
            {
                artifactId = artifact,
                artifactDigest = digest,
                artifactStatus = "LOCKED",
                approvalEvidenceId = approvalId,
                scopeEvidenceId = scopeId,
                approvalWindowHours = 24,
            };

        var allowed = await Validate(
            service,
            context,
            contract,
            ArtifactBindingEvaluator.ExecuteStep,
            Step(Digest),
            ApprovalType.CalendarAuthorized,
            DcmCategory.DeterministicRequired
        );
        Assert.Equal(ValidationDecision.Allow, allowed.Decision);

        var tampered = await Validate(
            service,
            context,
            contract,
            ArtifactBindingEvaluator.ExecuteStep,
            Step(new string('c', 63) + "d"),
            ApprovalType.CalendarAuthorized,
            DcmCategory.DeterministicRequired
        );
        Assert.Equal(ValidationDecision.Deny, tampered.Decision);
        Assert.Equal("ARTIFACT_BINDING_MISMATCH", tampered.Reason);
    }
}
