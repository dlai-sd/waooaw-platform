// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md
// Constitutional basis: C-023, C-059 (Implementation Traceability)

using System.Security.Claims;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AcceptanceSynthetic;

public sealed class SyntheticFreshSignInTests
{
    private const string Issuer = "https://identity.invalid/realms/waooaw";
    private static readonly DateTimeOffset Now = new(2026, 12, 5, 6, 0, 0, TimeSpan.Zero);

    private static ClaimsPrincipal User(string subject, DateTimeOffset signedInAt) =>
        new(
            new ClaimsIdentity(
                [
                    new Claim("iss", Issuer),
                    new Claim("sub", subject),
                    new Claim("auth_time", signedInAt.ToUnixTimeSeconds().ToString()),
                ],
                "Test"
            )
        );

    private static SyntheticVerificationCode Codes(bool enabled = true)
    {
        var registry = new FakeSyntheticAcceptanceRegistry();
        registry.Actors.Add((Issuer, "synthetic-sub"));
        return new(registry, Options.Create(new AcceptanceSyntheticOptions { Enabled = enabled }));
    }

    [Fact]
    public async Task ASyntheticCustomerWhoSignedInRecentlyPasses() =>
        Assert.True(
            await SyntheticFreshSignIn.IsAsync(
                User("synthetic-sub", Now.AddMinutes(-2)),
                Codes(),
                Now,
                default
            )
        );

    [Fact]
    public async Task ASyntheticCustomerWhoSignedInLongAgoDoesNot() =>
        Assert.False(
            await SyntheticFreshSignIn.IsAsync(
                User("synthetic-sub", Now.AddMinutes(-6)),
                Codes(),
                Now,
                default
            )
        );

    [Fact]
    public async Task AnyOtherCustomerNeverPasses() =>
        Assert.False(
            await SyntheticFreshSignIn.IsAsync(
                User("someone-else", Now.AddMinutes(-1)),
                Codes(),
                Now,
                default
            )
        );

    [Fact]
    public async Task NothingPassesWhereTheSyntheticFeatureIsOffOrAbsent()
    {
        var recent = User("synthetic-sub", Now.AddMinutes(-1));

        Assert.False(
            await SyntheticFreshSignIn.IsAsync(recent, Codes(enabled: false), Now, default)
        );
        Assert.False(await SyntheticFreshSignIn.IsAsync(recent, null, Now, default));
    }
}
