// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 and P6.6 (WC229-R051, WC229-R048; CT-K03, CT-F11)
// Constitutional basis: C-023, C-049, C-059, C-063
// Authored with the implementation; executed in the consolidated verification phase.

using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.PlatformNotices;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229EscalationTests
{
    private sealed class RecordingSink : IOperationAlertSink
    {
        public List<(
            string Signal,
            string Severity,
            string Period,
            string Meaning
        )> Raised { get; } = [];

        public Task RaiseAsync(
            Guid tenantId,
            Guid relationshipId,
            string signal,
            string severity,
            string period,
            string meaning,
            CancellationToken ct,
            string destinationSurface = "ALERTS",
            string? destinationSubjectId = null
        )
        {
            Raised.Add((signal, severity, period, meaning));
            return Task.CompletedTask;
        }
    }

    [Fact]
    public void OnlyTheDocumentedControlWordInvokesTheEscalationControl()
    {
        Assert.Equal(PlanCommandKind.Escalate, WhatsAppPlanCommands.Parse("ESCALATE")!.Kind);
        // Anything else is ordinary conversation for the professional to read; the platform does not interpret it.
        Assert.Null(WhatsAppPlanCommands.Parse("escalate this"));
    }

    [Fact]
    public async Task ARequestRaisesOneFloorClassAlertPerDayAndNothingElse()
    {
        var sink = new RecordingSink();
        var service = new OwnerEscalationService(
            sink,
            new FixedClock(new DateTimeOffset(2026, 12, 28, 9, 0, 0, TimeSpan.Zero))
        );

        var receipt = await service.RequestAsync(Guid.NewGuid(), Guid.NewGuid(), default);

        Assert.True(receipt.Raised);
        var raised = Assert.Single(sink.Raised);
        Assert.Equal(AlertSignals.EscalationRequested, raised.Signal);
        Assert.Equal("2026-12-28", raised.Period);
        Assert.Equal(
            AlertClasses.Floor,
            AlertPolicy.DeclaredSignals[AlertSignals.EscalationRequested].Class
        );
    }

    [Fact]
    public void NoEscalationTextPromisesAPersonOrLiftsALimit()
    {
        foreach (var language in new[] { "en", "hi", "mr" })
        {
            var text = PlanText.Escalated(language);
            Assert.DoesNotContain("will contact", text, StringComparison.OrdinalIgnoreCase);
            Assert.Contains("EMERGENCY STOP", text);
        }
        var body = AlertPolicy.DeclaredSignals.ContainsKey(AlertSignals.EscalationRequested);
        Assert.True(body);
    }

    [Fact]
    public void TheHireEndedNoticeMakesNoRetentionExportOrRefundPromise()
    {
        var notice = PlatformNoticeCatalogue.Find(PlatformNoticeKinds.HireEnded)!;
        foreach (var word in new[] { "90", "days", "export", "refund", "retain" })
            Assert.DoesNotContain(word, notice.Text, StringComparison.OrdinalIgnoreCase);
    }

    [Fact]
    public async Task TheRouteIsNotFoundUnlessEnabledAndForAnyoneButAParticipantAndRaisesOtherwise()
    {
        var relationship = Guid.NewGuid();
        var tenant = Guid.NewGuid();
        var access = new Mock<IInboxOwnerAccess>();
        access
            .SetupSequence(item =>
                item.IsActiveParticipantAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(false)
            .ReturnsAsync(true);
        OwnerEscalationController Build(IOwnerEscalation? escalation)
        {
            var context = new DefaultHttpContext();
            context.Items[CustomerMembershipMiddleware.MembershipItem] =
                new CustomerWorkspaceMembership(Guid.NewGuid(), tenant, Guid.NewGuid(), ["OWNER"]);
            return new OwnerEscalationController(access.Object, escalation)
            {
                ControllerContext = new ControllerContext { HttpContext = context },
            };
        }

        Assert.IsType<NotFoundObjectResult>(await Build(null).RequestAsync(relationship, default));
        var sink = new RecordingSink();
        var service = new OwnerEscalationService(sink, TimeProvider.System);
        Assert.IsType<NotFoundObjectResult>(
            await Build(service).RequestAsync(relationship, default)
        );
        Assert.Empty(sink.Raised);
        Assert.IsType<OkObjectResult>(await Build(service).RequestAsync(relationship, default));
        Assert.Single(sink.Raised);
    }

    private sealed class FixedClock(DateTimeOffset now) : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => now;
    }
}
