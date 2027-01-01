// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R001, WC186-R002
// constitutional_basis: C-005, C-023, C-026, C-059, C-088

using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Npgsql;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The Business Platform's half of the paid Hire, run as the real application login (bp_runtime, row security forced) on a
/// database built from every file in infrastructure/postgres/init: quote, acquisition intent, continuation, Hire setup,
/// contract acceptance, checkout and activation, through the real controllers and services. Billing is the other half
/// (tests/billing-engine/test_wc186_hire_chain_postgres.py runs the real Billing on the real tables); here its HTTP is a
/// stand-in that answers exactly the messages pinned in tests/fixtures/wc186-hire-wire.json, and the real
/// HttpRelationshipPaymentGateway reads them. The Constitutional Engine, Temporal and the agent's manifest owner are
/// stand-ins too, as in every other Business Platform test.
/// </summary>
public sealed class HireChainDatabase : IAsyncLifetime
{
    private Testcontainers.PostgreSql.PostgreSqlContainer? _postgres;

    public string AdminConnectionString { get; private set; } = string.Empty;
    public string RuntimeConnectionString { get; private set; } = string.Empty;

    public async Task InitializeAsync()
    {
        var initDirectory = Path.GetDirectoryName(
            RepositoryPaths.Resolve("infrastructure/postgres/init/01-schemas.sql")
        )!;
        var password = Guid.NewGuid().ToString("N");
        _postgres = new Testcontainers.PostgreSql.PostgreSqlBuilder("pgvector/pgvector:pg16")
            .WithDatabase("waooaw")
            .WithUsername("waooaw")
            .WithPassword(password)
            .WithResourceMapping(new DirectoryInfo(initDirectory), "/docker-entrypoint-initdb.d")
            .Build();
        await _postgres.StartAsync();
        AdminConnectionString = _postgres.GetConnectionString();
        var runtimePassword = Guid.NewGuid().ToString("N");
        await using (var connection = new NpgsqlConnection(AdminConnectionString))
        {
            await connection.OpenAsync();
            await using var alter = new NpgsqlCommand(
                $"ALTER ROLE bp_runtime PASSWORD '{runtimePassword}'",
                connection
            );
            await alter.ExecuteNonQueryAsync();
        }
        RuntimeConnectionString = new NpgsqlConnectionStringBuilder(AdminConnectionString)
        {
            Username = "bp_runtime",
            Password = runtimePassword,
        }.ConnectionString;
    }

    public async Task DisposeAsync()
    {
        if (_postgres is not null)
            await _postgres.DisposeAsync();
    }
}

/// <summary>What Billing answers over HTTP for the messages the Business Platform sends after the contract is accepted.</summary>
internal sealed class BillingWire : HttpMessageHandler
{
    public sealed record Paid(string Reference, Guid Evidence, Guid? ContractIntent);

    public ConcurrentDictionary<Guid, Paid> PaidByRelationship { get; } = new();
    public ConcurrentQueue<JsonDocument> CheckoutRequests { get; } = new();
    public IReadOnlyCollection<string> LastReplyNames { get; private set; } = [];

    protected override async Task<HttpResponseMessage> SendAsync(
        HttpRequestMessage request,
        CancellationToken cancellationToken
    )
    {
        if (
            request.Method != HttpMethod.Post
            || request.RequestUri?.AbsolutePath != "/payments/relationship-checkout"
        )
            return Json(HttpStatusCode.NotFound, new { detail = "unhandled" });
        var body = JsonDocument.Parse(await request.Content!.ReadAsStringAsync(cancellationToken));
        CheckoutRequests.Enqueue(body);
        var relationship = body.RootElement.GetProperty("relationship_id").GetGuid();
        var intent = body.RootElement.GetProperty("checkout_intent_id").GetGuid();
        // Billing's own answers, pinned by the Python chain test: nothing paid yet, and one payment buys one contract.
        if (!PaidByRelationship.TryGetValue(relationship, out var paid))
            return Json(
                HttpStatusCode.Conflict,
                new { detail = new { code = "PRE_HIRE_PAYMENT_NOT_FINAL" } }
            );
        if (paid.ContractIntent is { } claimed && claimed != intent)
            return Json(
                HttpStatusCode.Conflict,
                new { detail = new { code = "PRE_HIRE_CONTRACT_CONFLICT" } }
            );
        PaidByRelationship[relationship] = paid with { ContractIntent = intent };
        var reply = new Dictionary<string, object?>
        {
            ["outcome_kind"] = "CAPTURED",
            ["checkout_intent_id"] = intent,
            ["relationship_id"] = relationship,
            ["contract_version"] = body.RootElement.GetProperty("contract_version").GetInt32(),
            ["produced_at"] = DateTimeOffset.UtcNow,
            ["commercial_outcome_reference"] = paid.Reference,
            ["commercial_evidence_id"] = paid.Evidence,
            ["evidence_state"] = "COMMITTED",
        };
        LastReplyNames = [.. reply.Keys];
        return Json(HttpStatusCode.OK, reply);
    }

