// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R030, WC218-R031, WC218-R034, WC218-R035, WC218-R036
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Net;
using System.Text;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class Wc218BContainerResumeTests
{
    private static MetaPublishException Fail(MetaPublishFailure failure, string? words = null) =>
        new(failure, words);

    private static int Count(PublicationRig rig, string entry) =>
        rig.Log.Count(value => value == entry);

    [Fact]
    public async Task R030AFailureAfterContainerCreationResumesFromTheStoredIdEvenAfterARestart()
    {
        var before = new PublicationRig();
        before.Meta.FailStatusOnce(Fail(MetaPublishFailure.Unavailable));

        var interrupted = await before.PublishAsync();
        var stored = MetaPublishStep.Parse((await before.IntentAsync()).StepRef);

        // A new process: new service objects over the same stored intent.
        var after = new PublicationRig(store: before.Store);
        var resumed = await after.PublishAsync();

        Assert.Equal(PublicationStates.Reconciling, interrupted.Receipt.State);
        Assert.Equal("c1", stored!.ContainerId);
        Assert.Equal(PublicationStates.Published, resumed.Receipt.State);
        Assert.Equal(0, after.Meta.CreateCalls);
        Assert.Equal(["c1"], after.Meta.Published);
        Assert.Equal(1, before.Meta.CreateCalls + after.Meta.CreateCalls);
        Assert.Equal(1, before.Meta.PublishCalls + after.Meta.PublishCalls);
    }

    [Fact]
    public async Task R031AContainerAlreadyPublishedGetsItsReceiptAndNoSecondMediaPublishCall()
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.Published, null),
        ]);

        var outcome = await rig.PublishAsync();
        var repeat = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Published, outcome.Receipt.State);
        Assert.Equal(outcome.Receipt.ReceiptDigest, repeat.Receipt.ReceiptDigest);
        Assert.Equal(0, rig.Meta.PublishCalls);
        Assert.Equal(0, Count(rig, "provider.publish"));
    }

    [Fact]
    public async Task R031APublishThatTimedOutIsOnlyReadAgainAndNeverCalledTwice()
    {
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(Fail(MetaPublishFailure.Unavailable));

        var timedOut = await rig.PublishAsync();
        // The provider did post it before the timeout.
        rig.Meta.Published.Add("c1");
        var repeat = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(PublicationStates.Published, repeat.Receipt.State);
        Assert.Equal(1, Count(rig, "provider.publish"));
    }

    [Fact]
    public async Task R035AfterTheContainerExpiredAResumeMakesANewContainerAndNeverReusesTheOldId()
    {
        var rig = new PublicationRig();
        rig.Meta.Script["c1"] = new Queue<MetaContainerStatus>([
            new MetaContainerStatus(MetaContainerStatusCodes.Expired, null),
        ]);

        var outcome = await rig.PublishAsync();
        var step = MetaPublishStep.Parse((await rig.IntentAsync()).StepRef);

        Assert.Equal(PublicationStates.Published, outcome.Receipt.State);
        Assert.Equal(["c1", "c2"], rig.Meta.Created);
        Assert.Equal(["c2"], rig.Meta.Published);
        Assert.Equal(1, rig.Meta.StatusReads.Count(id => id == "c1"));
        Assert.Equal(("c2", 2), (step!.ContainerId, step.Attempt));
        Assert.Equal("c2", (await rig.IntentAsync()).ProviderCorrelation);
        // The old picture URL ended with the old container and a new one was issued for the new container.
        Assert.Equal(2, rig.Media.Issued);
        Assert.Contains("slot-key-0001", rig.Media.Settled);
    }

    [Fact]
    public async Task R034AnExpiredRuleSetRaisesCapabilityStaleBeforeAnyProviderCall()
    {
        var expired = new FixedRules(
            CapabilityRuleSet.Seed with
            {
                ExpiresOn = DateOnly.FromDateTime(PublicationKit.Now.UtcDateTime).AddDays(-1),
            }
        );
        var rig = new PublicationRig(rules: expired);

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Blocked, outcome.Receipt.State);
        Assert.Equal(PublicationCodes.CapabilityStale, outcome.Receipt.Code);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
    }

    [Fact]
    public void R034TheRuleSetCarriesItsFetchDateAndItsExpiryAndTheLastDayStillCounts()
    {
        var rules = CapabilityRuleSet.Seed;
        var lastDay = new DateTimeOffset(rules.ExpiresOn.ToDateTime(TimeOnly.MaxValue));

        Assert.True(rules.FetchedOn < rules.ExpiresOn);
        Assert.False(rules.IsExpired(lastDay));
        Assert.True(rules.IsExpired(lastDay.AddSeconds(1)));
    }

    [Fact]
    public void R034TheRuleSetReadsFromDataAndAnythingMissingOrIncompleteIsStale()
    {
        var json = """
            {"fetchedOn":"2027-01-05","expiresOn":"2027-04-05","imageContentTypes":["image/jpeg"],
             "maxImageBytes":1000,"minAspect":0.8,"maxAspect":1.91,"minPixels":320,"maxPixels":1440,
             "minReelSeconds":3,"maxReelSeconds":900,"maxReelBytes":5000,"maxCaptionCharacters":2200,
             "maxHashtags":30,"maxMentions":20,"postsPer24Hours":50,"containersPer24Hours":400}
            """;

        var parsed = CapabilityRuleSetJson.Parse(json);

        Assert.Equal(new DateOnly(2027, 1, 5), parsed.FetchedOn);
        Assert.Equal(new DateOnly(2027, 4, 5), parsed.ExpiresOn);
        Assert.Equal(1000, parsed.MaxImageBytes);
        Assert.Equal(["image/jpeg"], parsed.ImageContentTypes);
        Assert.False(parsed.IsExpired(new DateTimeOffset(2027, 4, 5, 12, 0, 0, TimeSpan.Zero)));
        foreach (
            var bad in new[]
            {
                null,
                "",
                "not json",
                "[]",
                """{"fetchedOn":"2027-01-05"}""",
                """{"fetchedOn":"2027-04-05","expiresOn":"2027-01-05","imageContentTypes":["image/jpeg"],"maxImageBytes":1,"maxCaptionCharacters":1}""",
            }
        )
            Assert.Equal(CapabilityRuleSetJson.Stale, CapabilityRuleSetJson.Parse(bad));
        Assert.True(CapabilityRuleSetJson.Stale.IsExpired(PublicationKit.Now));
    }

    [Fact]
    public void R034AFileRuleSetIsReReadWhenItChangesAndAMissingFileIsStale()
    {
        var path = Path.Combine(AppContext.BaseDirectory, $"wc218b-rules-{Guid.NewGuid():N}.json");
        var source = new FileCapabilityRuleSource(path);
        try
        {
            Assert.Equal(CapabilityRuleSetJson.Stale, source.Current);

            File.WriteAllText(
                path,
                """{"fetchedOn":"2027-01-05","expiresOn":"2027-04-05","imageContentTypes":["image/jpeg"],"maxImageBytes":7,"maxCaptionCharacters":9}"""
            );
            File.SetLastWriteTimeUtc(path, DateTime.UtcNow.AddMinutes(1));

            Assert.Equal(7, source.Current.MaxImageBytes);
            Assert.Equal(7, source.Current.MaxImageBytes);

            File.Delete(path);

            Assert.Equal(CapabilityRuleSetJson.Stale, source.Current);
        }
        finally
        {
            File.Delete(path);
        }
    }

    [Fact]
    public void R034AFileThatCannotBeReadIsStale()
    {
        var path = Path.Combine(AppContext.BaseDirectory, $"wc218b-lock-{Guid.NewGuid():N}.json");
        File.WriteAllText(path, "{}");
        try
        {
            using var held = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.None);

            Assert.Equal(CapabilityRuleSetJson.Stale, new FileCapabilityRuleSource(path).Current);
        }
        finally
        {
            File.Delete(path);
        }
    }

    [Fact]
    public async Task R036AMissingPagePublishingAuthorizationFromGraphIsAccountUnsupportedWithTheOwnerMessage()
    {
        var client = new MetaGraphClient(
            new HttpClient(
                new Reply(
                    HttpStatusCode.BadRequest,
                    """{"error":{"code":10,"type":"OAuthException","message":"Application does not have permission for this action"}}"""
                )
            ),
            new MetaConnectionOptions { GraphVersion = "v99.0" }
        );

        var graph = await Assert.ThrowsAsync<MetaGraphException>(() =>
            client.PublishInstagramContainerAsync("1784", "page-token", "9001", default)
        );
        var mapped = InstagramAdapter.ToPublishFailure(graph);
        var rig = new PublicationRig();
        rig.Meta.FailPublishOnce(mapped);
        var outcome = await rig.PublishAsync();

        Assert.Equal(MetaGraphFailure.AccountUnsupported, graph.Failure);
        Assert.Equal(MetaPublishFailure.AccountUnsupported, mapped.Failure);
        Assert.Equal(PublicationCodes.AccountUnsupported, outcome.Receipt.Code);
        Assert.Equal(MetaPublishCodes.PagePublishingAuthorizationMessage, outcome.OwnerMessage);
        Assert.Equal(PublicationItemStates.Scheduled, outcome.ItemState);
    }

    [Fact]
    public async Task R036AConfigIssueIsReconcilingWithTheReasonShown()
    {
        var rig = new PublicationRig();
        rig.Meta.ConfigIssue = "PAGE_PUBLISHING_AUTHORIZATION_MISSING";

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationStates.Reconciling, outcome.Receipt.State);
        Assert.Equal("config_issue:PAGE_PUBLISHING_AUTHORIZATION_MISSING", outcome.Receipt.Code);
        Assert.Contains("page publishing authorization missing", outcome.OwnerMessage);
    }

    private sealed class FixedRules(CapabilityRuleSet rules) : ICapabilityRuleSource
    {
        public CapabilityRuleSet Current => rules;
    }

    private sealed class Reply(HttpStatusCode status, string body) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        ) =>
            Task.FromResult(
                new HttpResponseMessage(status)
                {
                    Content = new StringContent(body, Encoding.UTF8, "application/json"),
                }
            );
    }
}
