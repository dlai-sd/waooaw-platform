// Implements: architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md §6.2 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AiNativeTrial;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.TrialPlanner;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AiNativeTrial;

public sealed class TrialSourcesTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();

    private sealed class KeptFacts(Dictionary<string, string>? kept = null, bool fails = false) : ITrialPlannerStore
    {
        public Task<JsonElement?> GetFactAsync(Guid tenantId, Guid relationshipId, string key, CancellationToken ct)
        {
            if (fails)
                throw new InvalidOperationException("store down");
            return Task.FromResult<JsonElement?>(
                kept is not null && kept.TryGetValue(key, out var json) ? JsonDocument.Parse(json).RootElement.Clone() : null
            );
        }

        public Task PutFactAsync(Guid tenantId, Guid relationshipId, string key, JsonElement value, CancellationToken ct) => Task.CompletedTask;

        public Task<bool> AppendTurnAsync(Guid tenantId, Guid relationshipId, Guid runId, int stepIndex, string dayKey, bool largeMoment, JsonElement record, CancellationToken ct) =>
            Task.FromResult(true);

        public Task<JsonElement?> GetTurnAsync(Guid tenantId, Guid relationshipId, Guid runId, int stepIndex, CancellationToken ct) =>
            Task.FromResult<JsonElement?>(null);

        public Task<int> CountLargeMomentsAsync(Guid tenantId, Guid relationshipId, string dayKey, CancellationToken ct) => Task.FromResult(0);
    }

    private sealed class Connection(GoogleConnectionFacts? facts, bool fails = false) : IGoogleProfileConnection
    {
        public Task<GoogleConnectionFacts?> GetFactsAsync(Guid tenantId, CancellationToken ct) =>
            fails ? throw new InvalidOperationException("custody down") : Task.FromResult(facts);

        public Task MarkNeedsRepairAsync(Guid tenantId, Guid connectionId, CancellationToken ct) => Task.CompletedTask;
    }

    private static GoogleConnectionFacts Facts(string status = "CONNECTED", string health = "OK", string scope = GoogleScopeGroups.BusinessProfile, DateTimeOffset? verified = null) =>
        new(Guid.NewGuid(), "GOOGLE", status, health, "acct", "Acme", [scope], new Dictionary<string, string>(), "APPROVED", [], verified ?? new DateTimeOffset(2026, 12, 18, 4, 0, 0, TimeSpan.Zero), null);

    private static Dictionary<string, TrialSource> ById(IReadOnlyList<TrialSource> sources) => sources.ToDictionary(source => source.SourceId);

    [Fact]
    public async Task ThePlannerKeepsNothingAndNoConnectionMeansEveryGenericSourceIsNotRead()
    {
        var sources = await new TrialSourcesReader(new KeptFacts(), new Connection(null)).ReadAsync(Tenant, Relationship, default);

        Assert.Equal(["site", "google", "youtube", "nearby"], sources.Select(source => source.SourceId).ToArray());
        Assert.Equal(["Our website", "Our Google page", "Our YouTube channel", "Nearby businesses"], sources.Select(source => source.Label).ToArray());
        Assert.All(sources, source => Assert.Equal("NOT_READ", source.State));
        Assert.All(sources, source => Assert.Null(source.AsOf));
    }

    [Fact]
    public async Task AUsableGoogleConnectionIsConnectedWithTheDateItWasLastChecked()
    {
        var checkedAt = new DateTimeOffset(2026, 12, 17, 9, 30, 0, TimeSpan.Zero);
        var sources = ById(await new TrialSourcesReader(new KeptFacts(), new Connection(Facts(verified: checkedAt))).ReadAsync(Tenant, Relationship, default));

        Assert.Equal("CONNECTED", sources["google"].State);
        Assert.Equal(checkedAt, sources["google"].AsOf);
        Assert.Equal("NOT_READ", sources["site"].State);
    }

    [Theory]
    [InlineData("REVOKED", "OK", GoogleScopeGroups.BusinessProfile)]
    [InlineData("NEEDS_REPAIR", "OK", GoogleScopeGroups.BusinessProfile)]
    [InlineData("CONNECTED", "NEEDS_REPAIR", GoogleScopeGroups.BusinessProfile)]
    [InlineData("CONNECTED", "OK", "SOME_OTHER_GROUP")]
    public async Task AConnectionThatCannotBeReadIsNeverShownAsConnected(string status, string health, string scope)
    {
        Assert.False(TrialSourcesReader.IsUsable(Facts(status, health, scope)));
        Assert.False(TrialSourcesReader.IsUsable(null));

        var sources = ById(await new TrialSourcesReader(new KeptFacts(), new Connection(Facts(status, health, scope))).ReadAsync(Tenant, Relationship, default));
        Assert.Equal("NOT_READ", sources["google"].State);
    }

    [Fact]
    public async Task WhatThePlannerKeptSaysReadWithItsDateOrBlockedAndNothingElseIsReadFromIt()
    {
        var kept = new Dictionary<string, string>
        {
            ["source_state:site"] = """{"state":"READ","asOf":"2026-12-18T03:40:00Z","reason":null}""",
            ["source_state:youtube"] = """{"state":"BLOCKED","asOf":"2026-12-18T03:41:00Z","reason":"BLOCKED_BY_SITE"}""",
            ["source_state:nearby"] = """{"state":"SOMETHING_ELSE","asOf":"2026-12-18T03:42:00Z"}""",
        };
        var sources = ById(await new TrialSourcesReader(new KeptFacts(kept), new Connection(null)).ReadAsync(Tenant, Relationship, default));

        Assert.Equal("READ", sources["site"].State);
        Assert.Equal(new DateTimeOffset(2026, 12, 18, 3, 40, 0, TimeSpan.Zero), sources["site"].AsOf);
        Assert.Equal("BLOCKED", sources["youtube"].State);
        Assert.Equal("NOT_READ", sources["nearby"].State);
        Assert.Null(sources["nearby"].AsOf);
        Assert.Equal("NOT_READ", sources["google"].State);
    }

    [Fact]
    public async Task AConnectedGooglePageIsConnectedEvenWhenAnEarlierPublicReadWasBlocked()
    {
        var kept = new Dictionary<string, string> { ["source_state:google"] = """{"state":"BLOCKED","asOf":"2026-12-18T03:40:00Z","reason":"TIMEOUT"}""" };
        var sources = ById(await new TrialSourcesReader(new KeptFacts(kept), new Connection(Facts())).ReadAsync(Tenant, Relationship, default));

        Assert.Equal("CONNECTED", sources["google"].State);
    }

    [Fact]
    public async Task AStoreOrCustodyFailureLeavesTheSourcesNotReadAndNeverFailsTheAnswer()
    {
        var sources = await new TrialSourcesReader(new KeptFacts(fails: true), new Connection(null, fails: true)).ReadAsync(Tenant, Relationship, default);

        Assert.All(sources, source => Assert.Equal("NOT_READ", source.State));
        Assert.All(await new TrialSourcesReader().ReadAsync(Tenant, Relationship, default), source => Assert.Equal("NOT_READ", source.State));
    }

    [Theory]
    [InlineData("""{"state":"READ"}""", "READ")]
    [InlineData("""{"state":"READING","asOf":"not a date"}""", "READING")]
    [InlineData("""{"asOf":"2026-12-18T03:40:00Z"}""", "NOT_READ")]
    [InlineData("""["READ"]""", "NOT_READ")]
    public void AKeptStateIsOneClosedWordAndAnythingElseIsNotRead(string json, string expected) =>
        Assert.Equal(expected, TrialSourcesReader.Interpret("site", "Our website", JsonDocument.Parse(json).RootElement).State);

    private static ConversationOutputDeclaration Row(Guid execution, long sequence, DateTimeOffset at, string? offer, string componentId = "OUR_BUSINESS_PUZZLE") =>
        new()
        {
            TenantId = Tenant,
            RelationshipId = Relationship,
            ConversationId = Guid.NewGuid(),
            ExecutionId = execution,
            Sequence = sequence,
            OutputId = $"out_{sequence}",
            ComponentId = componentId,
            ComponentKind = "PUZZLE",
            KindVersion = 1,
            DeclarationJson = $$$"""{"outputId":"out_{{{sequence}}}","componentId":"{{{componentId}}}","componentKind":"PUZZLE","kindVersion":1,"data":{"phase":"OPEN","pieces":[]},"fallback":[{"type":"TEXT","data":{"text":"1 of 22 pieces are in place."}}]}""",
            FallbackJson = """[{"type":"TEXT","data":{"text":"1 of 22 pieces are in place."}}]""",
            OfferConnection = offer,
            DeclaredAt = at,
        };

    private static async Task<WorkspaceOutputsService> ServiceAsync(TrialSourcesReader? sources, params ConversationOutputDeclaration[] rows)
    {
        var store = new ConversationFitnessDbFactory(Guid.NewGuid().ToString("N"));
        await using (var db = store.CreateDbContext())
        {
            db.OutputDeclarations.AddRange(rows);
            await db.SaveChangesAsync();
        }
        return new WorkspaceOutputsService(store, TimeProvider.System, sources: sources);
    }

    private static readonly ChannelCapabilities Web = ChannelCapabilities.Parse("channel=WEB;outputs=PUZZLE:1")!;

    [Fact]
    public async Task TheOfferToConnectGoogleIsReportedForTheLatestTurnOnlyAndTheSourcesTravelWithIt()
    {
        var start = DateTimeOffset.UtcNow.AddMinutes(-10);
        var asked = Guid.NewGuid();
        var later = Guid.NewGuid();
        var sources = new TrialSourcesReader(new KeptFacts(), new Connection(Facts()));

        var offered = await (await ServiceAsync(sources, Row(asked, 1, start, "google"))).ReadAsync(Tenant, Relationship, Web, default);
        Assert.Equal("google", offered.OfferConnection);
        Assert.Equal("CONNECTED", offered.Sources!.Single(source => source.SourceId == "google").State);

        var moved = await (await ServiceAsync(sources, Row(asked, 1, start, "google"), Row(later, 2, start.AddMinutes(1), null))).ReadAsync(Tenant, Relationship, Web, default);
        Assert.Null(moved.OfferConnection);

        var none = await (await ServiceAsync(null)).ReadAsync(Tenant, Relationship, Web, default);
        Assert.Null(none.OfferConnection);
        Assert.Null(none.Sources);
    }

    [Fact]
    public async Task AnOfferOnAnotherRelationshipIsNeverReported()
    {
        var other = Row(Guid.NewGuid(), 1, DateTimeOffset.UtcNow.AddMinutes(-1), "google");
        var foreign = new ConversationOutputDeclaration
        {
            TenantId = Guid.NewGuid(),
            RelationshipId = Guid.NewGuid(),
            ConversationId = other.ConversationId,
            ExecutionId = other.ExecutionId,
            Sequence = other.Sequence,
            OutputId = other.OutputId,
            ComponentId = other.ComponentId,
            ComponentKind = other.ComponentKind,
            KindVersion = 1,
            DeclarationJson = other.DeclarationJson,
            FallbackJson = other.FallbackJson,
            OfferConnection = "google",
            DeclaredAt = other.DeclaredAt,
        };

        var view = await (await ServiceAsync(null, foreign)).ReadAsync(Tenant, Relationship, Web, default);

        Assert.Null(view.OfferConnection);
    }

    [Fact]
    public void TheGoalStateKeepsAtMostTwelveClosedOwnerCorrections()
    {
        static bool Valid(string corrections) =>
            OutputDeclarationShape.GoalStateIsValid(JsonDocument.Parse($$"""{"schemaVersion":"1.0","corrections":{{corrections}}}""").RootElement);
        const string one = """{"correctionId":"co_0123456789","goalId":"g_enquiries","assumptionId":"as_enquiries_package","pieceId":null,"text":"We are moving to the Runner package.","evidenceRef":"trn_1:as_enquiries_package"}""";

        Assert.True(Valid("[]"));
        Assert.True(Valid($"[{one}]"));
        Assert.True(Valid($"[{string.Join(",", Enumerable.Repeat(one, 12))}]"));
        Assert.False(Valid($"[{string.Join(",", Enumerable.Repeat(one, 13))}]"));
        Assert.False(Valid($"[{one.Replace("\"pieceId\":null", "\"pieceId\":null,\"extra\":1")}]"));
        Assert.False(Valid($"[{one.Replace("\"text\":\"We are moving to the Runner package.\",", string.Empty)}]"));
        Assert.False(Valid($"[{one.Replace("We are moving to the Runner package.", new string('x', 201))}]"));
        Assert.False(Valid("""["a correction"]"""));
        Assert.False(Valid("\"none\""));
    }
}
