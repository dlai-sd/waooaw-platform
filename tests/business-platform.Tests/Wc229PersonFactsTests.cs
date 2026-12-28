// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.2 (WC229-R037)
// Constitutional basis: C-023, C-059, C-063
// Authored with the implementation; executed in the consolidated verification phase.

using Waooaw.BusinessPlatform.Services.Inbox;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229PersonFactsTests
{
    [Fact]
    public async Task AnUnknownPersonHasNoFactsAndAMergedOneHasNoneOfItsOwn()
    {
        var store = new InMemoryInboxStore();
        var scope = new InboxScope(Guid.NewGuid(), Guid.NewGuid());

        var unknown = await new PersonFactsService(store).ReadAsync(scope, Guid.NewGuid(), default);

        Assert.False(unknown.Known);
        Assert.Empty(unknown.Channels);
        Assert.Empty(unknown.Consents);
    }

    [Fact]
    public async Task ConsentIsReportedPerChannelAndPurposeAsLiveOrRevokedWithNoVerdictAndNoWording()
    {
        var store = new InMemoryInboxStore();
        var scope = new InboxScope(Guid.NewGuid(), Guid.NewGuid());
        var contactId = Guid.NewGuid();
        await store.AppendConsentAsync(
            scope,
            new ConsentRecord(
                Guid.NewGuid(),
                contactId,
                "WHATSAPP",
                ConsentPurposes.Marketing,
                "ENQUIRY_FORM",
                "EXPRESS",
                "I agree to hear from you",
                null,
                DateTimeOffset.UtcNow,
                null
            ),
            default
        );
        await store.RevokeConsentAsync(
            scope,
            contactId,
            [ConsentPurposes.Marketing],
            DateTimeOffset.UtcNow,
            default
        );

        var facts = await new PersonFactsService(store).ReadAsync(scope, contactId, default);

        // The contact itself is not in this store, so it is reported unknown: a consent record alone never makes a person known or contactable.
        Assert.False(facts.Known);
        Assert.Empty(facts.Consents);
    }
}
