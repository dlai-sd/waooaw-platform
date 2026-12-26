// Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §3 SD-8 and §9 (WC225-R032)
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc225EmployedPassTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Actor = Guid.NewGuid();
    private static readonly Guid Instance = Guid.NewGuid();
    private static readonly Guid Parent = Guid.NewGuid();
    private static readonly Guid Execution = Guid.NewGuid();
    private static readonly Guid Idempotency = Guid.NewGuid();
    private static readonly string ParentDigest = "sha256:" + new string('a', 64);
    private const string ProfessionalType = "SOME_TYPE";

    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = new(2026, 12, 22, 9, 0, 0, TimeSpan.Zero);

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class Parents(TrialPassParent parent) : ITrialPassParents
    {
        public Task<TrialPassParent?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid mandateId,
            CancellationToken ct
        ) => Task.FromResult<TrialPassParent?>(mandateId == Parent ? parent : null);
    }

    private sealed class Layers(bool published = true, string status = "PUBLISHED")
        : ITrialPassLayers
    {
        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult<PromptLayer?>(
                published
                    ? new PromptLayer(
                        Guid.NewGuid(),
                        "L4",
                        name,
                        version,
                        "text",
                        "sha256:" + new string('b', 64),
                        status,
                        "founder"
                    )
                    : null
            );
    }

    private sealed class TrialProof : ITrialReservationProof
    {
        public Task<long?> HeldPaiseAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid reservationId,
            CancellationToken ct
        ) => Task.FromResult<long?>(540);
    }

    private sealed class Mandates(JsonObject? mandate) : IReasoningMandates
    {
        public Task<JsonObject?> FindByIdempotencyAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid idempotencyIdentity,
            CancellationToken ct
        ) => Task.FromResult(idempotencyIdentity == Idempotency ? mandate : null);
    }

    private sealed class Usage(bool used) : IReasoningPassUsage
    {
        public Task<bool> UsedAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid reservationId,
            CancellationToken ct
        ) => Task.FromResult(used);
    }

    /// <summary>Billing as the offering-usage owner behaves: one reservation per identity, replayed by identity, closed once.</summary>
    private sealed class FakeBilling : IAuthenticatedOfferingUsageGateway
    {
        private OfferingUsageIdentity? _identity;

        public Guid ReservationId { get; } = Guid.NewGuid();

        public string State { get; set; } = OfferingUsageStates.Reserved;

        public long Paise { get; set; } = 540;

        public bool FailReserve { get; set; }

        public bool FailReconcile { get; set; }

        public List<string> Calls { get; } = [];

        private OfferingUsageReceipt Receipt() =>
            new(ReservationId, State, 1, Paise, Paise, "thread", Guid.NewGuid(), "1", false);

        public Task<OfferingUsageReceipt> ReserveAsync(
            OfferingUsageIdentity identity,
            long maximumUnits,
            CancellationToken ct
        )
        {
            Calls.Add("reserve");
            if (FailReserve)
                throw new OfferingUsageOwnerUnavailableException("down");
            _identity = identity;
            return Task.FromResult(Receipt());
        }

        public Task<OfferingUsageReceipt> SettleAsync(
            OfferingUsageIdentity identity,
            Guid reservationId,
            long actualUnits,
            Guid evidenceId,
            CancellationToken ct
        )
        {
            Calls.Add($"settle:{actualUnits}");
            State = OfferingUsageStates.Settled;
            return Task.FromResult(Receipt());
        }

        public Task<OfferingUsageReceipt> ReleaseAsync(
            OfferingUsageIdentity identity,
            Guid reservationId,
            Guid nonDispatchEvidenceId,
            CancellationToken ct
        )
        {
            Calls.Add("release");
            State = OfferingUsageStates.Released;
            return Task.FromResult(Receipt());
        }

        public Task<OfferingUsageReceipt?> ReconcileAsync(
            OfferingUsageIdentity identity,
            Guid? reservationId,
            CancellationToken ct
        )
        {
            Calls.Add("reconcile");
            if (FailReconcile)
                throw new OfferingUsageOwnerUnavailableException("down");
            if (_identity is null)
                return Task.FromResult<OfferingUsageReceipt?>(null);
            // The owner refuses an identity that is not the reserved one: the proof can only succeed by rebuilding it exactly.
            if (identity != _identity)
                throw new OfferingUsageOwnerUnavailableException("conflict");
            return Task.FromResult<OfferingUsageReceipt?>(Receipt());
        }
    }

    private static JsonObject ParentMandate(string lifecycle, string mode) =>
        new()
        {
            ["schemaVersion"] = "1.0",
            ["mandateId"] = Parent.ToString("D"),
            ["mandateDigest"] = ParentDigest,
            ["tenantId"] = Tenant.ToString("D"),
            ["relationshipId"] = Relationship.ToString("D"),
            ["actorId"] = Actor.ToString("D"),
            ["actorRole"] = "OWNER",
            ["agentInstanceId"] = Instance.ToString("D"),
            ["professionalType"] = ProfessionalType,
            ["professionalVersion"] = "1.0.0",
            ["relationshipLifecycle"] = lifecycle,
            ["engagementMode"] = mode,
            ["skillId"] = "CUSTOMER_PROFILING",
            ["skillVersion"] = "1.0.0",
            ["inputSchemaDigest"] = "sha256:" + new string('c', 64),
            ["outputSchemaDigest"] = "sha256:" + new string('d', 64),
            ["approvalRefs"] = new JsonArray("ce-evidence:1"),
            ["stopped"] = false,
            ["stopEvidenceRef"] = null,
            ["permittedActions"] = new JsonArray("conversation.advise"),
            ["exclusions"] = new JsonArray(),
            ["deadline"] = "2026-12-22T10:00:00Z",
        };

    private static OperationalMandateV1 LiveMandate() =>
        new(
            "1.0",
            Parent,
            ParentDigest,
            Tenant,
            Relationship,
            Instance,
            Actor,
            "EMPLOYER",
            "ACTIVE",
            "LIVE",
            ProfessionalType,
            1,
            "1.0.0",
            "1",
            ParentDigest,
            1,
            ParentDigest,
            ParentDigest,
            "1.0",
            "1.0",
            "1.0.0",
            "1.0.0",
            ParentDigest,
            "CUSTOMER_PROFILING",
            "1.0.0",
            ParentDigest,
            ParentDigest,
            "1.0.0",
            ParentDigest,
            1,
            1,
            1,
            1,
            "allowance",
            1,
            ["approval"],
            false,
            null,
            "Reason",
            ["llm.complete"],
            [],
            new DateTimeOffset(2027, 1, 1, 0, 0, 0, TimeSpan.Zero),
            Idempotency,
            "decision",
            "evidence",
            null,
            null
        );

    private static IConfiguration Switch(bool on) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [ProfessionalLoopSwitches.KeyFor(ProfessionalType)] = on ? "true" : null,
                }
            )
            .Build();

    private sealed class Wired
    {
        public Clock Clock { get; } = new();

        public FakeBilling Billing { get; } = new();

        public IReasoningReservationLedger Ledger { get; }

        public BillingReasoningReservations Reservations { get; }

        public TrialModelPassService Service { get; }

        public Wired(
            bool switchOn = true,
            bool layersPublished = true,
            string lifecycle = "ACTIVE",
            string mode = "LIVE",
            bool used = false,
            string layerStatus = "PUBLISHED",
            IDomainLayerSource? domain = null,
            bool ownerMemory = false,
            IActiveGoalCheck? goals = null
        )
        {
            Ledger = new InMemoryReasoningReservationLedger(Clock);
            var configuration = Switch(switchOn);
            var parent = ParentMandate(lifecycle, mode);
            Reservations = new BillingReasoningReservations(
                Billing,
                Ledger,
                configuration,
                Clock,
                new Layers(layersPublished, layerStatus),
                new Mandates(ParentMandate("ACTIVE", "LIVE")),
                new Usage(used)
            );
            var options = new TrialModelPassOptions(
                true,
                true,
                1000,
                TimeSpan.FromSeconds(120),
                ownerMemory
            );
            Service = new TrialModelPassService(
                () => options,
                new Parents(new TrialPassParent(parent, false)),
                new Layers(layersPublished, layerStatus),
                new TrialProof(),
                new InMemoryTrialModelPassStore(),
                Clock,
                new EmployedReasoningReservationProof(Billing, Ledger, configuration, Clock),
                domain,
                goals
            );
        }

        public Task<ReasoningReservation?> ReserveAsync() =>
            Reservations.ReserveAsync(LiveMandate(), Execution, default);

        public TrialModelPassRequest Request(
            ReasoningReservation held,
            string layer = TrialModelPassService.ReasonerLayerPin,
            string kind = TrialModelPassService.EmployedKind,
            long paise = 540,
            Guid? execution = null,
            string turn = "model:r1:0:0"
        ) =>
            new(
                Tenant,
                Relationship,
                Parent,
                ParentDigest,
                turn,
                Guid.NewGuid(),
                1,
                "tr_loop0",
                held.Id,
                paise,
                layer,
                kind,
                execution ?? held.ExecutionRef
            );
    }

    private static async Task<string> RefusedAsync(Func<Task> action) =>
        (await Assert.ThrowsAsync<TrialModelPassException>(action)).Code;

    [Theory]
    [InlineData(TrialModelPassService.ReasonerLayerPin, "professional_reasoner")]
    [InlineData(TrialModelPassService.GuardLayerPin, "professional_guard")]
    [InlineData(TrialModelPassService.ReasonerLayerPin6, "professional_reasoner")]
    [InlineData(TrialModelPassService.GuardLayerPin5, "professional_guard")]
    public async Task AnEmployedPassNamesOneOfTheTwoProfessionalLayersUnderTheScrubbedKind(
        string pin,
        string name
    )
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;

        var issued = await wired.Service.MintAsync(wired.Request(held, pin, turn: name), default);

        var mandate = issued.Mandate;
        Assert.Equal("PROFESSIONAL_REASONING", mandate["operationalPurpose"]!.GetValue<string>());
        Assert.Equal("ACTIVE", mandate["relationshipLifecycle"]!.GetValue<string>());
        var operation = mandate["conversationOperation"]!.AsObject();
        Assert.Equal("SKILL_COMPLETION", operation["kind"]!.GetValue<string>());
        Assert.Equal(name, operation["promptPolicy"]!["ref"]!.GetValue<string>());
        var terms = mandate["trialPass"]!.AsObject();
        Assert.Equal("EMPLOYED", terms["engagementKind"]!.GetValue<string>());
        Assert.Equal(pin, terms["layer"]!.GetValue<string>());
        Assert.Equal(held.Id.ToString("D"), terms["reservationId"]!.GetValue<string>());
        Assert.Equal(
            TrialModelPassService.DigestOf(mandate),
            mandate["mandateDigest"]!.GetValue<string>()
        );
    }

    [Fact]
    public async Task TheReasonerTextWithOwnerPointsIsServedOnlyWhileThePlatformRecordsWhatTheOwnerStates()
    {
        var off = new Wired();
        var heldOff = (await off.ReserveAsync())!;
        Assert.Equal(
            TrialModelPassCodes.LayerNotEnabled,
            await RefusedAsync(() =>
                off.Service.MintAsync(
                    off.Request(
                        heldOff,
                        TrialModelPassService.ReasonerOwnerPointsLayerPin7,
                        turn: "model:r1:0:7"
                    ),
                    default
                )
            )
        );

        var on = new Wired(ownerMemory: true);
        var heldOn = (await on.ReserveAsync())!;
        var issued = await on.Service.MintAsync(
            on.Request(
                heldOn,
                TrialModelPassService.ReasonerOwnerPointsLayerPin7,
                turn: "model:r1:0:7"
            ),
            default
        );
        Assert.Equal(
            TrialModelPassService.ReasonerOwnerPointsLayerPin7,
            issued.Mandate["trialPass"]!["layer"]!.GetValue<string>()
        );
        // the earlier pins stay accepted with the switch on, so a rollback is a setting change
        var back = await on.Service.MintAsync(
            on.Request(heldOn, TrialModelPassService.ReasonerLayerPin, turn: "model:r1:0:1"),
            default
        );
        Assert.Equal(
            TrialModelPassService.ReasonerLayerPin,
            back.Mandate["trialPass"]!["layer"]!.GetValue<string>()
        );
    }

    private static async Task<string?> GoalLedOutcomeAsync(
        string pin,
        IActiveGoalCheck? goals,
        string kind = TrialModelPassService.EmployedKind
    )
    {
        var wired = new Wired(goals: goals);
        var held = (await wired.ReserveAsync())!;
        try
        {
            await wired.Service.MintAsync(
                wired.Request(held, pin, kind, turn: "model:r1:0:10"),
                default
            );
            return null;
        }
        catch (TrialModelPassException error)
        {
            return error.Code;
        }
    }

    private static OperationItem Goal(
        string state,
        string authorState,
        Guid? relationship = null,
        int version = 1,
        int approved = 0,
        object? payload = null
    ) =>
        new(
            Tenant,
            relationship ?? Relationship,
            Guid.NewGuid(),
            OperationVocabulary.Kinds.Goal,
            null,
            null,
            null,
            "A goal",
            null,
            null,
            null,
            state,
            authorState,
            version,
            approved,
            OperationVocabulary.Origins.Agent,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(payload ?? new { skillId = "SKILL_ONE" }),
            DateTimeOffset.UnixEpoch,
            DateTimeOffset.UnixEpoch,
            "test"
        );

    private static async Task<IActiveGoalCheck> GoalsAsync(params OperationItem[] items)
    {
        var store = new InMemoryAgentOperationStore();
        foreach (var item in items)
            await store.InsertAsync(item, default);
        return new OperationActiveGoalCheck(store);
    }

    private static readonly string Proposed = OperationVocabulary.States.Proposed;
    private static readonly string Suggested = OperationVocabulary.AuthorStates.AgentSuggested;

    [Theory]
    [InlineData(TrialModelPassService.ReasonerGoalLayerPin10)]
    [InlineData(TrialModelPassService.ReasonerGoalLayerPin11)]
    [InlineData(TrialModelPassService.ReasonerGoalLayerPin12)]
    [InlineData(TrialModelPassService.ReasonerGoalLayerPin13)]
    [InlineData(TrialModelPassService.ReasonerGoalLayerPin14)]
    [InlineData(TrialModelPassService.ReasonerGoalLayerPin15)]
    [InlineData(TrialModelPassService.GuardGoalLayerPin6)]
    [InlineData(TrialModelPassService.GuardGoalLayerPin7)]
    public async Task TheGoalLedLayersAreRefusedWithNoGoalOrWithoutAnyWayToCheck(string pin)
    {
        Assert.Equal(
            TrialModelPassCodes.LayerNotEnabled,
            await GoalLedOutcomeAsync(pin, await GoalsAsync())
        );
        Assert.Equal(TrialModelPassCodes.LayerNotEnabled, await GoalLedOutcomeAsync(pin, null));
    }

    [Theory]
    [InlineData("PROPOSED", "AGENT_SUGGESTED")]
    [InlineData("SUGGESTED", "AGENT_SUGGESTED")]
    [InlineData("PENDING_CONFIRMATION", "AGENT_SUGGESTED")]
    [InlineData("PENDING_CONFIRMATION", "CUSTOMER_EDITED")]
    [InlineData("HIDDEN", "CUSTOMER_EDITED")]
    [InlineData("REJECTED", "AGENT_SUGGESTED")]
    [InlineData("APPROVED", "AGENT_SUGGESTED")]
    public async Task AGoalThatTheOwnerDoesNotStandBehindDoesNotCount(string state, string author)
    {
        var goals = await GoalsAsync(
            Goal(state, author, payload: new { skillId = "S", pending = new { target = "9" } })
        );

        Assert.Equal(
            TrialModelPassCodes.LayerNotEnabled,
            await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin10, goals)
        );
        Assert.Equal(
            TrialModelPassCodes.LayerNotEnabled,
            await GoalLedOutcomeAsync(TrialModelPassService.GuardGoalLayerPin6, goals)
        );
    }

    [Fact]
    public async Task AConfirmedGoalOfAnotherRelationshipOfTheSameTenantDoesNotCount()
    {
        var goals = await GoalsAsync(
            Goal("CONFIRMED", "CUSTOMER_EDITED", relationship: Guid.NewGuid())
        );

        Assert.Equal(
            TrialModelPassCodes.LayerNotEnabled,
            await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin10, goals)
        );
    }

    [Fact]
    public async Task AnActiveGoalIsEnoughConfirmedApprovedOrAConfirmedOneBesideAPendingGoal()
    {
        foreach (
            var items in new[]
            {
                new[] { Goal("CONFIRMED", "CUSTOMER_EDITED") },
                new[] { Goal("APPROVED", "APPROVED_VERSION", version: 2, approved: 2) },
                new[]
                {
                    Goal("CONFIRMED", "CUSTOMER_EDITED"),
                    Goal(
                        "PENDING_CONFIRMATION",
                        "CUSTOMER_EDITED",
                        payload: new { skillId = "S2", pending = new { target = "12" } }
                    ),
                },
            }
        )
        {
            var goals = await GoalsAsync(items);
            Assert.Null(
                await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin10, goals)
            );
            Assert.Null(
                await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin11, goals)
            );
            Assert.Null(
                await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin12, goals)
            );
            Assert.Null(await GoalLedOutcomeAsync(TrialModelPassService.GuardGoalLayerPin6, goals));
        }
    }

    [Fact]
    public async Task OnceTheLastConfirmedGoalIsHiddenTheLayersAreRefusedAgain()
    {
        var store = new InMemoryAgentOperationStore();
        var goal = Goal("CONFIRMED", "CUSTOMER_EDITED");
        await store.InsertAsync(goal, default);
        var check = new OperationActiveGoalCheck(store);
        Assert.Null(await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin10, check));

        await store.UpdateAsync(goal with { State = "HIDDEN", VersionNo = 2 }, 1, default);

        Assert.Equal(
            TrialModelPassCodes.LayerNotEnabled,
            await GoalLedOutcomeAsync(TrialModelPassService.ReasonerGoalLayerPin10, check)
        );
    }

    [Fact]
    public async Task AGoalLedPinThatIsNotPublishedIsStillRefusedByThePublicationGate()
    {
        var wired = new Wired(
            layersPublished: false,
            goals: await GoalsAsync(Goal("CONFIRMED", "CUSTOMER_EDITED"))
        );
        var held = new ReasoningReservation(
            wired.Billing.ReservationId,
            540,
            wired.Clock.Now.AddMinutes(5),
            Execution
        );

        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() =>
                wired.Service.MintAsync(
                    wired.Request(
                        held,
                        TrialModelPassService.ReasonerGoalLayerPin10,
                        turn: "model:r1:0:10"
                    ),
                    default
                )
            )
        );
    }

    [Fact]
    public async Task TheEarlierPinsAndTheTrialKindDoNotAskForAGoal()
    {
        var none = await GoalsAsync();
        Assert.Null(await GoalLedOutcomeAsync(TrialModelPassService.ReasonerLayerPin6, none));
        Assert.Null(await GoalLedOutcomeAsync(TrialModelPassService.GuardLayerPin5, none));
        // a trial pass never names an employed pin, with or without a goal
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await GoalLedOutcomeAsync(
                TrialModelPassService.ReasonerGoalLayerPin10,
                await GoalsAsync(Goal("CONFIRMED", "CUSTOMER_EDITED")),
                TrialModelPassService.TrialKind
            )
        );
    }

    [Fact]
    public async Task APinNobodyListedIsStillRefusedAndATrialPassNeverNamesAnEmployedPin()
    {
        var wired = new Wired(ownerMemory: true);
        var held = (await wired.ReserveAsync())!;
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() =>
                wired.Service.MintAsync(
                    wired.Request(held, "professional_reasoner@5", turn: "model:r1:0:5"),
                    default
                )
            )
        );
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() =>
                wired.Service.MintAsync(
                    wired.Request(
                        held,
                        TrialModelPassService.ReasonerLayerPin6,
                        TrialModelPassService.TrialKind,
                        turn: "model:r1:0:6"
                    ),
                    default
                )
            )
        );
    }

    [Fact]
    public async Task LayersOfOneKindAreNeverAcceptedForTheOtherAndAnUnknownKindIsInvalid()
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;

        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() =>
                wired.Service.MintAsync(wired.Request(held, "skill_trial_planner@1"), default)
            )
        );
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() =>
                wired.Service.MintAsync(
                    wired.Request(
                        held,
                        TrialModelPassService.ReasonerLayerPin,
                        TrialModelPassService.TrialKind
                    ),
                    default
                )
            )
        );
        Assert.Equal(
            TrialModelPassCodes.RequestInvalid,
            await RefusedAsync(() =>
                wired.Service.MintAsync(wired.Request(held, kind: "STAFF"), default)
            )
        );
    }

    [Theory]
    [InlineData("DRAFT")]
    [InlineData("RETIRED")]
    public async Task ADraftOrRetiredEmployedLayerIsRefusedAtMintAndHoldsNothing(string status)
    {
        var wired = new Wired(layerStatus: status);
        var held = new ReasoningReservation(
            wired.Billing.ReservationId,
            540,
            wired.Clock.Now.AddMinutes(5),
            Execution
        );

        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
        );
        Assert.Null(await wired.ReserveAsync());
        Assert.DoesNotContain("reserve", wired.Billing.Calls);
    }

    [Theory]
    [InlineData("professional_reasoner@2")]
    [InlineData("professional_guard@2")]
    public async Task AnUnlistedEmployedLayerVersionIsRefusedAtMint(string pin)
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;

        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held, pin), default))
        );
    }

    [Fact]
    public async Task AnEmployedMintIsRefusedPlainlyWhenTheLayersAreNotPublishedAndNothingIsHeld()
    {
        var wired = new Wired(layersPublished: false);
        var held = new ReasoningReservation(
            wired.Billing.ReservationId,
            540,
            wired.Clock.Now.AddMinutes(5),
            Execution
        );

        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
        );
        Assert.Equal("TRIAL_PASS_LAYER_UNKNOWN", TrialModelPassCodes.LayerUnknown);

        // Nothing was reserved for a turn whose loop cannot run, so there is nothing to give back.
        Assert.Null(await wired.ReserveAsync());
        Assert.DoesNotContain("reserve", wired.Billing.Calls);
    }

    [Fact]
    public async Task TheMintProvesTheReservationWithBillingAndAnyOtherStateIsNoProof()
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;

        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            await RefusedAsync(() =>
                wired.Service.MintAsync(wired.Request(held, execution: Guid.NewGuid()), default)
            )
        );
        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            await RefusedAsync(() =>
                wired.Service.MintAsync(wired.Request(held with { Id = Guid.NewGuid() }), default)
            )
        );
        Assert.Equal(
            TrialModelPassCodes.CeilingAboveReservation,
            await RefusedAsync(() =>
                wired.Service.MintAsync(wired.Request(held, paise: 541), default)
            )
        );

        wired.Billing.FailReconcile = true;
        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
        );
        wired.Billing.FailReconcile = false;

        foreach (
            var state in new[]
            {
                OfferingUsageStates.Settled,
                OfferingUsageStates.Released,
                "EXPIRED",
            }
        )
        {
            wired.Billing.State = state;
            Assert.Equal(
                TrialModelPassCodes.ReservationUnproven,
                await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
            );
        }
    }

    [Fact]
    public async Task AReservationPastItsExpiryIsRefusedEvenWhileBillingStillHoldsIt()
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;
        wired.Clock.Now = held.ExpiresAt.AddSeconds(1);

        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
        );
    }

    [Fact]
    public async Task AnEmployedMintNeedsTheDispatchExecutionAndALiveParent()
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;
        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            await RefusedAsync(() =>
                wired.Service.MintAsync(wired.Request(held) with { ExecutionRef = null }, default)
            )
        );

        var trialParent = new Wired(true, true, "TRIAL_ACTIVE", "TRIAL");
        var other = (await trialParent.ReserveAsync())!;
        Assert.Equal(
            TrialModelPassCodes.NotEmployed,
            await RefusedAsync(() =>
                trialParent.Service.MintAsync(trialParent.Request(other), default)
            )
        );
    }

    [Fact]
    public async Task ATrialMintIsUnchangedByTheEngagementKind()
    {
        var wired = new Wired(true, true, "TRIAL_ACTIVE", "TRIAL");
        var held = new ReasoningReservation(Guid.NewGuid(), 540, wired.Clock.Now, Execution);

        var issued = await wired.Service.MintAsync(
            wired.Request(held, "skill_trial_planner@1", TrialModelPassService.TrialKind),
            default
        );

        var mandate = issued.Mandate;
        Assert.Equal("TRIAL_PLANNER_THINKING", mandate["operationalPurpose"]!.GetValue<string>());
        Assert.Equal("TRIAL_ACTIVE", mandate["relationshipLifecycle"]!.GetValue<string>());
        Assert.False(mandate["trialPass"]!.AsObject().ContainsKey("engagementKind"));
    }

    [Fact]
    public async Task VerifyAcceptsTheEmployedPassOnceAndRefusesAnAlteredPurpose()
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;
        var issued = await wired.Service.MintAsync(wired.Request(held), default);

        var altered = (JsonObject)issued.Mandate.DeepClone();
        altered["operationalPurpose"] = "TRIAL_PLANNER_THINKING";
        Assert.Equal(
            TrialModelPassCodes.Tampered,
            await RefusedAsync(() =>
                wired.Service.VerifyAsync(Tenant, Relationship, altered, 100, false, default)
            )
        );

        await wired.Service.VerifyAsync(Tenant, Relationship, issued.Mandate, 100, true, default);
        Assert.Equal(
            TrialModelPassCodes.Replayed,
            await RefusedAsync(() =>
                wired.Service.VerifyAsync(Tenant, Relationship, issued.Mandate, 100, true, default)
            )
        );
    }

    [Fact]
    public async Task TheInferenceOwnerAuthorisesTheEmployedPassAsALiveEmployment()
    {
        var wired = new Wired();
        var held = (await wired.ReserveAsync())!;
        var issued = await wired.Service.MintAsync(wired.Request(held), default);

        var grant = await wired.Service.AuthorizeInferenceAsync(
            Tenant,
            Relationship,
            issued.PassId,
            issued.Mandate["mandateDigest"]!.GetValue<string>(),
            Guid.NewGuid(),
            TrialPassInferencePhase.Resolve,
            default
        );

        Assert.Equal("professional_reasoner", grant.Layer.Name);
        Assert.Equal(540, grant.Record.CeilingPaise);
    }

    [Fact]
    public async Task TheDispatchReservesOnlyWhileTheSwitchIsOnAndTheReservationNamesItsExecution()
    {
        var off = new Wired(switchOn: false);
        Assert.Null(await off.ReserveAsync());
        Assert.Empty(off.Billing.Calls);

        var on = new Wired();
        var reserved = await on.ReserveAsync();

        Assert.NotNull(reserved);
        Assert.Equal(on.Billing.ReservationId, reserved.Id);
        Assert.Equal(540, reserved.Paise);
        Assert.Equal(Execution, reserved.ExecutionRef);
        Assert.Equal(on.Clock.Now + BillingReasoningReservations.Lifetime, reserved.ExpiresAt);
    }

    [Fact]
    public async Task ABillingFailureAReplayOfAClosedReservationAndANonLiveEmploymentAreNoAllowance()
    {
        var failing = new Wired();
        failing.Billing.FailReserve = true;
        Assert.Null(await failing.ReserveAsync());

        var closed = new Wired();
        closed.Billing.State = OfferingUsageStates.Released;
        Assert.Null(await closed.ReserveAsync());

        var zero = new Wired();
        zero.Billing.Paise = 0;
        Assert.Null(await zero.ReserveAsync());

        var trial = new Wired();
        Assert.Null(
            await trial.Reservations.ReserveAsync(
                LiveMandate() with
                {
                    RelationshipLifecycle = "TRIAL_ACTIVE",
                    EngagementMode = "TRIAL",
                },
                Execution,
                default
            )
        );
        Assert.Empty(trial.Billing.Calls);
    }

    [Theory]
    [InlineData(true, "settle:1")]
    [InlineData(false, "release")]
    public async Task TheEndOfTheTurnSettlesAUsedAllowanceReleasesAnUnusedOneAndRepeatsAreHarmless(
        bool used,
        string expected
    )
    {
        var wired = new Wired(true, true, "ACTIVE", "LIVE", used);
        await wired.ReserveAsync();

        await wired.Reservations.CloseAsync(Tenant, Relationship, Idempotency, Execution, default);
        await wired.Reservations.CloseAsync(Tenant, Relationship, Idempotency, Execution, default);

        Assert.Single(wired.Billing.Calls, call => call is "release" || call.StartsWith("settle"));
        Assert.Contains(expected, wired.Billing.Calls);
    }

    [Fact]
    public async Task AnAllowanceIsReturnedWhenTheDispatchFailsAndNothingHappensWithTheSwitchOff()
    {
        var wired = new Wired();
        await wired.ReserveAsync();

        await wired.Reservations.ReleaseAsync(LiveMandate(), Execution, default);

        Assert.Equal(OfferingUsageStates.Released, wired.Billing.State);

        var off = new Wired(switchOn: false);
        await off.Reservations.CloseAsync(Tenant, Relationship, Idempotency, Execution, default);
        Assert.Empty(off.Billing.Calls);
    }

    private sealed class DomainLayer(PromptLayer? layer, Exception? fault = null)
        : IDomainLayerSource
    {
        public Task<PromptLayer?> FindPinnedL3Async(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        ) => fault is null ? Task.FromResult(layer) : Task.FromException<PromptLayer?>(fault);
    }

    private static PromptLayer L3(string text = "DOMAIN EXPERTISE", string status = "PUBLISHED") =>
        new(
            Guid.NewGuid(),
            "L3",
            "dma_expertise",
            1,
            text,
            "sha256:" + new string('e', 64),
            status,
            "founder"
        );

    private static async Task<(TrialPassInferenceGrant Grant, JsonObject Mandate)> AuthorizeAsync(
        Wired wired,
        string pin = TrialModelPassService.ReasonerLayerPin
    )
    {
        var held = (await wired.ReserveAsync())!;
        var issued = await wired.Service.MintAsync(wired.Request(held, pin, turn: pin), default);
        var grant = await wired.Service.AuthorizeInferenceAsync(
            Tenant,
            Relationship,
            issued.PassId,
            issued.Mandate["mandateDigest"]!.GetValue<string>(),
            Guid.NewGuid(),
            TrialPassInferencePhase.Resolve,
            default
        );
        return (grant, issued.Mandate);
    }

    [Fact]
    public async Task TheEmployedReasonersModelRequestCarriesThePinnedL3BeforeItsL4AndOneDigestCoversBoth()
    {
        var wired = new Wired(domain: new DomainLayer(L3()));

        var (grant, mandate) = await AuthorizeAsync(wired);

        Assert.Equal("DOMAIN EXPERTISE\n\ntext", grant.PromptText);
        var digest = TrialModelPassService.ArtifactDigest(grant.PromptText);
        Assert.Equal(digest, grant.PromptDigest);
        Assert.Equal(digest, mandate["promptDigest"]!.GetValue<string>());
    }

    [Fact]
    public async Task WithoutAPinnedL3TheRequestIsTheL4AloneAsBefore()
    {
        var (grant, _) = await AuthorizeAsync(new Wired(domain: new DomainLayer(null)));
        var (bare, _) = await AuthorizeAsync(new Wired());

        Assert.Equal("text", grant.PromptText);
        Assert.Equal(bare.PromptDigest, grant.PromptDigest);
    }

    [Fact]
    public async Task TheGuardPassIsNeverComposedWithADomainLayer()
    {
        var (grant, _) = await AuthorizeAsync(
            new Wired(domain: new DomainLayer(L3())),
            TrialModelPassService.GuardLayerPin
        );

        Assert.Equal("text", grant.PromptText);
    }

    [Fact]
    public async Task ARetiredButPinnedL3IsStillServedToItsEngagement()
    {
        var (grant, _) = await AuthorizeAsync(
            new Wired(domain: new DomainLayer(L3("OLD EXPERTISE", "RETIRED")))
        );

        Assert.StartsWith("OLD EXPERTISE", grant.PromptText);
    }

    [Fact]
    public async Task ACorruptedPinIsRefusedAndNeverServed()
    {
        var wired = new Wired(
            domain: new DomainLayer(null, new TrialModelPassException(TrialModelPassCodes.Tampered))
        );
        var held = (await wired.ReserveAsync())!;

        Assert.Equal(
            TrialModelPassCodes.Tampered,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
        );
    }

    [Fact]
    public async Task AComposedPromptPastTheRuntimeLimitIsRefusedNotCut()
    {
        var wired = new Wired(domain: new DomainLayer(L3(new string('x', 32_000))));
        var held = (await wired.ReserveAsync())!;

        Assert.Equal(
            TrialModelPassCodes.PromptTooLong,
            await RefusedAsync(() => wired.Service.MintAsync(wired.Request(held), default))
        );
    }
}
