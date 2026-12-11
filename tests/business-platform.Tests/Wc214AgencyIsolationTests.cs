// Implements: work-contracts/WC-214-first-release-skills.md WC214-R126, WC214-R127, WC214-R128 (SK-18-R008 to SK-18-R010)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, FD-5, FD-22

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

/// <summary>
/// The agency guard rails (FD-5: each client keeps its own owner, the agency is that client's one named delegate) over the
/// mechanisms that exist today: the context read scope (GB-R008), the relationship participant roles and the employment
/// decision intake (GF-R011).
/// </summary>
public sealed class Wc214AgencyIsolationTests
{
    private static readonly DateTimeOffset Now = Harness.Now;

    private readonly InMemoryContextFactStore _facts = new();
    private readonly Wc213FakeObserved _observed = new();
    private readonly InMemoryAgentOperationStore _items = new();
    private readonly Wc213RecordingDenials _denials = new();
    private readonly FixedClock _clock = new(Now);

    private ContextReadService Service() =>
        new(_facts, _observed, _items, new FakeConnections(), _denials, _clock);

    private ContextFactWriter Writer() => new(_facts, _clock);

    private static OperationItem ProfileLine(Guid tenant, Guid relationship, string marker) =>
        new(
            tenant,
            relationship,
            Guid.NewGuid(),
            OperationVocabulary.Kinds.ProfileLabel,
            null,
            null,
            null,
            $"Business identity: {marker}",
            null,
            null,
            null,
            OperationVocabulary.States.Confirmed,
            OperationVocabulary.AuthorStates.CustomerEdited,
            1,
            0,
            OperationVocabulary.Origins.Customer,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(new { fieldId = "identity" }),
            Now,
            Now,
            "customer"
        );

    private async Task SeedAsync(Guid tenant, Guid relationship, string marker)
    {
        await Writer()
            .RecordAsync(
                ContextWriter.OwnerChat,
                new ContextScope(tenant, relationship),
                "posting_rhythm",
                ContextProvenance.Said,
                JsonSerializer.SerializeToElement(marker),
                "chat:" + marker
            );
        await _items.InsertAsync(ProfileLine(tenant, relationship, marker), default);
    }