    private static HttpResponseMessage Json(HttpStatusCode status, object value) =>
        new(status)
        {
            Content = new StringContent(
                JsonSerializer.Serialize(value),
                Encoding.UTF8,
                "application/json"
            ),
        };
}

internal sealed class FixedHttpClientFactory(HttpMessageHandler handler) : IHttpClientFactory
{
    public HttpClient CreateClient(string name) =>
        new(handler, disposeHandler: false) { BaseAddress = new Uri("http://billing-engine") };
}

internal sealed class ActivationBillingStandIn : IActivationBillingGateway
{
    private readonly ConcurrentDictionary<string, Guid> _subscriptions = new();
    public ConcurrentQueue<ActivationBillingRequest> Requests { get; } = new();
    public int Subscriptions => _subscriptions.Count;
    public bool FailNext { get; set; }

    public Task<ActivationBillingOutcome> ActivatePaidSubscriptionAsync(
        ActivationBillingRequest request,
        CancellationToken cancellationToken
    )
    {
        Requests.Enqueue(request);
        if (FailNext)
        {
            FailNext = false;
            throw new HttpRequestException("Billing is unavailable.");
        }
        // Billing activates a payment once: the same payment returns the same subscription.
        var subscription = _subscriptions.GetOrAdd(request.PaymentReference, _ => Guid.NewGuid());
        return Task.FromResult(new ActivationBillingOutcome(subscription, "ACTIVE"));
    }
}

internal sealed class ConcurrentConstitution : IRelationshipConstitutionalGateway
{
    public Task<Guid> AuthorizeAndRecordAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        string actionType,
        Guid correlationId,
        object actionParameters,
        CancellationToken cancellationToken
    ) => Task.FromResult(Guid.NewGuid());
}

internal sealed class InlineActivationStarter(ActivationOrchestrationService orchestration)
    : IActivationWorkflowStarter
{
    public Task<ActivationOutcome> StartOrJoinAsync(
        ActivationRequest request,
        CancellationToken cancellationToken
    ) => orchestration.ActivateAsync(request, cancellationToken);
}

internal sealed class EligibleOffer : IOfferabilityGuard
{
    public Task RequireEligibleAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) => Task.CompletedTask;
}

/// <summary>One registered customer. The participant that signs in and pays is the account; the tenant is a different id.</summary>
internal sealed class HireCustomer
{
    public Guid TenantId { get; } = Guid.NewGuid();
    public Guid AccountId { get; } = Guid.NewGuid();
    public Guid Key { get; } = Guid.NewGuid();
    public DefaultHttpContext Context { get; }
    public AcquisitionController Acquisition { get; set; } = null!;
    public EmploymentRelationshipsController Relationships { get; set; } = null!;

    public HireCustomer(DateTimeOffset? authenticatedAt = null)
    {
        Context = new DefaultHttpContext();
        Context.User = SignedIn(authenticatedAt ?? DateTimeOffset.UtcNow);
        Context.Items[TenantIsolationMiddleware.TenantIdItemKey] = TenantId.ToString("D");
        Context.Items[CustomerMembershipMiddleware.MembershipItem] =
            new CustomerWorkspaceMembership(AccountId, TenantId, Guid.NewGuid(), ["OWNER"]);
    }

    /// <summary>The customer's last sign-in is now older than the five minutes a payment or activation may rely on.</summary>
    public void ExpireStepUp() => Context.User = SignedIn(DateTimeOffset.UtcNow.AddMinutes(-10));

    public void RenewStepUp() => Context.User = SignedIn(DateTimeOffset.UtcNow);

    private ClaimsPrincipal SignedIn(DateTimeOffset authenticatedAt) =>
        new(
            new ClaimsIdentity(
                [
                    new Claim("iss", "https://identity.example.test/realms/customer"),
                    new Claim("sub", $"google-oauth2|{AccountId:N}"),
                    new Claim("authentication_assurance", "TIER_4_PORTAL_FRESH"),
                    new Claim("identity_provider", "keycloak"),
                    new Claim("auth_time", authenticatedAt.ToUnixTimeSeconds().ToString()),
                ],
                "Test"
            )
        );
}

internal sealed class HireChainWorld
{
    public const string AgentType = "DIGITAL_MARKETING_LOCAL_SERVICE";
    public const string Version = "1.0.0";
    public const string PackageCode = "STARTER_LIVE";
    public const long StarterPaise = 59900;

    private readonly HireChainDatabase _database;
    public HttpContextAccessor Accessor { get; } = new();
    public PooledDbContextFactory<EmploymentRelationshipDbContext> Factory { get; }
    public IProfessionalCatalog Catalog { get; }
    public FakePackageCatalogGateway Packages { get; }
    public BillingWire BillingWire { get; } = new();
    public ActivationBillingStandIn ActivationBilling { get; } = new();
    public EmploymentRelationshipService Relationships { get; }
    public EmploymentContractService Contracts { get; }
    public EmploymentContractAcceptanceService Acceptances { get; }
    public RelationshipPaymentService Payments { get; }
    public ActivationWorkflowDispatchService Dispatch { get; }
    public RelationshipConfigurationService Configuration { get; }
    public EmploymentWorkspaceBootstrapper Workspaces { get; }
    public OwnerPackage Starter { get; }

