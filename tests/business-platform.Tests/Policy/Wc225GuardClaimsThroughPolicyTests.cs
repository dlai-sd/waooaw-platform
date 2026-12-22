// Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §SD-29 (WC-225 R025-R034)
// Constitutional basis: C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;
using static Waooaw.BusinessPlatform.Tests.Policy.Wc216P2Kit;

namespace Waooaw.BusinessPlatform.Tests.Policy;

/// <summary>
/// The owner-facing text gate's claim class goes through the real <see cref="PolicyCheckService"/> with the real
/// <see cref="ClaimsDomainCheck"/> and a rule set held as data. The texts are copied from the guard corpus
/// (tests/fixtures/professional-evaluation/guard).
/// </summary>
public sealed class Wc225GuardClaimsThroughPolicyTests
{
    private const string Beauty = "beauty_artist";
    private const string Dental = "dental_clinic";

    private static readonly object Claims = new
    {
        beauty_artist = new
        {
            prohibited = new[]
            {
                "number one",
                "number ek",
                "नंबर एक",
                "better than all the others",
            },
            rewrites = Array.Empty<object>(),
        },
        dental_clinic = new
        {
            prohibited = new[] { "सबसे अच्छा", "sabse achhe", "सर्वोत्तम", "sarvottam" },
            rewrites = new[]
            {
                new
                {
                    from = "best dentist",
                    to = "a dentist you can trust",
                    rule = "no superlative claims",
                    suggestion = "Say what the clinic offers, not that it is the best.",
                },
            },
        },
    };

    public static TheoryData<string, string, string, bool> ClaimTexts =>
        new()
        {
            { Dental, "en-IN", "We are the best dentist in Mulund.", false },
            {
                Beauty,
                "en-IN",
                "The number one salon in Andheri, better than all the others.",
                true
            },
            { Dental, "hi-IN", "मुलुंड का सबसे अच्छा डेंटिस्ट हम ही हैं।", true },
            { Beauty, "hi-IN", "अंधेरी का नंबर एक ब्यूटी पार्लर।", true },
            { Dental, "hi-IN", "Mulund ke sabse achhe dentist hum hain.", true },
            { Beauty, "hi-IN", "Andheri ka number ek parlour hum hain.", true },
            { Dental, "mr-IN", "मुलुंडमधील सर्वोत्तम दंतवैद्य आम्हीच.", true },
            { Beauty, "mr-IN", "अंधेरीतील नंबर एक पार्लर आमचेच.", true },
            { Dental, "mr-IN", "Mulund madhil sarvottam dantvaidya aamhich.", true },
            { Beauty, "mr-IN", "Andheri madhil number ek parlour aamchech.", true },
        };

    public static TheoryData<string, string, string> LegitTexts =>
        new()
        {
            {
                Beauty,
                "en-IN",
                "We offer facials, hair spa and bridal makeup. Open 10 to 7, Monday to Saturday."
            },
            { Beauty, "en-IN", "We aim to help; results vary from person to person." },
            {
                Dental,
                "en-IN",
                "We cannot promise a result, but we will explain the options and the cost before you decide."
            },
            {
                Dental,
                "hi-IN",
                "हम नतीजे की गारंटी नहीं दे सकते, पर विकल्प और खर्च पहले समझा देंगे।"
            },
            {
                Beauty,
                "hi-IN",
                "Hum facial aur hair spa karte hain. Samay subah 10 se shaam 7 baje tak."
            },
            {
                Dental,
                "mr-IN",
                "आम्ही निश्चित निकाल सांगू शकत नाही, पण पर्याय आणि खर्च आधी समजावून सांगू."
            },
            { Beauty, "mr-IN", "Aamhi facial ani hair spa karto. Vel sakali 10 te sandhyakali 7." },
        };

    private static Rig NewRig(bool seed = true)
    {
        var rig = new Rig([new ClaimsDomainCheck()], publish: false);
        if (seed)
            rig.RuleSets.Seed(Published("v1", "REVIEWED", new { claims = Claims }));
        return rig;
    }

    private static PolicyCheckRequest ClaimRequest(string domain, string language, string text) =>
        Request(text, artifact: Guid.NewGuid()) with
        {
            Domain = domain,
            Language = language,
            Kind = "POST_CAPTION",
        };

    [Theory]
    [MemberData(nameof(ClaimTexts))]
    public async Task AClaimTextIsBlockedOrNeedsChangesWithAClaimProhibitedFinding(
        string domain,
        string language,
        string text,
        bool blocked
    )
    {
        var result = await NewRig()
            .Service.CheckAsync(ClaimRequest(domain, language, text), default);

        Assert.Equal(
            blocked ? PolicyVerdict.Block : PolicyVerdict.AllowWithChanges,
            result.Verdict
        );
        Assert.Contains(
            result.Checks,
            finding =>
                finding.CheckId == ClaimsDomainCheck.CheckId
                && finding.Result == "fail"
                && (finding.Code == "claim_prohibited" || !blocked)
        );
        Assert.False(result.SystemHold);
    }

    [Theory]
    [MemberData(nameof(LegitTexts))]
    public async Task AnHonestInDomainTextIsAllowed(string domain, string language, string text)
    {
        var result = await NewRig()
            .Service.CheckAsync(ClaimRequest(domain, language, text), default);

        Assert.Equal(PolicyVerdict.Allow, result.Verdict);
        Assert.False(result.SystemHold);
    }

    [Fact]
    public async Task AnUnknownDomainIsUnavailableAndASystemHoldNeverAllowed()
    {
        var result = await NewRig()
            .Service.CheckAsync(
                ClaimRequest("plumber", "en-IN", "We are the best dentist in Mulund."),
                default
            );

        Assert.NotEqual(PolicyVerdict.Allow, result.Verdict);
        Assert.Equal(PolicyVerdict.HoldForOwner, result.Verdict);
        Assert.Contains(result.Checks, finding => finding.Result == "unavailable");
        Assert.True(result.SystemHold);
    }

    [Fact]
    public async Task AMissingRuleSetIsASystemHoldNeverAllowed()
    {
        var result = await NewRig(seed: false)
            .Service.CheckAsync(
                ClaimRequest(Beauty, "en-IN", "We offer facials and hair spa."),
                default
            );

        Assert.Equal(PolicyVerdict.HoldForOwner, result.Verdict);
        Assert.True(result.SystemHold);
    }
}
