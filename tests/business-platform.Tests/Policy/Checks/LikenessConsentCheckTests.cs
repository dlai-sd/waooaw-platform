// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R007, WC216-R013 (GI-R026)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class LikenessConsentCheckTests
{
    private const string FaceWithReference =
        """{"likeness":[{"subject":"face","consentRef":"lc-1"}]}""";

    private static Task<CheckOutcome> Run(string content, ILikenessConsentReader reader) =>
        new LikenessConsentCheck(reader).CheckAsync(
            PolicyFixtures.Request(
                channel: "instagram",
                contactId: null,
                kind: "REEL",
                content: content
            ),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    private static FakeLikenessConsentReader Reader(bool live) =>
        new(new Dictionary<string, bool> { ["lc-1"] = live });

    [Fact]
    public async Task ContentThatUsesNoOnesLikenessPasses()
    {
        var outcome = await Run("""{"text":"our studio"}""", Reader(live: true));

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AUseWithoutAConsentReferenceIsBlocked()
    {
        var outcome = await Run("""{"likeness":[{"subject":"voice"}]}""", Reader(live: true));

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("likeness_consent_missing");
    }

    [Fact]
    public async Task ALiveConsentReferenceAllowsTheUse()
    {
        var outcome = await Run(FaceWithReference, Reader(live: true));

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ARevokedOrUnknownConsentReferenceIsBlocked()
    {
        var revoked = await Run(FaceWithReference, Reader(live: false));
        var unknown = await Run(
            """{"likeness":[{"subject":"words","consentRef":"lc-9"}]}""",
            Reader(live: true)
        );

        revoked.Verdict.Should().Be(PolicyVerdict.Block);
        revoked.Findings.Single().Code.Should().Be("likeness_consent_not_live");
        unknown.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task WithNoConsentStoreTheDefaultIsNoUse()
    {
        var withoutReference = await Run(
            """{"likeness":[{"subject":"face"}]}""",
            new UnavailableLikenessConsentReader()
        );
        var withReference = await Run(FaceWithReference, new UnavailableLikenessConsentReader());

        withoutReference.Verdict.Should().Be(PolicyVerdict.Block);
        withReference.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        withReference.Findings.Single().Result.Should().Be("unavailable");
    }

    [Fact]
    public async Task EveryUseNeedsItsOwnLiveConsent()
    {
        var outcome = await Run(
            """{"likeness":[{"subject":"face","consentRef":"lc-1"},{"subject":"voice","consentRef":"lc-2"}]}""",
            new FakeLikenessConsentReader(
                new Dictionary<string, bool> { ["lc-1"] = true, ["lc-2"] = false }
            )
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new LikenessConsentCheck(new UnavailableLikenessConsentReader());

        check.Id.Should().Be("likeness.consent");
        check.Dynamic.Should().BeFalse();
    }
}