    public HireChainWorld(HireChainDatabase database)
    {
        _database = database;
        var interceptor = new TenantDbConnectionInterceptor(
            Accessor,
            NullLogger<TenantDbConnectionInterceptor>.Instance
        );
        Factory = new PooledDbContextFactory<EmploymentRelationshipDbContext>(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                .UseNpgsql(database.RuntimeConnectionString)
                .AddInterceptors(interceptor)
                .Options
        );
        var environment = new Mock<IHostEnvironment>();
        environment
            .SetupGet(value => value.ContentRootPath)
            .Returns(Path.Join(RepositoryPaths.Root(), "src", "business-platform"));
        Catalog = new ProfessionalCatalog(environment.Object);
        Starter = HireQuoteFixtures.Package(PackageCode, StarterPaise, 9137, 30, Version);
        Packages = new FakePackageCatalogGateway(Starter);
        var constitution = new ConcurrentConstitution();
        Relationships = new EmploymentRelationshipService(
            Factory,
            constitution,
            NullLogger<EmploymentRelationshipService>.Instance
        );
        Configuration = new RelationshipConfigurationService(Factory, constitution);
        Contracts = new EmploymentContractService(Factory, Catalog);
        Acceptances = new EmploymentContractAcceptanceService(Factory, constitution);
        Payments = new RelationshipPaymentService(
            Factory,
            constitution,
            new HttpRelationshipPaymentGateway(new FixedHttpClientFactory(BillingWire))
        );
        var orchestration = new ActivationOrchestrationService(
            Factory,
            Relationships,
            constitution,
            ActivationBilling,
            new EligibleOffer()
        );
        Dispatch = new ActivationWorkflowDispatchService(
            Factory,
            orchestration,
            new InlineActivationStarter(orchestration)
        );
        var manifests = new Mock<IAdmittedExperienceManifestSource>();
        manifests
            .Setup(item =>
                item.GetAsync(It.IsAny<AdmittedManifestRequest>(), It.IsAny<CancellationToken>())
            )
            .ReturnsAsync(() =>
                JsonDocument.Parse(
                    File.ReadAllText(
                        RepositoryPaths.Resolve(
                            "src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json"
                        )
                    )
                )
            );
        Workspaces = new EmploymentWorkspaceBootstrapper(
            new ConversationalEmploymentService(
                new PostgresConversationalEmploymentPersistence(database.RuntimeConnectionString)
            ),
            manifests.Object,
            Microsoft.Extensions.Options.Options.Create(
                new EmploymentWorkspaceOptions
                {
                    AdmittedManifests =
                    [
                        new AdmittedManifestBinding
                        {
                            AgentType = AgentType,
                            AgentVersion = Version,
                            ManifestVersion = "1.4.0",
                        },
                    ],
                }
            ),
            TimeProvider.System,
            NullLogger<EmploymentWorkspaceBootstrapper>.Instance
        );
    }

    /// <summary>Registers a customer the way identity provisioning leaves one, with the Founder's approval of the agent.</summary>
    public async Task<HireCustomer> RegisterAsync(DateTimeOffset? authenticatedAt = null)
    {
        var customer = new HireCustomer(authenticatedAt);
        await using (var connection = new NpgsqlConnection(_database.AdminConnectionString))
        {
            await connection.OpenAsync();
            await using var organisation = new NpgsqlCommand(
                "INSERT INTO business.organisations (id, tenant_id, name) VALUES (@id, @id, 'WC186 chain customer')",
                connection
            );
            organisation.Parameters.AddWithValue("id", customer.TenantId);
            await organisation.ExecuteNonQueryAsync();
        }
        await using (
            var admin = new EmploymentRelationshipDbContext(
                new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                    .UseNpgsql(_database.AdminConnectionString)
                    .Options
            )
        )
        {
            admin.AgentAdmissions.Add(
                new AgentAdmission
                {
                    TenantId = customer.TenantId,
                    ProfessionalTypeId = AgentType,
                    ProfessionalVersion = Version,
                    OwnerSubjectId = Guid.NewGuid(),
                    State = AgentAdmissionState.Active,
                    AdmissionContentDigest = "sha256:" + new string('a', 64),
                    EvidenceSetDigest = "sha256:" + new string('b', 64),
                    ArtifactDigest = "sha256:" + new string('c', 64),
                }
            );
            await admin.SaveChangesAsync();
        }
        customer.Acquisition = new AcquisitionController(
            Factory,
            Catalog,
            Relationships,
            NullLogger<AcquisitionController>.Instance,
            trials: null,
            quotes: new HireQuoteService(Packages),
            approvals: null,
            workspaces: Workspaces
        )
        {
            ControllerContext = new ControllerContext { HttpContext = customer.Context },
        };
        customer.Relationships = new EmploymentRelationshipsController(
            Relationships,
            trials: null,
            contracts: Contracts,
            contractAcceptances: Acceptances,
            payments: Payments,
            activationDispatch: Dispatch,
            configuration: Configuration,
            professionalCatalog: Catalog
        )
        {
            ControllerContext = new ControllerContext { HttpContext = customer.Context },
        };
        return customer;
    }

