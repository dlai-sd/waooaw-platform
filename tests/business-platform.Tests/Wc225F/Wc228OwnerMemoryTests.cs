// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6: owner memory is listed, correctable, retractable and isolated)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228OwnerMemoryTests
{
    private sealed class MovingClock(DateTimeOffset start) : TimeProvider
    {
        private DateTimeOffset now = start;

        public override DateTimeOffset GetUtcNow() => now = now.AddMinutes(1);
    }

    private const string Key = "owner.constraint.abc123def4";

    private static async Task<(
        OwnerMemoryService Service,
        InMemoryContextFactStore Store,
        ContextFactWriter Writer
    )> NewAsync()
    {
        var store = new InMemoryContextFactStore();
        var clock = new MovingClock(Wc225Kit.Now);
        var writer = new ContextFactWriter(store, clock);
        var scope = new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        await writer.RecordAsync(
            ContextWriter.OwnerChat,
            scope,
            Key,
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement("never discount the signature thali"),
            "conversation:m1",
            Wc225Kit.Now.AddDays(-2)
        );
        return (new OwnerMemoryService(writer, store, clock), store, writer);
    }

    [Fact]
    public async Task TheOwnerSeesWhatWasSaidWithItsClassificationAndSourceAndItIsActive()
    {
        var (service, _, _) = await NewAsync();

        var items = await service.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default);

        var item = Assert.Single(items);
        Assert.Equal(Key, item.Key);
        Assert.Equal("CONSTRAINT", item.Classification);
        Assert.Equal("never discount the signature thali", item.Text);
        Assert.Equal("conversation:m1", item.Source);
        Assert.Equal("ACTIVE", item.State);
        Assert.Empty(item.Earlier);
    }

    [Fact]
    // covers M03-A04-02
    public async Task ACorrectionIsALaterStatementAndTheEarlierWordingStaysOnRecord()
    {
        var (service, _, _) = await NewAsync();

        await service.CorrectAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Key,
            "avoid discounts on the signature thali during weekdays",
            default
        );

        var item = Assert.Single(await service.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default));
        Assert.Equal("avoid discounts on the signature thali during weekdays", item.Text);
        Assert.StartsWith("owner-memory:correction:", item.Source);
        var earlier = Assert.Single(item.Earlier);
        Assert.Equal("never discount the signature thali", earlier.Text);
        Assert.Equal("ACTIVE", item.State);
    }

    [Fact]
    public async Task ARetractionHidesTheKeyFromTheRuntimeReadWhateverWasSaidBeforeAndKeepsTheHistoryForTheOwner()
    {
        var (service, store, _) = await NewAsync();
        var read = new ContextReadService(
            store,
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc225SilentDenials(),
            new Wc225Clock(Wc225Kit.Now.AddDays(1))
        );
        var scope = new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1);
        var before = await read.ReadAsync(scope, Wc225Kit.Rel1, [ContextKinds.Facts], default);
        Assert.Contains(before.Kinds[ContextKinds.Facts], entry => entry.Title == Key);

        await service.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Key, default);

        var after = await read.ReadAsync(scope, Wc225Kit.Rel1, [ContextKinds.Facts], default);
        Assert.DoesNotContain(after.Kinds[ContextKinds.Facts], entry => entry.Title == Key);
        var item = Assert.Single(await service.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default));
        Assert.Equal("RETRACTED", item.State);
        Assert.Equal("never discount the signature thali", item.Text);
    }

    [Fact]
    public async Task ARetractedItemCannotBeCorrectedOrRetractedAgainAndAnUnknownOrForeignKeyIsRefused()
    {
        var (service, _, writer) = await NewAsync();
        await service.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Key, default);
        await writer.RecordAsync(
            ContextWriter.Platform,
            new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1),
            "website.rating",
            ContextProvenance.Observed,
            JsonSerializer.SerializeToElement("4.3"),
            "observation:1"
        );

        Assert.Equal(
            "owner_memory_retracted",
            (
                await Assert.ThrowsAsync<ContextRequestException>(() =>
                    service.CorrectAsync(
                        Wc225Kit.TenantA,
                        Wc225Kit.Rel1,
                        Key,
                        "a new wording here",
                        default
                    )
                )
            ).Message
        );
        Assert.Equal(
            "owner_memory_retracted",
            (
                await Assert.ThrowsAsync<ContextRequestException>(() =>
                    service.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Key, default)
                )
            ).Message
        );
        Assert.Equal(
            "owner_memory_not_found",
            (
                await Assert.ThrowsAsync<ContextRequestException>(() =>
                    service.RetractAsync(
                        Wc225Kit.TenantA,
                        Wc225Kit.Rel1,
                        "owner.preference.zzzzzzzzzz",
                        default
                    )
                )
            ).Message
        );
        Assert.Equal(
            "owner_memory_key_invalid",
            (
                await Assert.ThrowsAsync<ContextRequestException>(() =>
                    service.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, "website.rating", default)
                )
            ).Message
        );
    }

    [Theory]
    [InlineData("short")]
    [InlineData("call me on 98765 43210 about this")]
    [InlineData("mail ravi.k@example.org with the plan")]
    public async Task ACorrectionThatIsTooShortOrCarriesAPhoneNumberOrEmailIsRefused(string text)
    {
        var (service, _, _) = await NewAsync();

        var error = await Assert.ThrowsAsync<ContextRequestException>(() =>
            service.CorrectAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Key, text, default)
        );

        Assert.Equal("owner_memory_text_invalid", error.Message);
    }

    [Fact]
    public async Task AnotherRelationshipOrTenantNeitherSeesNorChangesTheOwnersMemory()
    {
        var (service, _, _) = await NewAsync();

        Assert.Empty(await service.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel2, default));
        Assert.Empty(await service.ListAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, default));
        await Assert.ThrowsAsync<ContextRequestException>(() =>
            service.RetractAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, Key, default)
        );
        await Assert.ThrowsAsync<ContextRequestException>(() =>
            service.CorrectAsync(
                Wc225Kit.TenantA,
                Wc225Kit.Rel2,
                Key,
                "a different wording here",
                default
            )
        );
        Assert.Equal(
            "ACTIVE",
            Assert.Single(await service.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default)).State
        );
    }

    [Fact]
    public async Task AnObservedFactIsNeverListedOrEditableAsOwnerMemory()
    {
        var (service, _, writer) = await NewAsync();
        await writer.RecordAsync(
            ContextWriter.Platform,
            new ContextScope(Wc225Kit.TenantA, Wc225Kit.Rel1),
            "owner.observed.fake",
            ContextProvenance.Observed,
            JsonSerializer.SerializeToElement("an observation"),
            "observation:2"
        );

        var items = await service.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default);

        Assert.DoesNotContain(items, item => item.Key == "owner.observed.fake");
    }

    [Fact]
    public async Task ACorrectionRequestedByTheRecorderCannotTargetARetractedKey()
    {
        var (service, store, writer) = await NewAsync();
        await service.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Key, default);
        var configuration = Wc225Kit.Config((MemorySwitches.OwnerStatements, "true"));
        var recorder = new OwnerStatementRecorder(
            writer,
            store,
            new Wc225Clock(Wc225Kit.Now.AddDays(1)),
            configuration
        );
        var completion = JsonSerializer.SerializeToElement(
            new
            {
                ownerPoints = new object[]
                {
                    new
                    {
                        kind = "CORRECTION",
                        quote = "actually discounts are fine now",
                        targetKey = Key,
                    },
                },
            }
        );

        var written = await recorder.RecordAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            Guid.NewGuid(),
            "actually discounts are fine now, thanks",
            completion,
            default
        );

        Assert.Equal(0, written);
    }
}
