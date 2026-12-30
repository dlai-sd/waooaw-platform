// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09/S10 (M04-A04-01, M04-A04-02, BP04-10-a, ADD-13)
// Constitutional basis: C-023, C-059, C-063

using System.Security.Cryptography;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class OwnerArtifactMediaReaderTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly byte[] Picture = [1, 2, 3, 4, 5];
    private static readonly string Digest = Convert.ToHexStringLower(SHA256.HashData(Picture));

    private sealed class FakeStore(Dictionary<string, StoredAsset> items) : IApprovedAssetBlobStore
    {
        public Task<StoredAsset?> ReadAsync(
            Guid tenantId,
            Guid relationshipId,
            string assetRef,
            CancellationToken ct
        ) => Task.FromResult(items.GetValueOrDefault($"{tenantId}/{relationshipId}/{assetRef}"));
    }

    private static (OwnerArtifactMediaReader Reader, Guid ArtifactId) Setup(
        object media,
        string contentType = "image/png",
        byte[]? stored = null
    )
    {
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
        var artifact = artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal(
                "CALENDAR_POST_DRAFT",
                JsonSerializer.SerializeToElement(new { media }),
                "A post."
            )
        );
        var store = new FakeStore(
            new()
            {
                [$"{Tenant}/{Relationship}/{Digest}"] = new StoredAsset(
                    stored ?? Picture,
                    contentType
                ),
            }
        );
        return (new OwnerArtifactMediaReader(artifacts, store), artifact.ArtifactId);
    }

    private static object[] Listed => [new { assetId = "asset-1", digest = Digest }];

    [Fact]
    public async Task M04_A04_01_AnAssetTheArtifactListsIsReadForItsOwnerWithTheProvenDigest()
    {
        var (reader, artifactId) = Setup(Listed);

        var read = await reader.ReadAsync(
            Tenant,
            Relationship,
            artifactId,
            "asset-1",
            CancellationToken.None
        );

        Assert.NotNull(read);
        Assert.Equal(Digest, read!.Digest);
        Assert.Equal("image/png", read.ContentType);
    }

    [Fact]
    public async Task M04_A04_02_AnAssetTheArtifactDoesNotListIsNotFound()
    {
        var (reader, artifactId) = Setup(Listed);

        Assert.Null(
            await reader.ReadAsync(
                Tenant,
                Relationship,
                artifactId,
                "asset-2",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task BP04_10_a_AForeignTenantOrRelationshipFindsNothing()
    {
        var (reader, artifactId) = Setup(Listed);

        Assert.Null(
            await reader.ReadAsync(
                Guid.NewGuid(),
                Relationship,
                artifactId,
                "asset-1",
                CancellationToken.None
            )
        );
        Assert.Null(
            await reader.ReadAsync(
                Tenant,
                Guid.NewGuid(),
                artifactId,
                "asset-1",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task ADD_13_AStoredAssetWhoseBytesNoLongerMatchTheNamedDigestIsRefused()
    {
        var (reader, artifactId) = Setup(Listed, stored: [9, 9, 9]);

        Assert.Null(
            await reader.ReadAsync(
                Tenant,
                Relationship,
                artifactId,
                "asset-1",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task ADD_13_ATypeABrowserShouldNotRenderIsRefused()
    {
        var (reader, artifactId) = Setup(Listed, contentType: "text/html");

        Assert.Null(
            await reader.ReadAsync(
                Tenant,
                Relationship,
                artifactId,
                "asset-1",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task AnAssetRefThatIsItselfTheDigestIsBoundToThatDigest()
    {
        var (reader, artifactId) = Setup(new object[] { new { assetRef = Digest } });

        Assert.NotNull(
            await reader.ReadAsync(Tenant, Relationship, artifactId, Digest, CancellationToken.None)
        );
    }

    [Theory]
    [InlineData("../x")]
    [InlineData("a/b")]
    public async Task AnUnsafeAssetIdIsNotFound(string assetId)
    {
        var (reader, artifactId) = Setup(Listed);

        Assert.Null(
            await reader.ReadAsync(
                Tenant,
                Relationship,
                artifactId,
                assetId,
                CancellationToken.None
            )
        );
    }
}