    /// <summary>Every database command of the caller runs inside that customer's tenant, as the middleware does per request.</summary>
    public void Act(HireCustomer customer) => Accessor.HttpContext = customer.Context;

    public ContinueAcquisitionRequest HireRequest(
        HireQuoteResponse? quote = null,
        bool validate = false
    ) =>
        new(
            AgentType,
            Version,
            "HIRE",
            Version,
            "2026-07-18",
            "ACCEPT_EMPLOYMENT_CONTRACT",
            null,
            PackageCode,
            quote?.QuoteVersion,
            validate
        );

    public static T Value<T>(IActionResult result, int? status = null)
    {
        var objectResult = Assert.IsAssignableFrom<ObjectResult>(result);
        if (status is not null)
            Assert.Equal(status, objectResult.StatusCode ?? StatusCodes.Status200OK);
        return Assert.IsType<T>(objectResult.Value);
    }

    public async Task<HireQuoteResponse> QuoteAsync(HireCustomer customer)
    {
        Act(customer);
        return Value<HireQuoteResponse>(
            await customer.Acquisition.PreviewHireQuoteAsync(
                new HireQuoteRequest(AgentType, Version, PackageCode),
                Guid.NewGuid(),
                CancellationToken.None
            ),
            200
        );
    }

    /// <summary>The web route's start: the intent is saved and its price locked, checking today's price before any charge.</summary>
    public async Task<IActionResult> StartAsync(HireCustomer customer, HireQuoteResponse quote)
    {
        Act(customer);
        return await customer.Acquisition.CreateIntentAsync(
            HireRequest(quote, validate: true),
            customer.Key,
            CancellationToken.None
        );
    }

    /// <summary>What the web route does after Razorpay captured the payment: continue the acquisition, then bind the payment.</summary>
    public async Task<Guid> ContinueAfterPaymentAsync(
        HireCustomer customer,
        string paymentReference
    )
    {
        Act(customer);
        var continued = Value<AcquisitionContinuationResponse>(
            await customer.Acquisition.ContinueAsync(
                HireRequest(),
                customer.Key,
                customer.Key,
                CancellationToken.None
            )
        );
        BillingWire.PaidByRelationship[continued.RelationshipId] = new BillingWire.Paid(
            paymentReference,
            Guid.NewGuid(),
            null
        );
        return continued.RelationshipId;
    }

    public async Task<EmploymentContractResponse> SetUpHireAsync(
        HireCustomer customer,
        Guid relationshipId
    )
    {
        Act(customer);
        var disclosure = Catalog.GetDisclosure(AgentType)!;
        return Value<EmploymentContractResponse>(
            await customer.Relationships.PrepareHireAsync(
                relationshipId,
                new PrepareRelationshipHireRequest(
                    "North Star Dental",
                    "Pune",
                    "Dental clinic",
                    "Increase qualified appointments",
                    "Monthly qualified bookings",
                    250000,
                    [disclosure.Skills[0].SkillId],
                    "CONFIRM_AUTHORITY_SCOPE"
                ),
                CancellationToken.None
            ),
            200
        );
    }

    public async Task<IActionResult> AcceptAsync(
        HireCustomer customer,
        Guid relationshipId,
        EmploymentContractResponse contract
    )
    {
        Act(customer);
        return await customer.Relationships.AcceptContractAsync(
            relationshipId,
            contract.Version,
            new AcceptEmploymentContractRequest(
                contract.ContractHash,
                ContractScopeConfirmation.ExplicitStatement
            ),
            CancellationToken.None
        );
    }

    public async Task<IActionResult> CheckoutAsync(
        HireCustomer customer,
        Guid relationshipId,
        Guid? key = null
    )
    {
        Act(customer);
        return await customer.Relationships.CreateOnboardingPaymentOrderAsync(
            relationshipId,
            1,
            key ?? Guid.NewGuid(),
            new CheckoutProceedRequest("CONFIRM_CHECKOUT_AND_RENEWAL_TERMS"),
            CancellationToken.None
        );
    }

    public async Task<IActionResult> ActivateAsync(
        HireCustomer customer,
        Guid relationshipId,
        RelationshipCheckoutOutcome paid
    )
    {
        Act(customer);
        return await customer.Relationships.StartPaidActivationAsync(
            relationshipId,
            new StartPaidActivationRequest(
                "CAPTURED",
                paid.CommercialOutcomeReference!,
                paid.CommercialEvidenceId!.Value
            ),
            CancellationToken.None
        );
    }

