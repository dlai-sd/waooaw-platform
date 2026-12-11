// Implements: architecture/reference/components/dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md option B (one-tap confirmation from the owner digest) (WC-219 package W1)
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.Booking;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc219W;

public sealed class Wc219WOneTapWiringTests
{
    private static readonly Guid Tenant = BookingRig.Tenant;
    private static readonly Guid Relationship = BookingRig.Relationship;
    private const string Payee = BookingRig.Payee;

    private sealed class EvidenceGateway : IRelationshipConstitutionalGateway
    {
        public List<string> Actions { get; } = [];
        public List<JsonElement> Parameters { get; } = [];

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        )
        {
            Actions.Add(actionType);
            Parameters.Add(JsonSerializer.SerializeToElement(actionParameters));
            return Task.FromResult(Guid.NewGuid());
        }
    }

    private sealed class Versions : IDecisionSpaceVersions
    {
        public long? Current(Guid tenantId, Guid relationshipId) => 7;
    }

    private sealed class Approvals
    {
        public EvidenceGateway Gateway { get; } = new();
        public RealWorkDecisionService Decisions { get; }
        public ApprovalArtifactService Service { get; }
        public InMemoryApprovedArtifactLinkStore Links { get; } = new();

        public Approvals()
        {
            var clock = new FixedClock(new DateTimeOffset(2026, 12, 1, 9, 0, 0, TimeSpan.Zero));
            var ledger = new InMemoryRealWorkLedger();
            var artifacts = new RealWorkArtifactService(ledger, clock);
            var versions = new Versions();
            Decisions = new RealWorkDecisionService(
                ledger,
                artifacts,
                Gateway,
                clock,
                versions,
                null,
                new ApprovalExpiryPolicy(
                    false,
                    new ApprovalWindows(
                        ApprovalWindowOptions.From(
                            new ConfigurationBuilder()
                                .AddInMemoryCollection(
                                    new Dictionary<string, string?>
                                    {
                                        [ApprovalWindowOptions.HoursKey] = "24",
                                        [ApprovalWindowOptions.ExtendedHoursKey] = "72",
                                    }
                                )
                                .Build()
                        )
                    )
                )
            );
            Service = new ApprovalArtifactService(
                artifacts,
                Decisions,
                Links,
                new InMemoryApprovedOfferStore(),
                versions,
                clock,
                new ApprovalArtifactOptions(true)
            );
        }

        public Task<ApprovedArtifactLink> ApproveAsync(ApprovalActor actor, Guid item) =>
            Service.RecordApprovalAsync(
                actor,
                new ApprovedItemFacts(
                    item,
                    "CONTENT",
                    "Booking",
                    "Haircut on the approved slot.",
                    "FACEBOOK",
                    JsonSerializer.SerializeToElement(new { }),
                    1
                ),
                default
            );
    }

    private static ApprovalActor Actor(string audience = WorkbenchAudiences.CustomerOwner) =>
        new(Tenant, Relationship, Guid.NewGuid(), audience, "TEST_PROFESSIONAL");

    [Fact]
    public async Task TheSecondActIsRecordedForThePayeeAccountAndTheSlotDaysAndBothEvidenceIdsComeBack()
    {
        var approvals = new Approvals();
        var item = Guid.NewGuid();
        var owner = Actor();
        var link = await approvals.ApproveAsync(owner, item);
        var terms = BookingRig.DefaultTerms();
        var act = new ApprovalBookingSecondAct(approvals.Service, approvals.Decisions);

        var evidence = await act.RecordAsync(owner, terms, item, 1, Guid.NewGuid(), default);

        Assert.NotNull(evidence);
        var state = approvals.Decisions.Check(
            Tenant,
            Relationship,
            link.ArtifactId,
            link.ArtifactDigest
        );
        Assert.Equal(state.Approval!.EvidenceId, evidence.ApprovalEvidenceId);
        Assert.Equal(state.ScopeConfirmation!.EvidenceId, evidence.ScopeEvidenceId);
        var scope = state.ScopeConfirmation.Scope!;
        Assert.Equal(ApprovalBookingSecondAct.Platform, scope.Platform);
        Assert.Equal(Payee, scope.AccountId);
        Assert.Equal(DateOnly.FromDateTime(terms.SlotStart.UtcDateTime), scope.WindowStart);
        Assert.Equal(DateOnly.FromDateTime(terms.SlotEnd.UtcDateTime), scope.WindowEnd);
        Assert.Equal(
            1,
            approvals.Gateway.Actions.Count(a => a == "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY")
        );
    }

    [Fact]
    public async Task ARepeatedTapRecordsNoSecondScopeRecord()
    {
        var approvals = new Approvals();
        var item = Guid.NewGuid();
        var owner = Actor();
        await approvals.ApproveAsync(owner, item);
        var act = new ApprovalBookingSecondAct(approvals.Service, approvals.Decisions);
        var booking = Guid.NewGuid();

        var first = await act.RecordAsync(
            owner,
            BookingRig.DefaultTerms(),
            item,
            1,
            booking,
            default
        );
        var again = await act.RecordAsync(
            owner,
            BookingRig.DefaultTerms(),
            item,
            1,
            booking,
            default
        );

        Assert.Equal(first, again);
        Assert.Equal(
            1,
            approvals.Gateway.Actions.Count(a => a == "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY")
        );
    }

    [Theory]
    [InlineData(WorkbenchAudiences.Steward)]
    [InlineData(WorkbenchAudiences.Beneficiary)]
    public async Task OnlyTheOwnerOrTheDelegateMakesTheSecondActAndNothingIsRecordedForAnyoneElse(
        string audience
    )
    {
        var approvals = new Approvals();
        var item = Guid.NewGuid();
        await approvals.ApproveAsync(Actor(), item);
        var act = new ApprovalBookingSecondAct(approvals.Service, approvals.Decisions);

        var evidence = await act.RecordAsync(
            Actor(audience),
            BookingRig.DefaultTerms(),
            item,
            1,
            Guid.NewGuid(),
            default
        );

        Assert.Null(evidence);
        Assert.DoesNotContain("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY", approvals.Gateway.Actions);
    }

    [Fact]
    public async Task AnItemTheOwnerNeverApprovedHasNoSecondAct()
    {
        var approvals = new Approvals();
        var act = new ApprovalBookingSecondAct(approvals.Service, approvals.Decisions);

        var evidence = await act.RecordAsync(
            Actor(),
            BookingRig.DefaultTerms(),
            Guid.NewGuid(),
            1,
            Guid.NewGuid(),
            default
        );

        Assert.Null(evidence);
    }

    // ───────────────────────── the owner route ─────────────────────────

    private sealed class Route
    {
        public BookingRig Rig { get; }
        public FakeSecondAct Second { get; }
        public FakePaidHolds Paid { get; } = new();
        public Guid Owner { get; } = Guid.NewGuid();
        public Guid Evaluator { get; } = Guid.NewGuid();
        public Guid Stranger { get; } = Guid.NewGuid();
        public BookingConfirmController Controller { get; }
        public BookingHold Hold { get; private set; } = null!;

        public Route(bool enabled = true, Guid? participant = null)
        {
            Rig = new BookingRig(enabled: enabled);
            Second = new FakeSecondAct(Rig.Log);
            var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
            Seed(factory);
            var relationships = new EmploymentRelationshipService(
                factory,
                new RecordingRelationshipConstitutionalGateway(),
                NullLogger<EmploymentRelationshipService>.Instance
            );
            Controller = new BookingConfirmController(
                relationships,
                new BookingOneTapConfirm(
                    Rig.Holds,
                    Paid,
                    Rig.Terms,
                    Rig.Payments,
                    Rig.Settlement,
                    Second,
                    Rig.Executor,
                    Rig.Options,
                    Rig.Clock
                ),
                Rig.Options
            )
            {
                ControllerContext = Context(participant ?? Owner),
            };
        }

        private void Seed(InMemoryEmploymentRelationshipFactory factory)
        {
            using var db = factory.CreateDbContext();
            db.EmploymentRelationships.Add(
                new EmploymentRelationship
                {
                    RelationshipId = Relationship,
                    TenantId = Tenant,
                    ProfessionalType = "TEST_PROFESSIONAL",
                    ProfessionalVersion = "1.0.0",
                    AcquisitionMode = "HIRE",
                    EvaluationIntentId = Guid.NewGuid(),
                    InitiatingParticipantId = Owner,
                    State = EmploymentRelationshipState.Active,
                    StateVersion = 1,
                }
            );
            foreach (
                var (participant, role) in new[]
                {
                    (Owner, RelationshipParticipantRole.Employer),
                    (Evaluator, RelationshipParticipantRole.Evaluator),
                }
            )
                db.RelationshipParticipants.Add(
                    new RelationshipParticipant
                    {
                        TenantId = Tenant,
                        RelationshipId = Relationship,
                        ParticipantId = participant,
                        Role = role,
                        BoundEvidenceId = Guid.NewGuid(),
                    }
                );
            db.SaveChanges();
        }

        public ControllerContext Context(Guid participant)
        {
            var http = new DefaultHttpContext
            {
                User = new ClaimsPrincipal(
                    new ClaimsIdentity(
                        [
                            new Claim("tenant_id", Tenant.ToString()),
                            new Claim("participant_id", participant.ToString()),
                        ],
                        "Test"
                    )
                ),
            };
            http.Items[TenantIsolationMiddleware.TenantIdItemKey] = Tenant.ToString();
            return new ControllerContext { HttpContext = http };
        }

        public async Task<BookingHold> CapturedAsync()
        {
            var held = await Rig.HeldWithLinkAsync();
            Rig.Payments.Statuses[held.PaymentRef!] = new PaymentStatusResult(
                ProviderPaymentStatuses.Paid,
                BookingRig.Amount,
                BookingRig.Currency,
                BookingRig.Start.AddMinutes(10)
            );
            await Rig.Settlement.ApplyAsync(
                new BookingHoldRef(held.TenantId, held.RelationshipId, held.HoldId),
                new PaymentObservation(
                    ProviderPaymentStatuses.Paid,
                    BookingRig.Amount,
                    BookingRig.Currency,
                    BookingRig.Start.AddMinutes(10)
                ),
                default
            );
            Hold = (await Rig.Holds.GetAsync(Tenant, Relationship, held.HoldId, default))!;
            return Hold;
        }

        public Task<IActionResult> ConfirmAsync(
            Guid? booking = null,
            Guid? item = null,
            int itemVersion = 1,
            int? version = null
        ) =>
            Controller.ConfirmAsync(
                Relationship,
                booking ?? Hold.HoldId,
                new ConfirmPaidBookingRequest(
                    item ?? BookingRig.Item,
                    itemVersion,
                    version ?? Hold.Version
                ),
                default
            );
    }

    private static int StatusOf(IActionResult result) =>
        Assert.IsAssignableFrom<ObjectResult>(result).StatusCode!.Value;

    private static JsonElement Body(IActionResult result) =>
        JsonSerializer.SerializeToElement(Assert.IsAssignableFrom<ObjectResult>(result).Value);

    [Fact]
    public async Task TheOwnersTapOnThePaidHoldConfirmsItThroughTheRouteAndNamesBothEvidenceIds()
    {
        var route = new Route();
        var paid = await route.CapturedAsync();

        var result = await route.ConfirmAsync();

        Assert.Equal(200, StatusOf(result));
        var body = Body(result);
        Assert.True(body.GetProperty("confirmed").GetBoolean());
        Assert.Equal("CONFIRMED", body.GetProperty("state").GetString());
        Assert.Equal(paid.Version + 1, body.GetProperty("version").GetInt32());
        Assert.Equal(
            route.Second.ApprovalEvidence,
            body.GetProperty("approvalEvidenceId").GetGuid()
        );
        Assert.Equal(route.Second.ScopeEvidence, body.GetProperty("scopeEvidenceId").GetGuid());
        Assert.Equal("TEST_PROFESSIONAL", route.Second.Actor!.ProfessionalType);
        Assert.Equal(WorkbenchAudiences.CustomerOwner, route.Second.Actor.Audience);
        Assert.Equal(route.Owner, route.Second.Actor.ParticipantId);
    }

    [Fact]
    public async Task TheDigestEntryListsThePaidHoldsOfThisRelationship()
    {
        var route = new Route();
        var paid = await route.CapturedAsync();
        route.Paid.Rows.Add(
            new PaidHoldSummary(
                paid.HoldId,
                paid.Version,
                paid.ContactRef,
                paid.Service,
                paid.SlotStart,
                paid.SlotEnd,
                paid.HoldExpiresAt,
                paid.ApprovedAmountMinor,
                paid.ApprovedCurrency
            )
        );

        var result = await route.Controller.AwaitingAsync(Relationship, default);

        Assert.Equal(200, StatusOf(result));
        var item = Assert.Single(Body(result).GetProperty("items").EnumerateArray());
        Assert.Equal(paid.HoldId, item.GetProperty("BookingRef").GetGuid());
    }

    [Theory]
    [InlineData("stranger", 403, "BOOKING_NOT_ACCESSIBLE")]
    [InlineData("evaluator", 403, "OWNER_ACT_REQUIRED")]
    public async Task OnlyTheOwnerOrTheDelegateOfTheRelationshipReachesTheTap(
        string who,
        int status,
        string code
    )
    {
        var route = new Route();
        await route.CapturedAsync();
        route.Controller.ControllerContext = route.Context(
            who == "stranger" ? route.Stranger : route.Evaluator
        );

        var confirm = await route.ConfirmAsync();
        var list = await route.Controller.AwaitingAsync(Relationship, default);

        Assert.Equal(status, StatusOf(confirm));
        Assert.Equal(code, Body(confirm).GetProperty("code").GetString());
        Assert.Equal(status, StatusOf(list));
        Assert.Equal(0, route.Second.Calls);
    }

    [Fact]
    public async Task ARequestWithoutATenantOrAParticipantIsNotAccessible()
    {
        var route = new Route();
        await route.CapturedAsync();
        route.Controller.ControllerContext = new ControllerContext
        {
            HttpContext = new DefaultHttpContext(),
        };

        var result = await route.ConfirmAsync();

        Assert.Equal(403, StatusOf(result));
        Assert.Equal(0, route.Second.Calls);
    }

    [Fact]
    public async Task WhileTheBookingExecutorIsOffEveryRouteAnswersNotFound()
    {
        var route = new Route(enabled: false);

        var confirm = await route.Controller.ConfirmAsync(
            Relationship,
            Guid.NewGuid(),
            new ConfirmPaidBookingRequest(BookingRig.Item, 1, 1),
            default
        );
        var list = await route.Controller.AwaitingAsync(Relationship, default);

        Assert.Equal(404, StatusOf(confirm));
        Assert.Equal("BOOKING_DISABLED", Body(confirm).GetProperty("code").GetString());
        Assert.Equal(404, StatusOf(list));
    }

    [Theory]
    [InlineData("item")]
    [InlineData("itemVersion")]
    [InlineData("version")]
    public async Task ATapWithoutTheItemTheItemVersionOrTheVersionTheOwnerSawIsInvalid(
        string missing
    )
    {
        var route = new Route();
        await route.CapturedAsync();

        var result = await route.Controller.ConfirmAsync(
            Relationship,
            route.Hold.HoldId,
            new ConfirmPaidBookingRequest(
                missing == "item" ? Guid.Empty : BookingRig.Item,
                missing == "itemVersion" ? 0 : 1,
                missing == "version" ? 0 : route.Hold.Version
            ),
            default
        );

        Assert.Equal(400, StatusOf(result));
        Assert.Equal(0, route.Second.Calls);
    }

    [Theory]
    [InlineData("unknown", 404, "BOOKING_NOT_FOUND")]
    [InlineData("stale", 409, "VERSION_CONFLICT")]
    public async Task ARefusedTapAnswersWithItsRuleAndConfirmsNothing(
        string scenario,
        int status,
        string code
    )
    {
        var route = new Route();
        await route.CapturedAsync();

        var result =
            scenario == "unknown"
                ? await route.ConfirmAsync(booking: Guid.NewGuid())
                : await route.ConfirmAsync(version: route.Hold.Version - 1);

        Assert.Equal(status, StatusOf(result));
        Assert.Equal(code, Body(result).GetProperty("code").GetString());
        Assert.Equal(0, route.Second.Calls);
    }

    [Fact]
    public async Task WithoutTheOwnersActTheRouteAnswersForbidden()
    {
        var route = new Route();
        await route.CapturedAsync();
        route.Second.Refuse = true;

        var result = await route.ConfirmAsync();

        Assert.Equal(403, StatusOf(result));
        Assert.Equal("OWNER_ACT_REQUIRED", Body(result).GetProperty("code").GetString());
    }
}
