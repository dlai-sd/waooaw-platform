// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6: owner-memory lifecycle through the runtime context path)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

/// <summary>
/// The lifecycle of one owner statement, observed where the runtime observes it: the context snapshot the dispatch carries. The real recorder, owner-memory
/// service, fact store, read service and snapshot builder are used; only the conversation store is a list of messages.
/// </summary>
public sealed class Wc228OwnerMemoryLifecycleTests
{
    private const string Original = "never discount the signature thali";
    private const string Corrected = "avoid weekday discounts on the signature thali";

    private sealed class Ticking(DateTimeOffset start) : TimeProvider
    {
        private DateTimeOffset now = start;

        public override DateTimeOffset GetUtcNow() => now = now.AddMinutes(1);
    }

    private sealed class Messages : IConversationHistoryReader
    {
        public Dictionary<Guid, List<SnapshotExchange>> ByRelationship { get; } = [];

        public Guid Add(Guid relationship, string actor, string text)
        {
            var id = Guid.NewGuid();
            if (!ByRelationship.TryGetValue(relationship, out var list))
                ByRelationship[relationship] = list = [];
            list.Add(
                new SnapshotExchange(
                    id.ToString(),
                    list.Count + 1,
                    actor,
                    Wc225Kit.Now.AddMinutes(list.Count),
                    text,
                    relationship.ToString(),
                    null,
                    null,
                    null,
                    null
                )
            );
            return id;
        }

