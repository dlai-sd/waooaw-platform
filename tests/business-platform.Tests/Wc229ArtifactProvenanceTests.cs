// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.4 (WC229-R031)
// Authored with the implementation; executed in the consolidated verification phase.

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229ArtifactProvenanceTests
{
    private static readonly string DigestA = "sha256:" + new string('a', 64);
    private static readonly string DigestB = "sha256:" + new string('b', 64);
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();

    private sealed class Declared(params string[] digests) : ICurrentProposalSchemas
    {
        public IReadOnlySet<string>? DigestsFor(string kind) =>
            digests.Length == 0 ? null : digests.ToHashSet();
    }

    private static ArtifactProposal Proposal(string? schema, string text = "hello") =>
        new(
            "CONTENT",
            JsonSerializer.SerializeToElement(new { text }),
            "A post",
            Provenance: schema is null ? null : new ArtifactProvenance("S_ONE", "1.4.0", schema)
        );

    private static RealWorkArtifactService Service(params string[] declared) =>
        new(new InMemoryRealWorkLedger(), TimeProvider.System, new Declared(declared));

    [Fact]
    public void TheDigestIsUnchangedAndTheProvenanceIsSealedToIt()
    {
        var service = Service(DigestA);
        var pinned = service.Propose(Tenant, Relationship, Proposal(DigestA));
        var bare = Service(DigestA).Propose(Tenant, Relationship, Proposal(null));

        Assert.Equal(bare.Digest, pinned.Digest);
        Assert.NotNull(pinned.Provenance);
        Assert.True(pinned.Provenance!.IsSealedTo(pinned.ArtifactType, pinned.Digest));
        Assert.Equal("1.4.0", pinned.Provenance.ProfessionalVersion);
    }

    [Fact]
    public void ApprovalIsRefusedAfterTheProfessionalDeclaresAnotherSchemaAndAnUnpinnedArtifactIsNotChecked()
    {
        var ledger = new InMemoryRealWorkLedger();
        var before = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestA)
        );
        var pinned = before.Propose(Tenant, Relationship, Proposal(DigestA));
        var bare = before.Propose(Tenant, Relationship, Proposal(null, "other"));

        var after = new RealWorkArtifactService(ledger, TimeProvider.System, new Declared(DigestB));
        var refused = Assert.Throws<RealWorkConflictException>(() =>
            after.Lock(Tenant, Relationship, pinned.ArtifactId, pinned.Digest, Guid.NewGuid())
        );
        Assert.Equal("REAL_WORK_PIN_CHANGED", refused.Code);
        Assert.Equal(
            "Locked",
            after
                .Lock(Tenant, Relationship, bare.ArtifactId, bare.Digest, Guid.NewGuid())
                .Status.ToString(),
            ignoreCase: true
        );
    }

    [Fact]
    public void TheSameContentPreparedUnderTheNewSchemaIsANewVersionThatCanBeApproved()
    {
        var ledger = new InMemoryRealWorkLedger();
        var old = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestA)
        ).Propose(Tenant, Relationship, Proposal(DigestA));
        var current = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestB)
        );
        var renewed = current.Propose(Tenant, Relationship, Proposal(DigestB));

        Assert.NotEqual(old.ArtifactId, renewed.ArtifactId);
        Assert.Equal(2, renewed.Version);
        current.Lock(Tenant, Relationship, renewed.ArtifactId, renewed.Digest, Guid.NewGuid());
    }

    [Fact]
    public void ARetriedProposalIsOneArtifactAndABadSchemaDigestIsRefused()
    {
        var service = Service(DigestA);
        var first = service.Propose(Tenant, Relationship, Proposal(DigestA));
        Assert.Equal(
            first.ArtifactId,
            service.Propose(Tenant, Relationship, Proposal(DigestA)).ArtifactId
        );
        Assert.Throws<RealWorkConflictException>(() =>
            service.Propose(Tenant, Relationship, Proposal("not-a-digest", "x"))
        );
    }

    private static Microsoft.Extensions.Configuration.IConfiguration From(string moment) =>
        new Microsoft.Extensions.Configuration.ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { ["RealWork:ProvenanceRequiredFrom"] = moment }
            )
            .Build();

    [Fact]
    public void AfterTheGovernedMomentMissingProvenanceIsRefusedWhenProposedAndWhenApprovedButHistoryStands()
    {
        var ledger = new InMemoryRealWorkLedger();
        var historical = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestA)
        ).Propose(Tenant, Relationship, Proposal(null, "old"));
        var required = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestA),
            From(DateTimeOffset.UtcNow.AddMinutes(1).ToString("O"))
        );
        // before the moment: nothing is required, so the unpinned artifact is the historical set
        required.Lock(
            Tenant,
            Relationship,
            historical.ArtifactId,
            historical.Digest,
            Guid.NewGuid()
        );

        var after = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestA),
            From(DateTimeOffset.UtcNow.AddMinutes(-1).ToString("O"))
        );
        Assert.Equal(
            "REAL_WORK_PROVENANCE_REQUIRED",
            Assert
                .Throws<RealWorkConflictException>(() =>
                    after.Propose(Tenant, Relationship, Proposal(null, "new"))
                )
                .Code
        );
        // an artifact whose proposal time is unknown, or after the moment, is never read as historical
        var later = new RealWorkArtifactService(
            ledger,
            TimeProvider.System,
            new Declared(DigestA),
            From(historical.ProposedAt!.Value.AddSeconds(1).ToString("O"))
        );
        Assert.Null(later.PinRefusal(historical)); // proposed before the moment
        Assert.Equal(
            "REAL_WORK_PROVENANCE_REQUIRED",
            after.PinRefusal(historical with { ProposedAt = null })
        );
        // a kind the professional declares no schema for is not subject to the requirement
        Assert.NotNull(
            new RealWorkArtifactService(
                ledger,
                TimeProvider.System,
                new Declared(),
                From("2020-01-01T00:00:00Z")
            ).Propose(Tenant, Relationship, Proposal(null, "free"))
        );
    }
}
