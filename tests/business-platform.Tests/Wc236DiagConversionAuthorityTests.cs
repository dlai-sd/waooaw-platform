// Architecture-Asset: as-implemented-reference-architecture.md#12.3 | findings F1, F9 | story S2 | desired behaviour (WC236-R005, R021): converted from the batch 3 characterisation
// WC-236 batch 3 (Business Platform), authority side: what the trial side looks like after conversion and whether a hire is refused before payment when it cannot start.
// Tests named R005_ and R021_ assert the desired behaviour; the reservation test keeps its characterisation (ReserveAsync never looks at goals; the goal gate is the mandate).
// Select with: dotnet test --filter "FullyQualifiedName~Wc236DiagConversion".
//
// Interpretation rules applied: a hire relationship existing is not the hired professional being able to act; a trial that Billing calls CONVERTED is not a
// trial that BP has ended; a committed charge is not a ready product.
//
// Levels: REAL TrialEndService, TrialRetentionService, AlertPolicyService, EmploymentRelationshipService, OperationalMandateResolver,
// ActivationOrchestrationService and BillingReasoningReservations over REAL PostgreSQL (the EF model creates the tables; the real init files for context
// facts and the trial retention tables are applied). Substitutions: the Billing owner gateway of TrialEndService (external), the activation billing gateway
// (external) and the offering-usage gateway (external). The goal status constraint is read from the real init file 20b and applied to a probe table.
// Database: WC236_DIAG_NPGSQL (an Npgsql connection string to a throwaway server's superuser) or, when unset, a Testcontainers PostgreSQL.
using System.Reflection;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Npgsql;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;
using Kits = Waooaw.BusinessPlatform.Tests.TrialEndHire;
using OperationalMandateResolverTests = Waooaw.BusinessPlatform.Tests.Conversation.OperationalMandateResolverTests;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc236DiagConversionAuthorityTests(Wc236DiagConversionFixture db)
    : Wc236ConvBase(db),
        IClassFixture<Wc236DiagConversionFixture>
{
    private sealed class StatusOwners(Dictionary<Guid, string> statuses)
        : IRelationshipTrialOwnerGateway
    {
        public List<Guid> Asked { get; } = [];

        public bool IsConfigured => true;

        public Task<WbeTrialEntitlement?> StartWbeTrialAsync(
            Guid c,
            string t,
            string v,
            Guid r,
            Guid k,
            CancellationToken ct,
            TrialIdentityContext? x = null
        ) => Task.FromResult<WbeTrialEntitlement?>(null);

        public Task<WbeTrialStatus?> GetWbeTrialStatusAsync(
            Guid customerId,
            Guid trialId,
            CancellationToken ct
        )
        {
            Asked.Add(trialId);
            return Task.FromResult(
                statuses.TryGetValue(trialId, out var status)
                    ? new WbeTrialStatus(trialId, status)
                    : null
            );
        }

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
            CancellationToken ct
        ) => Task.FromResult<PrTrialWorkflow?>(null);
    }

    private async Task ResetAsync()
    {
        await using var connection = new NpgsqlConnection(Db.ConnectionFor());
        await connection.OpenAsync();
        await Wc236DiagConversionFixture.ExecuteAsync(
            connection,
            "TRUNCATE business.employment_relationships CASCADE; TRUNCATE business.trial_retention, business.trial_hire_links, business.trial_carry_over_links, business.context_facts;"
        );
    }

    private (TrialEndService Service, Kits.MemoryFunnel Funnel) EndService(
        StatusOwners owners,
        bool endHire = true
    )
    {
        var factory = RelationshipFactory();
        var clock = new Wc225Clock(Now);
        var connection = Db.ConnectionFor();
        var funnel = new Kits.MemoryFunnel();
        var retention = new TrialRetentionService(
            new PostgresTrialRetentionStore(connection),
            new PostgresTrialHireLinkStore(connection),
            new Kits.FakeErasure(),
            new TrialFunnelService(funnel, Kits.Kit.Config(), clock),
            Kits.Kit.Retention(90),
            clock,
            NullLogger<TrialRetentionService>.Instance
        );
        var service = new TrialEndService(
            factory,
            owners,
            new EmploymentRelationshipService(
                factory,
                new RecordingRelationshipConstitutionalGateway(),
                NullLogger<EmploymentRelationshipService>.Instance
            ),
            new AlertPolicyService(
                factory,
                Options.Create(new AlertDeliveryOptions()),
                new UnavailableProactiveAllowance(),
                new ClosedAlertWhatsAppSender(),
                clock
            ),
            Kits.Kit.Retention(90),
            clock,
            NullLogger<TrialEndService>.Instance,
            endHire
                ? Kits.Kit.Config((TrialEndHireSwitches.EndHireKey, "true"))
                : Kits.Kit.Config(),
            retention,
            new PostgresTrialHireLinkStore(connection)
        );
        return (service, funnel);
    }

    private async Task<EmploymentRelationshipState> StateOfAsync(Guid relationship)
    {
        await using var context = RelationshipFactory().CreateDbContext();
        return (
            await context
                .EmploymentRelationships.AsNoTracking()
                .SingleAsync(value => value.RelationshipId == relationship)
        ).State;
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 3: the trial side after Billing converted the trial
    // ------------------------------------------------------------------------------------------------------------------------------------

    // R005 (desired behaviour; was the prediction that a converted trial stays TrialActive, is asked about on every poll and never gets a retention mark): when Billing reports the
    // trial CONVERTED the trial-end service closes it (the trial relationship leaves the trial state, so it holds no advisory authority next to the hire) and writes its
    // retention mark, and it is never asked about again.
    [Fact]
    public async Task R005_a_converted_trial_is_closed_and_marked_once_and_never_asked_about_again()
    {
        await ResetAsync();
        var tenant = Guid.NewGuid();
        var (relationship, trialId) = (Guid.NewGuid(), Guid.NewGuid());
        await SeedRelationshipAsync(
            tenant,
            relationship,
            EmploymentRelationshipState.TrialActive,
            trialId,
            Now.AddDays(-1)
        );
        var owners = new StatusOwners(new() { [trialId] = "CONVERTED" });
        var (service, _) = EndService(owners);

        Assert.Equal(1, await service.EndDueTrialsAsync(default));
        Assert.Equal(0, await service.EndDueTrialsAsync(default));
        Assert.Equal(0, await service.EndDueTrialsAsync(default));

        Assert.Equal(EmploymentRelationshipState.Configuring, await StateOfAsync(relationship));
        Assert.Equal([trialId], owners.Asked);
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r AND state = 'RETAINED'",
                ("r", relationship)
            )
        );
    }

    // R005 (desired behaviour; was the prediction that 25 converted trials ahead of an expired one starve it): converted trials leave the trial state when they are closed, so an
    // expired trial is always ended (alert, Configuring, retention mark) however many others converted, and each converted trial is asked about once.
    [Fact]
    public async Task R005_converted_trials_ahead_of_an_expired_one_no_longer_starve_it()
    {
        foreach (var converted in new[] { 25, 24 })
        {
            await ResetAsync();
            var tenant = Guid.NewGuid();
            var convertedIds = new Dictionary<Guid, string>();
            var convertedRelationships = new List<Guid>();
            for (var i = 0; i < converted; i++)
            {
                var (trial, relationship) = (Guid.NewGuid(), Guid.NewGuid());
                convertedIds[trial] = "CONVERTED";
                convertedRelationships.Add(relationship);
                await SeedRelationshipAsync(
                    tenant,
                    relationship,
                    EmploymentRelationshipState.TrialActive,
                    trial,
                    Now.AddDays(-40).AddDays(i)
                );
            }
            var (expiredRelationship, expiredTrial) = (Guid.NewGuid(), Guid.NewGuid());
            await SeedRelationshipAsync(
                tenant,
                expiredRelationship,
                EmploymentRelationshipState.TrialActive,
                expiredTrial,
                Now.AddHours(-1)
            );
            var owners = new StatusOwners(
                new Dictionary<Guid, string>(convertedIds) { [expiredTrial] = "EXPIRED" }
            );
            var (service, _) = EndService(owners);

            var first = await service.EndDueTrialsAsync(default);
            var second = await service.EndDueTrialsAsync(default);

            // 25 ahead fill the first batch (the expired trial is the 26th) and the second poll reaches it; with 24 ahead it is in the first batch.
            Assert.Equal(converted == 25 ? (25, 1) : (25, 0), (first, second));
            Assert.Equal(
                EmploymentRelationshipState.Configuring,
                await StateOfAsync(expiredRelationship)
            );
            Assert.Equal(
                1,
                await CountAsync(
                    "SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r AND state = 'RETAINED'",
                    ("r", expiredRelationship)
                )
            );
            foreach (var relationship in convertedRelationships)
                Assert.Equal(
                    EmploymentRelationshipState.Configuring,
                    await StateOfAsync(relationship)
                );
            Assert.Equal(converted, owners.Asked.Count(id => convertedIds.ContainsKey(id)));
        }
    }

    // R005: a hire that is linked to a trial closes that trial at the next look even before the trial's own expiry, so a closing that failed at payment is retried and the
    // trial never keeps advisory authority next to the hire.
    [Fact]
    public async Task R005_a_trial_linked_to_a_converted_hire_is_closed_before_its_own_expiry()
    {
        await ResetAsync();
        var tenant = Guid.NewGuid();
        var (relationship, trialId, hire) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        await SeedRelationshipAsync(
            tenant,
            relationship,
            EmploymentRelationshipState.TrialActive,
            trialId,
            Now.AddDays(5)
        );
        await new PostgresTrialHireLinkStore(Db.ConnectionFor()).AddAsync(
            new TrialHireLink(
                tenant,
                hire,
                trialId,
                relationship,
                TrialHireLinkKinds.Conversion,
                Now.AddDays(-1)
            ),
            default
        );
        var owners = new StatusOwners(new() { [trialId] = "CONVERTED" });
        var (service, _) = EndService(owners);

        Assert.Equal(1, await service.EndDueTrialsAsync(default));

        Assert.Equal(EmploymentRelationshipState.Configuring, await StateOfAsync(relationship));
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r",
                ("r", relationship)
            )
        );
        // A linked trial Billing still calls ACTIVE (the hire has not paid yet) is left as it is.
        var (waiting, waitingTrial, waitingHire) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        await SeedRelationshipAsync(
            tenant,
            waiting,
            EmploymentRelationshipState.TrialActive,
            waitingTrial,
            Now.AddDays(5)
        );
        await new PostgresTrialHireLinkStore(Db.ConnectionFor()).AddAsync(
            new TrialHireLink(
                tenant,
                waitingHire,
                waitingTrial,
                waiting,
                TrialHireLinkKinds.Conversion,
                Now.AddHours(-2)
            ),
            default
        );
        var (still, _) = EndService(new StatusOwners(new() { [waitingTrial] = "ACTIVE" }));
        Assert.Equal(0, await still.EndDueTrialsAsync(default));
        Assert.Equal(EmploymentRelationshipState.TrialActive, await StateOfAsync(waiting));
    }

    // R005 (desired behaviour; was the prediction that the trial keeps its advisory authority until its own expiry while the hire is active): once the trial is closed at conversion
    // the lifecycle check refuses it (NOT_TRIAL_ACTIVE) even though its binding has not expired, so exactly one authority, the hire, acts for the customer.
    [Fact]
    public async Task R005_the_trial_lifecycle_check_refuses_a_converted_trial_after_it_is_closed_while_the_hire_is_active()
    {
        await ResetAsync();
        var tenant = Guid.NewGuid();
        var (trialRelationship, trialId, hire) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        // The lifecycle check reads the real clock, so the expiry is relative to now.
        await SeedRelationshipAsync(
            tenant,
            trialRelationship,
            EmploymentRelationshipState.TrialActive,
            trialId,
            DateTimeOffset.UtcNow.AddDays(5)
        );
        await SeedRelationshipAsync(tenant, hire, EmploymentRelationshipState.Active);
        await AppendAsync(
            tenant,
            trialRelationship,
            Fact("business.name", "SAID", new { text = "Sharma Dental" }, "msg:1", Now.AddDays(-1))
        );
        var (service, _) = EndService(new StatusOwners(new Dictionary<Guid, string>()));
        await using (var context = RelationshipFactory().CreateDbContext())
        {
            var open = await context
                .EmploymentRelationships.AsNoTracking()
                .SingleAsync(value => value.RelationshipId == trialRelationship);
            Assert.Null(
                (
                    await ConversationSkillCatalogue.CheckTrialLifecycleAsync(
                        context,
                        open,
                        default
                    )
                ).ReasonCode
            );
        }

        Assert.True(
            await service.CloseConvertedTrialAsync(tenant, trialRelationship, trialId, default)
        );
        Assert.True(
            await service.CloseConvertedTrialAsync(tenant, trialRelationship, trialId, default)
        );

        await using var after = RelationshipFactory().CreateDbContext();
        var closed = await after
            .EmploymentRelationships.AsNoTracking()
            .SingleAsync(value => value.RelationshipId == trialRelationship);
        Assert.Equal(
            ConversationSkillReason.NotTrialActive,
            (
                await ConversationSkillCatalogue.CheckTrialLifecycleAsync(after, closed, default)
            ).ReasonCode
        );
        Assert.Equal(EmploymentRelationshipState.Active, await StateOfAsync(hire));
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r",
                ("r", trialRelationship)
            )
        );
        // Conversion removes the trial's authority, never the customer's understanding: its facts stay, the mark is RETAINED (not PURGED) and nothing is erased.
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.context_facts WHERE relationship_id = @r",
                ("r", trialRelationship)
            )
        );
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r AND state = 'RETAINED' AND purged_at IS NULL",
                ("r", trialRelationship)
            )
        );
        // The erase-on-retention setting for converted trials is off unless the Founder sets it: no shipped settings file names it.
        foreach (var file in new[] { "appsettings.json", "appsettings.Development.json" })
            Assert.DoesNotContain(
                "PurgeConvertedTrial",
                File.ReadAllText(RepositoryPaths.Resolve($"src/business-platform/{file}")),
                StringComparison.Ordinal
            );
    }

    // ------------------------------------------------------------------------------------------------------------------------------------

    private async Task<OperationalMandateResolverTests.Fixture> HireFixtureAsync(
        string goalStatus,
        bool verifiedDecision
    )
    {
        var fixture = await OperationalMandateResolverTests.CreateFixtureAsync(
            database: RelationshipFactory()
        );
        await using var context = RelationshipFactory().CreateDbContext();
        await context.Database.ExecuteSqlRawAsync(
            "UPDATE business.relationship_goals SET status = {0} WHERE relationship_id = {1}",
            goalStatus,
            fixture.RelationshipId
        );
        if (!verifiedDecision)
            await context.Database.ExecuteSqlRawAsync(
                "DELETE FROM business.relationship_goal_decisions WHERE relationship_id = {0}",
                fixture.RelationshipId
            );
        return fixture;
    }

    private static Task<OperationalMandateV1> ResolveAsync(
        OperationalMandateResolverTests.Fixture fixture
    ) =>
        new OperationalMandateResolver(fixture.Factory).ResolveAsync(
            fixture.TenantId,
            fixture.ParticipantId,
            fixture.RelationshipId,
            Guid.NewGuid(),
            Guid.NewGuid(),
            "CUSTOMER_PROFILING",
            "Prepare the profile",
            default
        );

    // R021 (desired behaviour; was the diagnostic prediction): the mandate accepts goal status ACCEPTED with a VERIFIED decision for the same goal version and skill.
    // PROPOSED or a missing decision is refused; confirmation moves a PROPOSED goal to ACCEPTED in the same step.
    [Fact]
    public async Task R021_an_accepted_goal_with_a_verified_decision_gives_a_mandate_and_proposed_or_undecided_goals_do_not()
    {
        var control = await HireFixtureAsync("ACCEPTED", verifiedDecision: true);
        var resolved = await ResolveAsync(control);
        Assert.Equal("LIVE", resolved.EngagementMode);
        Assert.Equal("ACTIVE", resolved.RelationshipLifecycle);

        foreach (
            var (status, decision) in new[]
            {
                ("PROPOSED", false),
                ("PROPOSED", true),
                ("ACCEPTED", false),
                ("EDITED", true),
                ("REJECTED", true),
            }
        )
        {
            var hire = await HireFixtureAsync(status, decision);
            var refusal = await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
                ResolveAsync(hire)
            );
            Assert.Equal(ConversationRefusalReason.GoalNotVerified, refusal.Reason);
        }
        // Confirmation accepts a PROPOSED goal in the same save as the decision, without touching the goal version.
        var service = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/RelationshipConfigurationService.cs"
            )
        );
        Assert.Contains("goal.Status = \"ACCEPTED\"", service, StringComparison.Ordinal);
        Assert.DoesNotContain("item.Status = \"ACTIVE\"", service, StringComparison.Ordinal);
    }

    // R021: the words one component requires are words another can write.
    [Fact]
    public async Task R021_the_real_goal_status_constraint_accepts_the_word_the_mandate_resolver_requires()
    {
        var init = File.ReadAllText(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/20b-ae01-context-configuration.sql"
            )
        );
        var list = Regex
            .Match(init, @"relationship_goals_status_check\s*CHECK \(status IN \(([^)]*)\)\)")
            .Groups[1]
            .Value;
        Assert.Equal("'PROPOSED', 'ACCEPTED', 'EDITED', 'REJECTED', 'DEFERRED', 'RETIRED'", list);
        var resolver = File.ReadAllText(
            RepositoryPaths.Resolve("src/business-platform/Services/OperationalMandateResolver.cs")
        );
        Assert.Matches(
            @"RelationshipGoals\.AsNoTracking\(\)\s*\.SingleOrDefaultAsync\([^;]*value\.Status == ""ACCEPTED""",
            resolver
        );
        Assert.DoesNotMatch(
            @"RelationshipGoals\.AsNoTracking\(\)\s*\.SingleOrDefaultAsync\([^;]*value\.Status == ""ACTIVE""",
            resolver
        );

        await using var connection = new NpgsqlConnection(Db.ConnectionFor());
        await connection.OpenAsync();
        await Wc236DiagConversionFixture.ExecuteAsync(
            connection,
            $"CREATE TEMP TABLE goal_status_probe (status varchar(16) NOT NULL CHECK (status IN ({list})))"
        );
        await Wc236DiagConversionFixture.ExecuteAsync(
            connection,
            "INSERT INTO goal_status_probe VALUES ('PROPOSED'), ('ACCEPTED')"
        );
        var refused = await Assert.ThrowsAsync<PostgresException>(() =>
            Wc236DiagConversionFixture.ExecuteAsync(
                connection,
                "INSERT INTO goal_status_probe VALUES ('ACTIVE')"
            )
        );
        Assert.Equal("23514", refused.SqlState);
    }

    // R021: what the customer reads when the mandate is refused names a step the customer can take. Since confirmation now accepts the goal in the same step as its
    // verification (and a hire is refused before payment when it cannot start), the named step (confirm a goal) is the one that unblocks the hire.
    [Fact]
    public void R021_the_customer_is_told_to_confirm_a_goal_when_the_goal_is_not_verified()
    {
        var title = typeof(ChannelNeutralConversationController).GetMethod(
            "PrerequisiteTitle",
            BindingFlags.NonPublic | BindingFlags.Static
        )!;
        Assert.Equal(
            "Your professional needs a verified goal before it can answer. Finish your business profile and confirm a goal first.",
            title.Invoke(null, [ConversationRefusalReason.GoalNotVerified])
        );
        var controller = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Controllers/ChannelNeutralConversationController.cs"
            )
        );
        Assert.Matches(
            @"catch \(OperationalMandateUnavailableException exception\)\s*\{\s*return Conflict\(\s*ProblemBody\(\s*StatusCodes\.Status409Conflict,\s*""CONVERSATION_STATE_CONFLICT""",
            controller
        );
    }

    // PREDICTION (12.3 Memory, last bullet): a first hired turn additionally needs a reasoning reservation, which needs the loop switch (off by default).
    // ACTUAL refinement: ReserveAsync itself does not look at the goal. With the switch on and an ACTIVE LIVE mandate it reserves; the goal gate is the mandate resolver upstream.
    // So "switch on but goal unverified" never reaches ReserveAsync: the gateway receives an already resolved mandate.
    // INVARIANT: default settings leave the hired turn to the delivered planner/journey path, with no call to Billing.
    [Fact]
    public async Task S4_reserve_returns_null_with_no_billing_call_on_default_settings_and_does_not_know_about_goals_when_the_switch_is_on()
    {
        var mandate = Wc225Kit.Mandate(Guid.NewGuid(), Guid.NewGuid());
        var off = new Wc225Billing { Maximum = 3 };
        var reservationsOff = new BillingReasoningReservations(
            off,
            new InMemoryReasoningReservationLedger(new Wc225Clock(Now)),
            Wc225Kit.Config(),
            new Wc225Clock(Now)
        );
        Assert.Null(await reservationsOff.ReserveAsync(mandate, Guid.NewGuid(), default));
        Assert.Empty(off.ByExecution);

        var on = new Wc225Billing { Maximum = 3 };
        var reservationsOn = new BillingReasoningReservations(
            on,
            new InMemoryReasoningReservationLedger(new Wc225Clock(Now)),
            Wc225Kit.BothOn(),
            new Wc225Clock(Now)
        );
        Assert.NotNull(await reservationsOn.ReserveAsync(mandate, Guid.NewGuid(), default));
        Assert.Single(on.ByExecution);

        var gateway = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/HttpConversationExecutionGateway.cs"
            )
        );
        Assert.DoesNotContain("IOperationalMandateResolver", gateway, StringComparison.Ordinal);
        var conversation = File.ReadAllText(
            RepositoryPaths.Resolve("src/business-platform/Services/ConversationService.cs")
        );
        Assert.Contains(
            "await _mandateResolver.ResolveAsync(",
            conversation,
            StringComparison.Ordinal
        );
    }

    private sealed class RecordingBilling(int failFirst = 0) : IActivationBillingGateway
    {
        public int Calls { get; private set; }

        public List<ActivationBillingRequest> Requests { get; } = [];

        public Task<ActivationBillingOutcome> ActivatePaidSubscriptionAsync(
            ActivationBillingRequest request,
            CancellationToken cancellationToken
        )
        {
            Calls++;
            Requests.Add(request);
            if (Calls <= failFirst)
                throw new ActivationOwnerUnavailableException("injected: Billing is unreachable");
            return Task.FromResult(new ActivationBillingOutcome(Guid.NewGuid(), "ACTIVE"));
        }
    }

    private sealed class RecordingPayments : IRelationshipPaymentGateway
    {
        public int Calls { get; private set; }

        public Task<HostedOnboardingOrder> CreateOrderAsync(
            ContractLinkedOnboardingOrderRequest request,
            CancellationToken cancellationToken
        )
        {
            Calls++;
            throw new InvalidOperationException("an order must not be created");
        }

        public Task<RelationshipCheckoutOutcome> CreateCheckoutAsync(
            ContractLinkedCheckoutRequest request,
            CancellationToken cancellationToken
        )
        {
            Calls++;
            throw new InvalidOperationException("a checkout must not be created");
        }

        public Task<RelationshipCheckoutOutcome> ReconcileCheckoutAsync(
            ContractLinkedCheckoutReconciliation request,
            CancellationToken cancellationToken
        )
        {
            Calls++;
            throw new InvalidOperationException("nothing is reconciled");
        }
    }

    private sealed class AllowOfferability : IOfferabilityGuard
    {
        public Task RequireEligibleAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken cancellationToken
        ) => Task.CompletedTask;
    }

    private const string ReadyTermsJson =
        """{"Currency":"INR","GrossAmountInrPaise":118000,"GstAmountInrPaise":18000,"Cadence":"MONTHLY","SubscriptionTerms":"Monthly","AdSpendTreatment":"Separate","CancellationAndRefundTerms":"Cancel any time","OfferingId":"offering-1","BundleTier":"STARTER","QuoteVersion":"q1","RenewalConsequence":"Renews monthly"}""";

    private async Task<(
        OperationalMandateResolverTests.Fixture Fixture,
        Guid Contract,
        Guid Acceptance,
        Guid Authority
    )> PendingPaymentAsync(
        bool binding = true,
        bool commercialTerms = true,
        string goalStatus = "ACCEPTED"
    )
    {
        var fixture = await OperationalMandateResolverTests.CreateFixtureAsync(
            includeRuntimeBinding: binding,
            database: RelationshipFactory()
        );
        await using var context = RelationshipFactory().CreateDbContext();
        await context.Database.ExecuteSqlRawAsync(
            "UPDATE business.relationship_goals SET status = {0} WHERE relationship_id = {1}",
            goalStatus,
            fixture.RelationshipId
        );
        if (commercialTerms)
            await context.Database.ExecuteSqlRawAsync(
                "UPDATE business.employment_contract_versions SET price_tax_summary_json = {0}::jsonb WHERE relationship_id = {1}",
                ReadyTermsJson,
                fixture.RelationshipId
            );
        var relationship = await context.EmploymentRelationships.SingleAsync(value =>
            value.RelationshipId == fixture.RelationshipId
        );
        relationship.State = EmploymentRelationshipState.ContractAcceptedPendingPayment;
        await context.SaveChangesAsync();
        var acceptance = (
            await context
                .ContractAcceptances.AsNoTracking()
                .SingleAsync(value => value.RelationshipId == fixture.RelationshipId)
        ).AcceptanceId;
        return (
            fixture,
            relationship.AcceptedContractId!.Value,
            acceptance,
            relationship.AuthoritySnapshotId!.Value
        );
    }

    private PurchaseReadinessService Readiness(
        bool enabled = true,
        IPromptLayerStore? layers = null,
        IConversationExecutionGateway? execution = null
    ) =>
        new(
            new OperationalMandateResolver(RelationshipFactory()),
            enabled
                ? Kits.Kit.Config((PurchaseReadinessService.EnabledKey, "true"))
                : Kits.Kit.Config(),
            layers,
            execution
        );

    private ActivationOrchestrationService Activation(
        RecordingBilling billing,
        ITrialHireLinkStore? links = null,
        TrialEndService? trialEnd = null
    )
    {
        var constitutional = new RecordingRelationshipConstitutionalGateway();
        var relationships = new EmploymentRelationshipService(
            RelationshipFactory(),
            constitutional,
            NullLogger<EmploymentRelationshipService>.Instance
        );
        return new ActivationOrchestrationService(
            RelationshipFactory(),
            relationships,
            constitutional,
            billing,
            new AllowOfferability(),
            null,
            links,
            trialEnd
        );
    }

    private static ActivationRequest ActivationRequestFor(
        (
            OperationalMandateResolverTests.Fixture Fixture,
            Guid Contract,
            Guid Acceptance,
            Guid Authority
        ) pending,
        string payment = "pay_wc236"
    ) =>
        new(
            pending.Fixture.TenantId,
            pending.Fixture.RelationshipId,
            pending.Fixture.ParticipantId,
            pending.Contract,
            1,
            pending.Acceptance,
            payment,
            Guid.NewGuid(),
            pending.Authority,
            Guid.NewGuid()
        );

    // R021: readiness before payment covers the PURCHASED CAPABILITIES: the admission and its current revision, an exact active runtime binding and operational authority for every
    // purchased skill, the published instruction asset each binding pins, the availability of execution, and the commercial configuration of the accepted offering. It is off
    // unless the setting says so, and it reads only (the existing mandate readiness is the base).
    [Fact]
    public async Task R021_purchase_readiness_reads_binding_published_asset_execution_and_commercial_configuration()
    {
        var ready = await PendingPaymentAsync();
        await Readiness()
            .RequireReadyAsync(
                ready.Fixture.TenantId,
                ready.Fixture.ParticipantId,
                ready.Fixture.RelationshipId,
                default
            );
        var purchase = await new OperationalMandateResolver(
            RelationshipFactory()
        ).GetPurchaseReadinessAsync(
            ready.Fixture.TenantId,
            ready.Fixture.ParticipantId,
            ready.Fixture.RelationshipId,
            default
        );
        Assert.True(purchase.Ready);
        Assert.Equal("CUSTOMER_PROFILING", Assert.Single(purchase.Bindings).SkillId);

        // An instruction asset that is not published (the binding's pinned prompt version does not name a published layer) refuses the purchase.
        var layers = new Moq.Mock<IPromptLayerStore>();
        var asset = await Assert.ThrowsAsync<PurchaseNotReadyException>(() =>
            Readiness(layers: layers.Object)
                .RequireReadyAsync(
                    ready.Fixture.TenantId,
                    ready.Fixture.ParticipantId,
                    ready.Fixture.RelationshipId,
                    default
                )
        );
        Assert.Contains(
            asset.Reasons,
            reason =>
                reason.Contains("instruction asset that is not published", StringComparison.Ordinal)
        );

        // Execution that is not configured refuses it.
        var execution = await Assert.ThrowsAsync<PurchaseNotReadyException>(() =>
            Readiness(execution: new UnconfiguredConversationExecutionGateway())
                .RequireReadyAsync(
                    ready.Fixture.TenantId,
                    ready.Fixture.ParticipantId,
                    ready.Fixture.RelationshipId,
                    default
                )
        );
        Assert.Contains("Execution is unavailable.", execution.Reasons);

        // No exact active runtime binding, and no commercial configuration, each refuse it; with the setting off nothing changes.
        var unbound = await PendingPaymentAsync(binding: false);
        var binding = await Assert.ThrowsAsync<PurchaseNotReadyException>(() =>
            Readiness()
                .RequireReadyAsync(
                    unbound.Fixture.TenantId,
                    unbound.Fixture.ParticipantId,
                    unbound.Fixture.RelationshipId,
                    default
                )
        );
        Assert.Contains(
            binding.Reasons,
            reason => reason.Contains("exact active runtime binding", StringComparison.Ordinal)
        );
        var unpriced = await PendingPaymentAsync(commercialTerms: false);
        var terms = await Assert.ThrowsAsync<PurchaseNotReadyException>(() =>
            Readiness()
                .RequireReadyAsync(
                    unpriced.Fixture.TenantId,
                    unpriced.Fixture.ParticipantId,
                    unpriced.Fixture.RelationshipId,
                    default
                )
        );
        Assert.Contains(
            terms.Reasons,
            reason => reason.Contains("commercial configuration", StringComparison.Ordinal)
        );
        await Readiness(enabled: false)
            .RequireReadyAsync(
                unbound.Fixture.TenantId,
                unbound.Fixture.ParticipantId,
                unbound.Fixture.RelationshipId,
                default
            );
    }

    // R021: no order or capture is created for an offering that cannot be delivered. The payment service refuses first with a typed exception the controller maps to a plain
    // customer message, on both routes that create an order.
    [Fact]
    public async Task R021_no_order_or_capture_is_created_for_an_offering_that_is_not_ready()
    {
        var unbound = await PendingPaymentAsync(binding: false);
        var payments = new RecordingPayments();
        var service = new RelationshipPaymentService(
            RelationshipFactory(),
            new RecordingRelationshipConstitutionalGateway(),
            payments,
            Readiness()
        );
        var assurance = new ContractPortalAssurance(true, DateTimeOffset.UtcNow);

        await Assert.ThrowsAsync<PurchaseNotReadyException>(() =>
            service.CreateCheckoutAsync(
                unbound.Fixture.TenantId,
                unbound.Fixture.RelationshipId,
                unbound.Fixture.ParticipantId,
                1,
                Guid.NewGuid(),
                new CheckoutProceedRequest("CONFIRM_CHECKOUT_AND_RENEWAL_TERMS"),
                assurance,
                Guid.NewGuid(),
                default
            )
        );
        await Assert.ThrowsAsync<PurchaseNotReadyException>(() =>
            service.CreateOnboardingOrderAsync(
                unbound.Fixture.TenantId,
                unbound.Fixture.RelationshipId,
                unbound.Fixture.ParticipantId,
                1,
                new PaymentProceedRequest("STARTER", 118000, 0, "PROCEED_TO_RAZORPAY"),
                assurance,
                Guid.NewGuid(),
                default
            )
        );

        Assert.Equal(0, payments.Calls);
        var controller = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Controllers/EmploymentRelationshipsController.cs"
            )
        );
        Assert.Contains("catch (PurchaseNotReadyException)", controller, StringComparison.Ordinal);
        Assert.Contains("PURCHASE_NOT_READY", controller, StringComparison.Ordinal);
        Assert.DoesNotContain("exception.Reasons", controller, StringComparison.Ordinal);
        // The switch is the Demo-qualification gate: off unless set, and no shipped settings file enables it (enabling follows the qualification procedure in the evidence record).
        foreach (var file in new[] { "appsettings.json", "appsettings.Development.json" })
            Assert.DoesNotContain(
                PurchaseReadinessService.EnabledKey.Split(':')[0],
                File.ReadAllText(RepositoryPaths.Resolve($"src/business-platform/{file}")),
                StringComparison.Ordinal
            );
    }

    // R021 readiness-to-activation race: the purchase was ready when the order was made, then the binding was superseded before the activation ran. The money is already captured,
    // so the activation completes (the customer is Active and Billing is called once for one intent): there is no capture without an activation. The lost readiness is visible
    // to the operator through the same readiness read, and the first turn is refused by the mandate, never silently answered.
    [Fact]
    public async Task R021_a_binding_lost_between_readiness_and_activation_leaves_a_consistent_paid_hire_and_a_visible_reason()
    {
        var pending = await PendingPaymentAsync();
        await Readiness()
            .RequireReadyAsync(
                pending.Fixture.TenantId,
                pending.Fixture.ParticipantId,
                pending.Fixture.RelationshipId,
                default
            );
        await using (var context = RelationshipFactory().CreateDbContext())
            await context.Database.ExecuteSqlRawAsync(
                "UPDATE business.agent_skill_runtime_bindings SET superseded_at = now() WHERE tenant_id = {0}",
                pending.Fixture.TenantId
            );
        var billing = new RecordingBilling();

        var outcome = await Activation(billing)
            .ActivateAsync(ActivationRequestFor(pending), default);

        Assert.Equal("SUCCEEDED", outcome.Status);
        Assert.Equal(1, billing.Calls);
        Assert.Equal(
            EmploymentRelationshipState.Active,
            await StateOfAsync(pending.Fixture.RelationshipId)
        );
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.activation_intents WHERE relationship_id = @r",
                ("r", pending.Fixture.RelationshipId)
            )
        );
        var after = await new OperationalMandateResolver(
            RelationshipFactory()
        ).GetPurchaseReadinessAsync(
            pending.Fixture.TenantId,
            pending.Fixture.ParticipantId,
            pending.Fixture.RelationshipId,
            default
        );
        Assert.False(after.Ready);
        Assert.Contains(
            after.BlockedReasons,
            reason => reason.Contains("exact active runtime binding", StringComparison.Ordinal)
        );
        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            ResolveAsync(pending.Fixture)
        );
    }

    // R021 partial-activation recovery: Billing is unreachable on the first attempt. The activation intent is kept retryable (no capture/activation split: the relationship stays
    // ActivationPending, never Active without Billing), and the retry with the same payment reference completes it once: one intent, the same payment reference and intent id.
    [Fact]
    public async Task R021_an_activation_that_fails_at_billing_is_retryable_and_the_retry_completes_it_once()
    {
        var pending = await PendingPaymentAsync();
        var billing = new RecordingBilling(failFirst: 1);
        var activation = Activation(billing);
        var request = ActivationRequestFor(pending, "pay_wc236_retry");

        await Assert.ThrowsAsync<ActivationOwnerUnavailableException>(() =>
            activation.ActivateAsync(request, default)
        );

        Assert.Equal(
            EmploymentRelationshipState.ActivationPending,
            await StateOfAsync(pending.Fixture.RelationshipId)
        );
        Assert.Equal(
            "FAILED_RETRYABLE",
            (string)
                (
                    await RowsAsync(
                        "SELECT status FROM business.activation_intents WHERE relationship_id = @r",
                        ("r", pending.Fixture.RelationshipId)
                    )
                )[0][0]!
        );

        var outcome = await activation.ActivateAsync(request, default);

        Assert.Equal("SUCCEEDED", outcome.Status);
        Assert.Equal(2, billing.Calls);
        Assert.Equal(
            EmploymentRelationshipState.Active,
            await StateOfAsync(pending.Fixture.RelationshipId)
        );
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.activation_intents WHERE relationship_id = @r",
                ("r", pending.Fixture.RelationshipId)
            )
        );
        Assert.Single(billing.Requests.Select(item => item.ActivationIntentId).Distinct());
        Assert.Equal(
            ["pay_wc236_retry"],
            billing.Requests.Select(item => item.PaymentReference).Distinct().ToArray()
        );
    }

    // R005: the activation of a hire that came from a trial hands Billing the exact trial it validated and linked, and closes that trial afterwards; a hire with no trial sends none.
    [Fact]
    public async Task R005_activation_passes_the_linked_trial_identity_to_billing_and_closes_that_trial()
    {
        await ResetAsync();
        var pending = await PendingPaymentAsync();
        var (trialRelationship, trialId) = (Guid.NewGuid(), Guid.NewGuid());
        await SeedRelationshipAsync(
            pending.Fixture.TenantId,
            trialRelationship,
            EmploymentRelationshipState.TrialActive,
            trialId,
            Now.AddDays(5)
        );
        var links = new PostgresTrialHireLinkStore(Db.ConnectionFor());
        await links.AddAsync(
            new TrialHireLink(
                pending.Fixture.TenantId,
                pending.Fixture.RelationshipId,
                trialId,
                trialRelationship,
                TrialHireLinkKinds.Conversion,
                Now.AddDays(-1)
            ),
            default
        );
        var billing = new RecordingBilling();
        var (trialEnd, _) = EndService(new StatusOwners(new Dictionary<Guid, string>()));

        await Activation(billing, links, trialEnd)
            .ActivateAsync(ActivationRequestFor(pending, "pay_wc236_trial"), default);

        Assert.Equal(trialId, Assert.Single(billing.Requests).FromTrialId);
        Assert.Equal(
            EmploymentRelationshipState.Active,
            await StateOfAsync(pending.Fixture.RelationshipId)
        );
        Assert.Equal(
            EmploymentRelationshipState.Configuring,
            await StateOfAsync(trialRelationship)
        );
        Assert.Equal(
            1,
            await CountAsync(
                "SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r AND trial_id = @t",
                ("r", trialRelationship),
                ("t", trialId)
            )
        );

        var direct = await PendingPaymentAsync();
        var directBilling = new RecordingBilling();
        await Activation(directBilling, links, trialEnd)
            .ActivateAsync(ActivationRequestFor(direct, "pay_wc236_direct"), default);
        Assert.Null(Assert.Single(directBilling.Requests).FromTrialId);
    }

    // R021: confirmation accepts the proposed goal and records the VERIFIED decision in one step, binding the same goal version and the same skill; the mandate then resolves.
    // The tables here are created by the EF model of the real entities; the goal status word and its constraint are asserted against the real init file in
    // R021_the_real_goal_status_constraint_accepts_the_word_the_mandate_resolver_requires.
    [Fact]
    public async Task R021_confirmation_accepts_the_goal_and_records_the_verified_decision_in_one_step_and_the_mandate_then_resolves()
    {
        var fixture = await HireFixtureAsync("PROPOSED", verifiedDecision: false);
        RelationshipGoal goal;
        int stateVersion;
        await using (var context = RelationshipFactory().CreateDbContext())
        {
            goal = await context
                .RelationshipGoals.AsNoTracking()
                .SingleAsync(value => value.RelationshipId == fixture.RelationshipId);
            stateVersion = (
                await context
                    .EmploymentRelationships.AsNoTracking()
                    .SingleAsync(value => value.RelationshipId == fixture.RelationshipId)
            ).StateVersion;
        }
        var goalVersion = RelationshipConfigurationService.GetGoalVersion(goal);
        await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() =>
            ResolveAsync(fixture)
        );
        var service = new RelationshipConfigurationService(
            RelationshipFactory(),
            new RecordingRelationshipConstitutionalGateway()
        );

        await service.VerifyGoalAsync(
            fixture.TenantId,
            fixture.RelationshipId,
            fixture.ParticipantId,
            Guid.NewGuid(),
            new string('a', 64),
            $"relationship-{stateVersion}",
            goalVersion,
            goal.GoalId,
            goalVersion,
            "VERIFIED",
            null,
            Guid.NewGuid(),
            default
        );

        await using var check = RelationshipFactory().CreateDbContext();
        var stored = await check
            .RelationshipGoals.AsNoTracking()
            .SingleAsync(value => value.RelationshipId == fixture.RelationshipId);
        var decision = await check
            .RelationshipGoalDecisions.AsNoTracking()
            .SingleAsync(value => value.RelationshipId == fixture.RelationshipId);
        Assert.Equal("ACCEPTED", stored.Status);
        Assert.Equal("VERIFIED", decision.Decision);
        Assert.Equal(goalVersion, RelationshipConfigurationService.GetGoalVersion(stored));
        Assert.Equal(goalVersion, decision.GoalVersion);
        Assert.Equal("CUSTOMER_PROFILING", decision.SkillId);
        Assert.Equal("LIVE", (await ResolveAsync(fixture)).EngagementMode);
    }
}
