// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md GG-R028 (WC215-R046)
// Constitutional basis: C-023, C-027, C-059

using System.Text.Json;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.Grpc;
using Waooaw.ConstitutionalEngine.Tests.Evaluators;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.Services;

/// <summary>The executor and spend evidence types are evidence only: RecordEvidence stores them and nothing runs.</summary>
public sealed class EvidenceOnlyActionTypesTests
{
    [Theory]
    [InlineData("EXECUTOR_PERMISSION_GRANT")]
    [InlineData("EXECUTOR_PERMISSION_REVOKE")]
    [InlineData("KILL_SWITCH_SET")]
    [InlineData("KILL_SWITCH_CLEAR")]
    [InlineData("SPEND_HALT_RECORDED")]
    public async Task EvidenceOnlyActionTypesAreWrittenThroughRecordEvidenceAndExecuteNothing(
        string actionType
    )
    {
        var engine = new InMemoryEngine();
        var tenant = Guid.NewGuid();
        var contract = Guid.NewGuid();

        var response = await engine.Service.RecordEvidence(
            new RecordEvidenceRequest
            {
                ActionInstanceId = Guid.NewGuid().ToString("D"),
                ContractId = contract.ToString("D"),
                ProfessionalId = "DIGITAL_MARKETING",
                ActionType = actionType,
                State = EvidenceState.Executed,
                ProposedContent = JsonSerializer.Serialize(new { recordedBy = "wc215-test" }),
                ExecutedContent = JsonSerializer.Serialize(new { recordedBy = "wc215-test" }),
                DecisionSpaceVersion = 1,
                ConstitutionalBasis = "C-023; C-059",
            },
            FakeServerCallContext.Create(tenant.ToString("D"))
        );

        var evidence = Assert.Single(await engine.Evidence());
        Assert.Equal(evidence.Id.ToString(), response.EvidenceRecordId);
        Assert.Equal(actionType, evidence.ActionType);
        Assert.Equal(EvidenceRecordState.Executed, evidence.State);
        Assert.Equal(tenant, evidence.TenantId);
        // Recording is all that happens: no relationship is halted and no audit-sink decision is written.
        Assert.Empty(await engine.Stops());
        Assert.Empty(await engine.Sink());
    }
}
