// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.4 (WC229-R031)
// Constitutional basis: C-049, C-059, C-063, C-090
// Authored with the implementation; executed in the consolidated verification phase.

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

public sealed class Wc229ProposalPinTests
{
    private const string Old =
        "sha256:1111111111111111111111111111111111111111111111111111111111111111";
    private const string Current =
        "sha256:2222222222222222222222222222222222222222222222222222222222222222";

    private sealed class Schemas(params (string Kind, string Digest)[] declared)
        : ICurrentProposalSchemas
    {
        public IReadOnlySet<string>? DigestsFor(string kind) =>
            declared.Any(item => item.Kind == kind)
                ? declared.Where(item => item.Kind == kind).Select(item => item.Digest).ToHashSet()
                : null;
    }

    private static AgentOperationService WithSchemas(
        Harness harness,
        ICurrentProposalSchemas schemas
    ) =>
        new(
            harness.Store,
            harness.Relationships,
            harness.Limits,
            harness.Connections,
            harness.Alerts,
            harness.Clock,
            false,
            schemas: schemas
        );

    [Fact]
    public void AStampLaysThePinBesideThePayloadAndLeavesAnUnpinnedProposalAlone()
    {
        var payload = JsonSerializer.SerializeToElement(new { title = "a post" });

        var stamped = ProposalPin.Stamp(payload, "1.2.0", Old);

        Assert.Equal("a post", stamped.GetProperty("title").GetString());
        Assert.Equal(new ProposalPin("1.2.0", Old), ProposalPin.Read(stamped));
        Assert.Equal(payload.GetRawText(), ProposalPin.Stamp(payload, "1.2.0", null).GetRawText());
        Assert.Null(ProposalPin.Read(payload));
    }

    [Fact]
    public async Task AProposalPreparedUnderASchemaThatIsNoLongerDeclaredCannotBeApprovedUntilPreparedAgain()
    {
        var harness = new Harness();
        var proposal = Harness.Content("c1") with { SkillVersion = "1.0.0", SchemaDigest = Old };
        var item = await harness.ProposeOneAsync(proposal);

        var refused = await harness.RefusedAsync(() =>
            WithSchemas(harness, new Schemas(("CONTENT", Current)))
                .ApproveAsync(
                    harness.Caller,
                    item.ItemId,
                    item.VersionNo,
                    null,
                    CancellationToken.None
                )
        );
        var stillHeld = (
            await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        ).Single();

        Assert.Equal(AgentOperationCodes.PinChanged, refused.Code);
        Assert.Equal(item.VersionNo, stillHeld.VersionNo); // the pending proposal and its pin are untouched
        var approved = await WithSchemas(
                harness,
                new Schemas(("CONTENT", Old), ("CONTENT", Current))
            )
            .ApproveAsync(
                harness.Caller,
                item.ItemId,
                item.VersionNo,
                null,
                CancellationToken.None
            );
        Assert.NotNull(approved);
    }

    [Fact]
    public async Task UnknownIsNeverReadAsAChange()
    {
        var harness = new Harness();
        var pinned = await harness.ProposeOneAsync(
            Harness.Content("c1") with
            {
                SkillVersion = "1.0.0",
                SchemaDigest = Old,
            }
        );
        var unpinned = await harness.ProposeOneAsync(Harness.Content("c2"));

        // The professional declares nothing for the kind: nothing is checked. An item with no pin is never checked.
        await WithSchemas(harness, new Schemas())
            .ApproveAsync(
                harness.Caller,
                pinned.ItemId,
                pinned.VersionNo,
                null,
                CancellationToken.None
            );
        await WithSchemas(harness, new Schemas(("CONTENT", Current)))
            .ApproveAsync(
                harness.Caller,
                unpinned.ItemId,
                unpinned.VersionNo,
                null,
                CancellationToken.None
            );
    }
}
