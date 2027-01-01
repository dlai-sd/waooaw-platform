// Architecture-Asset: as-implemented-reference-architecture.md#12.4 | findings F6, F7 | story S5 | characterisation: convert to desired-behaviour assertions when the story lands
// WC-236 diagnostic batch 2 (Business Platform): inference succeeded, then settlement or billing fails. CHARACTERISATION tests.
// Each test asserts the ACTUAL behaviour of the UNCHANGED code and records the PREDICTION (reference architecture sections 9 and 12.4) and the
// INVARIANT it relates to. Select with: dotnet test --filter "FullyQualifiedName~Wc236Diag".
//
// Levels: the REAL BillingReasoningReservations (employed loop allowance, Path C) over the delivered Wc225Billing double wrapped in a fault injector
// (a thrown OfferingUsageOwnerUnavailableException is what AuthenticatedOfferingUsageGateway throws for every non-2xx, timeout and transport failure:
// lines 326-350 of AuthenticatedOfferingUsageGateway.cs, asserted below). The REAL ConversationInferenceOwner.Cost (Path B/trial ceiling arithmetic).
// NOT exercised at runtime: ConversationInferenceOwner.SettleAsync/ReconcileAsync against a failing Billing gateway on Postgres. Its only fixture is a private
// nested class in ConversationInferenceOwnerPostgresTests (Testcontainers, about 1,000 lines of seeding), so the ordering, the state split and the callers are
// asserted on the source text instead, as the Unverified section of the evidence record states.
using System.Text.RegularExpressions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

internal sealed class Wc236FlakyBilling(Wc225Billing inner) : IAuthenticatedOfferingUsageGateway
{
    public Exception? ReserveThrows { get; set; }
    public Exception? SettleThrows { get; set; }
    public Exception? ReleaseThrows { get; set; }
    public Exception? ReconcileThrows { get; set; }

    /// <summary>The lost reply: Billing performs the settle or release and the caller still sees the failure.</summary>
    public bool CommitThenThrow { get; set; }

    public Task<OfferingUsageReceipt> ReserveAsync(
        OfferingUsageIdentity identity,
        long maximumUnits,
        CancellationToken ct
    ) =>
        ReserveThrows is { } error
            ? Task.FromException<OfferingUsageReceipt>(error)
            : inner.ReserveAsync(identity, maximumUnits, ct);

    public async Task<OfferingUsageReceipt> SettleAsync(
        OfferingUsageIdentity identity,
        Guid reservationId,
        long actualUnits,
        Guid evidenceId,
        CancellationToken ct
    )
    {
        if (SettleThrows is not { } error)
            return await inner.SettleAsync(identity, reservationId, actualUnits, evidenceId, ct);
        if (CommitThenThrow)
            await inner.SettleAsync(identity, reservationId, actualUnits, evidenceId, ct);
        throw error;
    }

    public async Task<OfferingUsageReceipt> ReleaseAsync(
        OfferingUsageIdentity identity,
        Guid reservationId,
        Guid nonDispatchEvidenceId,
        CancellationToken ct
    )
    {
        if (ReleaseThrows is not { } error)
            return await inner.ReleaseAsync(identity, reservationId, nonDispatchEvidenceId, ct);
        if (CommitThenThrow)
            await inner.ReleaseAsync(identity, reservationId, nonDispatchEvidenceId, ct);
        throw error;
    }

    public Task<OfferingUsageReceipt?> ReconcileAsync(
        OfferingUsageIdentity identity,
        Guid? reservationId,
        CancellationToken ct
    ) =>
        ReconcileThrows is { } error
            ? Task.FromException<OfferingUsageReceipt?>(error)
            : inner.ReconcileAsync(identity, reservationId, ct);
}

internal sealed class Wc236ListLogger<T> : ILogger<T>
{
    public List<string> Warnings { get; } = [];

    public IDisposable? BeginScope<TState>(TState state)
        where TState : notnull => null;

    public bool IsEnabled(LogLevel logLevel) => true;

    public void Log<TState>(
        LogLevel logLevel,
        EventId eventId,
        TState state,
        Exception? exception,
        Func<TState, Exception?, string> formatter
    )
    {
        if (logLevel >= LogLevel.Warning)
            Warnings.Add(formatter(state, exception));
    }
}

public sealed class Wc236DiagSettlementTests
{
    private static readonly OfferingUsageOwnerUnavailableException Down = new(
        "billing unavailable"
    );