    /// <summary>The whole journey of one customer to the point of paying for the accepted contract.</summary>
    public async Task<(Guid RelationshipId, RelationshipCheckoutOutcome Paid)> HireAndPayAsync(
        HireCustomer customer,
        string paymentReference,
        Guid? checkoutKey = null
    )
    {
        var quote = await QuoteAsync(customer);
        Value<AcquisitionIntentResponse>(await StartAsync(customer, quote), 201);
        var relationshipId = await ContinueAfterPaymentAsync(customer, paymentReference);
        var contract = await SetUpHireAsync(customer, relationshipId);
        Assert.Equal(
            201,
            Assert
                .IsAssignableFrom<ObjectResult>(
                    await AcceptAsync(customer, relationshipId, contract)
                )
                .StatusCode
        );
        var paid = Value<RelationshipCheckoutOutcome>(
            await CheckoutAsync(customer, relationshipId, checkoutKey),
            200
        );
        return (relationshipId, paid);
    }

    public async Task<T> ReadAsync<T>(
        HireCustomer customer,
        Func<EmploymentRelationshipDbContext, Task<T>> read
    )
    {
        Act(customer);
        await using var db = await Factory.CreateDbContextAsync();
        return await read(db);
    }

    public async Task<EmploymentRelationshipState> StateOfAsync(
        HireCustomer customer,
        Guid relationshipId
    ) =>
        await ReadAsync(
            customer,
            db =>
                db.EmploymentRelationships.AsNoTracking()
                    .Where(item => item.RelationshipId == relationshipId)
                    .Select(item => item.State)
                    .SingleAsync()
        );
}

