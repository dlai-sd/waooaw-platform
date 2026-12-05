// Implements: work-contracts/WC-058-goal005-ae01-discover-trial-configure.md §WC058-04
// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-04
// constitutional_basis: C-023, C-026, C-049, C-059, C-076, C-088

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

internal sealed class TrialOwnerGatewayStub : IRelationshipTrialOwnerGateway
{
    public bool IsConfigured { get; set; } = true;

    public WbeTrialEntitlement? Wbe { get; set; }
    public WbeTrialStatus? WbeStatus { get; set; }
    public PrTrialWorkflow? Pr { get; set; }
    public int WbeCalls { get; private set; }
    public TrialIdentityContext? WbeContext { get; private set; }
    public Guid? WbeCustomerId { get; private set; }
    public int PrCalls { get; private set; }
    public Guid? AgentInstanceId { get; private set; }
    public Guid? ProfessionalAdmissionId { get; private set; }
    public string? ProfessionalVersion { get; private set; }

    public Task<WbeTrialEntitlement?> StartWbeTrialAsync(
        Guid customerId,
        string professionalType,
        string professionalVersion,
        Guid relationshipId,
        Guid correlationId,
        CancellationToken cancellationToken,
        TrialIdentityContext? context = null
    )
    {
        WbeCalls++;
        WbeCustomerId = customerId;
        ProfessionalVersion = professionalVersion;
        WbeContext = context;
        return Task.FromResult(Wbe);
    }

    public Task<WbeTrialStatus?> GetWbeTrialStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken cancellationToken
    ) => Task.FromResult(WbeStatus);

    public Task<PrTrialWorkflow?> StartPrTrialAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid agentInstanceId,
        Guid professionalAdmissionId,
        string professionalType,
        string professionalVersion,
        Guid trialId,
        DateTimeOffset startsAt,
        DateTimeOffset expiresAt,
        Guid correlationId,
        CancellationToken cancellationToken
    )
    {
        PrCalls++;
        AgentInstanceId = agentInstanceId;
        ProfessionalAdmissionId = professionalAdmissionId;
        ProfessionalVersion = professionalVersion;
        return Task.FromResult(Pr);
    }
}

