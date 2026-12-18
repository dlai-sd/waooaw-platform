// Implements: work-contracts/WC-220-ai-native-trial.md WC220-R067 (the owner's own Google connection through the provider-connections flow)
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using FluentAssertions;
using Microsoft.Extensions.Configuration;
using Moq;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Google;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class GoogleProviderConnectionsTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Actor = Guid.NewGuid();
    private static readonly DateTimeOffset Now = new(2026, 12, 18, 9, 0, 0, TimeSpan.Zero);

    private sealed class Clock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class Resolver(bool known) : IProviderCredentialResolver
    {
        public Task<ResolvedProviderCredential?> ResolveAsync(string providerName, CancellationToken ct) =>
            Task.FromResult<ResolvedProviderCredential?>(
                known && providerName == "google" ? new("google", "provider-google-ref", "v1", "bearer") : null
            );
    }

    private static GoogleOptions Options(bool custody = true, string? redirect = "https://demo.example/api/provider-connections/google/callback") =>
        GoogleOptions.From(
            new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        [GoogleOptions.CustodyKey] = custody ? "true" : "false",
                        [GoogleOptions.RedirectKey] = redirect,
                    }
                )
                .Build()
        );

    private static GoogleConnectionRecord Record(DateTimeOffset? expires = null, string status = CustomerConnectionStatuses.Connected) =>
        new(Guid.NewGuid(), Tenant, "acct-1", "Acme", ["BUSINESS_PROFILE"], status, "secret", "v1", Now.AddDays(-1), null, expires, null, [], Actor);

    private sealed record Wired(GoogleProviderConnections Service, Mock<IGoogleConnectionService> Google, InMemoryGoogleConnectionStore Store);

    private static Wired Wire(GoogleOptions? options = null, bool credentials = true)
    {
        var google = new Mock<IGoogleConnectionService>(MockBehavior.Strict);
        var store = new InMemoryGoogleConnectionStore();
        return new(new GoogleProviderConnections(google.Object, store, options ?? Options(), new Resolver(credentials), new Clock()), google, store);
    }

    [Theory]
    [InlineData(true, true, true, true)]
    [InlineData(false, true, true, false)]
    [InlineData(true, false, true, false)]
    [InlineData(true, true, false, false)]
    public async Task GoogleIsOfferedOnlyWhenTheCustodyDecisionTheRedirectAndTheAppCredentialsAreAllInPlace(
        bool custody, bool redirect, bool credentials, bool offered)
    {
        var wired = Wire(Options(custody, redirect ? "https://demo.example/cb" : null), credentials);

        var view = await wired.Service.PlatformAsync(default);

        view.Platform.Should().Be("google");
        view.Offered.Should().Be(offered);
        view.Configured.Should().Be(redirect && credentials);
        view.Capabilities.Should().BeEquivalentTo(["connect", "read"]);
    }

    [Fact]
    public async Task OnlyTheBusinessProfileGroupIsStartedAndNothingStartsWhileGoogleIsNotOffered()
    {
        var wired = Wire();
        var start = new ProviderConnectionStart("https://accounts.google.com/x", Now.AddMinutes(10));
        wired.Google.Setup(g => g.StartAsync(Tenant, Actor, "BUSINESS_PROFILE", default)).ReturnsAsync(start);

        (await wired.Service.StartAsync(Tenant, Actor, null, default)).Should().Be(start);
        (await wired.Service.StartAsync(Tenant, Actor, " BUSINESS_PROFILE ", default)).Should().Be(start);
        foreach (var other in new[] { "SEARCH_CONSOLE", "ANALYTICS", "business_profile", "x" })
            (await Assert.ThrowsAsync<ProviderConnectionException>(() => wired.Service.StartAsync(Tenant, Actor, other, default)))
                .Status.Should().Be(400);

        var closed = Wire(Options(custody: false));
        (await Assert.ThrowsAsync<ProviderConnectionException>(() => closed.Service.StartAsync(Tenant, Actor, null, default)))
            .Code.Should().Be("CONNECTION_NOT_OFFERED");
        closed.Google.VerifyNoOtherCalls();
    }

    [Theory]
    [InlineData(null, CustomerConnectionStatuses.Connected)]
    [InlineData(30, CustomerConnectionStatuses.Connected)]
    [InlineData(3, CustomerConnectionStatuses.Expiring)]
    [InlineData(-1, CustomerConnectionStatuses.NeedsRepair)]
    public void TheSummaryUsesTheSameStatusWordsAsTheOtherPlatforms(int? daysToEnd, string expected)
    {
        var summary = GoogleProviderConnections.Summarise(Record(daysToEnd is null ? null : Now.AddDays(daysToEnd.Value)), Now);

        summary.Provider.Should().Be("google");
        summary.Status.Should().Be(expected);
        summary.Scopes.Should().BeEquivalentTo(["BUSINESS_PROFILE"]);
    }

    [Fact]
    public async Task ARepairStateIsKeptAndATokenOrVaultNameNeverAppearsInTheSummary()
    {
        var wired = Wire();
        await wired.Store.SaveAsync(Record(status: CustomerConnectionStatuses.NeedsRepair), default);

        var summary = (await wired.Service.SummaryAsync(Tenant, default))!;

        summary.Status.Should().Be("NEEDS_REPAIR");
        System.Text.Json.JsonSerializer.Serialize(summary).Should().NotContain("secret").And.NotContain("refresh");
        (await wired.Service.SummaryAsync(Guid.NewGuid(), default)).Should().BeNull();
    }

    [Fact]
    public async Task ARevokeNamesTheTenantsOwnConnectionOrIsNotFoundAndATestChecksTheGrantThenShowsTheSummary()
    {
        var wired = Wire();
        var record = Record();
        await wired.Store.SaveAsync(record, default);
        wired.Google.Setup(g => g.RevokeAsync(Tenant, Actor, default)).Returns(Task.CompletedTask);
        wired.Google.Setup(g => g.VerifyAsync(Tenant, default)).ReturnsAsync(GoogleCheckOutcome.Healthy);

        (await Assert.ThrowsAsync<ProviderConnectionException>(() => wired.Service.RevokeAsync(Tenant, Actor, Guid.NewGuid(), default)))
            .Status.Should().Be(404);
        (await Assert.ThrowsAsync<ProviderConnectionException>(() => wired.Service.RevokeAsync(Guid.NewGuid(), Actor, record.ConnectionId, default)))
            .Status.Should().Be(404);
        wired.Google.Verify(g => g.RevokeAsync(It.IsAny<Guid>(), It.IsAny<Guid>(), default), Times.Never);

        (await wired.Service.TestAsync(Tenant, Actor, record.ConnectionId, default)).Id.Should().Be(record.ConnectionId);
        await wired.Service.RevokeAsync(Tenant, Actor, record.ConnectionId, default);
        wired.Google.Verify(g => g.RevokeAsync(Tenant, Actor, default), Times.Once);

        wired.Google.Setup(g => g.VerifyAsync(Tenant, default)).ReturnsAsync(GoogleCheckOutcome.Unavailable);
        (await Assert.ThrowsAsync<ProviderConnectionException>(() => wired.Service.TestAsync(Tenant, Actor, record.ConnectionId, default)))
            .Status.Should().Be(503);
    }

    [Fact]
    public async Task ACompletedConnectionIsShownInTheSharedShape()
    {
        var wired = Wire();
        var record = Record();
        wired.Google
            .Setup(g => g.CompleteAsync(Tenant, Actor, It.IsAny<ProviderConnectionCallbackRequest>(), default))
            .Callback(() => wired.Store.SaveAsync(record, default).GetAwaiter().GetResult())
            .ReturnsAsync(new GoogleConnectionFacts(record.ConnectionId, "GOOGLE", "CONNECTED", "OK", "acct-1", "Acme", ["BUSINESS_PROFILE"], new Dictionary<string, string>(), "QUOTA_0", [], null, null));

        var summary = await wired.Service.CompleteAsync(Tenant, Actor, new ProviderConnectionCallbackRequest("c", "s"), default);

        summary.Id.Should().Be(record.ConnectionId);
        summary.Provider.Should().Be("google");
    }
}
