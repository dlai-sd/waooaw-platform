// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Constitutional basis: C-001, C-059, C-063

using System.Net;
using System.Text;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The pass rests on what billing says the reservation holds; anything but a clear, matching, positive hold is no reservation.</summary>
public sealed class Wc223ReservationProofTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Reservation = Guid.NewGuid();

    private sealed class Handler(Func<HttpRequestMessage, HttpResponseMessage> answer)
        : HttpMessageHandler
    {
        public Uri? Seen { get; private set; }

        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        )
        {
            Seen = request.RequestUri;
            return Task.FromResult(answer(request));
        }
    }

    private sealed class Factory(Handler handler) : IHttpClientFactory
    {
        public string? Name { get; private set; }

        public HttpClient CreateClient(string name)
        {
            Name = name;
            return new HttpClient(handler) { BaseAddress = new Uri("http://billing.test") };
        }
    }

    private static HttpResponseMessage Json(
        string body,
        HttpStatusCode status = HttpStatusCode.OK
    ) => new(status) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    private static string Body(
        Guid? tenant = null,
        Guid? relationship = null,
        Guid? reservation = null,
        string held = "true",
        long paise = 300
    ) =>
        $$"""
            {"tenantId":"{{tenant ?? Tenant}}","relationshipId":"{{relationship
                ?? Relationship}}","reservationId":"{{reservation
                ?? Reservation}}","state":"RESERVED","held":{{held}},"heldPaise":{{paise}}}
            """;

    private static async Task<(long? Held, Handler Handler, Factory Factory)> AskAsync(
        Func<HttpRequestMessage, HttpResponseMessage> answer
    )
    {
        var handler = new Handler(answer);
        var factory = new Factory(handler);
        var held = await new HttpTrialReservationProof(factory).HeldPaiseAsync(
            Tenant,
            Relationship,
            Reservation,
            CancellationToken.None
        );
        return (held, handler, factory);
    }

    [Fact]
    public async Task A_held_reservation_answers_its_paise_over_the_billing_client_for_this_tenant_and_relationship()
    {
        var (held, handler, factory) = await AskAsync(_ => Json(Body()));

        Assert.Equal(300, held);
        Assert.Equal("WBE", factory.Name);
        Assert.Equal("/trial/reservation-proof", handler.Seen!.AbsolutePath);
        Assert.Contains($"tenant_id={Tenant:D}", handler.Seen.Query);
        Assert.Contains($"relationship_id={Relationship:D}", handler.Seen.Query);
        Assert.Contains($"reservation_id={Reservation:D}", handler.Seen.Query);
    }

    [Fact]
    public async Task Not_found_forbidden_server_error_and_unreadable_answers_are_no_reservation()
    {
        Assert.Null((await AskAsync(_ => Json("{}", HttpStatusCode.NotFound))).Held);
        Assert.Null((await AskAsync(_ => Json("{}", HttpStatusCode.Forbidden))).Held);
        Assert.Null((await AskAsync(_ => Json("{}", HttpStatusCode.InternalServerError))).Held);
        Assert.Null((await AskAsync(_ => Json("not json"))).Held);
        Assert.Null((await AskAsync(_ => Json("[]"))).Held);
        Assert.Null((await AskAsync(_ => Json("{\"held\":true}"))).Held);
        Assert.Null((await AskAsync(_ => throw new HttpRequestException("down"))).Held);
    }

    [Fact]
    public async Task A_released_or_expired_hold_a_zero_hold_and_a_mismatched_answer_are_no_reservation()
    {
        Assert.Null((await AskAsync(_ => Json(Body(held: "false", paise: 0)))).Held);
        Assert.Null((await AskAsync(_ => Json(Body(paise: 0)))).Held);
        Assert.Null((await AskAsync(_ => Json(Body(held: "\"true\"")))).Held);
        Assert.Null((await AskAsync(_ => Json(Body(tenant: Guid.NewGuid())))).Held);
        Assert.Null((await AskAsync(_ => Json(Body(relationship: Guid.NewGuid())))).Held);
        Assert.Null((await AskAsync(_ => Json(Body(reservation: Guid.NewGuid())))).Held);
    }

    [Fact]
    public void The_pass_registration_uses_the_billing_proof_not_the_unconfigured_one()
    {
        var configuration = new ConfigurationBuilder().Build();
        var services = new ServiceCollection();
        services.AddHttpClient();
        services.AddTrialModelPass(configuration);
        using var provider = services.BuildServiceProvider();

        Assert.IsType<HttpTrialReservationProof>(
            provider.GetRequiredService<ITrialReservationProof>()
        );
    }
}
