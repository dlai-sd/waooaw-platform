// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md section 6.3 and 6.4 (WC220-R008, R009, R019)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.TrialPlanner;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class TrialPlannerFactWriterTests
{
    private static readonly Guid Tenant = Guid.Parse("7d0c1b6e-0000-4000-8000-000000000001");
    private static readonly Guid Relationship = Guid.Parse("b1f0c9a2-0000-4000-8000-0000000000a1");
    private static readonly DateTimeOffset Now = new(2026, 12, 18, 4, 0, 0, TimeSpan.Zero);
    private static readonly string Digest = "sha256:" + new string('a', 64);

    private static TrialPublicNotice Notice(string? website = "https://example.org", IReadOnlyList<string>? scope = null) =>
        new("2026-12-17.1", Digest, "en-IN", scope, website);

    private static async Task<JsonElement?> Fact(InMemoryTrialPlannerStore store, string key) =>
        await store.GetFactAsync(Tenant, Relationship, key, CancellationToken.None);

    [Fact]
    public async Task TheTrialStartWritesTheExpiryTheNoticeAndTheOwnersOwnWebsiteAsFacts()
    {
        var store = new InMemoryTrialPlannerStore();

        await new TrialPlannerFactWriter(store).RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), Notice(), Now, CancellationToken.None);

        Assert.Equal("2027-01-01T04:00:00Z", (await Fact(store, TrialPlannerFactWriter.ExpiryKey))!.Value.GetString());
        var notice = (await Fact(store, TrialPlannerFactWriter.NoticeKey))!.Value;
        Assert.Equal("public_observation_notice", notice.GetProperty("factKey").GetString());
        Assert.Equal("2026-12-17.1", notice.GetProperty("noticeVersion").GetString());
        Assert.Equal(Digest, notice.GetProperty("textDigest").GetString());
        Assert.Equal("2026-12-18T04:00:00Z", notice.GetProperty("givenAt").GetString());
        Assert.Equal("OWNER_BOUND_ASSUMPTION", notice.GetProperty("provenance").GetString());
        Assert.Equal("DMA-IND-011", notice.GetProperty("requirementRef").GetString());
        Assert.Equal(Relationship.ToString(), notice.GetProperty("relationshipId").GetString());
        Assert.Equal(new[] { "OWNER_PUBLIC_PAGES", "NEARBY_BUSINESS_PUBLIC_PAGES" }, notice.GetProperty("scope").EnumerateArray().Select(item => item.GetString()).ToArray());
        Assert.Equal("https://example.org/", (await Fact(store, TrialPlannerFactWriter.RefsKey))!.Value.GetProperty(TrialPlannerFactWriter.WebsitePiece).GetString());
    }

    [Fact]
    public async Task WithNoNoticeOnlyTheExpiryIsWrittenSoThePlannerRefusesToObserve()
    {
        var store = new InMemoryTrialPlannerStore();

        await new TrialPlannerFactWriter(store).RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), null, Now, CancellationToken.None);

        Assert.NotNull(await Fact(store, TrialPlannerFactWriter.ExpiryKey));
        Assert.Null(await Fact(store, TrialPlannerFactWriter.NoticeKey));
        Assert.Null(await Fact(store, TrialPlannerFactWriter.RefsKey));
    }

    [Theory]
    [InlineData("1.0 beta version too long to be a notice version", "a")]
    [InlineData("2026-12-17.1", "not-a-digest")]
    public async Task ANoticeWithAMalformedVersionOrDigestIsNeverRecorded(string version, string digest)
    {
        var store = new InMemoryTrialPlannerStore();
        var notice = new TrialPublicNotice(version, digest == "a" ? Digest : digest, "en-IN");

        await new TrialPlannerFactWriter(store).RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), notice, Now, CancellationToken.None);

        Assert.Null(await Fact(store, TrialPlannerFactWriter.NoticeKey));
    }

    [Fact]
    public async Task ANoticeWithNoRecognisedScopeOrALanguageThatIsNotACodeIsNeverRecorded()
    {
        var store = new InMemoryTrialPlannerStore();
        var writer = new TrialPlannerFactWriter(store);

        await writer.RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), Notice(scope: ["ANYTHING_AT_ALL"]), Now, CancellationToken.None);
        await writer.RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), new TrialPublicNotice("2026-12-17.1", Digest, "English please"), Now, CancellationToken.None);

        Assert.Null(await Fact(store, TrialPlannerFactWriter.NoticeKey));
    }

    [Fact]
    public async Task OnlyTheClosedScopeValuesAreKeptAndTheNoticeIsAppendOnly()
    {
        var store = new InMemoryTrialPlannerStore();
        var writer = new TrialPlannerFactWriter(store);

        await writer.RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), Notice(scope: ["OWNER_PUBLIC_PAGES", "SOMETHING_ELSE", "OWNER_PUBLIC_PAGES"]), Now, CancellationToken.None);
        await writer.RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), Notice(scope: ["NEARBY_BUSINESS_PUBLIC_PAGES"]), Now.AddHours(1), CancellationToken.None);

        var notice = (await Fact(store, TrialPlannerFactWriter.NoticeKey))!.Value;
        Assert.Equal(new[] { "OWNER_PUBLIC_PAGES" }, notice.GetProperty("scope").EnumerateArray().Select(item => item.GetString()).ToArray());
        Assert.Equal("2026-12-18T04:00:00Z", notice.GetProperty("givenAt").GetString());
    }

    [Theory]
    [InlineData("http://example.org")]
    [InlineData("https://user:secret@example.org")]
    [InlineData("https://example.org:8443/")]
    [InlineData("https://exa mple.org")]
    [InlineData("ftp://example.org")]
    [InlineData("example.org")]
    [InlineData("")]
    [InlineData(null)]
    public async Task OnlyASafeHttpsAddressBecomesAReferenceThePlannerMayRead(string? website)
    {
        var store = new InMemoryTrialPlannerStore();

        await new TrialPlannerFactWriter(store).RecordTrialStartAsync(Tenant, Relationship, Now.AddDays(14), Notice(website), Now, CancellationToken.None);

        Assert.Null(TrialPlannerFactWriter.SafeWebsite(website));
        Assert.Null(await Fact(store, TrialPlannerFactWriter.RefsKey));
        Assert.NotNull(await Fact(store, TrialPlannerFactWriter.NoticeKey));
    }

    [Fact]
    public void AnAddressLongerThanThreeHundredCharactersIsNotRegistered()
    {
        Assert.Null(TrialPlannerFactWriter.SafeWebsite("https://example.org/" + new string('a', 300)));
        Assert.Equal("https://example.org/page", TrialPlannerFactWriter.SafeWebsite("  https://example.org/page  "));
    }

    [Fact]
    public void TheNoticeIsNotPartOfTheAcquisitionIdempotencyHashSoARetryWithoutItIsTheSameRequest()
    {
        var source = File.ReadAllText(Path.Combine(RepositoryRoot(), "src/business-platform/Controllers/AcquisitionController.cs"));
        var start = source.IndexOf("private static string MaterialHash", StringComparison.Ordinal);
        var hash = source.Substring(start, 900);
        Assert.DoesNotContain("PublicNotice", hash);
        Assert.Contains("TrialPlannerSwitches.PlannerOn(trialSettings)", source);
        Assert.Contains("completion.Trial.ExpiresAt", source);
    }

    [Fact]
    public void TheFactsAreWrittenOnlyWhileThePlannerSwitchIsExactlyTrue()
    {
        Assert.False(TrialPlannerSwitches.PlannerOn(null));
        Assert.False(TrialPlannerSwitches.PlannerOn(new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?> { ["TrialPlanner:Enabled"] = "yes" }).Build()));
        Assert.True(TrialPlannerSwitches.PlannerOn(new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?> { ["TrialPlanner:Enabled"] = "true" }).Build()));
    }

    [Fact]
    public void ThePlannerReadsTheSameKeysTheWriterWrites()
    {
        var python = File.ReadAllText(Path.Combine(RepositoryRoot(), "src/professional-runtime/trial_induction_planner.py"));
        Assert.Contains($"NOTICE_KEY = \"{TrialPlannerFactWriter.NoticeKey}\"", python);
        Assert.Contains($"EXPIRY_KEY = \"{TrialPlannerFactWriter.ExpiryKey}\"", python);
        Assert.Contains($"REFS_KEY = \"{TrialPlannerFactWriter.RefsKey}\"", python);
    }

    private static string RepositoryRoot()
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);
        while (directory is not null && !File.Exists(Path.Combine(directory.FullName, "ROADMAP.md")))
            directory = directory.Parent;
        return directory?.FullName ?? throw new InvalidOperationException("The repository root was not found.");
    }
}
