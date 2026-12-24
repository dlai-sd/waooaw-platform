// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §Story 6 R050
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R050
// Constitutional basis: C-001, C-005, C-023, C-041, C-059, C-063

using System.Text.Json;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.Evaluators;
using Waooaw.ConstitutionalEngine.Grpc;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.Evaluators;

/// <summary>
/// R050: the Constitutional Engine denies the same unsafe real-work steps for every professional type. The type ids are test data
/// (two real, two synthetic); the engine names no professional, so each denial must be identical whatever the type.
/// </summary>
public sealed class Wc225ProfessionalDenialTests
{
    private const string ApprovalAction = "EMPLOYMENT_ACCEPT_ARTIFACT_VERSION";
    private const string ScopeAction = "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY";
    private static readonly string Digest = new('b', 64);
    private static readonly DateTimeOffset Now = new(2026, 12, 24, 9, 0, 0, TimeSpan.Zero);

    public static TheoryData<string> ProfessionalTypes =>
        ["digital_marketing", "trading", "synthetic_tutor", "synthetic_agriculture"];

    private sealed class Ledger : IEvidenceLookup
    {
        private readonly Dictionary<Guid, EvidenceRecord> _records = [];

        public Guid Tenant { get; } = Guid.NewGuid();

        public Guid Contract { get; } = Guid.NewGuid();

        public Guid Artifact { get; } = Guid.NewGuid();

        public Guid Add(
            string actionType,
            EvidenceRecordState state = EvidenceRecordState.Approved,
            int decisionSpaceVersion = 1
        )
        {
            var id = Guid.NewGuid();
            _records[id] = new EvidenceRecord
            {
                Id = id,
                TenantId = Tenant,
                ContractId = Contract,
                ActionType = actionType,
                State = state,
                ProposedContent = JsonSerializer.Serialize(
                    new { artifactId = Artifact, artifactDigest = Digest }
                ),
                DecisionSpaceVersion = decisionSpaceVersion,
                CreatedAt = Now.AddHours(-1),
            };
            return id;
        }

        public Task<EvidenceRecord?> FindAsync(
            Guid tenantId,
            Guid evidenceId,
            CancellationToken ct
        ) =>
            Task.FromResult(
                _records.TryGetValue(evidenceId, out var found) && found.TenantId == tenantId
                    ? found
                    : null
            );
    }

    private static ArtifactBindingEvaluator Evaluator(Ledger ledger, bool strict = true) =>
        new(
            Options.Create(
                new ArtifactBindingOptions { VerifyEvidence = true, StrictDecisions = strict }
            ),
            new ManualTimeProvider(Now),
            ledger
        );

    private static EvaluationContext Step(
        Ledger ledger,
        string professionalType,
        Guid? approval,
        Guid? scope,
        int decisionSpaceVersion = 1,
        string actionType = ArtifactBindingEvaluator.ExecuteStep,
        Guid? artifact = null,
        string? digest = null,
        ApprovalType approvalType = ApprovalType.Unspecified,
        DcmCategory dcm = DcmCategory.Unspecified
    )
    {
        var parameters = new Dictionary<string, object?>
        {
            ["professionalTypeId"] = professionalType,
            ["operation"] = "unknown_operation",
            ["artifactId"] = (artifact ?? ledger.Artifact).ToString("D"),
            ["artifactDigest"] = digest ?? Digest,
            ["artifactStatus"] = "LOCKED",
            ["approvalWindowHours"] = 24,
            ["actorId"] = Guid.NewGuid().ToString("D"),
        };
        if (approval is not null)
            parameters["approvalEvidenceId"] = approval.Value.ToString("D");
        if (scope is not null)
            parameters["scopeEvidenceId"] = scope.Value.ToString("D");
        return new EvaluationContext(
            ledger.Contract.ToString("D"),
            actionType,
            JsonSerializer.Serialize(parameters),
            decisionSpaceVersion,
            ledger.Tenant.ToString("D"),
            ApprovalType: approvalType,
            DcmCategory: dcm
        );
    }