public sealed class RelationshipTrialServiceTests
{
    [Fact]
    public async Task AuthorizedOwnerDurationOverrideIsPreserved()
    {
        var (service, _, _, gateway, relationship, tenantId, actorId) = await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(21));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(21));

        var result = await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None
        );

        Assert.Equal(startsAt.AddDays(21), result.ExpiresAt);
    }

    [Fact]
    public async Task StartPassesTenantAndVerifiedIdentityHashToTheWalletOwner()
    {
        var (service, _, _, gateway, relationship, tenantId, actorId) = await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        var hash = new string('a', 64);
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));

        await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None,
            hash
        );

        Assert.Equal(new TrialIdentityContext(tenantId, hash), gateway.WbeContext);
        // Billing keys a Trial by the organisation id, which is the tenant id.
        Assert.Equal(tenantId, gateway.WbeCustomerId);
    }

    [Theory]
    [InlineData(
        "WHATSAPP",
        "ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789",
        true
    )]
    [InlineData("WEB", "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789", false)]
    [InlineData("WHATSAPP", "not-a-hash", false)]
    public void VerifiedIdentityHashIsReadOnlyFromAWhatsAppSession(
        string channel,
        string hash,
        bool expected
    )
    {
        var user = new System.Security.Claims.ClaimsPrincipal(
            new System.Security.Claims.ClaimsIdentity([
                new System.Security.Claims.Claim("channel", channel),
                new System.Security.Claims.Claim("external_subject_hash", hash),
            ])
        );

        var value = TrialIdentityHash.FromClaims(user);

        Assert.Equal(expected ? hash.ToLowerInvariant() : null, value);
    }

    [Fact]
    public async Task BothOwnersConfirmBeforeDurableRelationshipBecomesTrialActive()
    {
        var (service, relationships, factory, gateway, relationship, tenantId, actorId) =
            await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));

        var result = await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None
        );

        Assert.Equal("ACTIVE", result.Status);
        Assert.Equal(relationship.AgentInstanceId, gateway.AgentInstanceId);
        Assert.Equal(relationship.ProfessionalAdmissionId, gateway.ProfessionalAdmissionId);
        Assert.Equal(relationship.ProfessionalVersion, gateway.ProfessionalVersion);
        Assert.Equal(
            EmploymentRelationshipState.TrialActive,
            (
                await relationships.GetAsync(
                    tenantId,
                    relationship.RelationshipId,
                    CancellationToken.None
                )
            )?.State
        );
        await using var db = factory.CreateDbContext();
        Assert.Equal("ACTIVE", (await db.RelationshipTrialBindings.SingleAsync()).Status);
    }

    [Theory]
    [InlineData("WBE")]
    [InlineData("PR")]
    public async Task OwnerUncertaintyLeavesRelationshipPreTrial(string owner)
    {
        var (service, relationships, factory, gateway, relationship, tenantId, actorId) =
            await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = owner == "WBE" ? null : new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr =
            owner == "PR" ? null : new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));

        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            service.StartAsync(
                tenantId,
                relationship.RelationshipId,
                actorId,
                Guid.NewGuid(),
                CancellationToken.None
            )
        );

        Assert.Equal(
            EmploymentRelationshipState.Interviewing,
            (
                await relationships.GetAsync(
                    tenantId,
                    relationship.RelationshipId,
                    CancellationToken.None
                )
            )?.State
        );
        await using var db = factory.CreateDbContext();
        var binding = await db.RelationshipTrialBindings.SingleAsync();
        Assert.Equal("UNRESOLVED", binding.Status);
        Assert.Equal(owner, binding.UnresolvedOwner);
    }

    [Fact]
    public async Task ActiveReplayDoesNotCallOwnersAgain()
    {
        var (service, _, _, gateway, relationship, tenantId, actorId) = await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));
        var correlationId = Guid.NewGuid();
        await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            correlationId,
            CancellationToken.None
        );

        var replay = await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            correlationId,
            CancellationToken.None
        );

        Assert.Equal(trialId, replay.TrialId);
        Assert.Equal(1, gateway.WbeCalls);
        Assert.Equal(1, gateway.PrCalls);
    }

    [Fact]
    public async Task RelationshipListUsesAuthoritativeExpiredStatusWithoutChangingLifecycle()
    {
        var (service, relationships, _, gateway, relationship, tenantId, actorId) =
            await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));
        await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None
        );
        gateway.WbeStatus = new(trialId, "EXPIRED");

        var statuses = await service.GetAuthoritativeStatusesAsync(
            tenantId,
            [relationship.RelationshipId],
            CancellationToken.None
        );

        Assert.Equal("EXPIRED", statuses[relationship.RelationshipId]);
        Assert.Equal(
            EmploymentRelationshipState.TrialActive,
            (
                await relationships.GetAsync(
                    tenantId,
                    relationship.RelationshipId,
                    CancellationToken.None
                )
            )?.State
        );
    }

    [Fact]
    public async Task TrialEndDatesAreTheOnesTheBillingOwnerRecordedAtStart()
    {
        var (service, _, _, gateway, relationship, tenantId, actorId) = await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));
        await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None
        );

        var ends = await service.GetTrialEndDatesAsync(
            tenantId,
            [relationship.RelationshipId, Guid.NewGuid()],
            CancellationToken.None
        );

        Assert.Single(ends);
        Assert.Equal(
            startsAt.AddDays(14).ToUnixTimeSeconds(),
            ends[relationship.RelationshipId].ToUnixTimeSeconds()
        );
    }

    [Fact]
    public async Task RelationshipListMarksActiveTrialUnresolvedWhenWbeStatusIsUnavailable()
    {
        var (service, _, _, gateway, relationship, tenantId, actorId) = await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));
        await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None
        );

        var statuses = await service.GetAuthoritativeStatusesAsync(
            tenantId,
            [relationship.RelationshipId],
            CancellationToken.None
        );

        Assert.Equal("UNRESOLVED", statuses[relationship.RelationshipId]);
    }

    [Fact]
    public async Task RelationshipListPreservesStoredStatusWithoutConsultingWbe()
    {
        var (service, _, factory, gateway, relationship, tenantId, _) = await CreateAsync();
        await using (var db = factory.CreateDbContext())
        {
            db.RelationshipTrialBindings.Add(
                new RelationshipTrialBinding
                {
                    TenantId = tenantId,
                    RelationshipId = relationship.RelationshipId,
                    CustomerId = relationship.InitiatingParticipantId,
                    CorrelationId = Guid.NewGuid(),
                    Status = "PENDING",
                }
            );
            await db.SaveChangesAsync();
        }
        gateway.WbeStatus = new(Guid.NewGuid(), "ACTIVE");

        var statuses = await service.GetAuthoritativeStatusesAsync(
            tenantId,
            [relationship.RelationshipId],
            CancellationToken.None
        );

        Assert.Equal("PENDING", statuses[relationship.RelationshipId]);
    }

    [Fact]
    public async Task PrUncertaintyRetryReusesDurableWbeConfirmation()
    {
        var (service, relationships, _, gateway, relationship, tenantId, actorId) =
            await CreateAsync();
        var startsAt = DateTimeOffset.UtcNow;
        var trialId = Guid.NewGuid();
        gateway.Wbe = new(trialId, startsAt, startsAt.AddDays(14));
        gateway.Pr = null;

        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            service.StartAsync(
                tenantId,
                relationship.RelationshipId,
                actorId,
                Guid.NewGuid(),
                CancellationToken.None
            )
        );
        gateway.Pr = new(trialId, "TRIAL_DEMONSTRATING", startsAt.AddDays(14));

        var result = await service.StartAsync(
            tenantId,
            relationship.RelationshipId,
            actorId,
            Guid.NewGuid(),
            CancellationToken.None
        );

        Assert.Equal("ACTIVE", result.Status);
        Assert.Equal(1, gateway.WbeCalls);
        Assert.Equal(2, gateway.PrCalls);
        Assert.Equal(
            EmploymentRelationshipState.TrialActive,
            (
                await relationships.GetAsync(
                    tenantId,
                    relationship.RelationshipId,
                    CancellationToken.None
                )
            )?.State
        );
    }

    private static async Task<(
        RelationshipTrialService Service,
        EmploymentRelationshipService Relationships,
        InMemoryEmploymentRelationshipFactory Factory,
        TrialOwnerGatewayStub Gateway,
        EmploymentRelationship Relationship,
        Guid TenantId,
        Guid ActorId
    )> CreateAsync()
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var constitutionalGateway = new RecordingRelationshipConstitutionalGateway();
        var relationships = new EmploymentRelationshipService(
            factory,
            constitutionalGateway,
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var tenantId = Guid.NewGuid();
        var actorId = Guid.NewGuid();
        var admission = new AgentAdmission
        {
            TenantId = tenantId,
            ProfessionalTypeId = "DMA",
            ProfessionalVersion = "1.0.0",
            OwnerSubjectId = Guid.NewGuid(),
            State = AgentAdmissionState.Active,
        };
        await using (var seed = factory.CreateDbContext())
        {
            seed.AgentAdmissions.Add(admission);
            await seed.SaveChangesAsync();
        }
        var admitted = await relationships.AdmitAsync(
            tenantId,
            actorId,
            Guid.NewGuid(),
            "DMA",
            admission.AdmissionId,
            admission.ProfessionalVersion,
            Guid.NewGuid(),
            CancellationToken.None
        );
        var relationship = await relationships.TransitionAsync(
            tenantId,
            admitted.Relationship.RelationshipId,
            actorId,
            RelationshipParticipantRole.Evaluator,
            EmploymentRelationshipState.Interviewing,
            Guid.NewGuid(),
            false,
            CancellationToken.None
        );
        var gateway = new TrialOwnerGatewayStub();
        return (
            new RelationshipTrialService(factory, relationships, gateway),
            relationships,
            factory,
            gateway,
            relationship!,
            tenantId,
            actorId
        );
    }
}
