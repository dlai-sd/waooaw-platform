// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R013, WC186-R014, WC186-R015
// constitutional_basis: C-007, C-023, C-059, C-063, C-088
using System.Security.Claims;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Operations;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class FounderScreensTests
{
    private const string ResolvableId = "7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11";
    private static readonly Guid TenantOne = Guid.NewGuid();
    private static readonly Guid TenantTwo = Guid.NewGuid();
    private static readonly DateTimeOffset Now = new(2026, 11, 30, 9, 0, 0, TimeSpan.Zero);

    private sealed record Harness(
        FounderController Controller,
        RecordingPricingGateway Gateway,
        FounderAlertService Alerts,
        InMemoryEmploymentRelationshipFactory Factory
    );

    private static Harness Create(
        string[] roles,
        bool stepUp,
        string? body = null,
        bool authenticated = true,
        InMemoryEmploymentRelationshipFactory? factory = null,
        RecordingPricingGateway? gateway = null
    )
    {
        gateway ??= new RecordingPricingGateway();
        factory ??= new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var clock = new FixedClock(Now);
        var founder = new FounderService(
            gateway,
            new PricingAdminWriteLimiter(Options.Create(new PricingAdminOptions()), clock),
            NullLogger<FounderService>.Instance
        );
        var alerts = new FounderAlertService(
            founder,
            factory,
            clock,
            NullLogger<FounderAlertService>.Instance
        );
        var claims = new List<Claim> { new("participant_id", "founder-subject-1") };
        claims.AddRange(roles.Select(role => new Claim("participant_role", role)));
        if (stepUp)
        {
            claims.Add(new Claim("amr", "mfa"));
            claims.Add(new Claim("acr", "2"));
            claims.Add(
                new Claim(
                    "auth_time",
                    (DateTimeOffset.UtcNow - TimeSpan.FromMinutes(1)).ToUnixTimeSeconds().ToString()
                )
            );
        }
        var http = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                authenticated ? new ClaimsIdentity(claims, "Test") : new ClaimsIdentity()
            ),
            TraceIdentifier = Guid.NewGuid().ToString(),
        };
        http.Items[TenantIsolationMiddleware.TenantIdItemKey] = Guid.NewGuid().ToString();
        http.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString();
        http.Request.Headers["X-Correlation-ID"] = Guid.NewGuid().ToString();
        http.Request.Body = new MemoryStream(Encoding.UTF8.GetBytes(body ?? "{}"));
        return new Harness(
            new FounderController(founder, alerts)
            {
                ControllerContext = new ControllerContext { HttpContext = http },
            },
            gateway,
            alerts,
            factory
        );
    }

    private static string Gate(bool enabled) =>
        $$"""{"schemaVersion":"1.0","enabled":{{(enabled ? "true" : "false")}},"reason":"Founder written decision"}""";

    private static string Resolve() =>
        $$"""{"schemaVersion":"1.0","evidenceId":"{{Guid.NewGuid()}}"}""";

    private static JsonElement Json(string text) => JsonDocument.Parse(text).RootElement.Clone();

    private static Task<IActionResult> Call(FounderController controller, string name)
    {
        var action = typeof(FounderController)
            .GetMethods()
            .Single(method =>
                method.Name.Equals(name + "Async", StringComparison.OrdinalIgnoreCase)
            );
        var arguments = action
            .GetParameters()
            .Select(parameter =>
                parameter.ParameterType == typeof(CancellationToken)
                    ? (object)CancellationToken.None
                    : ResolvableId
            )
            .ToArray();
        return (Task<IActionResult>)action.Invoke(controller, arguments)!;
    }

    public static IEnumerable<object[]> EveryRoute() =>
        new[]
        {
            "ListSales",
            "GetSale",
            "MoneyOverview",
            "TaxDocuments",
            "Discrepancies",
            "SetMoneyGate",
            "ResolveDiscrepancy",
            "PackageHireImpact",
            "Alerts",
        }.Select(name => new object[] { name });

    private static string CodeOf(IActionResult result) =>
        Json(Assert.IsType<ContentResult>(result).Content!).GetProperty("code").GetString()!;

    [Theory]
    [MemberData(nameof(EveryRoute))]
    public async Task A_customer_and_a_pricing_administrator_without_the_founder_role_are_refused_every_money_action(
        string route
    )
    {
        foreach (
            var harness in new[] { Array.Empty<string>(), ["EMPLOYER"], ["pricing_admin"] }.Select(
                roles =>
                    Create(roles, true, route == "ResolveDiscrepancy" ? Resolve() : Gate(false))
            )
        )
        {
            var refused = Assert.IsType<ContentResult>(await Call(harness.Controller, route));

            Assert.Equal(403, refused.StatusCode);
            Assert.Equal("FOUNDER_FORBIDDEN", CodeOf(refused));
            Assert.Empty(harness.Gateway.Requests);
        }
    }

    [Theory]
    [MemberData(nameof(EveryRoute))]
    public async Task An_anonymous_caller_is_refused_every_route(string route)
    {
        var harness = Create([], false, Gate(false), authenticated: false);

        Assert.Equal(
            401,
            Assert.IsType<ContentResult>(await Call(harness.Controller, route)).StatusCode
        );
        Assert.Empty(harness.Gateway.Requests);
    }

    [Fact]
    public async Task A_founder_without_a_fresh_sign_in_is_refused_turning_money_on_and_resolving_but_may_turn_it_off()
    {
        var on = Create(["founder"], false, Gate(true));
        var resolve = Create(["founder"], false, Resolve());
        var off = Create(["founder"], false, Gate(false));

        var onResult = Assert.IsType<ContentResult>(await Call(on.Controller, "SetMoneyGate"));
        var resolveResult = Assert.IsType<ContentResult>(
            await Call(resolve.Controller, "ResolveDiscrepancy")
        );
        var offResult = Assert.IsType<ContentResult>(await Call(off.Controller, "SetMoneyGate"));

        Assert.Equal(403, onResult.StatusCode);
        Assert.Equal("FOUNDER_STEP_UP_REQUIRED", CodeOf(onResult));
        Assert.Equal("FOUNDER_STEP_UP_REQUIRED", CodeOf(resolveResult));
        Assert.Empty(on.Gateway.Requests);
        Assert.Empty(resolve.Gateway.Requests);
        Assert.Equal(200, offResult.StatusCode);
        var sent = Assert.Single(off.Gateway.Requests);
        Assert.False(sent.StepUp);
        Assert.Equal("FOUNDER", sent.EffectiveRole);
        Assert.Equal("wbeSetMoneyGate", sent.WbeOperation);
    }

    [Fact]
    public async Task A_founder_with_a_fresh_sign_in_reaches_the_billing_owner_with_the_step_up_and_a_refusal_there_is_told_plainly()
    {
        var harness = Create(["founder"], true, Gate(true));
        harness.Gateway.Respond = _ => new PricingGatewayResponse(
            409,
            Json("""{"code":"MONEY_GATE_NOT_PRODUCTION","status":409}"""),
            null
        );

        var refused = Assert.IsType<ContentResult>(await Call(harness.Controller, "SetMoneyGate"));

        var sent = Assert.Single(harness.Gateway.Requests);
        Assert.True(sent.StepUp);
        Assert.Equal("/internal/v1/money/gate", sent.RouteTemplate);
        Assert.NotNull(sent.IdempotencyKey);
        Assert.Equal(409, refused.StatusCode);
        Assert.Equal("MONEY_GATE_NOT_PRODUCTION", CodeOf(refused));
        Assert.Contains("Production", Json(refused.Content!).GetProperty("detail").GetString());
    }

    [Fact]
    public async Task A_write_the_billing_owner_does_not_publish_a_code_for_becomes_unavailable_never_a_guess()
    {
        var harness = Create(["founder"], true, Resolve());
        harness.Gateway.Respond = _ => new PricingGatewayResponse(
            500,
            Json("""{"code":"SOMETHING_ELSE"}"""),
            null
        );

        var failed = Assert.IsType<ContentResult>(
            await Call(harness.Controller, "ResolveDiscrepancy")
        );

        Assert.Equal(503, failed.StatusCode);
        Assert.Equal("FOUNDER_UNAVAILABLE", CodeOf(failed));
        Assert.Equal(
            "/internal/v1/money/discrepancies/7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11/resolve",
            Assert.Single(harness.Gateway.Requests).Path
        );
    }

    [Fact]
    public async Task The_sales_list_passes_the_billing_facts_through_for_every_customer_and_asks_only_for_hires()
    {
        var harness = Create(["founder"], false);
        harness.Gateway.Respond = _ => new PricingGatewayResponse(
            200,
            Json(
                $$"""
                {"schemaVersion":"1.0","hires":[
                  {"tenantId":"{{TenantOne}}","relationshipId":"{{Guid.NewGuid()}}","customer":{"name":"Acme Legal"},"feePaidPaise":59900,"paymentState":"PAID"},
                  {"tenantId":"{{TenantTwo}}","relationshipId":"{{Guid.NewGuid()}}","customer":{"name":null},"feePaidPaise":0,"paymentState":"NO_CHARGE"}]}
                """
            ),
            null
        );

        var result = Assert.IsType<ContentResult>(await Call(harness.Controller, "ListSales"));

        var hires = Json(result.Content!).GetProperty("hires").EnumerateArray().ToArray();
        Assert.Equal(2, hires.Length);
        Assert.Equal(
            "Acme Legal",
            hires[0].GetProperty("customer").GetProperty("name").GetString()
        );
        Assert.Equal("NO_CHARGE", hires[1].GetProperty("paymentState").GetString());
        var sent = Assert.Single(harness.Gateway.Requests);
        Assert.Equal("wbeFounderListHires", sent.WbeOperation);
        Assert.Equal("FOUNDER", sent.EffectiveRole);
    }

    private static PricingGatewayResponse Feed(params (string Kind, string Key)[] events) =>
        new(
            200,
            Json(
                JsonSerializer.Serialize(
                    new
                    {
                        schemaVersion = "1.0",
                        events = events.Select(item => new
                        {
                            kind = item.Kind,
                            eventKey = item.Key,
                            occurredAt = "2026-11-30T08:00:00Z",
                            summary = $"Summary of {item.Key}",
                            actionPath = "/admin/money",
                        }),
                    }
                )
            ),
            null
        );

    [Fact]
    public async Task Each_money_event_raises_one_alert_once_and_a_second_look_raises_nothing_new()
    {
        var harness = Create(["founder"], false);
        harness.Gateway.Respond = _ =>
            Feed(
                ("PAYMENT_FAILED", "PAYMENT_FAILED:evt_1"),
                ("RENEWAL_IN_GRACE", "RENEWAL_IN_GRACE:rel_1:2026-11-01"),
                ("REFUND_REQUESTED", "REFUND_REQUESTED:adj_1"),
                ("DISCREPANCY_OPEN", "DISCREPANCY_OPEN:dis_1")
            );
        var actor = new PricingAdminActor("founder-subject-1", Guid.NewGuid(), false, true, false);

        var first = await harness.Alerts.EvaluateAsync(actor, default);
        var second = await harness.Alerts.EvaluateAsync(actor, default);
        var concurrent = await Task.WhenAll(
            harness.Alerts.EvaluateAsync(actor, default),
            harness.Alerts.EvaluateAsync(actor, default)
        );

        Assert.Equal(4, first.Count);
        Assert.All(first, alert => Assert.True(alert.NewlyRaised));
        Assert.All(second, alert => Assert.False(alert.NewlyRaised));
        Assert.All(
            concurrent.SelectMany(alerts => alerts),
            alert => Assert.False(alert.NewlyRaised)
        );
        await using var db = harness.Factory.CreateDbContext();
        var rows = await db.AlertDeliveries.ToListAsync();
        Assert.Equal(4, rows.Count);
        Assert.All(
            rows,
            row => Assert.Equal(("operator_page", "EMITTED"), (row.Channel, row.Outcome))
        );
        Assert.Equal(4, rows.Select(row => row.Signal).Distinct().Count());
        Assert.All(rows, row => Assert.Matches("^FOUNDER_[A-Z_]+_[0-9A-F]{16}$", row.Signal));
        Assert.Equal("/admin/money", first[0].ActionPath);
    }

    [Fact]
    public async Task A_later_event_is_a_new_alert_and_an_acknowledged_one_is_not_raised_again()
    {
        var harness = Create(["founder"], false);
        var feed = new List<(string, string)> { ("PAYMENT_FAILED", "PAYMENT_FAILED:evt_1") };
        harness.Gateway.Respond = _ => Feed(feed.ToArray());
        var actor = new PricingAdminActor("founder-subject-1", Guid.NewGuid(), false, true, false);
        var first = Assert.Single(await harness.Alerts.EvaluateAsync(actor, default));
        var pages = new OperatorPageService(harness.Factory, new FixedClock(Now));
        await pages.AcknowledgeAsync(first.Code, "founder-subject-1", default);
        feed.Add(("REFUND_REQUESTED", "REFUND_REQUESTED:adj_2"));

        var again = await harness.Alerts.EvaluateAsync(actor, default);

        Assert.Equal(2, again.Count);
        var old = again.Single(alert => alert.Code == first.Code);
        Assert.True(old.Acknowledged);
        Assert.False(old.NewlyRaised);
        Assert.True(again.Single(alert => alert.Kind == "REFUND_REQUESTED").NewlyRaised);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Equal(2, await db.AlertDeliveries.CountAsync(row => row.Outcome == "EMITTED"));
    }

    [Fact]
    public async Task A_pricing_version_waiting_for_the_Founder_is_alerted_on_submit_and_cleared_when_it_leaves_the_feed()
    {
        var harness = Create(["founder"], false);
        var waiting = new List<(string, string)>
        {
            ("PRICING_AWAITING_AUTHORIZATION", "PRICING_AWAITING_AUTHORIZATION:ver_1"),
            ("PAYMENT_FAILED", "PAYMENT_FAILED:evt_1"),
        };
        harness.Gateway.Respond = _ => Feed(waiting.ToArray());
        var actor = new PricingAdminActor("founder-subject-1", Guid.NewGuid(), false, true, false);

        var submitted = await harness.Alerts.EvaluateAsync(actor, default);
        var pricing = submitted.Single(alert => alert.Kind == "PRICING_AWAITING_AUTHORIZATION");
        Assert.True(pricing.NewlyRaised);
        Assert.False(pricing.Acknowledged);

        waiting.RemoveAt(0);
        var authorized = await harness.Alerts.EvaluateAsync(actor, default);
        var again = await harness.Alerts.EvaluateAsync(actor, default);

        Assert.Equal("PAYMENT_FAILED", Assert.Single(authorized).Kind);
        Assert.Single(again);
        await using var db = harness.Factory.CreateDbContext();
        var rows = await db.AlertDeliveries.Where(row => row.Signal == pricing.Code).ToListAsync();
        Assert.Equal(["ACKNOWLEDGED", "EMITTED"], rows.Select(row => row.Outcome).Order());
        var payment = await db.AlertDeliveries.Where(row => row.Signal != pricing.Code).ToListAsync();
        Assert.All(payment, row => Assert.Equal("EMITTED", row.Outcome));
    }

    [Fact]
    public async Task Alerts_are_not_read_for_anyone_but_the_founder()
    {
        var harness = Create(["pricing_admin"], true);

        var refused = Assert.IsType<ContentResult>(await Call(harness.Controller, "Alerts"));

        Assert.Equal(403, refused.StatusCode);
        Assert.Empty(harness.Gateway.Requests);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Empty(db.AlertDeliveries);
    }

    [Fact]
    public async Task Closing_a_package_is_shown_with_how_many_hires_keep_their_locked_price()
    {
        var harness = Create(["founder"], false);
        harness.Gateway.Respond = _ => new PricingGatewayResponse(
            200,
            Json(
                """{"schemaVersion":"1.0","hiresKeepingLockedPrice":2,"lockedPricePaise":59900}"""
            ),
            null
        );

        var result = Assert.IsType<ContentResult>(
            await Call(harness.Controller, "PackageHireImpact")
        );

        Assert.Equal(2, Json(result.Content!).GetProperty("hiresKeepingLockedPrice").GetInt32());
        Assert.Equal(
            "/internal/v1/founder/packages/7d5e5d5e-6a16-4d35-9b44-7f3a1f0d1a11/hire-impact",
            Assert.Single(harness.Gateway.Requests).Path
        );
    }
}
