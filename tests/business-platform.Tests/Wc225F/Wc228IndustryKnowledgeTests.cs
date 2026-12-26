// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R020 (B7 write boundary)
// Constitutional basis: C-059

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228IndustryKnowledgeTests
{
    private static readonly IndustryKnowledgeClaim Good = new(
        "industry.terminology.0123456789",
        "An aligner is a removable orthodontic appliance.",
        "removable orthodontic appliance",
        "https://indiandentalassociation.org/glossary",
        new DateOnly(2026, 12, 20),
        "TERMINOLOGY",
        "LOWER",
        1,
        "SUPPORTED",
        "PUBLIC_INDUSTRY",
        []
    );

    private static (IndustryKnowledgeRecorder Recorder, InMemoryContextFactStore Store) New()
    {
        var store = new InMemoryContextFactStore();
        var clock = new Wc225Clock(Wc225Kit.Now);
        return (new IndustryKnowledgeRecorder(new ContextFactWriter(store, clock), clock), store);
    }

    private static async Task<string> RefusedAsync(IndustryKnowledgeClaim claim)
    {
        var (recorder, store) = New();
        var error = await Assert.ThrowsAsync<ContextRequestException>(() =>
            recorder.RecordAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, claim, default)
        );
        Assert.Empty(await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default));
        return error.Message;
    }

    [Fact]
    public async Task AVerifiedLowerRiskClaimIsStoredAsAPlatformObservedFactInTheAskingRelationshipOnly()
    {
        var (recorder, store) = New();

        Assert.True(await recorder.RecordAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Good, default));

        var fact = Assert.Single(
            await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default)
        );
        Assert.Equal(ContextProvenance.Observed, fact.Provenance);
        Assert.Equal(Good.Key, fact.Key);
        Assert.Equal(1, fact.Value.GetProperty("verificationLevel").GetInt32());
        Assert.Equal("PUBLIC_INDUSTRY", fact.Value.GetProperty("knowledgeClass").GetString());
        Assert.Empty(await store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel2, Wc225Kit.Now, default));
        Assert.Empty(await store.ListAsync(Wc225Kit.TenantB, Wc225Kit.Rel1, Wc225Kit.Now, default));
    }

    [Fact]
    public async Task AHigherRiskClaimNeedsLevelTwoAndACorroboratingSource()
    {
        var higher = Good with
        {
            Key = "industry.financial.0123456789",
            ClaimKind = "FINANCIAL",
            Risk = "HIGHER",
        };

        Assert.Equal(
            "knowledge_level_insufficient",
            await RefusedAsync(higher with { VerificationLevel = 1 })
        );
        Assert.Equal(
            "knowledge_corroboration_missing",
            await RefusedAsync(higher with { VerificationLevel = 2 })
        );
        var (recorder, _) = New();
        Assert.True(
            await recorder.RecordAsync(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                higher with
                {
                    VerificationLevel = 2,
                    CorroboratedBy = ["https://healthnews.in/x"],
                },
                default
            )
        );
    }

    [Theory]
    [InlineData("level0", "knowledge_level_insufficient")]
    [InlineData("unjudged", "knowledge_support_not_established")]
    [InlineData("notsupported", "knowledge_support_not_established")]
    [InlineData("owner", "knowledge_key_invalid")]
    [InlineData("class", "knowledge_class_invalid")]
    [InlineData("kind", "knowledge_kind_invalid")]
    [InlineData("http", "knowledge_source_invalid")]
    [InlineData("userinfo", "knowledge_source_invalid")]
    [InlineData("port", "knowledge_source_invalid")]
    [InlineData("ip", "knowledge_source_invalid")]
    [InlineData("future", "knowledge_date_in_future")]
    [InlineData("phone", "knowledge_text_invalid")]
    [InlineData("noquote", "knowledge_text_invalid")]
    public async Task AFailedUnsupportedOrMalformedClaimNeverBecomesAnEstablishedFact(
        string defect,
        string code
    )
    {
        var claim = defect switch
        {
            "level0" => Good with { VerificationLevel = 0 },
            "unjudged" => Good with { Support = "UNJUDGED" },
            "notsupported" => Good with { Support = "NOT_SUPPORTED" },
            "owner" => Good with { Key = "owner.constraint.0123456789" },
            "class" => Good with { KnowledgeClass = "RELATIONSHIP" },
            "kind" => Good with { Risk = "MEDIUM" },
            "http" => Good with { SourceUrl = "http://nrai.org/x" },
            "userinfo" => Good with { SourceUrl = "https://gov.in@evil.com/x" },
            "port" => Good with { SourceUrl = "https://nrai.org:8443/x" },
            "ip" => Good with { SourceUrl = "https://203.0.113.9/x" },
            "future" => Good with { RetrievedOn = new DateOnly(2027, 1, 1) },
            "phone" => Good with { Text = "Call 98765 43210 for aligners now." },
            _ => Good with { Quote = "  " },
        };

        Assert.Equal(code, await RefusedAsync(claim));
    }

    [Fact]
    public async Task AnAcquiredClaimIsNeverAnOwnerStatementSoOwnerMemoryCannotListOrEditIt()
    {
        var (recorder, store) = New();
        await recorder.RecordAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Good, default);
        var memory = new OwnerMemoryService(
            new ContextFactWriter(store, new Wc225Clock(Wc225Kit.Now)),
            store,
            new Wc225Clock(Wc225Kit.Now)
        );

        Assert.Empty(await memory.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, default));
        await Assert.ThrowsAsync<ContextRequestException>(() =>
            memory.RetractAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Good.Key, default)
        );
    }
}
