// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Constitutional basis: C-001, C-059, C-063

using System.Net;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The pass rests on what billing says the reservation holds, asked with a signed context and no shared token; anything but a clear, matching, positive hold is no reservation.</summary>
public sealed class Wc223ReservationProofTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Reservation = Guid.NewGuid();

    private sealed class Handler(Func<HttpRequestMessage, HttpResponseMessage> answer)
        : HttpMessageHandler
    {
        public HttpRequestMessage? Seen { get; private set; }
        public string SentBody { get; private set; } = "";

        protected override async Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        )
        {
            Seen = request;
            SentBody = request.Content is null
                ? ""
                : await request.Content.ReadAsStringAsync(cancellationToken);
            return answer(request);
        }
    }

    private sealed record Signed(
        DelegatedRequestContext Context,
        string Route,
        string Operation,
        string Digest
    );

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

    private static async Task<(long? Held, Handler Handler, List<Signed> Signed)> AskAsync(
        Func<HttpRequestMessage, HttpResponseMessage> answer,
        Func<DelegatedRequestContext, string, string, string, string>? sign = null
    )
    {
        var handler = new Handler(answer);
        var signed = new List<Signed>();
        var proof = new SignedTrialReservationProof(
            new HttpClient(handler) { BaseAddress = new Uri("https://billing.test") },
            sign
                ?? (
                    (context, route, operation, digest) =>
                    {
                        signed.Add(new(context, route, operation, digest));
                        return "signed-token";
                    }
                )
        );
        var held = await proof.HeldPaiseAsync(
            Tenant,
            Relationship,
            Reservation,
            CancellationToken.None
        );
        return (held, handler, signed);
    }

    [Fact]
    public async Task A_held_reservation_answers_its_paise_through_a_signed_post_for_this_tenant_and_relationship()
    {
        var (held, handler, signed) = await AskAsync(_ => Json(Body()));

        Assert.Equal(300, held);
        var request = handler.Seen!;
        Assert.Equal(HttpMethod.Post, request.Method);
        Assert.Equal(
            $"/internal/v1/relationships/{Relationship:D}/trial-spend/proof",
            request.RequestUri!.AbsolutePath
        );
        Assert.Equal("Bearer", request.Headers.Authorization!.Scheme);
        Assert.Equal("signed-token", request.Headers.Authorization.Parameter);
        Assert.False(request.Headers.Contains("X-Ops-Token"));

        var one = Assert.Single(signed);
        Assert.Equal(SignedTrialReservationProof.Route, one.Route);
        Assert.Equal("wbeGetTrialSpendProof", one.Operation);
        Assert.Equal(Tenant.ToString("D"), one.Context.TenantId);
        Assert.Equal(Relationship.ToString("D"), one.Context.RelationshipId);
        Assert.Equal(
            request.Headers.GetValues("Idempotency-Key").Single(),
            one.Context.IdempotencyKey
        );
        Assert.Equal(
            request.Headers.GetValues("X-Correlation-ID").Single(),
            one.Context.CorrelationId
        );
    }

    [Fact]
    public async Task The_signature_covers_exactly_the_bytes_that_are_sent()
    {
        var (_, handler, signed) = await AskAsync(_ => Json(Body()));

        Assert.Equal($"{{\"reservationId\":\"{Reservation:D}\"}}", handler.SentBody);
        Assert.Equal(
            Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(handler.SentBody))),
            signed.Single().Digest
        );
    }

    [Fact]
    public async Task Not_found_forbidden_unauthorized_server_error_and_unreadable_answers_are_no_reservation()
    {
        Assert.Null((await AskAsync(_ => Json("{}", HttpStatusCode.NotFound))).Held);
        Assert.Null((await AskAsync(_ => Json("{}", HttpStatusCode.Forbidden))).Held);
        Assert.Null((await AskAsync(_ => Json("{}", HttpStatusCode.Unauthorized))).Held);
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
    public async Task Without_a_live_workload_credential_nothing_is_sent_and_there_is_no_reservation()
    {
        var (held, handler, _) = await AskAsync(
            _ => Json(Body()),
            (_, _, _, _) => throw new WorkloadCredentialsUnavailableException()
        );

        Assert.Null(held);
        Assert.Null(handler.Seen);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("http://ca-demo-billing-engine")]
    public void The_pass_registration_has_no_proof_without_a_workload_identity_and_an_https_billing_address(
        string? address
    )
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["BillingEngine:RelationshipWorkspaceBaseUrl"] = address,
                }
            )
            .Build();
        var services = new ServiceCollection();
        services.AddHttpClient();
        services.AddTrialModelPass(configuration);
        using var provider = services.BuildServiceProvider();

        Assert.IsType<UnconfiguredTrialReservationProof>(
            provider.GetRequiredService<ITrialReservationProof>()
        );
    }
}