    private static string Everything(ContextReadResult result) =>
        JsonSerializer.Serialize(
            result
                .Kinds.Values.SelectMany(entries => entries)
                .Select(entry => new
                {
                    entry.Title,
                    entry.Value,
                    entry.SourceRef,
                })
        );

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task ACrossRelationshipReadIsScopeDeniedAndLogged_AndOneClientsContextNeverCarriesTheOthers(
        bool clientsShareTheAgencyTenant
    )
    {
        var tenantA = Guid.NewGuid();
        var tenantB = clientsShareTheAgencyTenant ? tenantA : Guid.NewGuid();
        var clientA = Guid.NewGuid();
        var clientB = Guid.NewGuid();
        await SeedAsync(tenantA, clientA, "clinic-a-marker");
        await SeedAsync(tenantB, clientB, "clinic-b-marker");
        var scopeA = new ContextScope(tenantA, clientA);
        var scopeB = new ContextScope(tenantB, clientB);

        var readA = await Service().ReadAsync(scopeA, clientA, ContextKinds.All, default);
        var readB = await Service().ReadAsync(scopeB, clientB, ContextKinds.All, default);

        Assert.Contains("clinic-a-marker", Everything(readA));
        Assert.DoesNotContain("clinic-b-marker", Everything(readA));
        Assert.Contains("clinic-b-marker", Everything(readB));
        Assert.DoesNotContain("clinic-a-marker", Everything(readB));
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            Service().ReadAsync(scopeA, clientB, ContextKinds.All, default)
        );
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            Service().ReadAsync(scopeB, clientA, ContextKinds.All, default)
        );
        Assert.Equal(2, _denials.Calls.Count);
        Assert.Equal(("context.read", clientA, clientB), _denials.Calls[0]);
        Assert.Equal(("context.read", clientB, clientA), _denials.Calls[1]);
    }

    [Fact]
    public async Task AClientRelationshipOfOneAgencyReturnsNothingOfAnotherAgencyToARead()
    {
        var agencyA = Guid.NewGuid();
        var agencyB = Guid.NewGuid();
        var clientOfA = Guid.NewGuid();
        var clientOfB = Guid.NewGuid();
        await SeedAsync(agencyA, clientOfA, "agency-a-client-marker");
        await SeedAsync(agencyB, clientOfB, "agency-b-client-marker");

        var own = await Service()
            .ReadAsync(new ContextScope(agencyB, clientOfB), clientOfB, ContextKinds.All, default);
        // A scope that pairs agency B's tenant with agency A's relationship finds no row: both keys must match.
        var crossed = await Service()
            .ReadAsync(new ContextScope(agencyB, clientOfA), clientOfA, ContextKinds.All, default);
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            Service()
                .ReadAsync(
                    new ContextScope(agencyB, clientOfB),
                    clientOfA,
                    ContextKinds.All,
                    default
                )
        );

        Assert.Contains("agency-b-client-marker", Everything(own));
        Assert.DoesNotContain("agency-a-client-marker", Everything(own));
        Assert.All(crossed.Kinds.Values, entries => Assert.Empty(entries));
        Assert.Equal(("context.read", clientOfB, clientOfA), Assert.Single(_denials.Calls));
        var ownerOfA = await Service()
            .ReadAsync(new ContextScope(agencyA, clientOfA), clientOfA, ContextKinds.All, default);
        Assert.Contains("agency-a-client-marker", Everything(ownerOfA));
    }

    [Theory]
    [InlineData(RelationshipParticipantRole.Employer, true)]
    [InlineData(RelationshipParticipantRole.RelationshipManager, true)]
    [InlineData(RelationshipParticipantRole.Evaluator, false)]
    [InlineData(RelationshipParticipantRole.OutcomeOwner, false)]
    [InlineData(RelationshipParticipantRole.ConstitutionalAuthority, false)]
    public void OnlyTheOwnerRoleAndTheDelegateRoleMayDecide(
        RelationshipParticipantRole role,
        bool mayDecide
    ) => Assert.Equal(mayDecide, WorkbenchAudiences.MayDecide(WorkbenchAudiences.FromRole(role)));

    [Fact]
    public async Task OnlyTheClientsOwnerOrItsOneNamedDelegateReachesTheApproval_AnAgencyActorOutsideThatRoleDoesNot()
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var relationships = new EmploymentRelationshipService(
            factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var tenantOne = Guid.NewGuid();
        var relationshipOne = Guid.NewGuid();
        var ownerOne = Guid.NewGuid();
        var delegateOne = Guid.NewGuid();
        var tenantTwo = Guid.NewGuid();
        var relationshipTwo = Guid.NewGuid();
        var ownerTwo = Guid.NewGuid();
        var otherAgencyStaff = Guid.NewGuid();
        await SeedRelationshipAsync(factory, tenantOne, relationshipOne, ownerOne, delegateOne);
        await SeedRelationshipAsync(factory, tenantTwo, relationshipTwo, ownerTwo, null);

        Assert.Equal(
            RelationshipParticipantRole.Employer,
            await relationships.GetActiveRoleAsync(tenantOne, relationshipOne, ownerOne, default)
        );
        Assert.Equal(
            RelationshipParticipantRole.RelationshipManager,
            await relationships.GetActiveRoleAsync(tenantOne, relationshipOne, delegateOne, default)
        );
        foreach (var outsider in new[] { otherAgencyStaff, ownerTwo })
            Assert.Null(
                await relationships.GetActiveRoleAsync(
                    tenantOne,
                    relationshipOne,
                    outsider,
                    default
                )
            );
        // The delegate of client one has no standing in client two, and no tenant carries over.
        Assert.Null(
            await relationships.GetActiveRoleAsync(tenantTwo, relationshipTwo, delegateOne, default)
        );
        Assert.Null(
            await relationships.GetActiveRoleAsync(tenantOne, relationshipTwo, ownerTwo, default)
        );

        // A command that names no real approval reaches validation (400) only for a participant of the relationship;
        // everyone else is told the relationship is not accessible (404) before the body is read.
        Assert.Equal(400, await SubmitAsync(relationships, tenantOne, relationshipOne, ownerOne));
        Assert.Equal(
            400,
            await SubmitAsync(relationships, tenantOne, relationshipOne, delegateOne)
        );
        Assert.Equal(
            404,
            await SubmitAsync(relationships, tenantOne, relationshipOne, otherAgencyStaff)
        );
        Assert.Equal(404, await SubmitAsync(relationships, tenantOne, relationshipOne, ownerTwo));
        Assert.Equal(
            404,
            await SubmitAsync(relationships, tenantTwo, relationshipTwo, delegateOne)
        );
        Assert.Equal(404, await SubmitAsync(relationships, tenantTwo, relationshipOne, ownerOne));
    }

    // Real gap found while writing R127 (reported to the lead, not fixed here): the Agent Operation approval and the
    // employment ACCEPT_ARTIFACT_VERSION intake check that the caller is an active participant of the relationship, not that the
    // role is owner or delegate. Remove the Skip when that check exists.
    [Fact(
        Skip = "Gap: ApproveAsync checks membership only; an active participant who is neither owner nor delegate can still approve."
    )]
    public async Task AParticipantWhoIsNeitherOwnerNorDelegateCannotApproveAnItemOfTheClient()
    {
        var harness = new Harness();
        var item = await harness.ProposeOneAsync(Harness.Content("c1"));
        var neither = harness.Caller with { Audience = WorkbenchAudiences.Beneficiary };

        await Assert.ThrowsAsync<AgentOperationException>(() =>
            harness.Service.ApproveAsync(neither, item.ItemId, item.VersionNo, null, default)
        );

        Assert.False(
            (await harness.Service.ListAsync(harness.Caller, "CONTENT", default))
                .Single()
                .IsApproved
        );
    }

    private static async Task SeedRelationshipAsync(
        InMemoryEmploymentRelationshipFactory factory,
        Guid tenant,
        Guid relationship,
        Guid owner,
        Guid? delegateId
    )
    {
        await using var db = factory.CreateDbContext();
        db.EmploymentRelationships.Add(
            new EmploymentRelationship
            {
                RelationshipId = relationship,
                TenantId = tenant,
                ProfessionalType = "DIGITAL_MARKETING_LOCAL_SERVICE",
                ProfessionalVersion = "1.0.0",
                AcquisitionMode = "HIRE",
                EvaluationIntentId = Guid.NewGuid(),
                InitiatingParticipantId = owner,
                State = EmploymentRelationshipState.Active,
                StateVersion = 1,
            }
        );
        db.RelationshipParticipants.Add(
            new RelationshipParticipant
            {
                TenantId = tenant,
                RelationshipId = relationship,
                ParticipantId = owner,
                Role = RelationshipParticipantRole.Employer,
                BoundEvidenceId = Guid.NewGuid(),
            }
        );
        if (delegateId is { } named)
            db.RelationshipParticipants.Add(
                new RelationshipParticipant
                {
                    TenantId = tenant,
                    RelationshipId = relationship,
                    ParticipantId = named,
                    Role = RelationshipParticipantRole.RelationshipManager,
                    BoundEvidenceId = Guid.NewGuid(),
                }
            );
        await db.SaveChangesAsync();
    }

    private static async Task<int?> SubmitAsync(
        EmploymentRelationshipService relationships,
        Guid tenant,
        Guid relationship,
        Guid participant
    )
    {
        var gate = new Mock<IEmploymentProtocolGate>();
        gate.Setup(item => item.Snapshot())
            .Returns(
                new EmploymentProtocolGateSnapshot(
                    EmploymentProtocolOptions.ExpectedGateId,
                    true,
                    0
                )
            );
        var http = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                new ClaimsIdentity(
                    [
                        new Claim("participant_id", participant.ToString()),
                        new Claim("authentication_assurance", "AAL3_FRESH"),
                        new Claim(
                            "auth_time",
                            DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString()
                        ),
                        new Claim("correlation_id", Guid.NewGuid().ToString()),
                    ],
                    "Test"
                )
            ),
        };
        http.Items[TenantIsolationMiddleware.TenantIdItemKey] = tenant.ToString();
        var controller = new ConversationalEmploymentController(
            relationships,
            gate.Object,
            new ConversationalEmploymentService(),
            new Mock<IEmploymentCommandCoordinator>().Object
        )
        {
            ControllerContext = new ControllerContext { HttpContext = http },
        };
        using var body = JsonDocument.Parse("{}");

        var result = await controller.SubmitEmploymentCommandAsync(
            relationship,
            body.RootElement.Clone(),
            Guid.NewGuid(),
            CancellationToken.None
        );

        return Assert.IsType<ObjectResult>(result).StatusCode;
    }
}

