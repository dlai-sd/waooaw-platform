// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S08 package suitability)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

public sealed class BillingCurrentPackageSourceTests
{
    private sealed class Billing(string? json) : ICustomerBillingGateway
    {
        public CustomerBillingCaller? Caller { get; private set; }

        public Task<JsonElement?> GetBillingAsync(
            CustomerBillingCaller caller,
            CancellationToken ct
        )
        {
            Caller = caller;
            return Task.FromResult<JsonElement?>(
                json is null ? null : JsonDocument.Parse(json).RootElement.Clone()
            );
        }

        public Task<JsonElement?> GetProjectionAsync(
            CustomerBillingCaller caller,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<JsonElement?> PreviewAsync(
            CustomerBillingCaller caller,
            string commandKind,
            string? targetPackageCode,
            IReadOnlyList<string>? componentIds,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<CustomerBillingCommandResult?> SubmitAsync(
            CustomerBillingCaller caller,
            Guid idempotencyKey,
            string expectedProjectionVersion,
            string commandKind,
            string? targetPackageCode,
            IReadOnlyList<string>? componentIds,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<JsonElement?> ListDocumentsAsync(
            Guid tenantId,
            string actorSubject,
            string correlationId,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<JsonElement?> GetDocumentAsync(
            Guid tenantId,
            string actorSubject,
            string correlationId,
            Guid documentId,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<JsonElement?> GetProfileAsync(
            Guid tenantId,
            Guid customerId,
            string actorSubject,
            string correlationId,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<CustomerBillingProfileWrite?> PutProfileAsync(
            Guid tenantId,
            Guid customerId,
            string actorSubject,
            string correlationId,
            string bodyJson,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }

    private sealed class Catalog : IProfessionalCatalog
    {
        public IReadOnlyList<ProfessionalDiscoveryResult> Discover(string outcome) => [];

        public ProfessionalDisclosure? GetDisclosure(string professionalType) => null;
    }

    private static async Task<(
        BillingCurrentPackageSource Source,
        Billing Billing,
        Wc120FitnessContext Context
    )> RigAsync(string? billingJson, string? quotedPackage = null, string? mode = "HIRE")
    {
        var context = await Wc120FitnessContext.CreateAsync();
        if (quotedPackage is not null)
        {
            var intentId = Guid.NewGuid();
            await using var db = context.Relationships.CreateDbContext();
            db.AcquisitionIntents.Add(
                new AcquisitionIntent
                {
                    AcquisitionIntentId = intentId,
                    TenantId = context.TenantId,
                    ProfessionalType = "neutral-professional",
                    Mode = mode!,
                    QuotePackageId = Guid.NewGuid(),
                    QuotePackageCode = quotedPackage,
                    QuotePeriodDays = 30,
                    QuoteGrossInrPaise = 118000,
                    QuoteGstInrPaise = 18000,
                    QuoteBaseInrPaise = 100000,
                    QuoteVersion = "q1",
                }
            );
            var relationship = db.EmploymentRelationships.Single(item =>
                item.TenantId == context.TenantId
            );
            db.Entry(relationship).Property(nameof(relationship.AcquisitionIntentId)).CurrentValue =
                intentId;
            await db.SaveChangesAsync();
        }
        var billing = new Billing(billingJson);
        var source = new BillingCurrentPackageSource(
            new EmploymentRelationshipService(
                context.Relationships,
                new RecordingRelationshipConstitutionalGateway(),
                NullLogger<EmploymentRelationshipService>.Instance
            ),
            billing,
            new EmploymentContractService(context.Relationships, new Catalog())
        );
        return (source, billing, context);
    }

    private static CustomerBillingAccess Access(
        Wc120FitnessContext context,
        Guid? participant = null
    ) => new(context.TenantId, participant ?? context.ParticipantId, "customer-subject", "corr-1");

    [Fact]
    public async Task The_plan_on_billings_current_period_is_the_hired_package_and_billing_is_called_with_the_callers_role()
    {
        var (source, billing, context) = await RigAsync(
            """{"state":"ACTIVE","plan":{"packageCode":"GROWTH"}}""",
            quotedPackage: "STARTER"
        );

        var package = await source.CurrentAsync(Access(context), context.RelationshipId, default);

        Assert.Equal(new HiredPackage("GROWTH", HiredPackageBases.BillingCurrent), package);
        Assert.Equal(context.TenantId, billing.Caller!.TenantId);
        Assert.Equal(context.RelationshipId, billing.Caller.RelationshipId);
        Assert.Equal("customer-subject", billing.Caller.ActorSubject);
        Assert.Equal("corr-1", billing.Caller.CorrelationId);
        Assert.Equal(
            RelationshipRoleCodec.ToDatabase(RelationshipParticipantRole.Employer),
            billing.Caller.EffectiveRole
        );
    }

    [Fact]
    public async Task Before_billing_starts_the_quote_locked_at_hire_is_used_and_the_basis_says_so()
    {
        var (source, _, context) = await RigAsync(
            """{"state":"NOT_STARTED"}""",
            quotedPackage: "STARTER"
        );

        var package = await source.CurrentAsync(Access(context), context.RelationshipId, default);

        Assert.Equal(
            new HiredPackage("STARTER", HiredPackageBases.QuotedBeforeBillingStarts),
            package
        );
    }

    [Fact]
    public async Task Before_billing_starts_with_no_quote_on_record_there_is_no_package_and_none_is_invented()
    {
        var (source, _, context) = await RigAsync("""{"state":"NOT_STARTED"}""");

        var package = await source.CurrentAsync(Access(context), context.RelationshipId, default);

        Assert.Equal(new HiredPackage(null, HiredPackageBases.NoneOnRecord), package);
    }

    [Fact]
    public async Task A_quote_from_a_trial_intent_is_not_a_hired_package()
    {
        var (source, _, context) = await RigAsync(
            """{"state":"NOT_STARTED"}""",
            quotedPackage: "STARTER",
            mode: "TRIAL"
        );

        var package = await source.CurrentAsync(Access(context), context.RelationshipId, default);

        Assert.Equal(new HiredPackage(null, HiredPackageBases.NoneOnRecord), package);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("[]")]
    [InlineData("""{"state":"ACTIVE"}""")]
    [InlineData("""{"state":"ACTIVE","plan":{"packageCode":""}}""")]
    [InlineData("""{"state":"ACTIVE","plan":{"packageCode":7}}""")]
    public async Task Billing_that_cannot_be_read_is_unreadable_and_never_replaced_by_the_quote(
        string? billingJson
    )
    {
        var (source, _, context) = await RigAsync(billingJson, quotedPackage: "STARTER");

        var package = await source.CurrentAsync(Access(context), context.RelationshipId, default);

        Assert.Equal(new HiredPackage(null, HiredPackageBases.Unreadable), package);
    }

    [Fact]
    public async Task A_caller_who_is_not_an_active_participant_never_reaches_billing()
    {
        var (source, billing, context) = await RigAsync(
            """{"state":"ACTIVE","plan":{"packageCode":"GROWTH"}}"""
        );

        var package = await source.CurrentAsync(
            Access(context, Guid.NewGuid()),
            context.RelationshipId,
            default
        );

        Assert.Equal(new HiredPackage(null, HiredPackageBases.Unreadable), package);
        Assert.Null(billing.Caller);
    }
}
