// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 (WC229-R051; CT-K01, partial)
// Constitutional basis: C-023, C-048, C-049, C-059, C-063

using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The customer's four distinct controls on WhatsApp: STOP (the recipient's opt-out from messages), EMERGENCY STOP (the relationship stop, handled by the journey through the
/// authenticated and constitutionally authorised stop service, and proven in WhatsAppJourneyServiceTests), and pausing, resuming or ending the employment, which are
/// consequential and are only REDIRECTED to the secure portal here. The redirect is not the commands: it is the part of the messaging integration that is partial.
/// </summary>
public sealed class Wc229EssentialControlTests
{
    private static IWhatsAppPlanChannel Channel() =>
        new WhatsAppPlanChannel(
            Options.Create(new WorkbenchOptions { Enabled = true }),
            null!, // the plan operation service is not supplied: a control that needed the plan snapshot would fail here
            new FakePlanEnvironment(),
            NullLogger<WhatsAppPlanChannel>.Instance
        );

    [Theory]
    [InlineData("pause", PlanCommandKind.EmploymentControl)]
    [InlineData("PAUSE THE HIRE", PlanCommandKind.EmploymentControl)]
    [InlineData("resume the hire", PlanCommandKind.EmploymentControl)]
    [InlineData("terminate", PlanCommandKind.EmploymentControl)]
    [InlineData("cancel my hire", PlanCommandKind.EmploymentControl)]
    [InlineData("end the employment", PlanCommandKind.EmploymentControl)]
    [InlineData("status", PlanCommandKind.Show)]
    [InlineData("approve 3 v2", PlanCommandKind.Approve)]
    public void EmploymentControlPhrasesAreExactAndDistinctFromTheOtherCommands(
        string text,
        PlanCommandKind kind
    ) => Assert.Equal(kind, WhatsAppPlanCommands.Parse(text)!.Kind);

    [Theory]
    [InlineData("STOP")]
    [InlineData("EMERGENCY STOP")]
    [InlineData("stop sending me offers")]
    [InlineData("pause it for a few days if that is fine")]
    [InlineData("I want to end the hire next month please")]
    public void TheOptOutTheEmergencyStopAndOrdinarySentencesAreNotEmploymentControl(string text) =>
        Assert.Null(WhatsAppPlanCommands.Parse(text));

    [Fact]
    public async Task TheRedirectAnswersWithoutThePlanSnapshotAndChangesNothing()
    {
        foreach (var text in new[] { "PAUSE", "RESUME", "TERMINATE" })
        {
            var request = new PlanChannelRequest(
                Guid.NewGuid(),
                Guid.NewGuid(),
                Guid.NewGuid(),
                RelationshipParticipantRole.Employer,
                WhatsAppPlanCommands.Parse(text)!,
                "wamid.1",
                false,
                "corr-1"
            );

            var reply = await Channel().HandleAsync(request, default);

            Assert.Equal("SECURE_PORTAL_REQUIRED", reply!.Status);
            Assert.Contains("Nothing was changed", reply.Text);
            Assert.Contains("reply STOP", reply.Text); // and says how the other two controls are done
            Assert.Contains("EMERGENCY STOP", reply.Text);
        }
    }
}