    private sealed class Wired
    {
        public Wc225Billing Billing { get; } = new() { Maximum = 4 };
        public Wc236FlakyBilling Flaky { get; }
        public Wc236ListLogger<BillingReasoningReservations> Log { get; } = new();
        public OperationalMandateV1 Mandate { get; } =
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);
        public Guid Execution { get; } = Guid.NewGuid();
        public IProfessionalReasoningReservations Reservations { get; }

        public Wired()
        {
            Flaky = new Wc236FlakyBilling(Billing);
            var mandates = new Wc225Mandates();
            mandates.ByIdempotency[Mandate.IdempotencyIdentity] = Wc225Kit.MandateJson(Mandate);
            Reservations = new BillingReasoningReservations(
                Flaky,
                new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
                Wc225Kit.BothOn(),
                new Wc225Clock(Wc225Kit.Now),
                mandates: mandates,
                logger: Log
            );
        }

        public async Task<Wc225Billing.Held> ReserveAsync()
        {
            Assert.NotNull(await Reservations.ReserveAsync(Mandate, Execution, default));
            return Billing.ByExecution[Execution];
        }

        public Task CloseAsync(ReasoningSpend? spend) =>
            Reservations.CloseAsync(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                Mandate.IdempotencyIdentity,
                Execution,
                spend,
                default
            );
    }

    private static ReasoningSpend Spend(long units) => new(units, units * 360, 2, "turn_1");

    [Fact]
    public async Task WC236_ClosingATrialTurnNeverAsksBillingForAnEmployedAllowance()
    {
        // A trial turn holds no employed allowance. Billing answers 422 to the probe, which left the customer with "the outcome is unknown" for a settled turn.
        var trial = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1) with
        {
            EngagementMode = "TRIAL",
        };
        var billing = new Wc225Billing { Maximum = 4 };
        var flaky = new Wc236FlakyBilling(billing) { ReconcileThrows = Down };
        var mandates = new Wc225Mandates();
        mandates.ByIdempotency[trial.IdempotencyIdentity] = Wc225Kit.MandateJson(trial);
        var reservations = new BillingReasoningReservations(
            flaky,
            new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
            Wc225Kit.BothOn(),
            new Wc225Clock(Wc225Kit.Now),
            mandates: mandates
        );

        await reservations.CloseRetryableAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            trial.IdempotencyIdentity,
            Guid.NewGuid(),
            null,
            default
        );

        Assert.Empty(billing.Calls);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // C: the employed loop allowance (BillingReasoningReservations.CloseAsync / ReleaseAsync)

    [Fact]
    public async Task C_ASettleThatThrowsIsSwallowedByCloseAndTheHoldStaysReservedWithNoRetry()
    {
        // PREDICTION (12.4 Path C): CloseAsync swallows a throwing settle with a warning; the hold stays RESERVED; the content is unaffected.
        // INVARIANT: every hold reaches a terminal state; a swallowed error is not a successful settlement.
        // ACTUAL: CONFIRMED. CloseAsync returns normally (no exception to the worker), the double still says RESERVED with no actual units, the only trace is one warning
        // "could not be returned or settled: OfferingUsageOwnerUnavailableException". A thrown exception (not a lost reply, not a partial commit): content RETURNED (the
        // execution already completed), hold STUCK (over-restriction of the allowance by the held units; the real 3 units of spend are unrecorded).
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        wired.Flaky.SettleThrows = Down;

        await wired.CloseAsync(Spend(3));

        Assert.Equal(OfferingUsageStates.Reserved, held.State);
        Assert.Equal(0, held.ActualUnits);
        Assert.DoesNotContain(
            wired.Billing.Calls,
            call => call.StartsWith("settle", StringComparison.Ordinal)
        );
        Assert.Single(wired.Log.Warnings);
        Assert.Contains("could not be returned or settled", wired.Log.Warnings[0]);
        Assert.Contains(nameof(OfferingUsageOwnerUnavailableException), wired.Log.Warnings[0]);
    }

    [Fact]
    public async Task C_ALostSettleReplyAfterBillingCommittedIsHarmlessBecauseTheHoldIsAlreadySettled()
    {
        // PREDICTION: a lost reply after Billing committed leaves SETTLED at the reported units; the swallowed error hides nothing.
        // ACTUAL: CONFIRMED: SETTLED with 3 units although CloseAsync saw the failure. Distinguish: a THROWN exception after a commit is not a stuck hold.
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        wired.Flaky.SettleThrows = Down;
        wired.Flaky.CommitThenThrow = true;

        await wired.CloseAsync(Spend(3));

        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(3, held.ActualUnits);
        Assert.Single(wired.Log.Warnings);
    }

    [Fact]
    public async Task C_AThrowingReconcileStopsTheCloseBeforeAnySettleOrReleaseIsTried()
    {
        // PREDICTION: EndAsync first asks Billing for the held reservation (ReconcileAsync); a throw there is swallowed and neither settle nor release is attempted.
        // ACTUAL: CONFIRMED: hold RESERVED, no settle or release call, one warning "could not be returned or settled".
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        wired.Flaky.ReconcileThrows = Down;

        await wired.CloseAsync(Spend(2));

        Assert.Equal(OfferingUsageStates.Reserved, held.State);
        Assert.Empty(wired.Billing.Calls);
        Assert.Single(wired.Log.Warnings);
    }

    [Fact]
    public async Task C_AReleaseThatThrowsAfterAFailedDispatchLeavesTheHoldReservedAndTheDispatchFailureIsNotHidden()
    {
        // PREDICTION: the dispatch-failure release (HttpConversationExecutionGateway catch block) is best-effort: its failure is swallowed here and the hold stays RESERVED.
        // ACTUAL: CONFIRMED at the reservation service: ReleaseAsync returns normally, state RESERVED, one warning "could not be returned or settled". (The gateway's own
        // `throw;` after the release, asserted in the source test below, is what keeps the dispatch failure visible.)
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        wired.Flaky.ReleaseThrows = Down;

        await wired.Reservations.ReleaseAsync(wired.Mandate, wired.Execution, default);

        Assert.Equal(OfferingUsageStates.Reserved, held.State);
        Assert.Single(wired.Log.Warnings);
    }

    [Fact]
    public async Task C_ARetryAfterBillingRecoversWouldSettleSoTheMissingPieceIsTheCallerNotTheLedger()
    {
        // PREDICTION: CloseAsync is idempotent, so a second call after the outage settles; nothing in src makes that second call.
        // ACTUAL: CONFIRMED: the second CloseAsync settles 3 units. See C_TheRuntimeTerminalRowIsWrittenBeforeTheCloseSoTheWorkerNeverRetries for why nothing calls it.
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        wired.Flaky.SettleThrows = Down;
        await wired.CloseAsync(Spend(3));
        Assert.Equal(OfferingUsageStates.Reserved, held.State);

        wired.Flaky.SettleThrows = null;
        await wired.CloseAsync(Spend(3));

        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(3, held.ActualUnits);
    }

    [Fact]
    public async Task R007_ARetryableCloseSurfacesTheFailureAndRepeatsFromTheOriginalReservationWithoutADoubleSettle()
    {
        // The worker's close is CloseRetryableAsync: a failure to settle is thrown (so the execution stays non-terminal and the worker repeats it), the reservation still
        // stands, and the repeat settles once from the original reservation; a further repeat settles nothing more.
        var wired = new Wired();
        var held = await wired.ReserveAsync();
        wired.Flaky.SettleThrows = Down;
        var close = () =>
            wired.Reservations.CloseRetryableAsync(
                Wc225Kit.TenantA,
                Wc225Kit.Rel1,
                wired.Mandate.IdempotencyIdentity,
                wired.Execution,
                Spend(3),
                default
            );

        await Assert.ThrowsAsync<ReasoningCloseIncompleteException>(close);
        Assert.Equal(OfferingUsageStates.Reserved, held.State);

        wired.Flaky.SettleThrows = null;
        await close();
        await close();

        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(3, held.ActualUnits);
        Assert.Single(
            wired.Billing.Calls,
            call => call.StartsWith("settle", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task R007_AnAmbiguousDispatchFailureKeepsTheHoldSoACompletedRunIsBilledOnce()
    {
        // A dispatch failure that may have reached the runtime does not release the hold: the run can still complete, and its close settles the reservation once.
        var gateway = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/HttpConversationExecutionGateway.cs"
            )
        );
        Assert.Contains("if (!DispatchMayHaveReachedRuntime(dispatchError))", gateway);
        var wired = new Wired();
        var held = await wired.ReserveAsync();

        await wired.CloseAsync(Spend(3));

        Assert.Equal(OfferingUsageStates.Settled, held.State);
        Assert.Equal(3, held.ActualUnits);
        Assert.Single(
            wired.Billing.Calls,
            call => call.StartsWith("settle", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task C_ADispatchFailureReleasesTheHoldSoALaterCloseOfWorkThatReallyRanIsNeverBilled()
    {
        // Still true at the reservation service for a release that really happened (a refusal proves non-dispatch); the gateway now releases only then (see
        // R007_AnAmbiguousDispatchFailureKeepsTheHoldSoACompletedRunIsBilledOnce), so an ambiguous failure never reaches this state.
        // PREDICTION: a dispatch that FAILED after reserve releases the hold; if PR in fact ran, the later CloseAsync (with a reported spend) finds a non-RESERVED hold and the
        // turn is never billed (under-charge).
        // INVARIANT: consumption is recorded once, at its real amount; a release is proof of non-dispatch only when the dispatch truly did not happen.
        // ACTUAL: CONFIRMED: after ReleaseAsync the state is RELEASED; CloseAsync with 3 reported units does nothing (no settle call, units unrecorded). This is UNRECORDED REAL SPEND
        // (under-recording), the opposite of a stuck hold; it is also unbilled consumption if the allowance is the customer's billing meter.
        var wired = new Wired();
        var held = await wired.ReserveAsync();

        await wired.Reservations.ReleaseAsync(wired.Mandate, wired.Execution, default);
        Assert.Equal(OfferingUsageStates.Released, held.State);
        await wired.CloseAsync(Spend(3));

        Assert.Equal(OfferingUsageStates.Released, held.State);
        Assert.Equal(0, held.ActualUnits);
        Assert.DoesNotContain(
            wired.Billing.Calls,
            call => call.StartsWith("settle", StringComparison.Ordinal)
        );
        Assert.Empty(wired.Log.Warnings);
    }

    [Fact]
    public async Task C_ABillingOutageOnTheNextReserveReturnsNoReservationAndHoldsNothing()
    {
        // PREDICTION: ReserveAsync swallows a Billing failure (warn once) and returns null; the gateway then sends the delivered envelope (no reasoning reservation), so the
        // employed loop does not run with spend; nothing is held.
        // ACTUAL: CONFIRMED at the reservation service: null, no held reservation, one warning. (Only ALLOWANCE_EXHAUSTED for every component tried is told to the owner;
        // an outage is not "spent": the notice code path is asserted by the delivered Wc229 tests.)
        var wired = new Wired();
        wired.Flaky.ReserveThrows = Down;

        var reservation = await wired.Reservations.ReserveAsync(
            wired.Mandate,
            wired.Execution,
            default
        );

        Assert.Null(reservation);
        Assert.Empty(wired.Billing.ByExecution);
    }

    [Fact]
    public void R007_TheAllowanceClosesBeforeTheRuntimeTerminalRowSoAFailedCloseIsRetriedByTheWorker()
    {
        // The worker closes the allowance (retryably) before ApplyAsync writes RuntimeTerminal; a failed close leaves the execution non-terminal and the candidate query
        // (which requires !row.RuntimeTerminal) picks it up again after its backoff. The gateway still rethrows a dispatch failure after any release.
        var worker = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/ConversationRuntimeEventWorker.cs"
            )
        );
        var ingestion = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/ConversationRuntimeEventIngestion.cs"
            )
        );
        Assert.True(
            worker.IndexOf("await allowance.CloseRetryableAsync(", StringComparison.Ordinal)
                < worker.IndexOf("await ingestion.ApplyAsync(", StringComparison.Ordinal)
        );
        Assert.Contains("&& !row.RuntimeTerminal", worker);
        Assert.Contains("TrialPass.ReasoningCloseIncompleteException", worker);
        Assert.Single(Regex.Matches(worker, @"allowance\.CloseRetryableAsync\("));
        var terminal = ingestion.IndexOf(
            "execution.RuntimeTerminal = true;",
            StringComparison.Ordinal
        );
        Assert.True(terminal > 0);
        Assert.Contains("\"execution.completed\"", ingestion[(terminal - 700)..terminal]);
        var gateway = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/HttpConversationExecutionGateway.cs"
            )
        );
        var release = gateway.IndexOf(
            "await reasoningReservations.ReleaseAsync(",
            StringComparison.Ordinal
        );
        Assert.True(
            release > 0 && gateway.IndexOf("throw;", release, StringComparison.Ordinal) > release
        );
    }

    [Fact]
    public void C_TheBillingGatewayMapsEveryNon2xxTimeoutAndTransportFailureToOneUnavailableException()
    {
        // PREDICTION: AuthenticatedOfferingUsageGateway throws OfferingUsageOwnerUnavailableException for non-2xx (409 settle conflict included), TaskCanceled (the 10 s timeout),
        // HttpRequestException and a 404; so callers cannot tell a lost reply from a refused settle.
        // ACTUAL: CONFIRMED by source (non-2xx at ~328; catch of HttpRequestException, TaskCanceledException, WbeOfferingNotFoundException at ~340-347).
        var gateway = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/AuthenticatedOfferingUsageGateway.cs"
            )
        );
        Assert.Contains("if (!response.IsSuccessStatusCode)", gateway);
        Assert.Matches(
            @"is\s+HttpRequestException\s+or\s+TaskCanceledException\s+or\s+WbeOfferingNotFoundException",
            gateway
        );
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // B (BP side of generation): ConversationInferenceOwner settle ordering, state split, healing and callers. Source-level only (see the header).

    private static string OwnerSource() =>
        File.ReadAllText(
            RepositoryPaths.Resolve("src/business-platform/Services/ConversationInferenceOwner.cs")
        );

    private static string Between(string text, string from, string to)
    {
        var start = text.IndexOf(from, StringComparison.Ordinal);
        Assert.True(start >= 0, from);
        var end = text.IndexOf(to, start, StringComparison.Ordinal);
        Assert.True(end > start, to);
        return text[start..end];
    }

    [Fact]
    public void B_TheOwnerCommitsItsLocalSettlementBeforeCallingBillingSoAFailingBillingSplitsTheTwoStates()
    {
        // PREDICTION (12.4 Path B): BP's local row (business.conversation_model_reservations SETTLED, coordinator operational_state SETTLED) commits BEFORE the Billing settle;
        // coordinator wbe_state is updated only after Billing answers. A failing Billing therefore leaves local SETTLED + coordinator wbe_state RESERVED; the exception propagates
        // (the controller maps OfferingUsageOwnerUnavailableException to 503), which is what AIR turns into UNRESOLVED without text.
        // INVARIANT: the two records of one cost agree, or the disagreement is visibly flagged and repairable.
        // ACTUAL: CONFIRMED by source order in SettleAsync: the UPDATE of operational_state and `transaction.CommitAsync` precede `_offeringUsage.SettleAsync`, and the
        // `SET wbe_state={offeringReceipt.State}` UPDATE follows it in a separate transaction. Not exercised at runtime (no fixture): see the header.
        var settle = Between(
            OwnerSource(),
            "public async Task SettleAsync(",
            "public async Task<ConversationInferenceReceiptV1> ReconcileAsync("
        );
        var commit = settle.IndexOf("await transaction.CommitAsync(ct);", StringComparison.Ordinal);
        var billing = settle.IndexOf("var offeringReceipt = release", StringComparison.Ordinal);
        var coordinator = settle.IndexOf(
            "SET wbe_state={offeringReceipt.State}",
            StringComparison.Ordinal
        );
        Assert.True(0 < commit && commit < billing && billing < coordinator);
        Assert.Contains("operational_state={state}", settle[..commit]);
        Assert.Contains("actual_paise={actual}", settle[..commit]);
        // Billing's unit for this settle is tokens (input + output), not paise.
        Assert.Contains(
            "checked(request.InputTokens!.Value + request.OutputTokens!.Value)",
            settle
        );
    }

    [Fact]
    public void B_ReconcileHealsALocallySettledButRemotelyReservedRowAndNoScheduledCallerExistsForIt()
    {
        // PREDICTION: ReconcileAsync settles Billing when the local row is SETTLED and Billing is still RESERVED (and releases for RELEASED), then sets coordinator wbe_state; its only
        // trigger is the participant endpoint (ConversationInferenceController /reconcile, driven by AIR replay); no BackgroundService or IHostedService reaches it.
        // ACTUAL: CONFIRMED by source. The healing branch exists; the files that mention IConversationInferenceOwner are the owner, the trial-pass owner, the controller and Program.cs
        // (registration), none of which is a hosted service; the only `.ReconcileAsync(` call on the owner outside itself is the controller's.
        var source = OwnerSource();
        var reconcile = Between(
            source,
            "public async Task<ConversationInferenceReceiptV1> ReconcileAsync(",
            "private const string UnpinnedClass"
        );
        Assert.Contains(
            "row.State == \"SETTLED\" && commercialReceipt.State == \"RESERVED\"",
            reconcile
        );
        Assert.Contains(
            "row.State == \"RELEASED\" && commercialReceipt.State == \"RESERVED\"",
            reconcile
        );
        var root = Path.GetFullPath(
            Path.Combine(
                Path.GetDirectoryName(
                    RepositoryPaths.Resolve(
                        "src/business-platform/Services/ConversationInferenceOwner.cs"
                    )
                )!,
                ".."
            )
        );
        var users = Directory
            .EnumerateFiles(root, "*.cs", SearchOption.AllDirectories)
            .Where(path =>
                File.ReadAllText(path)
                    .Contains("IConversationInferenceOwner", StringComparison.Ordinal)
            )
            .Select(path => Path.GetRelativePath(root, path).Replace('\\', '/'))
            .OrderBy(path => path, StringComparer.Ordinal)
            .ToArray();
        Assert.Equal(
            [
                "Controllers/ConversationInferenceController.cs",
                "Program.cs",
                "Services/ConversationInferenceOwner.cs",
                "Services/TrialPass/TrialPassInferenceOwner.cs",
            ],
            users
        );
        foreach (var user in users.Where(path => path != "Program.cs"))
        {
            var text = File.ReadAllText(Path.Combine(root, user));
            Assert.DoesNotContain("BackgroundService", text);
            Assert.DoesNotContain("IHostedService", text);
        }
        var controller = File.ReadAllText(
            Path.Combine(root, "Controllers/ConversationInferenceController.cs")
        );
        Assert.Contains("owner.ReconcileAsync(caller, value, ct)", controller);
    }

    // ------------------------------------------------------------------------------------------------------------------------------------
    // D1: the ceiling arithmetic at the 2600 / 21200 paise per million the demo binding and PR's TRIAL_MODEL_*_PAISE_PER_MILLION use

    [Theory]
    [InlineData(1, 1, 2)]
    [InlineData(400, 60, 4)]
    [InlineData(1000, 100, 6)]
    [InlineData(1500, 100, 7)]
    [InlineData(2000, 150, 10)]
    [InlineData(3000, 200, 13)]
    [InlineData(8192, 2048, 66)]
    [InlineData(0, 100, 3)]
    [InlineData(1000, 0, 3)]
    public void D1_TheBusinessPlatformAndPrPriceTheSameTokensIdenticallyFromOneRateArtifact(
        long input,
        long output,
        long bp
    )
    {
        // R008: one basis. BP Cost = ceil(in*2600/1e6) + ceil(out*21200/1e6) (CEIL_COMPONENT_PER_MILLION, the AI Runtime approved rate artifact); the Python test
        // (test_wc236_diag_settlement_trial.py::test_r008_*) pins the identical PR column for the same pairs. A full-size call (8192/2048) costs at most 66 paise at these rates.
        Assert.Equal(bp, (long)ConversationInferenceOwner.Cost(2600, 21200, input, output));
        var pr =
            (long)Math.Ceiling((decimal)input * 2600m / 1_000_000m)
            + (long)Math.Ceiling((decimal)output * 21200m / 1_000_000m);
        Assert.Equal(bp, pr);
    }

    [Fact]
    public void D1_TheTrialPassOwnerUsesTheSameCostAndRefusesASettleAboveTheGrantCeiling()
    {
        // PREDICTION: TrialPassInferenceOwner prices with ConversationInferenceOwner.Cost and refuses a settle whose cost exceeds the grant's ceiling (= the PR reserve), which is
        // how "actual above ceiling" turns a completed call into an AIR withheld result; the ceiling equals the reserve, so an honest call (<= 66 paise) never trips it.
        // ACTUAL: CONFIRMED by source (TrialPassInferenceOwner.cs ~242-250 for reserve, ~330-336 for settle).
        var source = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/TrialPass/TrialPassInferenceOwner.cs"
            )
        );
        Assert.Equal(2, Regex.Matches(source, @"ConversationInferenceOwner\.Cost\(").Count);
        Assert.Equal(2, Regex.Matches(source, @"> grant\.Record\.CeilingPaise").Count);
    }
}
