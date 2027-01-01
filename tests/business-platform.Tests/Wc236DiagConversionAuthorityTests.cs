// Architecture-Asset: as-implemented-reference-architecture.md#12.3 | findings F1, F9 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
// WC-236 diagnostic batch 3 (Business Platform), authority side: what the trial side looks like after conversion (scenario 3) and whether the hired
// professional can act (scenario 4). CHARACTERISATION tests against the UNCHANGED code; each carries its PREDICTION (reference architecture section 12.3)
// and INVARIANT. Select with: dotnet test --filter "FullyQualifiedName~Wc236DiagConversion".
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
    private sealed class StatusOwners(Dictionary<Guid, string> statuses) : IRelationshipTrialOwnerGateway
    {
        public List<Guid> Asked { get; } = [];

        public bool IsConfigured => true;

        public Task<WbeTrialEntitlement?> StartWbeTrialAsync(Guid c, string t, string v, Guid r, Guid k, CancellationToken ct, TrialIdentityContext? x = null) =>
            Task.FromResult<WbeTrialEntitlement?>(null);

        public Task<WbeTrialStatus?> GetWbeTrialStatusAsync(Guid customerId, Guid trialId, CancellationToken ct)
        {
            Asked.Add(trialId);
            return Task.FromResult(statuses.TryGetValue(trialId, out var status) ? new WbeTrialStatus(trialId, status) : null);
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

    private (TrialEndService Service, Kits.MemoryFunnel Funnel) EndService(StatusOwners owners, bool endHire = true)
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
            new EmploymentRelationshipService(factory, new RecordingRelationshipConstitutionalGateway(), NullLogger<EmploymentRelationshipService>.Instance),
            new AlertPolicyService(factory, Options.Create(new AlertDeliveryOptions()), new UnavailableProactiveAllowance(), new ClosedAlertWhatsAppSender(), clock),
            Kits.Kit.Retention(90),
            clock,
            NullLogger<TrialEndService>.Instance,
            endHire ? Kits.Kit.Config((TrialEndHireSwitches.EndHireKey, "true")) : Kits.Kit.Config(),
            retention
        );
        return (service, funnel);
    }

    private async Task<EmploymentRelationshipState> StateOfAsync(Guid relationship)
    {
        await using var context = RelationshipFactory().CreateDbContext();
        return (await context.EmploymentRelationships.AsNoTracking().SingleAsync(value => value.RelationshipId == relationship)).State;
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 3: the trial side after Billing converted the trial
    // ------------------------------------------------------------------------------------------------------------------------------------

    // PREDICTION (12.3 Authority and the trial side): the trial relationship stays TrialActive after Billing converts the trial; TrialEndService skips a CONVERTED trial on
    // every poll; no retention mark is written for it; it keeps its own advisory authority until its own expiry.
    // INVARIANT: after conversion exactly one authority (the hire) should act for the customer; the converted trial should be closed and marked.
    [Fact]
    public async Task S3_a_converted_trial_stays_trial_active_is_asked_about_on_every_poll_and_never_gets_a_retention_mark()
    {
        await ResetAsync();
        var tenant = Guid.NewGuid();
        var (relationship, trialId) = (Guid.NewGuid(), Guid.NewGuid());
        await SeedRelationshipAsync(tenant, relationship, EmploymentRelationshipState.TrialActive, trialId, Now.AddDays(-1));
        var owners = new StatusOwners(new() { [trialId] = "CONVERTED" });
        var (service, _) = EndService(owners);

        Assert.Equal(0, await service.EndDueTrialsAsync(default));
        Assert.Equal(0, await service.EndDueTrialsAsync(default));
        Assert.Equal(0, await service.EndDueTrialsAsync(default));

        Assert.Equal(EmploymentRelationshipState.TrialActive, await StateOfAsync(relationship));
        Assert.Equal([trialId, trialId, trialId], owners.Asked);
        Assert.Equal(0, await CountAsync("SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r", ("r", relationship)));
        // BP does nothing to the trial relationship when the hire is acquired: the continuation never reads the trial relationship id of the check.
        var controller = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Controllers/AcquisitionController.cs"));
        Assert.DoesNotContain("fromTrial.Binding", controller, StringComparison.Ordinal);
    }

    // PREDICTION (12.3): converted trials stay in the ordered query of 25 and can crowd an EXPIRED trial out; "26+ converted trials".
    // ACTUAL refinement: 25 converted trials whose ExpiresAt precedes the expired one are enough (the batch is 25, ordered by ExpiresAt ascending); with 24 the
    // expired trial is the 25th and is ended. The converted ones are asked about, forever, on every poll.
    // INVARIANT: an expired trial must end (alert, Configuring, retention mark) no matter how many others converted.
    [Fact]
    public async Task S3_twenty_five_converted_trials_ahead_of_it_starve_an_expired_trial_and_twenty_four_do_not()
    {
        foreach (var (converted, expectedEnded) in new[] { (25, 0), (24, 1) })
        {
            await ResetAsync();
            var tenant = Guid.NewGuid();
            var convertedIds = new Dictionary<Guid, string>();
            for (var i = 0; i < converted; i++)
            {
                var trial = Guid.NewGuid();
                convertedIds[trial] = "CONVERTED";
                await SeedRelationshipAsync(tenant, Guid.NewGuid(), EmploymentRelationshipState.TrialActive, trial, Now.AddDays(-40).AddDays(i));
            }
            var (expiredRelationship, expiredTrial) = (Guid.NewGuid(), Guid.NewGuid());
            await SeedRelationshipAsync(tenant, expiredRelationship, EmploymentRelationshipState.TrialActive, expiredTrial, Now.AddHours(-1));
            var statuses = new Dictionary<Guid, string>(convertedIds) { [expiredTrial] = "EXPIRED" };
            var owners = new StatusOwners(statuses);
            var (service, _) = EndService(owners);

            var endedFirst = await service.EndDueTrialsAsync(default);
            var endedAgain = await service.EndDueTrialsAsync(default);

            Assert.Equal(expectedEnded, endedFirst);
            Assert.Equal(0, endedAgain);
            if (expectedEnded == 0)
            {
                // Starved: the expired trial is never even asked about, in any poll; it is still a trial with no alert and no retention mark.
                Assert.DoesNotContain(expiredTrial, owners.Asked);
                Assert.Equal(EmploymentRelationshipState.TrialActive, await StateOfAsync(expiredRelationship));
                Assert.Equal(0, await CountAsync("SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r", ("r", expiredRelationship)));
                Assert.Equal(50, owners.Asked.Count);
                Assert.Equal(25, owners.Asked.Distinct().Count());
            }
            else
            {
                Assert.Equal(EmploymentRelationshipState.Configuring, await StateOfAsync(expiredRelationship));
                Assert.Equal(1, await CountAsync("SELECT count(*) FROM business.trial_retention WHERE trial_relationship_id = @r AND state = 'RETAINED'", ("r", expiredRelationship)));
            }
        }
    }

    // PREDICTION (12.3): the trial keeps its advisory authority until its own expiry: the conversation lifecycle check reads only the local binding. Trial and hire authority coexist.
    // INVARIANT: the trial's advisory authority should end when the customer hires.
    [Fact]
    public async Task S3_the_trial_lifecycle_check_still_grants_a_converted_trial_until_its_own_expiry_while_the_hire_is_active()
    {
        await ResetAsync();
        var tenant = Guid.NewGuid();
        var (trialRelationship, trialId, hire) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        // The lifecycle check reads the real clock, so the expiry is relative to now.
        await SeedRelationshipAsync(tenant, trialRelationship, EmploymentRelationshipState.TrialActive, trialId, DateTimeOffset.UtcNow.AddDays(5));
        await SeedRelationshipAsync(tenant, hire, EmploymentRelationshipState.Active);
        var method = typeof(ConversationSkillCatalogue).GetMethod("CheckTrialLifecycleAsync", BindingFlags.NonPublic | BindingFlags.Static)!;
        // It takes the database context and the relationship: there is no parameter through which the trial's Billing status could reach it.
        Assert.Equal([typeof(EmploymentRelationshipDbContext), typeof(EmploymentRelationship), typeof(CancellationToken)], method.GetParameters().Select(p => p.ParameterType).ToArray());

        await using var context = RelationshipFactory().CreateDbContext();
        var trialRow = await context.EmploymentRelationships.AsNoTracking().SingleAsync(value => value.RelationshipId == trialRelationship);
        var granted = await ConversationSkillCatalogue.CheckTrialLifecycleAsync(context, trialRow, default);

        Assert.Null(granted.ReasonCode);
        Assert.Equal(EmploymentRelationshipState.Active, await StateOfAsync(hire));
        Assert.Equal(EmploymentRelationshipState.TrialActive, await StateOfAsync(trialRelationship));

        // Only the binding's own expiry ends it (the reason code is then TRIAL_EXPIRED), whatever Billing says.
        var binding = await context.RelationshipTrialBindings.SingleAsync(value => value.RelationshipId == trialRelationship);
        binding.ExpiresAt = DateTimeOffset.UtcNow.AddMinutes(-1);
        await context.SaveChangesAsync();
        var expired = await ConversationSkillCatalogue.CheckTrialLifecycleAsync(context, trialRow, default);
        Assert.Equal(ConversationSkillReason.TrialExpired, expired.ReasonCode);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // Scenario 4: hire readiness
    // ------------------------------------------------------------------------------------------------------------------------------------

    private async Task<OperationalMandateResolverTests.Fixture> HireFixtureAsync(string goalStatus, bool verifiedDecision)
    {
        var fixture = await OperationalMandateResolverTests.CreateFixtureAsync(database: RelationshipFactory());
        await using var context = RelationshipFactory().CreateDbContext();
        await context.Database.ExecuteSqlRawAsync("UPDATE business.relationship_goals SET status = {0} WHERE relationship_id = {1}", goalStatus, fixture.RelationshipId);
        if (!verifiedDecision)
            await context.Database.ExecuteSqlRawAsync("DELETE FROM business.relationship_goal_decisions WHERE relationship_id = {0}", fixture.RelationshipId);
        return fixture;
    }

    private static Task<OperationalMandateV1> ResolveAsync(OperationalMandateResolverTests.Fixture fixture) =>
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

    // PREDICTION (12.3 Authority): a hire mandate needs state Active, the accepted contract and authority snapshot, an ACTIVE admission, a matching runtime binding and
    // an ACTIVE goal with a VERIFIED decision. A trial hire's goal is PROPOSED until the owner confirms, so the full mandate is blocked (GoalNotVerified).
    // ACTUAL refinement: confirming does not help. VerifyGoalAsync only appends a decision; the goal's status stays PROPOSED (or ACCEPTED for a direct hire), and the resolver
    // requires the status word ACTIVE, which nothing writes (see the schema test).
    // INVARIANT: a confirmed goal must let the hired professional act.
    [Fact]
    public async Task S4_a_proposed_or_accepted_goal_gives_no_mandate_even_with_a_verified_decision_and_only_an_active_status_does()
    {
        var control = await HireFixtureAsync("ACTIVE", verifiedDecision: true);
        var resolved = await ResolveAsync(control);
        Assert.Equal("LIVE", resolved.EngagementMode);
        Assert.Equal("ACTIVE", resolved.RelationshipLifecycle);

        foreach (var (status, decision) in new[] { ("PROPOSED", false), ("PROPOSED", true), ("ACCEPTED", true), ("ACCEPTED", false) })
        {
            var hire = await HireFixtureAsync(status, decision);
            var refusal = await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() => ResolveAsync(hire));
            Assert.Equal(ConversationRefusalReason.GoalNotVerified, refusal.Reason);
        }
        // The owner's decision turn only appends: no assignment of a goal's Status exists outside the creation of the goal.
        var service = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Services/RelationshipConfigurationService.cs"));
        Assert.Single(Regex.Matches(service, @"new RelationshipGoal\s*\{"));
        Assert.DoesNotContain("goal.Status =", service, StringComparison.Ordinal);
        Assert.DoesNotContain("item.Status = \"ACTIVE\"", service, StringComparison.Ordinal);
        Assert.Equal(["Services/RelationshipConfigurationService.cs"], SourceFilesContaining("src/business-platform", "new RelationshipGoal"));
    }

    // NEW FINDING (real schema): the goal status word the mandate requires (ACTIVE) is not a value the real relationship_goals table accepts.
    // INVARIANT: the words one component requires must be words another component can write. Unverified: the deployed Demo schema (only the repository init files are read).
    [Fact]
    public async Task S4_the_real_goal_status_constraint_refuses_the_word_the_mandate_resolver_requires()
    {
        var init = File.ReadAllText(RepositoryPaths.Resolve("infrastructure/postgres/init/20b-ae01-context-configuration.sql"));
        var list = Regex.Match(init, @"relationship_goals_status_check\s*CHECK \(status IN \(([^)]*)\)\)").Groups[1].Value;
        Assert.Equal("'PROPOSED', 'ACCEPTED', 'EDITED', 'REJECTED', 'DEFERRED', 'RETIRED'", list);
        var resolver = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Services/OperationalMandateResolver.cs"));
        Assert.Matches(@"RelationshipGoals\.AsNoTracking\(\)\s*\.SingleOrDefaultAsync\([^;]*value\.Status == ""ACTIVE""", resolver);

        await using var connection = new NpgsqlConnection(Db.ConnectionFor());
        await connection.OpenAsync();
        await Wc236DiagConversionFixture.ExecuteAsync(connection, $"CREATE TEMP TABLE goal_status_probe (status varchar(16) NOT NULL CHECK (status IN ({list})))");
        await Wc236DiagConversionFixture.ExecuteAsync(connection, "INSERT INTO goal_status_probe VALUES ('PROPOSED'), ('ACCEPTED')");
        var refused = await Assert.ThrowsAsync<PostgresException>(() => Wc236DiagConversionFixture.ExecuteAsync(connection, "INSERT INTO goal_status_probe VALUES ('ACTIVE')"));
        Assert.Equal("23514", refused.SqlState);
    }

    // PREDICTION (12.3 Authority/Readiness): what the customer reads when the mandate is refused.
    // INVARIANT: a refusal should name a step the customer can take; here the named step (confirm a goal) is the step that does not help.
    [Fact]
    public void S4_the_customer_is_told_to_confirm_a_goal_when_the_goal_is_not_verified()
    {
        var title = typeof(ChannelNeutralConversationController).GetMethod("PrerequisiteTitle", BindingFlags.NonPublic | BindingFlags.Static)!;
        Assert.Equal(
            "Your professional needs a verified goal before it can answer. Finish your business profile and confirm a goal first.",
            title.Invoke(null, [ConversationRefusalReason.GoalNotVerified])
        );
        var controller = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Controllers/ChannelNeutralConversationController.cs"));
        Assert.Matches(@"catch \(OperationalMandateUnavailableException exception\)\s*\{\s*return Conflict\(\s*ProblemBody\(\s*StatusCodes\.Status409Conflict,\s*""CONVERSATION_STATE_CONFLICT""", controller);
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
        var reservationsOff = new BillingReasoningReservations(off, new InMemoryReasoningReservationLedger(new Wc225Clock(Now)), Wc225Kit.Config(), new Wc225Clock(Now));
        Assert.Null(await reservationsOff.ReserveAsync(mandate, Guid.NewGuid(), default));
        Assert.Empty(off.ByExecution);

        var on = new Wc225Billing { Maximum = 3 };
        var reservationsOn = new BillingReasoningReservations(on, new InMemoryReasoningReservationLedger(new Wc225Clock(Now)), Wc225Kit.BothOn(), new Wc225Clock(Now));
        Assert.NotNull(await reservationsOn.ReserveAsync(mandate, Guid.NewGuid(), default));
        Assert.Single(on.ByExecution);

        var gateway = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Services/HttpConversationExecutionGateway.cs"));
        Assert.DoesNotContain("IOperationalMandateResolver", gateway, StringComparison.Ordinal);
        var conversation = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Services/ConversationService.cs"));
        Assert.Contains("await _mandateResolver.ResolveAsync(", conversation, StringComparison.Ordinal);
    }

    private sealed class RecordingBilling : IActivationBillingGateway
    {
        public int Calls { get; private set; }

        public Task<ActivationBillingOutcome> ActivatePaidSubscriptionAsync(ActivationBillingRequest request, CancellationToken cancellationToken)
        {
            Calls++;
            return Task.FromResult(new ActivationBillingOutcome(Guid.NewGuid(), "ACTIVE"));
        }
    }

    private sealed class AllowOfferability : IOfferabilityGuard
    {
        public Task RequireEligibleAsync(Guid tenantId, Guid relationshipId, CancellationToken cancellationToken) => Task.CompletedTask;
    }

    // PREDICTION (12.3 step 5 and 6): payment/activation completes and bills BEFORE any readiness check; goal confirmation comes after the relationship is Active.
    // INVARIANT: the customer should not be charged for a product that cannot answer its first message.
    // Billing's side of the order (paid_activation.py) is asserted in tests/billing-engine/test_wc236_diag_conversion_billing.py.
    [Fact]
    public async Task S4_activation_charges_and_activates_a_hire_whose_goal_is_still_proposed_and_the_first_turn_is_then_refused()
    {
        var fixture = await HireFixtureAsync("PROPOSED", verifiedDecision: false);
        Guid contract, acceptance, authority;
        await using (var context = RelationshipFactory().CreateDbContext())
        {
            var relationship = await context.EmploymentRelationships.SingleAsync(value => value.RelationshipId == fixture.RelationshipId);
            relationship.State = EmploymentRelationshipState.ContractAcceptedPendingPayment;
            await context.SaveChangesAsync();
            contract = relationship.AcceptedContractId!.Value;
            authority = relationship.AuthoritySnapshotId!.Value;
            acceptance = (await context.ContractAcceptances.AsNoTracking().SingleAsync(value => value.RelationshipId == fixture.RelationshipId)).AcceptanceId;
        }
        var billing = new RecordingBilling();
        var constitutional = new RecordingRelationshipConstitutionalGateway();
        var relationships = new EmploymentRelationshipService(RelationshipFactory(), constitutional, NullLogger<EmploymentRelationshipService>.Instance);
        var activation = new ActivationOrchestrationService(RelationshipFactory(), relationships, constitutional, billing, new AllowOfferability());
        var request = new ActivationRequest(fixture.TenantId, fixture.RelationshipId, fixture.ParticipantId, contract, 1, acceptance, "pay_wc236_diag", Guid.NewGuid(), authority, Guid.NewGuid());

        var outcome = await activation.ActivateAsync(request, default);

        // Charged (Billing called), Active, with the goal never verified and no readiness question asked by the orchestration.
        Assert.Equal("SUCCEEDED", outcome.Status);
        Assert.Equal(1, billing.Calls);
        Assert.Equal(EmploymentRelationshipState.Active, await StateOfAsync(fixture.RelationshipId));
        Assert.Equal("PROPOSED", (string)(await RowsAsync("SELECT status FROM business.relationship_goals WHERE relationship_id = @r", ("r", fixture.RelationshipId)))[0][0]!);
        Assert.Equal(0, await CountAsync("SELECT count(*) FROM business.relationship_goal_decisions WHERE relationship_id = @r", ("r", fixture.RelationshipId)));
        var refusal = await Assert.ThrowsAsync<OperationalMandateUnavailableException>(() => ResolveAsync(fixture));
        Assert.Equal(ConversationRefusalReason.GoalNotVerified, refusal.Reason);
        // The orchestration's eligibility check asks about the relationship state, the accepted contract, the acceptance and the offerability decision only.
        var source = File.ReadAllText(RepositoryPaths.Resolve("src/business-platform/Services/ActivationOrchestrationService.cs"));
        foreach (var word in new[] { "RelationshipGoal", "Mandate", "RuntimeBinding", "SkillConfiguration", "ReasoningReservation", "HireGoal" })
            Assert.DoesNotContain(word, source, StringComparison.Ordinal);
    }
}