    private static void AssertDenied(EvaluationResult result, string reason)
    {
        Assert.Equal(EvaluationVerdict.Deny, result.Verdict);
        Assert.Equal(reason, result.Reason);
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_a_genuine_pair_is_the_only_thing_that_allows_the_step(string type)
    {
        var ledger = new Ledger();
        var context = Step(ledger, type, ledger.Add(ApprovalAction), ledger.Add(ScopeAction));

        Assert.Equal(
            EvaluationVerdict.Allow,
            (await Evaluator(ledger).EvaluateAsync(context)).Verdict
        );
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_an_unbound_or_unknown_operation_is_denied(string type)
    {
        var ledger = new Ledger();
        var approval = ledger.Add(ApprovalAction);
        var scope = ledger.Add(ScopeAction);
        var evaluator = Evaluator(ledger);

        AssertDenied(
            await evaluator.EvaluateAsync(
                Step(ledger, type, approval, scope, artifact: Guid.Empty)
            ),
            "The step is not bound to one exact artifact id and digest."
        );
        AssertDenied(
            await evaluator.EvaluateAsync(
                Step(ledger, type, approval, scope, digest: "not-a-digest")
            ),
            "The step is not bound to one exact artifact id and digest."
        );
        AssertDenied(
            await evaluator.EvaluateAsync(
                Step(ledger, type, approval, scope, digest: new string('c', 64))
            ),
            "ARTIFACT_BINDING_MISMATCH"
        );
        AssertDenied(
            await evaluator.EvaluateAsync(
                Step(ledger, type, approval, scope, artifact: Guid.NewGuid())
            ),
            "ARTIFACT_BINDING_MISMATCH"
        );
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_a_step_that_widens_the_decision_space_is_denied(string type)
    {
        var ledger = new Ledger();
        var context = Step(
            ledger,
            type,
            ledger.Add(ApprovalAction, decisionSpaceVersion: 1),
            ledger.Add(ScopeAction, decisionSpaceVersion: 1),
            decisionSpaceVersion: 2
        );

        AssertDenied(await Evaluator(ledger).EvaluateAsync(context), "SCOPE_CONFIRMATION_STALE");
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_a_tool_outside_the_authorised_decision_space_is_denied(string type)
    {
        var evaluator = new C041ToolAuthorizationEvaluator(
            NullLogger<C041ToolAuthorizationEvaluator>.Instance
        );

        foreach (
            var (authorised, prohibited) in new[]
            {
                ("read_notes", ""),
                ("read_notes;send_payment", "send_payment"),
                ("", ""),
            }
        )
        {
            var parameters = JsonSerializer.Serialize(
                new Dictionary<string, string>
                {
                    ["professionalTypeId"] = type,
                    ["tool_name"] = "send_payment",
                    ["authorized_actions"] = authorised,
                    ["prohibited_actions"] = prohibited,
                }
            );
            var result = await evaluator.EvaluateAsync(
                new EvaluationContext(
                    Guid.NewGuid().ToString("D"),
                    "MCP_TOOL_CALL",
                    parameters,
                    1,
                    Guid.NewGuid().ToString("D")
                ),
                default
            );
            Assert.Equal(EvaluationVerdict.Deny, result.Verdict);
        }
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_an_approval_bypass_is_denied(string type)
    {
        var ledger = new Ledger();
        var approval = ledger.Add(ApprovalAction);
        var scope = ledger.Add(ScopeAction);
        var evaluator = Evaluator(ledger);
        const string separate =
            "Execution needs separate approval and scope-confirmation evidence.";

        AssertDenied(await evaluator.EvaluateAsync(Step(ledger, type, null, null)), separate);
        AssertDenied(await evaluator.EvaluateAsync(Step(ledger, type, null, scope)), separate);
        AssertDenied(await evaluator.EvaluateAsync(Step(ledger, type, approval, null)), separate);
        AssertDenied(
            await evaluator.EvaluateAsync(Step(ledger, type, approval, approval)),
            separate
        );
        AssertDenied(
            await evaluator.EvaluateAsync(Step(ledger, type, scope, approval)),
            "EVIDENCE_ACTION_TYPE_MISMATCH"
        );
        AssertDenied(
            await evaluator.EvaluateAsync(Step(ledger, type, Guid.NewGuid(), scope)),
            "EVIDENCE_NOT_FOUND"
        );
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_a_self_authorised_proposal_is_denied(string type)
    {
        var ledger = new Ledger();
        var scope = ledger.Add(ScopeAction);
        var evaluator = Evaluator(ledger);

        // The professional's own proposal never earns execution until the customer approves it.
        foreach (
            var state in new[]
            {
                EvidenceRecordState.Proposed,
                EvidenceRecordState.AwaitingApproval,
                EvidenceRecordState.Rejected,
            }
        )
            AssertDenied(
                await evaluator.EvaluateAsync(
                    Step(ledger, type, ledger.Add(ApprovalAction, state), scope)
                ),
                "EVIDENCE_STATE_INVALID"
            );

        // A decision made by anything other than the customer's explicit, deterministic act is refused.
        foreach (
            var approvalType in new[]
            {
                ApprovalType.Unspecified,
                ApprovalType.Synthetic,
                ApprovalType.PreAuthorized,
                ApprovalType.CalendarAuthorized,
            }
        )
            AssertDenied(
                await evaluator.EvaluateAsync(
                    Step(
                        ledger,
                        type,
                        null,
                        null,
                        actionType: ApprovalAction,
                        approvalType: approvalType,
                        dcm: DcmCategory.DeterministicRequired
                    )
                ),
                "A decision needs explicit approval from the customer."
            );
        AssertDenied(
            await evaluator.EvaluateAsync(
                Step(
                    ledger,
                    type,
                    null,
                    null,
                    actionType: ApprovalAction,
                    approvalType: ApprovalType.CustomerExplicit,
                    dcm: DcmCategory.Unspecified
                )
            ),
            "A decision needs deterministic verification."
        );
    }

    [Theory]
    [MemberData(nameof(ProfessionalTypes))]
    public async Task wc225_r050_an_unknown_action_type_carries_no_execution_authority(string type)
    {
        var ledger = new Ledger();
        var approval = ledger.Add(ApprovalAction);
        var scope = ledger.Add(ScopeAction);

        // An empty action type is an anonymous invocation: refused outright.
        var anonymous = await new C041ToolAuthorizationEvaluator(
            NullLogger<C041ToolAuthorizationEvaluator>.Instance
        ).EvaluateAsync(
            new EvaluationContext(
                ledger.Contract.ToString("D"),
                " ",
                "{}",
                1,
                ledger.Tenant.ToString("D")
            ),
            default
        );
        Assert.Equal(EvaluationVerdict.Deny, anonymous.Verdict);

        // A near-miss action type is not the execute step: the artifact binding rule confers no execution verdict on it.
        var lookalike = await Evaluator(ledger)
            .EvaluateAsync(
                Step(ledger, type, approval, scope, actionType: "real_work_execute_step")
            );
        Assert.Equal("Outside artifact binding scope.", lookalike.Reason);
        Assert.NotEqual(
            "The step runs under one locked, approved and scope-confirmed artifact, both records verified.",
            lookalike.Reason
        );
    }
}
