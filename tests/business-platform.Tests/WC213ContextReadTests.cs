// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R029, WC213-R030, WC213-R032, WC213-R033, WC213-R034
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

internal sealed class Wc213FakeObserved : IObservationFactSource
{
    public List<ContextFact> Facts { get; } = [];

    public Task<IReadOnlyList<ContextFact>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset now,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyList<ContextFact>>(Facts.ToArray());
}

public sealed class WC213ContextReadTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;
    private static readonly Guid OtherRelationship = Guid.Parse(
        "33333333-3333-3333-3333-333333333333"
    );
    private static readonly DateTimeOffset Now = Harness.Now;
    private static readonly ContextScope Scope = new(Tenant, Relationship);

    private readonly InMemoryContextFactStore _facts = new();
    private readonly Wc213FakeObserved _observed = new();
    private readonly InMemoryAgentOperationStore _items = new();
    private readonly FakeConnections _connections = new();
    private readonly Wc213RecordingDenials _denials = new();
    private readonly FixedClock _clock = new(Now);

    private ContextReadService Service() =>
        new(_facts, _observed, _items, _connections, _denials, _clock);

    private ContextFactWriter Writer() => new(_facts, _clock);

    private static OperationItem Item(
        Guid relationship,
        string kind,
        string title,
        string state,
        string authorState,
        string origin,
        object payload,
        string? body = null
    ) =>
        new(
            Tenant,
            relationship,
            Guid.NewGuid(),
            kind,
            null,
            null,
            null,
            title,
            body,
            null,
            null,
            state,
            authorState,
            1,
            0,
            origin,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(payload),
            Now,
            Now,
            "agent"
        );

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    [Fact]
    public async Task ContextReadReturnsEveryKindForTheRelationshipOnly_EachEntryWithProvenanceAndRetention()
    {
        var scenario = Wc213Fixtures.Scenario(1, 1);
        var question = scenario.GetProperty("rq").GetProperty("question").GetString()!;
        var read = scenario.GetProperty("rs").GetProperty("facts")[0];
        await Writer()
            .RecordAsync(
                ContextWriter.OwnerChat,
                Scope,
                question,
                ContextProvenance.Said,
                Json("weekly"),
                "chat:turn_1"
            );
        _observed.Facts.Add(
            new ContextFact(
                question,
                ContextProvenance.Observed,
                read.GetProperty("value").Clone(),
                "evidence_1",
                Now.AddDays(-1),
                SourceRef: "observation:obs_4c1e"
            )
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "PROFILE_LABEL",
                "Business identity: Dental clinic",
                "INFERRED",
                "AGENT_SUGGESTED",
                "AGENT",
                new { fieldId = "identity" }
            ),
            default
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "PROFILE_LABEL",
                "Brand and approved claims: Warm, plain words",
                "CONFIRMED",
                "CUSTOMER_EDITED",
                "AGENT",
                new { fieldId = "brand" }
            ),
            default
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "PROFILE_LABEL",
                "Offering and pricing: Check-up and cleaning",
                "CONFIRMED",
                "CUSTOMER_OWNED",
                "CUSTOMER",
                new { fieldId = "offering" }
            ),
            default
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "PROFILE_LABEL",
                "Primary location: Pune",
                "HIDDEN",
                "CUSTOMER_EDITED",
                "AGENT",
                new { fieldId = "location" }
            ),
            default
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "GOAL",
                "More enquiries",
                "PROPOSED",
                "AGENT_SUGGESTED",
                "AGENT",
                new
                {
                    skillId = "SKILL_X",
                    measure = "enquiries_per_week",
                    baseline = 4,
                    asOf = "2026-12-01",
                    source = "owner stated",
                    target = "ignored",
                }
            ),
            default
        );
        await _items.InsertAsync(
            Item(
                OtherRelationship,
                "PROFILE_LABEL",
                "Another customer's line",
                "CONFIRMED",
                "CUSTOMER_EDITED",
                "CUSTOMER",
                new { fieldId = "identity" }
            ),
            default
        );
        _connections.Facts.Add(
            new ConnectionFacts(Guid.NewGuid(), "meta", "CONNECTED", "act_1", "Clinic page")
        );

        var result = await Service().ReadAsync(Scope, Relationship, ContextKinds.All, default);

        Assert.Equal(
            ContextKinds.All.OrderBy(kind => kind),
            result.Kinds.Keys.OrderBy(kind => kind)
        );
        var facts = result.Kinds["facts"];
        Assert.Equal(
            ["OBSERVED", "SAID"],
            facts.Select(entry => entry.Provenance).Order().ToArray()
        );
        Assert.All(facts, entry => Assert.Equal(question, entry.Title));
        Assert.Equal(3, result.Kinds["profile"].Count);
        Assert.DoesNotContain(
            result.Kinds["profile"],
            entry => entry.Title.Contains("Pune") || entry.Title.Contains("Another")
        );
        Assert.Equal("OWNER", Assert.Single(result.Kinds["brand"]).Provenance);
        Assert.Equal("SAID", Assert.Single(result.Kinds["approved_offers"]).Provenance);
        var goal = Assert.Single(result.Kinds["goals"]);
        Assert.Equal("INFERRED", goal.Provenance);
        Assert.Equal(4, goal.Value.GetProperty("baseline").GetInt32());
        Assert.False(goal.Value.TryGetProperty("target", out _));
        var connection = Assert.Single(result.Kinds["connections"]);
        Assert.False(connection.Value.TryGetProperty("accountId", out _));
        Assert.All(
            result.Kinds.Values.SelectMany(entries => entries),
            entry =>
            {
                Assert.StartsWith("fact_", entry.Id);
                Assert.False(string.IsNullOrWhiteSpace(entry.Retention.Reason));
                Assert.False(string.IsNullOrWhiteSpace(entry.State));
            }
        );
        Assert.Equal(0, result.Withheld);
    }

    [Fact]
    public async Task AnotherRelationshipsContextIsDeniedAndLogged_AndABadKindListIsRefused()
    {
        var service = Service();

        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            service.ReadAsync(Scope, OtherRelationship, ["facts"], default)
        );

        var logged = Assert.Single(_denials.Calls);
        Assert.Equal(("context.read", Relationship, OtherRelationship), logged);
        foreach (var kinds in new string[][] { [], ["facts", "facts"], ["facts", "orders"] })
            Assert.Equal(
                "kinds_invalid",
                (
                    await Assert.ThrowsAsync<ContextRequestException>(() =>
                        service.ReadAsync(Scope, Relationship, kinds, default)
                    )
                ).Code
            );
    }

    [Fact]
    public async Task SaidAndObservedValuesOfOneFactAreStoredSideBySide_AndNeitherOverwritesTheOther()
    {
        var question = Wc213Fixtures
            .Scenario(1, 1)
            .GetProperty("rq")
            .GetProperty("question")
            .GetString()!;
        var writer = Writer();

        Assert.True(
            await writer.RecordAsync(
                ContextWriter.OwnerChat,
                Scope,
                question,
                ContextProvenance.Said,
                Json("weekly"),
                "chat:turn_1"
            )
        );
        Assert.True(
            await writer.RecordAsync(
                ContextWriter.Platform,
                Scope,
                question,
                ContextProvenance.Observed,
                Json(3),
                "observation:obs_4c1e"
            )
        );
        Assert.False(
            await writer.RecordAsync(
                ContextWriter.OwnerChat,
                Scope,
                question,
                ContextProvenance.Said,
                Json("weekly"),
                "chat:turn_1"
            )
        );
        Assert.True(
            await writer.RecordAsync(
                ContextWriter.OwnerChat,
                Scope,
                question,
                ContextProvenance.Said,
                Json("monthly"),
                "chat:turn_9"
            )
        );

        var stored = await _facts.ListAsync(Tenant, Relationship, Now, default);
        Assert.Equal(3, stored.Count);
        Assert.Equal(2, stored.Count(fact => fact.Provenance == "SAID"));
        Assert.Equal(
            3,
            Assert.Single(stored, fact => fact.Provenance == "OBSERVED").Value.GetInt32()
        );
        Assert.Empty(await _facts.ListAsync(Tenant, OtherRelationship, Now, default));
    }

    [Fact]
    public async Task OnlyThePlatformWritesObservedFacts_AnAgentWriterIsRefused()
    {
        var writer = Writer();

        foreach (
            var attempt in new (ContextWriter Writer, string Provenance)[]
            {
                (ContextWriter.Agent, ContextProvenance.Observed),
                (ContextWriter.Agent, ContextProvenance.Said),
                (ContextWriter.OwnerChat, ContextProvenance.Observed),
                (ContextWriter.Platform, ContextProvenance.Owner),
            }
        )
            Assert.Equal(
                "observed_write_refused",
                (
                    await Assert.ThrowsAsync<ContextRequestException>(() =>
                        writer.RecordAsync(
                            attempt.Writer,
                            Scope,
                            "city",
                            attempt.Provenance,
                            Json("Pune"),
                            "ev_1"
                        )
                    )
                ).Code
            );

        Assert.Empty(await _facts.ListAsync(Tenant, Relationship, Now, default));
    }

    [Fact]
    public async Task AGoogleDerivedFactIsKeptAtMostThirtyDays_AndNothingCredentialLikeIsStoredOrRead()
    {
        var credential = "api_" + "key=" + "abcdef123456";
        await Writer()
            .RecordAsync(
                ContextWriter.Platform,
                Scope,
                "place_rating",
                ContextProvenance.Observed,
                Json(4.6),
                "obs_g1",
                googleDerived: true,
                retentionDays: 90
            );
        var stored = Assert.Single(await _facts.ListAsync(Tenant, Relationship, Now, default));
        Assert.Equal(30, stored.RetentionDays);
        Assert.Empty(await _facts.ListAsync(Tenant, Relationship, Now.AddDays(31), default));

        Assert.Equal(
            "credential_like_value",
            (
                await Assert.ThrowsAsync<ContextRequestException>(() =>
                    Writer()
                        .RecordAsync(
                            ContextWriter.OwnerChat,
                            Scope,
                            "website",
                            ContextProvenance.Said,
                            Json(credential),
                            "chat:turn_2"
                        )
                )
            ).Code
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "PROFILE_LABEL",
                "Website: shared by mistake",
                "INFERRED",
                "AGENT_SUGGESTED",
                "AGENT",
                new { fieldId = "website" },
                body: credential
            ),
            default
        );
        await _items.InsertAsync(
            Item(
                Relationship,
                "PROFILE_LABEL",
                "Primary location: Pune",
                "INFERRED",
                "AGENT_SUGGESTED",
                "AGENT",
                new { fieldId = "location" }
            ),
            default
        );

        var result = await Service().ReadAsync(Scope, Relationship, ["profile", "facts"], default);

        Assert.Equal(1, result.Withheld);
        Assert.Equal("Primary location: Pune", Assert.Single(result.Kinds["profile"]).Title);
        Assert.False(
            ContextCredentialScan.LooksLikeCredential(JsonSerializer.Serialize(result.Kinds))
        );
    }

    [Fact]
    public async Task WhatTheOwnerCorrectedOrHidAnAgentItemIsWhatIsRead_NotTheProposal()
    {
        var h = new Harness();
        var kept = await h.ProposeOneAsync(Harness.Label("k1", "Business identity: Dental clinic"));
        var hidden = await h.ProposeOneAsync(Harness.Label("k2", "Competition: A rival clinic"));
        await h.Service.ConfirmLabelAsync(
            h.Caller,
            kept.ItemId,
            "Business identity: Orthodontic clinic",
            null,
            default
        );
        await h.Service.HideAsync(h.Caller, hidden.ItemId, null, default);
        var service = new ContextReadService(
            _facts,
            _observed,
            h.Store,
            h.Connections,
            _denials,
            h.Clock
        );

        var result = await service.ReadAsync(Scope, Relationship, ["profile"], default);

        var line = Assert.Single(result.Kinds["profile"]);
        Assert.Equal("Business identity: Orthodontic clinic", line.Title);
        Assert.Equal("OWNER", line.Provenance);
        Assert.Equal("CONFIRMED", line.State);
    }
}
