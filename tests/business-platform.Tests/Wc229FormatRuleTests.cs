// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.4 (WC229-R045)
// Constitutional basis: C-049, C-059, C-063
// CS-P34-01 a supported format, count and caption length passes the preflight; CS-P34-02 each rule is bound to a source and a channel and an unbound rule fails the check;
// EM1-P3.4-3 an item that fails format preflight, or whose approval is for another version, is blocked with a closed reason and its approval is not reused.

using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229FormatRuleTests
{
    private static readonly string RulesJson = File.ReadAllText(
        RepositoryPaths.Resolve(
            "src/business-platform/Services/Publication/channel-format-rules.v1.json"
        )
    );

    private static ChannelFormatPreflight Preflight() => ChannelFormatPreflight.FromJson(RulesJson);

    private static PublicationItem Item(
        string channel = "instagram_feed",
        string[]? kinds = null,
        string? caption = null,
        string digest = "sha256:a",
        string approved = "sha256:a"
    ) => new(channel, kinds ?? ["IMAGE"], caption ?? "A short caption", digest, approved);

    [Fact]
    public void ASupportedFormatCountAndCaptionLengthPasses()
    {
        var verdict = Preflight().Check(Item());
        Assert.True(verdict.Passed);
        Assert.Empty(verdict.Reasons);
        Assert.Contains("RULE_PENDING_SOURCE_CHECK", verdict.Disclosures); // enforced as written and disclosed until its source is checked
        Assert.True(
            Preflight()
                .Check(
                    Item(
                        kinds: new string[10]
                            .Select(_ => "IMAGE")
                            .ToArray(),
                        caption: new string('a', 2200)
                    )
                )
                .Passed
        );
    }

    [Fact]
    public void EveryRuleIsBoundToAChannelAndASourceAndAnUnboundOrMissingRuleFailsTheIntegrityCheck()
    {
        Assert.Empty(Preflight().Integrity());
        var unbound = ChannelFormatPreflight.FromJson(
            RulesJson.Replace("channel-docs/instagram-content-publishing", "")
        );
        Assert.Equal(["RULE_UNBOUND_TO_SOURCE:instagram_feed"], unbound.Integrity());
        var missing = new ChannelFormatPreflight([], ["instagram_feed"]);
        Assert.Equal(["CHANNEL_WITHOUT_ONE_RULE:instagram_feed"], missing.Integrity());
        var stray = new ChannelFormatPreflight(
            [new ChannelFormatRule("tiktok", ["VIDEO"], 1, 100, "docs", "VERIFIED")],
            ["instagram_feed"]
        );
        Assert.Contains("RULE_CHANNEL_NOT_ADMITTED:tiktok", stray.Integrity());
        // A matrix that is not whole lets nothing through.
        Assert.Equal(
            [FormatRefusals.ChannelNotAdmitted],
            unbound
                .Check(Item())
                .Reasons.Where(r => r == FormatRefusals.ChannelNotAdmitted)
                .ToArray()
        );
        Assert.False(unbound.Check(Item()).Passed);
    }

    [Theory]
    [InlineData(
        "instagram_feed",
        new[] { "DOCUMENT" },
        "caption",
        FormatRefusals.FormatUnsupported
    )]
    [InlineData(
        "google_business_profile",
        new[] { "IMAGE", "IMAGE" },
        "caption",
        FormatRefusals.AssetCountExceeded
    )]
    [InlineData("instagram_feed", new[] { "IMAGE" }, "TOO_LONG", FormatRefusals.CaptionTooLong)]
    [InlineData("tiktok", new[] { "VIDEO" }, "caption", FormatRefusals.ChannelNotAdmitted)]
    public void AnItemThatFailsTheFormatPreflightIsBlockedWithAClosedReasonBeforeAnyProviderCall(
        string channel,
        string[] kinds,
        string caption,
        string reason
    )
    {
        var text = caption == "TOO_LONG" ? new string('a', 2201) : caption;
        var verdict = Preflight().Check(Item(channel, kinds, text));
        Assert.False(verdict.Passed);
        Assert.Contains(reason, verdict.Reasons);
    }

    [Fact]
    public void AnApprovalGivenForAnotherVersionOfTheItemIsNotReused()
    {
        var verdict = Preflight()
            .Check(Item(digest: "sha256:changed", approved: "sha256:original"));
        Assert.False(verdict.Passed);
        Assert.Equal([FormatRefusals.ApprovalVersionMismatch], verdict.Reasons);
        Assert.False(
            Preflight()
                .Check(new PublicationItem("instagram_feed", [], "", "sha256:a", "sha256:a"))
                .Passed
        );
    }
}