        public Task<IReadOnlyList<SnapshotExchange>> ReadAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        ) =>
            Task.FromResult<IReadOnlyList<SnapshotExchange>>(
                ByRelationship.TryGetValue(relationshipId, out var list) ? [.. list] : []
            );
    }

    private sealed class World
    {
        public Messages Conversation { get; } = new();
        public InMemoryContextFactStore Store { get; } = new();
        public OwnerStatementRecorder Recorder { get; }
        public OwnerMemoryService Memory { get; }
        public ContextSnapshotBuilder Builder { get; }

        public World()
        {
            var clock = new Ticking(Wc225Kit.Now);
            var writer = new ContextFactWriter(Store, clock);
            var configuration = Wc225Kit.Config(
                (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
                (MemorySwitches.ContextRead, "true"),
                (MemorySwitches.ConversationHistory, "true"),
                (MemorySwitches.OwnerStatements, "true")
            );
            Recorder = new OwnerStatementRecorder(writer, Store, clock, configuration);
            Memory = new OwnerMemoryService(writer, Store, clock);
            var read = new ContextReadService(
                Store,
                new Wc213FakeObserved(),
                new InMemoryAgentOperationStore(),
                new FakeConnections(),
                new Wc225SilentDenials(),
                clock
            );
            Builder = new ContextSnapshotBuilder(
                read,
                configuration,
                clock,
                history: Conversation,
                ownerMemory: Memory
            );
        }

        public async Task<int> OwnerSaysAsync(
            Guid relationship,
            string text,
            string quote,
            string kind = "CONSTRAINT",
            string? target = null,
            Guid? tenant = null
        )
        {
            var id = Conversation.Add(relationship, "CUSTOMER", text);
            var point = target is null
                ? (object)new { kind, quote }
                : new
                {
                    kind,
                    quote,
                    targetKey = target,
                };
            return await Recorder.RecordAsync(
                tenant ?? Wc225Kit.TenantA,
                relationship,
                id,
                text,
                JsonSerializer.SerializeToElement(new { ownerPoints = new[] { point } }),
                default
            );
        }

        public async Task<ContextSnapshot> SnapshotAsync(Guid relationship, Guid? tenant = null) =>
            (
                await Builder.BuildAsync(
                    Wc225Kit.Mandate(tenant ?? Wc225Kit.TenantA, relationship),
                    default
                )
            )!;

        public async Task<string> KeyAsync(Guid relationship) =>
            Assert.Single(await Memory.ListAsync(Wc225Kit.TenantA, relationship, default)).Key;
    }

    private static string Everything(ContextSnapshot snapshot) =>
        JsonSerializer.Serialize(snapshot, new JsonSerializerOptions(JsonSerializerDefaults.Web));

    private static IEnumerable<ContextEntry> Entries(ContextSnapshot snapshot, string key) =>
        snapshot.Kinds[ContextKinds.Facts].Where(entry => entry.Title == key);

    [Fact]
    public async Task TheOriginalStatementIsRememberedAndServedWithItsWording()
    {
        var world = new World();

        Assert.Equal(
            1,
            await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original)
        );

        var snapshot = await world.SnapshotAsync(Wc225Kit.Rel1);
        var key = await world.KeyAsync(Wc225Kit.Rel1);
        Assert.Contains(Original, Entries(snapshot, key).Single().Value.GetString());
        Assert.Contains(snapshot.Conversation!.Entries, entry => entry.Text.Contains(Original));
    }

    [Fact]
    public async Task ACorrectionSupersedesTheOriginalAndTheOriginalMessageIsNotServedAsCurrent()
    {
        var world = new World();
        await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original);
        var key = await world.KeyAsync(Wc225Kit.Rel1);

        await world.Memory.CorrectAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, Corrected, default);

        var snapshot = await world.SnapshotAsync(Wc225Kit.Rel1);
        var entries = Entries(snapshot, key).ToList();
        var standing = Assert.Single(entries, entry => entry.State != "SUPERSEDED");
        Assert.Equal(Corrected, standing.Value.GetString());
        Assert.Equal(
            Original,
            Assert.Single(entries, entry => entry.State == "SUPERSEDED").Value.GetString()
        );
        var message = Assert.Single(snapshot.Conversation!.Entries);
        Assert.Equal(ContextSnapshotBuilder.WithdrawnNotice, message.Text);
    }

    [Fact]
    public async Task ARetractedStatementIsNowhereInTheSnapshotNotInFactsNorInTheServedConversation()
    {
        var world = new World();
        await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original);
        var key = await world.KeyAsync(Wc225Kit.Rel1);
        await world.Memory.CorrectAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, Corrected, default);

        await world.Memory.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, default);

        var snapshot = await world.SnapshotAsync(Wc225Kit.Rel1);
        Assert.Empty(Entries(snapshot, key));
        var everything = Everything(snapshot);
        Assert.DoesNotContain("signature thali", everything);
        Assert.Contains(ContextSnapshotBuilder.WithdrawnNotice, everything);
    }

    [Fact]
    public async Task NothingAutomaticBringsARetractedOrSupersededStatementBack()
    {
        var world = new World();
        await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original);
        var key = await world.KeyAsync(Wc225Kit.Rel1);
        await world.Memory.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, default);

        // a later, unrelated owner message with a reasoner proposal that quotes the old wording from the history
        var replayed = await world.OwnerSaysAsync(
            Wc225Kit.Rel1,
            "Thanks, and what about the festival plan?",
            Original
        );
        // the reasoner proposing a correction to the retracted key from the current message
        var corrected = await world.OwnerSaysAsync(
            Wc225Kit.Rel1,
            $"Actually {Corrected} please",
            Corrected,
            "CORRECTION",
            key
        );
        var viaOwnerRoute = await Assert.ThrowsAsync<ContextRequestException>(() =>
            world.Memory.CorrectAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, Corrected, default)
        );

        Assert.Equal(0, replayed);
        Assert.Equal(0, corrected);
        Assert.Equal("owner_memory_retracted", viaOwnerRoute.Message);
        var snapshot = await world.SnapshotAsync(Wc225Kit.Rel1);
        Assert.Empty(Entries(snapshot, key));
        Assert.Equal(
            "RETRACTED",
            Assert
                .Single(await world.Memory.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default))
                .State
        );
    }

    [Fact]
    public async Task AnExplicitLaterStatementByTheOwnerIsAnActiveItemMarkedAsRestatedNotARestoration()
    {
        var world = new World();
        await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original);
        var key = await world.KeyAsync(Wc225Kit.Rel1);
        await world.Memory.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, default);

        Assert.Equal(
            1,
            await world.OwnerSaysAsync(Wc225Kit.Rel1, $"On reflection, {Original}.", Original)
        );

        var item = Assert.Single(
            await world.Memory.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default)
        );
        Assert.Equal("ACTIVE", item.State);
        Assert.True(item.Restated);
        Assert.StartsWith("conversation:", item.Source);
        var snapshot = await world.SnapshotAsync(Wc225Kit.Rel1);
        Assert.Contains(Original, Assert.Single(Entries(snapshot, key)).Value.GetString());
        var texts = snapshot.Conversation!.Entries.Select(entry => entry.Text).ToList();
        Assert.Equal(ContextSnapshotBuilder.WithdrawnNotice, texts[0]);
        Assert.Contains("On reflection", texts[1]);
    }

    [Fact]
    public async Task AnOrdinaryStatementOrCorrectionIsNeverMarkedRestated()
    {
        var world = new World();
        await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original);
        var key = await world.KeyAsync(Wc225Kit.Rel1);
        Assert.False(
            Assert
                .Single(await world.Memory.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default))
                .Restated
        );

        await world.Memory.CorrectAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, Corrected, default);

        Assert.False(
            Assert
                .Single(await world.Memory.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default))
                .Restated
        );
    }

    [Fact]
    public async Task ARetractionInOneRelationshipOrTenantLeavesTheSameWordsInAnotherUntouched()
    {
        var world = new World();
        await world.OwnerSaysAsync(Wc225Kit.Rel1, $"Please {Original}, thanks", Original);
        await world.OwnerSaysAsync(Wc225Kit.Rel2, $"Please {Original}, thanks", Original);
        var key = await world.KeyAsync(Wc225Kit.Rel1);

        await world.Memory.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, key, default);

        var first = await world.SnapshotAsync(Wc225Kit.Rel1);
        var second = await world.SnapshotAsync(Wc225Kit.Rel2);
        Assert.Empty(Entries(first, key));
        Assert.Contains(Original, Entries(second, key).Single().Value.GetString());
        Assert.Contains(Original, Assert.Single(second.Conversation!.Entries).Text);
        Assert.Empty(
            await world.Memory.WithdrawnMessageIdsAsync(Wc225Kit.TenantA, Wc225Kit.Rel2, default)
        );
        Assert.Empty(await world.Memory.ListAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, default));
        Assert.Empty(
            await world.Memory.WithdrawnMessageIdsAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, default)
        );
    }

    [Fact]
    public async Task AnotherTenantsOrRelationshipsStatementNeverAppearsInAnotherSnapshotNorInItsMemoryList()
    {
        var world = new World();
        await world.OwnerSaysAsync(
            Wc225Kit.Rel1,
            "Please never mention the dental discount, thanks",
            "never mention the dental discount"
        );
        await world.OwnerSaysAsync(
            Wc225Kit.Rel2,
            "Please never use the zebra banner, thanks",
            "never use the zebra banner"
        );
        await world.OwnerSaysAsync(
            Wc225Kit.Rel1,
            "Please never use the zebra banner, thanks",
            "never use the zebra banner",
            tenant: Wc225Kit.TenantB
        );

        var snapshot = await world.SnapshotAsync(Wc225Kit.Rel1);
        var theirs = await world.SnapshotAsync(Wc225Kit.Rel1, Wc225Kit.TenantB);

        Assert.DoesNotContain("zebra", JsonSerializer.Serialize(snapshot.Kinds));
        Assert.Contains("zebra", JsonSerializer.Serialize(theirs.Kinds));
        Assert.DoesNotContain("dental", JsonSerializer.Serialize(theirs.Kinds));
        var listed = Assert.Single(
            await world.Memory.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default)
        );
        Assert.Contains("dental", listed.Text);
    }

    [Fact]
    public async Task WhenTheSwitchIsOffTheServedConversationIsNotRewrittenAndNothingIsRemembered()
    {
        var world = new World();
        var off = new ContextSnapshotBuilder(
            await Wc225Kit.ReaderAsync(),
            Wc225Kit.Config(
                (ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA), "true"),
                (MemorySwitches.ContextRead, "true"),
                (MemorySwitches.ConversationHistory, "true")
            ),
            new Wc225Clock(Wc225Kit.Now),
            history: world.Conversation,
            ownerMemory: world.Memory
        );
        world.Conversation.Add(Wc225Kit.Rel1, "CUSTOMER", $"Please {Original}");

        var snapshot = await off.BuildAsync(
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
            default
        );

        Assert.Contains(Original, Assert.Single(snapshot!.Conversation!.Entries).Text);
        Assert.Null(snapshot.OwnerMemory);
    }
}
