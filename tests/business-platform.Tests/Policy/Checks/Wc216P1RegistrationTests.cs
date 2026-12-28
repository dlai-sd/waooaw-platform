// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013, WC216-R015 (GI-R001, GI-R003)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;
using PolicyVerdict = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class Wc216P1RegistrationTests
{
    private static readonly string[] CheckIds =
    [
        "consent.optin",
        "channel.window",
        "quiet_hours",
        "claims.domain",
        "offer.terms",
        "ai.label",
        "likeness.consent",
        "ai.disclosure",
        "voice.conduct",
        "action.optin",
        "review.fair_ask",
        "restrictions.facts",
    ];

    [Fact]
    public void TheTwelveChecksAreRegisteredOnceEvenWhenRegisteredTwice()
    {
        var services = new ServiceCollection();
        services.AddWc216PolicyChecks();
        services.AddWc216PolicyChecks();
        using var provider = services.BuildServiceProvider();

        var checks = provider.GetServices<IPolicyCheck>().ToArray();

        checks.Select(check => check.Id).Should().BeEquivalentTo(CheckIds);
        checks
            .Where(check => check.Dynamic)
            .Select(check => check.Id)
            .Should()
            .BeEquivalentTo(
                "consent.optin",
                "channel.window",
                "quiet_hours",
                "action.optin",
                "restrictions.facts"
            );
    }

    [Fact]
    public async Task EveryReaderDefaultsToUnavailableSoNoCustomerMessageIsAllowed()
    {
        var services = new ServiceCollection();
        services.AddWc216PolicyChecks();
        using var provider = services.BuildServiceProvider();

        var consent = await provider
            .GetRequiredService<IConsentReader>()
            .ReadAsync(PolicyFixtures.Tenant, PolicyFixtures.Relationship, "c", default);
        var thread = await provider
            .GetRequiredService<IContactThreadReader>()
            .ReadAsync(PolicyFixtures.Tenant, PolicyFixtures.Relationship, "c", default);
        var action = await provider
            .GetRequiredService<IActionPermissionReader>()
            .IsGrantedAsync(PolicyFixtures.Tenant, PolicyFixtures.Relationship, "op", default);
        var likeness = await provider
            .GetRequiredService<ILikenessConsentReader>()
            .HasLiveConsentAsync(
                PolicyFixtures.Tenant,
                PolicyFixtures.Relationship,
                "ref",
                default
            );

        consent.Should().BeNull();
        thread.Should().BeNull();
        action.Should().BeNull();
        likeness.Should().BeNull();

        var verdicts = new List<PolicyVerdict>();
        foreach (var check in provider.GetServices<IPolicyCheck>())
            verdicts.Add(
                (
                    await check.CheckAsync(
                        PolicyFixtures.Request(purpose: "marketing", operation: "OP"),
                        PolicyFixtures.RuleSet(),
                        default
                    )
                ).Verdict
            );
        PolicyVerdicts.Strictest(verdicts).Should().NotBe(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ARealReaderRegisteredBeforeTheChecksIsNotReplacedByTheDefault()
    {
        var services = new ServiceCollection();
        services.AddSingleton<IConsentReader>(FakeConsentReader.Of(PolicyFixtures.Entry()));
        services.AddWc216PolicyChecks();
        using var provider = services.BuildServiceProvider();

        var entries = await provider
            .GetRequiredService<IConsentReader>()
            .ReadAsync(PolicyFixtures.Tenant, PolicyFixtures.Relationship, "c", default);

        entries.Should().ContainSingle();
    }

    [Fact]
    public async Task TheOfferCheckUsesTheApprovedOfferStoreWhenOneIsRegistered()
    {
        var store = new InMemoryApprovedOfferStore();
        var services = new ServiceCollection();
        services.AddSingleton<IApprovedOfferStore>(store);
        services.AddWc216PolicyChecks();
        using var provider = services.BuildServiceProvider();
        var offer = provider.GetServices<IPolicyCheck>().Single(check => check.Id == "offer.terms");

        var outcome = await offer.CheckAsync(
            PolicyFixtures.Request(text: "That is ₹15,000."),
            PolicyFixtures.RuleSet(),
            default
        );

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        outcome.Findings.Single().Code.Should().Be("offer_not_approved");
    }
}
