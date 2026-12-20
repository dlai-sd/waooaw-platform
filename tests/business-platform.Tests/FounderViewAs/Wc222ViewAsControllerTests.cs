// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderViewAs;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderViewAs;

public sealed class Wc222ViewAsControllerTests
{
    private static FounderViewAsController Controller(
        Wc222ViewAsRig rig,
        System.Security.Claims.ClaimsPrincipal user,
        string method,
        string? ticket = null
    )
    {
        var context = Wc222ViewAsRig.Request(user, ticket, method, "/api/v1/founder/view-as");
        return new FounderViewAsController(
            rig.Configuration,
            rig.Tickets,
            rig.Resolver,
            rig.Gate,
            rig.Clock
        )
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };
    }

    private static int StatusOf(IActionResult result) =>
        result switch
        {
            ContentResult content => content.StatusCode ?? 200,
            ObjectResult objectResult => objectResult.StatusCode ?? 200,
            StatusCodeResult statusCode => statusCode.StatusCode,
            _ => throw new InvalidOperationException(result.GetType().Name),
        };

    private static JsonElement BodyOf(IActionResult result) =>
        JsonSerializer.SerializeToElement(((ObjectResult)result).Value);

    [Fact]
    public void OnlyTheFounderMayAskAndTheStatusSaysWhetherTheSwitchIsOn()
    {
        var off = new Wc222ViewAsRig(switchOn: false);
        var on = new Wc222ViewAsRig();

        Assert.Equal(
            403,
            StatusOf(Controller(on, Wc222ViewAsRig.Principal("customer-subject-1"), "GET").Status())
        );
        Assert.False(
            BodyOf(Controller(off, Wc222ViewAsRig.Founder(), "GET").Status())
                .GetProperty("switchOn")
                .GetBoolean()
        );
        Assert.True(
            BodyOf(Controller(on, Wc222ViewAsRig.Founder(), "GET").Status())
                .GetProperty("switchOn")
                .GetBoolean()
        );
    }

    [Fact]
    public async Task AStartNeedsTheFounderTheSwitchAndAnActiveRegisteredCustomer()
    {
        var off = new Wc222ViewAsRig(switchOn: false);
        var on = new Wc222ViewAsRig();
        var request = new StartViewAsRequest(Wc222ViewAsRig.Registration);

        var customer = await Controller(on, Wc222ViewAsRig.Principal("customer-subject-1"), "POST")
            .StartAsync(request, default);
        var switchedOff = await Controller(off, Wc222ViewAsRig.Founder(), "POST")
            .StartAsync(request, default);
        var empty = await Controller(on, Wc222ViewAsRig.Founder(), "POST")
            .StartAsync(new StartViewAsRequest(Guid.Empty), default);
        on.Resolver.Membership = null;
        var unknown = await Controller(on, Wc222ViewAsRig.Founder(), "POST")
            .StartAsync(request, default);

        Assert.Equal(403, StatusOf(customer));
        Assert.Equal(403, StatusOf(switchedOff));
        Assert.Equal(400, StatusOf(empty));
        Assert.Equal(404, StatusOf(unknown));
        Assert.Empty(on.Audit.Records);
        Assert.Empty(off.Resolver.Asked);
    }

    [Fact]
    public async Task AStartAnswersATicketForThisFounderThatEndsInFifteenMinutesAndIsAudited()
    {
        var rig = new Wc222ViewAsRig();

        var result = await Controller(rig, Wc222ViewAsRig.Founder(), "POST")
            .StartAsync(new StartViewAsRequest(Wc222ViewAsRig.Registration), default);

        Assert.Equal(200, StatusOf(result));
        var body = BodyOf(result);
        var ticket = rig.Tickets.Read(body.GetProperty("ticket").GetString());
        Assert.Equal(Wc222ViewAsRig.FounderSubject, ticket!.FounderSubject);
        Assert.Equal(Wc222ViewAsRig.Registration, ticket.RegistrationId);
        Assert.Equal(Wc222ViewAsRig.Start + FounderViewAsSwitch.Lifetime, ticket.ExpiresAt);
        Assert.Equal(15, body.GetProperty("lifetimeMinutes").GetInt32());
        var record = Assert.Single(rig.Audit.Records);
        Assert.Equal(ViewAsAuditRecord.Started, record.Event);
        Assert.Equal(Wc222ViewAsRig.FounderSubject, record.ActorId);
        Assert.Equal(Wc222ViewAsRig.Registration, record.RegistrationId);
        Assert.Equal(Wc222ViewAsRig.Account, record.AccountId);
        Assert.DoesNotContain(body.GetProperty("ticket").GetString()!, record.ToString());
    }

    [Fact]
    public async Task AStartThatCannotBeAuditedStartsNothing()
    {
        var rig = new Wc222ViewAsRig();
        rig.Audit.Fail = true;

        var result = await Controller(rig, Wc222ViewAsRig.Founder(), "POST")
            .StartAsync(new StartViewAsRequest(Wc222ViewAsRig.Registration), default);

        Assert.Equal(503, StatusOf(result));
    }

    [Fact]
    public async Task ADependencyFailureOnStartIsUnavailableAndNotATicket()
    {
        var rig = new Wc222ViewAsRig();
        rig.Resolver.Throws = new CustomerWorkspaceException(
            CustomerWorkspaceError.DependencyUnavailable
        );

        var result = await Controller(rig, Wc222ViewAsRig.Founder(), "POST")
            .StartAsync(new StartViewAsRequest(Wc222ViewAsRig.Registration), default);

        Assert.Equal(503, StatusOf(result));
        Assert.Empty(rig.Audit.Records);
    }

    [Fact]
    public void AnEndIsAuditedWithTheViewedRegistrationAndStillAnswersWhenTheTicketHasEnded()
    {
        var rig = new Wc222ViewAsRig();
        var ticket = rig.Ticket();

        var ended = StatusOf(Controller(rig, Wc222ViewAsRig.Founder(), "DELETE", ticket).End());
        rig.Clock.Now += FounderViewAsSwitch.Lifetime;
        var late = StatusOf(Controller(rig, Wc222ViewAsRig.Founder(), "DELETE", ticket).End());
        var customer = StatusOf(
            Controller(rig, Wc222ViewAsRig.Principal("customer-subject-1"), "DELETE", ticket).End()
        );

        Assert.Equal(204, ended);
        Assert.Equal(204, late);
        Assert.Equal(403, customer);
        Assert.Equal(2, rig.Audit.Records.Count);
        Assert.All(
            rig.Audit.Records,
            record => Assert.Equal(ViewAsAuditRecord.Ended, record.Event)
        );
        Assert.Equal(Wc222ViewAsRig.Registration, rig.Audit.Records[0].RegistrationId);
        Assert.Null(rig.Audit.Records[1].RegistrationId);
    }
}