public sealed class HireEndToEndChainPostgresTests(HireChainDatabase database)
    : IClassFixture<HireChainDatabase>
{
    private HireChainWorld World() => new(database);

    [Fact]
    // covers J03-01, J03-02, J04-02
    public async Task APaidHireGoesFromTheStarterQuoteThroughContractAcceptanceAndCheckoutToAnActiveRelationshipWithItsWorkspace()
    {
        var world = World();
        var customer = await world.RegisterAsync();
        Assert.NotEqual(customer.AccountId, customer.TenantId);

        var quote = await world.QuoteAsync(customer);
        Assert.Equal(
            (HireChainWorld.PackageCode, HireChainWorld.StarterPaise, "MONTHLY"),
            (quote.PackageCode, quote.GrossAmountInrPaise, quote.Cadence)
        );
        var intent = HireChainWorld.Value<AcquisitionIntentResponse>(
            await world.StartAsync(customer, quote),
            201
        );
        Assert.Equal(quote.QuoteVersion, intent.Quote!.QuoteVersion);

        // The payment is taken between the intent and the continuation; the web then continues and binds it.
        var relationshipId = await world.ContinueAfterPaymentAsync(customer, "pay_wc186chainone");
        Assert.Equal(
            EmploymentRelationshipState.Configuring,
            await world.StateOfAsync(customer, relationshipId)
        );

        var contract = await world.SetUpHireAsync(customer, relationshipId);
        Assert.Equal(
            EmploymentRelationshipState.ContractPendingAcceptance,
            await world.StateOfAsync(customer, relationshipId)
        );
        var accepted = await world.AcceptAsync(customer, relationshipId, contract);
        Assert.Equal(201, Assert.IsAssignableFrom<ObjectResult>(accepted).StatusCode);
        Assert.Equal(
            EmploymentRelationshipState.ContractAcceptedPendingPayment,
            await world.StateOfAsync(customer, relationshipId)
        );

        // The payment taken before the relationship existed is recognised at checkout: no new order, and activation is next.
        var paid = HireChainWorld.Value<RelationshipCheckoutOutcome>(
            await world.CheckoutAsync(customer, relationshipId),
            200
        );
        Assert.Equal("CAPTURED", paid.OutcomeKind);
        Assert.Equal("pay_wc186chainone", paid.CommercialOutcomeReference);
        Assert.Equal(
            EmploymentRelationshipState.ContractAcceptedPendingPayment,
            await world.StateOfAsync(customer, relationshipId)
        );

        var activated = HireChainWorld.Value<ActivationOutcome>(
            await world.ActivateAsync(customer, relationshipId, paid),
            200
        );
        Assert.Equal("SUCCEEDED", activated.Status);
        Assert.Equal(
            EmploymentRelationshipState.Active,
            await world.StateOfAsync(customer, relationshipId)
        );

        var trail = await world.ReadAsync(
            customer,
            async db => new
            {
                States = await db
                    .RelationshipStateHistory.AsNoTracking()
                    .Where(item => item.RelationshipId == relationshipId)
                    .OrderBy(item => item.StateVersion)
                    .Select(item => item.ToState)
                    .ToListAsync(),
                Employer = await db
                    .RelationshipParticipants.AsNoTracking()
                    .CountAsync(item =>
                        item.RelationshipId == relationshipId
                        && item.ParticipantId == customer.AccountId
                        && item.Role == RelationshipParticipantRole.Employer
                        && item.Status == "ACTIVE"
                    ),
                Intent = await db
                    .AcquisitionIntents.AsNoTracking()
                    .Where(item => item.IdempotencyKey == customer.Key)
                    .Select(item => new { item.Status, item.RelationshipId })
                    .SingleAsync(),
                Workspaces = await db
                    .Database.SqlQueryRaw<long>(
                        "SELECT count(*) AS \"Value\" FROM business.employment_workspace_versions WHERE relationship_id = {0}",
                        relationshipId
                    )
                    .SingleAsync(),
            }
        );
        Assert.Equal(
            new[]
            {
                EmploymentRelationshipState.Interviewing,
                EmploymentRelationshipState.Configuring,
                EmploymentRelationshipState.ContractPendingAcceptance,
                EmploymentRelationshipState.ContractAcceptedPendingPayment,
                EmploymentRelationshipState.ActivationPending,
                EmploymentRelationshipState.Active,
            },
            trail.States.Skip(trail.States.Count - 6).ToArray()
        );
        Assert.Equal(1, trail.Employer);
        Assert.Equal(
            ("COMPLETED", relationshipId),
            (trail.Intent.Status, trail.Intent.RelationshipId!.Value)
        );
        Assert.Equal(1L, trail.Workspaces);

        // Billing was asked once to activate exactly the payment, contract and acceptance the customer accepted.
        var request = Assert.Single(world.ActivationBilling.Requests);
        Assert.Equal(
            ("pay_wc186chainone", paid.CommercialEvidenceId, customer.TenantId),
            (request.PaymentReference, request.PaymentEvidenceId, request.TenantId)
        );
        Assert.Equal(customer.AccountId, request.ActorParticipantId);
    }

    [Fact]
    // covers M03-A09-01, M03-A09-02
    public async Task APackageClosedAfterTheQuoteIsRefusedBeforeAnyChargeAndAPriceChangeAsksTheCustomerAgain()
    {
        var world = World();
        var customer = await world.RegisterAsync();
        var quote = await world.QuoteAsync(customer);

        // The Founder takes the package off sale after the customer saw the price and before they press Pay.
        world.Packages.Packages.Clear();
        var closed = HireChainWorld.Value<ProblemDetails>(
            await world.StartAsync(customer, quote),
            409
        );
        Assert.Equal("https://waooaw.com/problems/hire-quote-unavailable", closed.Type);
        // Nothing is saved, so the web route never reaches Billing and nothing is charged.
        Assert.Equal(
            0,
            await world.ReadAsync(
                customer,
                db => db.AcquisitionIntents.CountAsync(item => item.IdempotencyKey == customer.Key)
            )
        );

        // The Founder puts a package back at another price: the customer is asked to review the new price.
        world.Packages.Packages.Add(
            HireQuoteFixtures.Package(
                HireChainWorld.PackageCode,
                69900,
                10662,
                30,
                HireChainWorld.Version
            )
        );
        var repriced = HireChainWorld.Value<ProblemDetails>(
            await world.StartAsync(customer, quote),
            409
        );
        Assert.Equal("https://waooaw.com/problems/hire-quote-changed", repriced.Type);
        Assert.Empty(world.BillingWire.CheckoutRequests);
    }

    [Fact]
    public async Task APaymentAlreadyTakenIsNeverRefusedBecauseThePackageClosedAfterwards()
    {
        var world = World();
        var customer = await world.RegisterAsync();
        var quote = await world.QuoteAsync(customer);
        HireChainWorld.Value<AcquisitionIntentResponse>(
            await world.StartAsync(customer, quote),
            201
        );
        // The customer pays; before the web route continues, the Founder takes the package off sale.
        world.Packages.Packages.Clear();

        var relationshipId = await world.ContinueAfterPaymentAsync(customer, "pay_wc186chaintwo");
        var contract = await world.SetUpHireAsync(customer, relationshipId);

        Assert.Equal(
            EmploymentRelationshipState.ContractPendingAcceptance,
            await world.StateOfAsync(customer, relationshipId)
        );
        Assert.Equal(HireChainWorld.StarterPaise, contract.Document.PriceTax.GrossAmountInrPaise);
        Assert.Equal(HireChainWorld.PackageCode, contract.Document.PriceTax.BundleTier);
    }

    [Fact]
    public async Task TwoCustomersHiringAtOnceNeverSeeOrAffectEachOthersRelationshipPaymentOrActivation()
    {
        var world = World();
        var first = await world.RegisterAsync();
        var second = await world.RegisterAsync();

        var results = await Task.WhenAll(
            world.HireAndPayAsync(first, "pay_wc186chainfirst"),
            world.HireAndPayAsync(second, "pay_wc186chainsecond")
        );
        var (firstRelationship, firstPaid) = results[0];
        var (secondRelationship, secondPaid) = results[1];
        await Task.WhenAll(
            world.ActivateAsync(first, firstRelationship, firstPaid),
            world.ActivateAsync(second, secondRelationship, secondPaid)
        );

        foreach (
            var (mine, mineRelationship, theirs, theirRelationship) in new[]
            {
                (first, firstRelationship, second, secondRelationship),
                (second, secondRelationship, first, firstRelationship),
            }
        )
        {
            Assert.Equal(
                EmploymentRelationshipState.Active,
                await world.StateOfAsync(mine, mineRelationship)
            );
            // Row security: the other customer's rows are not there for this customer, whatever they ask for.
            var visible = await world.ReadAsync(
                mine,
                async db => new
                {
                    Relationships = await db
                        .EmploymentRelationships.AsNoTracking()
                        .Select(item => item.RelationshipId)
                        .ToListAsync(),
                    TheirIntent = await db.AcquisitionIntents.CountAsync(item =>
                        item.IdempotencyKey == theirs.Key
                    ),
                    TheirActivations = await db.ActivationIntents.CountAsync(item =>
                        item.RelationshipId == theirRelationship
                    ),
                    TheirCheckouts = await db.RelationshipCheckoutIntents.CountAsync(item =>
                        item.RelationshipId == theirRelationship
                    ),
                }
            );
            Assert.Equal([mineRelationship], visible.Relationships);
            Assert.Equal(
                (0, 0, 0),
                (visible.TheirIntent, visible.TheirActivations, visible.TheirCheckouts)
            );
            // And nothing they send reaches the other customer's hire.
            Assert.IsType<NotFoundResult>(await world.CheckoutAsync(mine, theirRelationship));
            var activation = await world.ActivateAsync(
                mine,
                theirRelationship,
                mine == first ? secondPaid : firstPaid
            );
            Assert.Equal(409, Assert.IsAssignableFrom<ObjectResult>(activation).StatusCode);
        }

        var requests = world.ActivationBilling.Requests.ToArray();
        Assert.Equal(2, requests.Length);
        Assert.Equal(
            new[]
            {
                ("pay_wc186chainfirst", first.TenantId),
                ("pay_wc186chainsecond", second.TenantId),
            },
            requests
                .Select(item => (item.PaymentReference, item.TenantId))
                .OrderBy(item => item.Item1)
                .ToArray()
        );
    }

    [Fact]
    // covers M03-A10-01, AR-03-01, P02-A06-01
    public async Task APaymentWhoseActivationFailsIsKeptAndActivatesOnceWhenTheCustomerRetries()
    {
        var world = World();
        var customer = await world.RegisterAsync();
        var (relationshipId, paid) = await world.HireAndPayAsync(customer, "pay_wc186chainthree");

        world.ActivationBilling.FailNext = true;
        var failed = HireChainWorld.Value<ProblemDetails>(
            await world.ActivateAsync(customer, relationshipId, paid),
            503
        );
        Assert.Equal("Activation remains unresolved", failed.Title);
        Assert.Equal(
            EmploymentRelationshipState.ActivationPending,
            await world.StateOfAsync(customer, relationshipId)
        );
        Assert.Equal(
            "FAILED_RETRYABLE",
            await world.ReadAsync(
                customer,
                db =>
                    db.ActivationIntents.Where(item => item.RelationshipId == relationshipId)
                        .Select(item => item.Status)
                        .SingleAsync()
            )
        );

        var recovered = HireChainWorld.Value<ActivationOutcome>(
            await world.ActivateAsync(customer, relationshipId, paid),
            200
        );
        var replayed = HireChainWorld.Value<ActivationOutcome>(
            await world.ActivateAsync(customer, relationshipId, paid),
            200
        );

        Assert.Equal(
            EmploymentRelationshipState.Active,
            await world.StateOfAsync(customer, relationshipId)
        );
        Assert.Equal(
            (recovered.ActivationIntentId, recovered.SubscriptionId),
            (replayed.ActivationIntentId, replayed.SubscriptionId)
        );
        Assert.Equal(2, world.ActivationBilling.Requests.Count);
        Assert.Equal(1, world.ActivationBilling.Subscriptions);
        // Another payment reference can never activate a relationship that is already active.
        var another = await customer.Relationships.StartPaidActivationAsync(
            relationshipId,
            new StartPaidActivationRequest("CAPTURED", "pay_wc186chainother", Guid.NewGuid()),
            CancellationToken.None
        );
        Assert.Equal(409, Assert.IsAssignableFrom<ObjectResult>(another).StatusCode);
        Assert.Equal(2, world.ActivationBilling.Requests.Count);
    }

    [Fact]
    // covers M03-A10-02, AR-03-02, P02-A06-04
    public async Task APayClickRepeatedWithTheSameKeyIsOneCheckoutAndWithANewKeyNeverBuysTheContractTwice()
    {
        var world = World();
        var customer = await world.RegisterAsync();
        var key = Guid.NewGuid();
        var (relationshipId, paid) = await world.HireAndPayAsync(
            customer,
            "pay_wc186chainfour",
            key
        );

        var again = HireChainWorld.Value<RelationshipCheckoutOutcome>(
            await world.CheckoutAsync(customer, relationshipId, key),
            200
        );
        Assert.Equal(
            (paid.CheckoutIntentId, paid.CommercialOutcomeReference),
            (again.CheckoutIntentId, again.CommercialOutcomeReference)
        );
        Assert.Single(world.BillingWire.CheckoutRequests);

        // A second click that carries another key reaches Billing, which refuses a second contract for one payment.
        var other = HireChainWorld.Value<ProblemDetails>(
            await world.CheckoutAsync(customer, relationshipId),
            503
        );
        Assert.Equal("Payment owner outcome unresolved", other.Title);
        Assert.Equal(
            EmploymentRelationshipState.ContractAcceptedPendingPayment,
            await world.StateOfAsync(customer, relationshipId)
        );
        // The customer can still activate with the payment already bound to the contract.
        HireChainWorld.Value<ActivationOutcome>(
            await world.ActivateAsync(customer, relationshipId, paid),
            200
        );
        Assert.Equal(
            EmploymentRelationshipState.Active,
            await world.StateOfAsync(customer, relationshipId)
        );
    }

    [Fact]
    public async Task ACustomerWhoseSignInIsOlderThanFiveMinutesCannotAcceptPayOrActivate()
    {
        var world = World();
        var customer = await world.RegisterAsync();
        var quote = await world.QuoteAsync(customer);
        HireChainWorld.Value<AcquisitionIntentResponse>(
            await world.StartAsync(customer, quote),
            201
        );
        var relationshipId = await world.ContinueAfterPaymentAsync(customer, "pay_wc186chainfive");
        var contract = await world.SetUpHireAsync(customer, relationshipId);

        customer.ExpireStepUp();
        Assert.Equal(
            403,
            Assert
                .IsAssignableFrom<ObjectResult>(
                    await world.AcceptAsync(customer, relationshipId, contract)
                )
                .StatusCode
        );
        Assert.Equal(
            EmploymentRelationshipState.ContractPendingAcceptance,
            await world.StateOfAsync(customer, relationshipId)
        );

        // Signing in again accepts; the next steps then need a fresh sign-in once more.
        customer.RenewStepUp();
        Assert.Equal(
            201,
            Assert
                .IsAssignableFrom<ObjectResult>(
                    await world.AcceptAsync(customer, relationshipId, contract)
                )
                .StatusCode
        );
        customer.ExpireStepUp();
        Assert.Equal(
            403,
            Assert
                .IsAssignableFrom<ObjectResult>(await world.CheckoutAsync(customer, relationshipId))
                .StatusCode
        );
        Assert.Empty(world.BillingWire.CheckoutRequests);
        customer.RenewStepUp();
        var paid = HireChainWorld.Value<RelationshipCheckoutOutcome>(
            await world.CheckoutAsync(customer, relationshipId),
            200
        );
        customer.ExpireStepUp();
        Assert.Equal(
            403,
            Assert
                .IsAssignableFrom<ObjectResult>(
                    await world.ActivateAsync(customer, relationshipId, paid)
                )
                .StatusCode
        );
        Assert.Empty(world.ActivationBilling.Requests);
        Assert.Equal(
            EmploymentRelationshipState.ContractAcceptedPendingPayment,
            await world.StateOfAsync(customer, relationshipId)
        );
    }

    [Fact]
    public async Task TheMessagesTheBusinessPlatformSendsAndReadsAreThePinnedMessagesBillingTestsRunOn()
    {
        using var wireDocument = JsonDocument.Parse(
            await File.ReadAllTextAsync(
                RepositoryPaths.Resolve("tests/fixtures/wc186-hire-wire.json")
            )
        );
        var wire = wireDocument.RootElement;
        string[] Names(string property) =>
            wire.GetProperty(property)
                .EnumerateArray()
                .Select(item => item.GetString()!)
                .Order(StringComparer.Ordinal)
                .ToArray();
        var world = World();
        var customer = await world.RegisterAsync();
        var (_, paid) = await world.HireAndPayAsync(customer, "pay_wc186chainsix");

        // The checkout the real gateway sent carries exactly the pinned names, and the pinned reply is read in full.
        var sent = world
            .BillingWire.CheckoutRequests.Single()
            .RootElement.EnumerateObject()
            .Select(item => item.Name)
            .Order(StringComparer.Ordinal);
        Assert.Equal(Names("relationship_checkout_request"), sent);
        Assert.Equal(("CAPTURED", "COMMITTED"), (paid.OutcomeKind, paid.EvidenceState));
        Assert.NotNull(paid.CommercialEvidenceId);
        Assert.Equal(
            Names("relationship_checkout_captured_response"),
            world.BillingWire.LastReplyNames.Order(StringComparer.Ordinal)
        );

        // The activation message is built in the authenticated gateway; its names are read from that code.
        var gateway = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "src/business-platform/Services/AuthenticatedActivationBillingGateway.cs"
            )
        );
        var block = System
            .Text.RegularExpressions.Regex.Match(
                gateway,
                "var body = new SortedDictionary<string, object\\?>\\(StringComparer\\.Ordinal\\)\\s*\\{(?<names>.*?)\\};",
                System.Text.RegularExpressions.RegexOptions.Singleline
            )
            .Groups["names"]
            .Value;
        var built = System
            .Text.RegularExpressions.Regex.Matches(block, "\\[\"([a-z_]+)\"\\] = ")
            .Select(match => match.Groups[1].Value)
            .Order(StringComparer.Ordinal)
            .ToArray();
        Assert.Equal(Names("paid_activation_request"), built);
        // WC236-R005: the trial identity is sent only for a hire that came from a trial, so the delivered message is unchanged without it.
        foreach (var optional in Names("paid_activation_optional_request"))
            Assert.Contains($"body[\"{optional}\"] = ", gateway, StringComparison.Ordinal);
    }
}