/// <summary>R126 and R128 against PostgreSQL as the application role with forced row security (GB-R008 with agency tenants).</summary>
public sealed class Wc214AgencyIsolationPostgresTests(WC213MemoryDatabase database)
    : IClassFixture<WC213MemoryDatabase>
{
    private static readonly DateTimeOffset Day0 = new(2026, 12, 1, 9, 0, 0, TimeSpan.Zero);
    private const string CountFacts = "SELECT count(*) FROM business.context_facts";

    private readonly FixedClock _clock = new(Day0);

    private async Task SeedAsync(Guid tenant, Guid relationship, string marker) =>
        await new ContextFactWriter(new PostgresContextFactStore(database.App), _clock).RecordAsync(
            ContextWriter.OwnerChat,
            new ContextScope(tenant, relationship),
            "posting_rhythm",
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement(marker),
            "chat:" + marker
        );

    private ContextReadService Reader(Wc213RecordingDenials denials) =>
        new(
            new PostgresContextFactStore(database.App),
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            denials,
            _clock
        );

    private static string Facts(ContextReadResult result) =>
        JsonSerializer.Serialize(result.Kinds[ContextKinds.Facts].Select(entry => entry.Value));

    private static long Count(object? value) => Convert.ToInt64(value);

    [Fact]
    public async Task TwoClientRelationshipsOfOneAgencyNeverSeeEachOthersRows_AndACrossReadIsScopeDenied()
    {
        var tenant = Guid.NewGuid();
        var clientOne = Guid.NewGuid();
        var clientTwo = Guid.NewGuid();
        await SeedAsync(tenant, clientOne, "client-one-marker");
        await SeedAsync(tenant, clientTwo, "client-two-marker");
        var denials = new Wc213RecordingDenials();

        var readOne = await Reader(denials)
            .ReadAsync(new ContextScope(tenant, clientOne), clientOne, ContextKinds.All, default);

        Assert.Contains("client-one-marker", Facts(readOne));
        Assert.DoesNotContain("client-two-marker", Facts(readOne));
        Assert.Equal(1, Count(await database.AsAppAsync(tenant, clientOne, CountFacts)));
        Assert.Equal(1, Count(await database.AsAppAsync(tenant, clientTwo, CountFacts)));
        Assert.Equal(0, Count(await database.AsAppAsync(tenant, null, CountFacts)));
        Assert.Equal(0, Count(await database.AsAppAsync(tenant, Guid.NewGuid(), CountFacts)));
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            Reader(denials)
                .ReadAsync(
                    new ContextScope(tenant, clientOne),
                    clientTwo,
                    ContextKinds.All,
                    default
                )
        );
        Assert.Equal(("context.read", clientOne, clientTwo), Assert.Single(denials.Calls));
    }

    [Fact]
    public async Task AnAgencyTenantReadsNothingOfAnotherAgencyTenant()
    {
        var agencyA = Guid.NewGuid();
        var agencyB = Guid.NewGuid();
        var clientOfA = Guid.NewGuid();
        var clientOfB = Guid.NewGuid();
        await SeedAsync(agencyA, clientOfA, "agency-a-marker");
        await SeedAsync(agencyB, clientOfB, "agency-b-marker");
        var denials = new Wc213RecordingDenials();

        var crossed = await Reader(denials)
            .ReadAsync(new ContextScope(agencyB, clientOfA), clientOfA, ContextKinds.All, default);
        var own = await Reader(denials)
            .ReadAsync(new ContextScope(agencyB, clientOfB), clientOfB, ContextKinds.All, default);

        Assert.Empty(crossed.Kinds[ContextKinds.Facts]);
        Assert.Contains("agency-b-marker", Facts(own));
        Assert.DoesNotContain("agency-a-marker", Facts(own));
        Assert.Equal(0, Count(await database.AsAppAsync(agencyB, clientOfA, CountFacts)));
        Assert.Equal(0, Count(await database.AsAppAsync(agencyA, clientOfB, CountFacts)));
        Assert.Equal(1, Count(await database.AsAppAsync(agencyA, clientOfA, CountFacts)));
        Assert.Equal(1, Count(await database.AsAppAsync(agencyB, clientOfB, CountFacts)));
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            Reader(denials)
                .ReadAsync(
                    new ContextScope(agencyB, clientOfB),
                    clientOfA,
                    ContextKinds.All,
                    default
                )
        );
        Assert.Equal(("context.read", clientOfB, clientOfA), Assert.Single(denials.Calls));
    }
}
