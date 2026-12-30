// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C6-03
// Constitutional basis: C-001, C-009, C-023, C-059, C-063, ADR-051

using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Workbench;

public sealed class WorkbenchWhatsAppResponderTests
{
    private static WorkbenchWhatsAppResponder Responder(WorkbenchHarness harness, bool enabled) =>
        new(
            Options.Create(
                new WorkbenchOptions
                {
                    Enabled = enabled,
                    HandoffBaseUrl = "https://app.example.test",
                }
            ),
            harness.Projection,
            harness.Handoffs,
            NullLogger<WorkbenchWhatsAppResponder>.Instance
        );

    [Fact]
    public async Task RenderProgress_WhenTheWorkbenchIsOff_LeavesTheLegacyAnswerInPlace()
    {
        var harness = await WorkbenchHarness.CreateAsync();

        var text = await Responder(harness, false)
            .RenderProgressAsync(
                harness.TenantId,
                harness.RelationshipId,
                harness.ParticipantId,
                harness.Role,
                Guid.NewGuid().ToString("D"),
                CancellationToken.None
            );

        Assert.Null(text);
    }

    [Fact]
    public async Task RenderProgress_ForAMember_ReturnsPlainTextWithAWebHandoffLink()
    {
        var harness = await WorkbenchHarness.CreateAsync();

        var text = await Responder(harness, true)
            .RenderProgressAsync(
                harness.TenantId,
                harness.RelationshipId,
                harness.ParticipantId,
                harness.Role,
                Guid.NewGuid().ToString("D"),
                CancellationToken.None
            );

        Assert.False(string.IsNullOrWhiteSpace(text));
        Assert.DoesNotContain("<", text);
    }

    // covers M03-A11-01: the WhatsApp and web views of one relationship carry the same blocks at the same versions
    [Fact]
    public async Task TheWhatsAppAndWebViewsCarryTheSameBlocksAtTheSameVersions()
    {
        var harness = await WorkbenchHarness.CreateAsync();
        var context = await harness.Projection.NarrowAsync(
            harness.Context(),
            CancellationToken.None
        );

        var web = await harness.Projection.BuildAsync(
            context,
            ChannelCapabilities.Default,
            CancellationToken.None
        );
        var whatsApp = await harness.Projection.BuildAsync(
            context,
            ChannelCapabilities.Default with
            {
                Channel = "WHATSAPP",
            },
            CancellationToken.None
        );

        var shared = web
            .Blocks.Join(whatsApp.Blocks, left => left.Id, right => right.Id, (l, r) => (l, r))
            .ToList();
        Assert.NotEmpty(shared);
        Assert.All(shared, pair => Assert.Equal(pair.l.Version, pair.r.Version));
    }

    [Fact]
    public async Task RenderProgress_ForARelationshipThatDoesNotExist_ReturnsNullInsteadOfThrowing()
    {
        var harness = await WorkbenchHarness.CreateAsync();

        var text = await Responder(harness, true)
            .RenderProgressAsync(
                harness.TenantId,
                Guid.NewGuid(),
                harness.ParticipantId,
                harness.Role,
                Guid.NewGuid().ToString("D"),
                CancellationToken.None
            );

        Assert.Null(text);
    }

    private static async Task<WorkbenchHandoffRedemption?> RedeemAsync(
        string text,
        WorkbenchHandoffService handoffs,
        Guid tenantId,
        Guid relationshipId,
        Guid participantId
    )
    {
        var match = System.Text.RegularExpressions.Regex.Match(text, @"handoff=([^\s&]+)");
        Assert.True(match.Success);
        return await handoffs.TryConsumeAsync(
            Uri.UnescapeDataString(match.Groups[1].Value),
            tenantId,
            relationshipId,
            participantId,
            CancellationToken.None
        );
    }

    // covers M06-A07-02: without a plan the fallback link stays generic
    [Fact]
    public async Task RenderProgress_WithoutACurrentPlan_IssuesAHandoffWithNoContextRef()
    {
        var harness = await WorkbenchHarness.CreateAsync();

        var text = await Responder(harness, true)
            .RenderProgressAsync(
                harness.TenantId,
                harness.RelationshipId,
                harness.ParticipantId,
                harness.Role,
                Guid.NewGuid().ToString("D"),
                CancellationToken.None
            );

        var redemption = await RedeemAsync(
            text!,
            harness.Handoffs,
            harness.TenantId,
            harness.RelationshipId,
            harness.ParticipantId
        );
        Assert.NotNull(redemption);
        Assert.Null(redemption.ContextRef);
    }

    // covers M06-A07-02: with a current plan the fallback link opens the plan
    [Fact]
    public async Task RenderProgress_WithACurrentPlan_IssuesAHandoffThatOpensThePlan()
    {
        var fixture = await WorkbenchProjectionFixture.CreateAsync();
        fixture.SetWorkspace(
            """{"induction":"READY","plan":"AGREED","operations":"ACTIVE"}""",
            new Dictionary<string, string>
            {
                ["plan-1"] =
                    """{"planVersion":"plan-1","state":"READY_FOR_REVIEW","milestones":[],"calendarCommitments":[]}""",
            },
            "plan-1"
        );
        var store = new InMemoryWorkbenchHandoffStore();
        var options = Options.Create(
            new WorkbenchOptions { Enabled = true, HandoffBaseUrl = "https://app.example.test" }
        );
        var handoffs = new WorkbenchHandoffService(store, options, TimeProvider.System);
        var responder = new WorkbenchWhatsAppResponder(
            options,
            fixture.Service,
            handoffs,
            NullLogger<WorkbenchWhatsAppResponder>.Instance
        );

        var text = await responder.RenderProgressAsync(
            fixture.TenantId,
            fixture.RelationshipId,
            fixture.ParticipantId,
            fixture.Role,
            Guid.NewGuid().ToString("D"),
            CancellationToken.None
        );

        var redemption = await RedeemAsync(
            text!,
            handoffs,
            fixture.TenantId,
            fixture.RelationshipId,
            fixture.ParticipantId
        );
        Assert.Equal("plan", redemption!.ContextRef);
    }
}
