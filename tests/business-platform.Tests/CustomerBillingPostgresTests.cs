// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, R005, R006, R007, R008, R014
// Constitutional basis: C-023, C-026, C-059, C-063, C-088

using System.Security.Claims;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.ConstitutionalEngine.Grpc;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// Two customers and a second participant on the real relationship tables: the customer billing routes show a customer
/// only their own tenant, let only the account owner act, make a double click one change, and refuse the evidence export
/// once the ended Hire's 90 days are over. The billing owner is the only stand-in; it behaves like the real one by
/// answering only for the tenant and relationship it was signed for.
/// </summary>
public sealed class CustomerBillingPostgresTests : IAsyncLifetime
{
    private const string AgentType = "DIGITAL_MARKETING_LOCAL_SERVICE";
    private static readonly string Password = Guid.NewGuid().ToString("N");
    private PostgreSqlContainer? _container;
    private PooledDbContextFactory<EmploymentRelationshipDbContext> _factory = null!;
    private readonly FakeBilling _billing = new();

    public async Task InitializeAsync()
    {
        _container = new PostgreSqlBuilder("pgvector/pgvector:pg16")
            .WithDatabase("waooaw")
            .WithUsername("waooaw")
            .WithPassword(Password)
            .Build();
        await _container.StartAsync();
        var owner = _container.GetConnectionString();
        await using var connection = new NpgsqlConnection(owner);
        await connection.OpenAsync();
        await ExecuteAsync(
            connection,
            $"""
            CREATE SCHEMA business; CREATE SCHEMA payload_store; CREATE SCHEMA professional;
            CREATE ROLE business_app LOGIN PASSWORD '{Password}';
            CREATE ROLE runtime_app; CREATE ROLE ai_runtime_app; CREATE ROLE wbe_app;
            CREATE ROLE domain_adapter_app;
            GRANT USAGE ON SCHEMA business TO business_app;
            """
        );
        await ExecuteFileAsync(
            connection,
            "infrastructure/postgres/init/19-ae01-employment-relationship.sql"
        );
        await ExecuteAsync(
            connection,
            "ALTER TABLE business.employment_relationships ADD COLUMN acquisition_mode VARCHAR(8);"
        );
        foreach (
            var file in new[]
            {
                "20b-ae01-context-configuration.sql",
                "25-agent-admission.sql",
                "31-agent-instance-binding.sql",
                "21-conversation-core.sql",
                "21b-ae01-contract-activation.sql",
                "22-ae01-continuity-evidence.sql",
                "36-wc095-operational-mandates.sql",
                "51-wc112-acquisition-contract-transfer.sql",
                "53-wc115-conversational-employment.sql",
            }
        )
            await ExecuteFileAsync(connection, $"infrastructure/postgres/init/{file}");
        _factory = new PooledDbContextFactory<EmploymentRelationshipDbContext>(
            new DbContextOptionsBuilder<EmploymentRelationshipDbContext>().UseNpgsql(owner).Options
        );
    }

    public async Task DisposeAsync()
    {
        if (_container is not null)
            await _container.DisposeAsync();
    }

    private sealed record Customer(
        Guid TenantId,
        Guid RelationshipId,
        Guid OwnerId,
        Guid ColleagueId
    );

    /// <summary>The billing owner's stand-in: answers only for the tenant and relationship a call is signed for, replays an idempotency key, and ends a Hire's export 90 days after its service ended.</summary>
    private sealed class FakeBilling : ICustomerBillingGateway
    {
        private readonly Dictionary<(Guid, Guid), JsonObject> _summaries = [];
        private readonly Dictionary<Guid, CustomerBillingCommandResult> _commands = [];
        public List<CustomerBillingCaller> Calls { get; } = [];
        public List<(Guid Key, string Kind)> Submissions { get; } = [];
        public bool Down { get; set; }

        public void Add(Customer customer, JsonObject summary) =>
            _summaries[(customer.TenantId, customer.RelationshipId)] = summary;

        public Task<JsonElement?> GetBillingAsync(
            CustomerBillingCaller caller,
            CancellationToken ct
        )
        {
            Calls.Add(caller);
            return Task.FromResult(
                Down
                || !_summaries.TryGetValue(
                    (caller.TenantId, caller.RelationshipId),
                    out var summary
                )
                    ? (Down ? null : Json(new JsonObject { ["state"] = "NOT_STARTED" }))
                    : Json(summary)
            );
        }

        public Task<JsonElement?> GetProjectionAsync(
            CustomerBillingCaller caller,
            CancellationToken ct
        )
        {
            Calls.Add(caller);
            return Task.FromResult(
                Down
                    ? null
                    : Json(
                        new JsonObject
                        {
                            ["projectionVersion"] = "p1",
                            ["actuals"] = "3 of 8 units used",
                            ["allowance"] = "5 units left this period",
                            ["wallet"] = new JsonObject
                            {
                                ["components"] = new JsonArray(
                                    new JsonObject
                                    {
                                        ["componentId"] = "CONTENT_DRAFT",
                                        ["label"] = "Content draft",
                                        ["remaining"] = 5,
                                        ["quantity"] = 8,
                                    }
                                ),
                            },
                        }
                    )
            );
        }

        public Task<JsonElement?> PreviewAsync(
            CustomerBillingCaller caller,
            string commandKind,
            string? targetPackageCode,
            IReadOnlyList<string>? componentIds,
            CancellationToken ct
        )
        {
            Calls.Add(caller);
            return Task.FromResult(
                Down
                    ? null
                    : Json(
                        new JsonObject
                        {
                            ["commandKind"] = commandKind,
                            ["status"] = "PENDING",
                            ["effectiveAt"] = "2027-01-31T00:00:00Z",
                            ["refundFeePaise"] = 0,
                            ["blockedReason"] = null,
                        }
                    )
            );
        }

        public Task<CustomerBillingCommandResult?> SubmitAsync(
            CustomerBillingCaller caller,
            Guid idempotencyKey,
            string expectedProjectionVersion,
            string commandKind,
            string? targetPackageCode,
            IReadOnlyList<string>? componentIds,
            CancellationToken ct
        )
        {
            Calls.Add(caller);
            Submissions.Add((idempotencyKey, commandKind));
            if (Down)
                return Task.FromResult<CustomerBillingCommandResult?>(null);
            if (_commands.TryGetValue(idempotencyKey, out var earlier))
                return Task.FromResult<CustomerBillingCommandResult?>(
                    earlier with
                    {
                        Replayed = true,
                    }
                );
            var made = new CustomerBillingCommandResult(
                "PENDING",
                Guid.NewGuid(),
                false,
                null,
                Json(
                    new JsonObject
                    {
                        ["effectiveAt"] = "2027-01-31T00:00:00Z",
                        ["refundFeePaise"] = 0,
                        ["exportAvailableUntil"] = "2027-05-01T00:00:00Z",
                    }
                )
            );
            _commands[idempotencyKey] = made;
            return Task.FromResult<CustomerBillingCommandResult?>(made);
        }

        public Task<JsonElement?> ListDocumentsAsync(
            Guid tenantId,
            string actorSubject,
            string correlationId,
            CancellationToken ct
        )
        {
            Calls.Add(
                new CustomerBillingCaller(
                    tenantId,
                    Guid.Empty,
                    actorSubject,
                    "EMPLOYER",
                    correlationId
                )
            );
            if (Down)
                return Task.FromResult<JsonElement?>(null);
            var own = _summaries.Keys.Any(key => key.Item1 == tenantId);
            return Task.FromResult(
                Json(
                    new JsonObject
                    {
                        ["documents"] = new JsonArray(
                            own
                                ?
                                [
                                    new JsonObject
                                    {
                                        ["documentId"] = Guid.NewGuid(),
                                        ["documentNumber"] =
                                            $"WAOOAW/2026-27/{tenantId.ToString()[..6]}",
                                        ["documentKind"] = "TAX_INVOICE",
                                        ["issuedAt"] = "2027-01-01T00:00:00Z",
                                        ["totalPaise"] = 59900,
                                    },
                                ]
                                : []
                        ),
                    }
                )
            );
        }

        public Task<JsonElement?> GetDocumentAsync(
            Guid tenantId,
            string actorSubject,
            string correlationId,
            Guid documentId,
            CancellationToken ct
        ) => Task.FromResult<JsonElement?>(null);

        private readonly Dictionary<(Guid, Guid), JsonObject> _profiles = [];

        public Task<JsonElement?> GetProfileAsync(
            Guid tenantId,
            Guid customerId,
            string actorSubject,
            string correlationId,
            CancellationToken ct
        ) =>
            Task.FromResult(
                Down
                    ? null
                    : Json(
                        new JsonObject
                        {
                            ["profile"] = _profiles.TryGetValue((tenantId, customerId), out var p)
                                ? JsonNode.Parse(p.ToJsonString())
                                : null,
                        }
                    )
            );

        public Task<CustomerBillingProfileWrite?> PutProfileAsync(
            Guid tenantId,
            Guid customerId,
            string actorSubject,
            string correlationId,
            string bodyJson,
            CancellationToken ct
        )
        {
            if (Down)
                return Task.FromResult<CustomerBillingProfileWrite?>(null);
            var body = JsonNode.Parse(bodyJson)!.AsObject();
            if (string.IsNullOrWhiteSpace((string?)body["legalName"]))
                return Task.FromResult<CustomerBillingProfileWrite?>(
                    new CustomerBillingProfileWrite(422, null, "LEGAL_NAME_REQUIRED")
                );
            body["updatedAt"] = "2027-01-01T00:00:00Z";
            _profiles[(tenantId, customerId)] = body;
            return Task.FromResult<CustomerBillingProfileWrite?>(
                new CustomerBillingProfileWrite(
                    200,
                    Json(new JsonObject { ["profile"] = body.DeepClone() }),
                    null
                )
            );
        }

        private static JsonElement? Json(JsonObject value) =>
            JsonDocument.Parse(value.ToJsonString()).RootElement.Clone();
    }

    private sealed class NoEvidence : IRelationshipEvidenceGateway
    {
        public Task<IReadOnlyList<CustomerVisibleEvidenceRecord>> QueryAsync(
            Guid tenantId,
            IReadOnlyCollection<Guid> evidenceIds,
            CancellationToken cancellationToken
        ) => Task.FromResult<IReadOnlyList<CustomerVisibleEvidenceRecord>>([]);
    }

    private CustomerBillingService Service(FakeBilling? billing = null, string? signingKey = null)
    {
        var relationships = new EmploymentRelationshipService(
            _factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var catalog = new Mock<IProfessionalCatalog>();
        var evidence = new RelationshipEvidenceService(
            _factory,
            new NoEvidence(),
            new RecordingRelationshipConstitutionalGateway(),
            Microsoft.Extensions.Options.Options.Create(
                new RelationshipEvidenceExportOptions
                {
                    SigningKey = signingKey ?? new string('k', 32),
                    DownloadBaseUrl = "https://api.example.test",
                }
            )
        );
        return new CustomerBillingService(
            relationships,
            billing ?? _billing,
            catalog.Object,
            new PackageCatalogService(
                new UnconfiguredPackageCatalogGateway(),
                new HumanizedComponentLabelSource()
            ),
            evidence
        );
    }

    private async Task<Customer> SeedAsync(
        EmploymentRelationshipState state = EmploymentRelationshipState.Active
    )
    {
        var customer = new Customer(Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        await using var db = await _factory.CreateDbContextAsync();
        db.EmploymentRelationships.Add(
            new EmploymentRelationship
            {
                RelationshipId = customer.RelationshipId,
                TenantId = customer.TenantId,
                ProfessionalType = AgentType,
                AcquisitionMode = "HIRE",
                EvaluationIntentId = Guid.NewGuid(),
                InitiatingParticipantId = customer.OwnerId,
                State = state,
            }
        );
        foreach (
            var (participant, role) in new[]
            {
                (customer.OwnerId, RelationshipParticipantRole.Employer),
                (customer.ColleagueId, RelationshipParticipantRole.OutcomeOwner),
            }
        )
            db.RelationshipParticipants.Add(
                new RelationshipParticipant
                {
                    TenantId = customer.TenantId,
                    RelationshipId = customer.RelationshipId,
                    ParticipantId = participant,
                    Role = role,
                    BoundEvidenceId = Guid.NewGuid(),
                }
            );
        await db.SaveChangesAsync();
        return customer;
    }

    private static CustomerBillingAccess As(Customer customer, Guid participant) =>
        new(
            customer.TenantId,
            participant,
            participant.ToString("D"),
            Guid.NewGuid().ToString("D")
        );

    private static JsonObject Active(JsonObject? renewal = null, JsonObject? exportWindow = null) =>
        new()
        {
            ["state"] = "ACTIVE",
            ["plan"] = new JsonObject
            {
                ["packageCode"] = "STARTER_LIVE",
                ["priceInclGstPaise"] = 59900,
            },
            ["renewal"] =
                renewal
                ?? new JsonObject
                {
                    ["state"] = "PAYMENT_DUE",
                    ["order"] = new JsonObject { ["orderId"] = "order_x", ["amountPaise"] = 59900 },
                },
            ["exportWindow"] = exportWindow ?? new JsonObject { ["state"] = "NOT_APPLICABLE" },
        };

    private static async Task<CustomerBillingException> RefusedAsync(Func<Task> action)
    {
        var thrown = await Assert.ThrowsAsync<CustomerBillingException>(action);
        return thrown;
    }

    [Fact]
    public async Task CustomerAOnlyEverSeesAndActsOnCustomerA()
    {
        var a = await SeedAsync();
        var b = await SeedAsync();
        _billing.Add(a, Active());
        _billing.Add(b, Active());
        var service = Service();

        var overview = await service.OverviewAsync(As(a, a.OwnerId), CancellationToken.None);

        var hires = overview["hires"]!.AsArray();
        Assert.Single(hires);
        Assert.Equal(a.RelationshipId, hires[0]!["relationshipId"]!.GetValue<Guid>());
        Assert.All(_billing.Calls, call => Assert.Equal(a.TenantId, call.TenantId));
        Assert.Single(overview["documents"]!.AsArray());

        _billing.Calls.Clear();
        var change = new CustomerBillingChange("TERMINATE", null, null);
        var key = Guid.NewGuid();
        foreach (
            var attempt in new Func<Task>[]
            {
                () => service.ConsequenceAsync(As(a, a.OwnerId), b.RelationshipId, change, default),
                () =>
                    service.ChangeAsync(
                        As(a, a.OwnerId),
                        b.RelationshipId,
                        key,
                        change,
                        true,
                        default
                    ),
                () => service.PlansAsync(As(a, a.OwnerId), b.RelationshipId, default),
                () =>
                    service.ExportAsync(As(a, a.OwnerId), b.RelationshipId, key, "export", default),
                () =>
                    service.GetExportAsync(
                        As(a, a.OwnerId),
                        b.RelationshipId,
                        Guid.NewGuid(),
                        default
                    ),
                // B's owner cannot act with A's tenant either: the membership is read in the signed-in tenant only.
                () =>
                    service.ChangeAsync(
                        As(a, b.OwnerId),
                        a.RelationshipId,
                        key,
                        change,
                        true,
                        default
                    ),
            }
        )
        {
            var refused = await RefusedAsync(attempt);
            Assert.Equal((404, "RELATIONSHIP_NOT_FOUND"), (refused.Status, refused.Code));
        }
        Assert.Empty(_billing.Calls);
        Assert.Empty(_billing.Submissions);
    }

    [Fact]
    public async Task ANonOwnerParticipantCanReadButCannotTerminateOrPay()
    {
        var a = await SeedAsync();
        _billing.Add(a, Active());
        var service = Service();
        var colleague = As(a, a.ColleagueId);

        var overview = await service.OverviewAsync(colleague, CancellationToken.None);
        var hire = overview["hires"]![0]!;
        Assert.False(hire["canManage"]!.GetValue<bool>());
        Assert.Null(hire["billing"]!["renewal"]!["order"]);
        var owner = await service.OverviewAsync(As(a, a.OwnerId), CancellationToken.None);
        Assert.NotNull(owner["hires"]![0]!["billing"]!["renewal"]!["order"]);

        var change = new CustomerBillingChange("TERMINATE", null, null);
        var preview = await RefusedAsync(() =>
            service.ConsequenceAsync(colleague, a.RelationshipId, change, default)
        );
        var terminate = await RefusedAsync(() =>
            service.ChangeAsync(colleague, a.RelationshipId, Guid.NewGuid(), change, true, default)
        );
        Assert.Equal((403, "ONLY_THE_ACCOUNT_OWNER"), (preview.Status, preview.Code));
        Assert.Equal((403, "ONLY_THE_ACCOUNT_OWNER"), (terminate.Status, terminate.Code));
        Assert.Empty(_billing.Submissions);
    }

    [Fact]
    // covers CSA-A03-01, CSA-A03-04, CSA-A03-05
    public async Task TerminateNeedsTheConfirmationAfterTheConsequenceAndADoubleClickIsOneChange()
    {
        var a = await SeedAsync();
        _billing.Add(a, Active());
        var service = Service();
        var access = As(a, a.OwnerId);
        var change = new CustomerBillingChange("TERMINATE", null, null);
        var key = Guid.NewGuid();

        var shown = await service.ConsequenceAsync(access, a.RelationshipId, change, default);
        var unconfirmed = await RefusedAsync(() =>
            service.ChangeAsync(access, a.RelationshipId, key, change, false, default)
        );
        var first = await service.ChangeAsync(access, a.RelationshipId, key, change, true, default);
        var second = await service.ChangeAsync(
            access,
            a.RelationshipId,
            key,
            change,
            true,
            default
        );

        Assert.Equal("2027-01-31T00:00:00Z", shown["effectiveAt"]!.GetValue<string>());
        Assert.Equal("CONSEQUENCE_NOT_ACKNOWLEDGED", unconfirmed.Code);
        Assert.Equal(
            ("PENDING", false, true),
            (
                first["status"]!.GetValue<string>(),
                first["replayed"]!.GetValue<bool>(),
                second["replayed"]!.GetValue<bool>()
            )
        );
        Assert.Equal(first["commandId"]!.GetValue<Guid>(), second["commandId"]!.GetValue<Guid>());
        Assert.Equal(0, first["refundFeePaise"]!.GetValue<long>());
        Assert.Equal("2027-05-01T00:00:00Z", first["exportAvailableUntil"]!.GetValue<string>());
        Assert.All(
            _billing.Submissions,
            item => Assert.Equal(("TERMINATE_RELATIONSHIP", key), (item.Kind, item.Key))
        );
    }

    [Fact]
    public async Task AnUpgradeNeedsATargetPlanAndAPauseDoesNot()
    {
        var a = await SeedAsync();
        _billing.Add(a, Active());
        var service = Service();
        var access = As(a, a.OwnerId);

        var missing = await RefusedAsync(() =>
            service.ConsequenceAsync(access, a.RelationshipId, new("UPGRADE", null, null), default)
        );
        var extra = await RefusedAsync(() =>
            service.ConsequenceAsync(
                access,
                a.RelationshipId,
                new("PAUSE", "GROWTH_LIVE", null),
                default
            )
        );
        var unknown = await RefusedAsync(() =>
            service.ConsequenceAsync(
                access,
                a.RelationshipId,
                new("DELETE_EVERYTHING", null, null),
                default
            )
        );

        Assert.All(
            [missing, extra, unknown],
            item => Assert.Equal("CHANGE_NOT_SUPPORTED", item.Code)
        );
        Assert.Empty(_billing.Submissions);
    }

    [Fact]
    public async Task TheEvidenceExportOfAnEndedHireIsRefusedAfterItsNinetyDays()
    {
        var a = await SeedAsync(EmploymentRelationshipState.Terminated);
        var closed = new JsonObject
        {
            ["state"] = "CLOSED",
            ["availableUntil"] = "2027-05-01T00:00:00Z",
        };
        var open = new JsonObject
        {
            ["state"] = "OPEN",
            ["availableUntil"] = "2027-05-01T00:00:00Z",
        };
        var service = Service();
        var access = As(a, a.OwnerId);

        _billing.Add(a, Active(exportWindow: open));
        var made = await service.ExportAsync(
            access,
            a.RelationshipId,
            Guid.NewGuid(),
            "for my records",
            default
        );
        Assert.Equal("COMPLETED", made["status"]!.GetValue<string>());
        Assert.Equal("2027-05-01T00:00:00Z", made["exportAvailableUntil"]!.GetValue<string>());
        var exportId = made["exportId"]!.GetValue<Guid>();
        Assert.Equal(
            CustomerBillingService.DownloadPath(a.RelationshipId, exportId),
            made["downloadUrl"]!.GetValue<string>()
        );
        var fetched = await service.GetExportAsync(access, a.RelationshipId, exportId, default);
        Assert.Equal(
            made["documentSha256"]!.GetValue<string>(),
            fetched["documentSha256"]!.GetValue<string>()
        );
        Assert.Equal(JsonValueKind.Object, fetched["document"]!.GetValueKind());

        _billing.Add(a, Active(exportWindow: closed));
        var refused = await RefusedAsync(() =>
            service.ExportAsync(access, a.RelationshipId, Guid.NewGuid(), "too late", default)
        );
        Assert.Equal((410, "EXPORT_WINDOW_CLOSED"), (refused.Status, refused.Code));
        await using var db = await _factory.CreateDbContextAsync();
        Assert.Equal(
            1,
            await db.RelationshipEvidenceExports.CountAsync(item =>
                item.RelationshipId == a.RelationshipId
            )
        );
    }

    [Fact]
    // covers CSA-A04-04
    public async Task AnExportThatCannotBeSignedAnswersUnavailableAndLogsTheRealCause()
    {
        // Found live on Demo: no signing key was configured, so every export answered 503 and nothing said why.
        var a = await SeedAsync(EmploymentRelationshipState.Terminated);
        _billing.Add(
            a,
            Active(
                exportWindow: new JsonObject
                {
                    ["state"] = "OPEN",
                    ["availableUntil"] = "2027-05-01T00:00:00Z",
                }
            )
        );
        var logger = new Mock<ILogger<CustomerBillingController>>();
        var controller = Controller(Service(signingKey: ""), a, a.OwnerId, logger.Object);

        var result = Assert.IsType<ObjectResult>(
            await controller.ExportAsync(
                a.RelationshipId,
                Guid.NewGuid().ToString(),
                new CustomerBillingExportRequest("for my records"),
                default
            )
        );

        Assert.Equal(503, result.StatusCode);
        logger.Verify(
            log =>
                log.Log(
                    LogLevel.Warning,
                    It.IsAny<EventId>(),
                    It.IsAny<It.IsAnyType>(),
                    It.Is<Exception>(error => error is InvalidOperationException),
                    It.IsAny<Func<It.IsAnyType, Exception?, string>>()
                ),
            Times.Once
        );
    }

    [Fact]
    public async Task WhenBillingDoesNotAnswerThePageStillRendersAndNothingIsChanged()
    {
        var a = await SeedAsync();
        var down = new FakeBilling { Down = true };
        var service = Service(down);
        var access = As(a, a.OwnerId);

        var overview = await service.OverviewAsync(access, CancellationToken.None);
        var hire = overview["hires"]![0]!;
        Assert.False(hire["billingAvailable"]!.GetValue<bool>());
        Assert.False(overview["documentsAvailable"]!.GetValue<bool>());

        var refused = await RefusedAsync(() =>
            service.ChangeAsync(
                access,
                a.RelationshipId,
                Guid.NewGuid(),
                new("PAUSE", null, null),
                true,
                default
            )
        );
        Assert.Equal((503, "BILLING_UNAVAILABLE"), (refused.Status, refused.Code));
    }

    [Fact]
    public async Task TheControllerAnswersOnlyForTheSignedInTenantAndMapsRefusalsToProblems()
    {
        var a = await SeedAsync();
        var b = await SeedAsync();
        _billing.Add(a, Active());
        _billing.Add(b, Active());
        var controller = Controller(Service(), a, a.ColleagueId);

        var own = Assert.IsType<OkObjectResult>(await controller.OverviewAsync(default));
        Assert.Single(((JsonObject)own.Value!)["hires"]!.AsArray());

        var other = Assert.IsType<ObjectResult>(
            await controller.ConsequenceAsync(
                b.RelationshipId,
                new CustomerBillingChangeRequest("TERMINATE", null, null, false),
                default
            )
        );
        Assert.Equal(404, other.StatusCode);
        var notOwner = Assert.IsType<ObjectResult>(
            await controller.ConsequenceAsync(
                a.RelationshipId,
                new CustomerBillingChangeRequest("TERMINATE", null, null, false),
                default
            )
        );
        Assert.Equal(403, notOwner.StatusCode);
        var noKey = Assert.IsType<ObjectResult>(
            await controller.ChangeAsync(
                a.RelationshipId,
                null,
                new CustomerBillingChangeRequest("TERMINATE", null, null, true),
                default
            )
        );
        Assert.Equal(400, noKey.StatusCode);
        Assert.Empty(_billing.Submissions);
        Assert.Equal("no-store", controller.Response.Headers.CacheControl.ToString());
    }

    [Fact]
    public async Task TheBillingProfileIsSavedAndReadOnlyForTheSignedInCustomerAndRefusalsKeepTheirCodes()
    {
        var a = await SeedAsync();
        var b = await SeedAsync();
        var controller = Controller(Service(), a, a.OwnerId);

        var empty = Assert.IsType<OkObjectResult>(await controller.ProfileAsync(default));
        Assert.Null(((JsonObject)empty.Value!)["profile"]);

        var saved = Assert.IsType<OkObjectResult>(
            await controller.SaveProfileAsync(
                new CustomerBillingProfileRequest("Asha Traders Pvt Ltd", null, null, "29"),
                default
            )
        );
        Assert.Equal(
            "Asha Traders Pvt Ltd",
            (string?)((JsonObject)saved.Value!)["profile"]!["legalName"]
        );
        var again = Assert.IsType<OkObjectResult>(await controller.ProfileAsync(default));
        Assert.Equal("29", (string?)((JsonObject)again.Value!)["profile"]!["stateCode"]);

        var other = Assert.IsType<OkObjectResult>(
            await Controller(Service(), b, b.OwnerId).ProfileAsync(default)
        );
        Assert.Null(((JsonObject)other.Value!)["profile"]);

        var refused = Assert.IsType<ObjectResult>(
            await controller.SaveProfileAsync(
                new CustomerBillingProfileRequest(" ", null, null, "29"),
                default
            )
        );
        Assert.Equal(422, refused.StatusCode);
        _billing.Down = true;
        var down = Assert.IsType<ObjectResult>(await controller.ProfileAsync(default));
        Assert.Equal(503, down.StatusCode);
    }

    private async Task<EmploymentRelationshipSummaryResponse> ListedAsync(
        Customer customer,
        FakeBilling? billing = null
    )
    {
        var relationships = new EmploymentRelationshipService(
            _factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var context = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                new ClaimsIdentity(
                    [new Claim(ClaimTypes.NameIdentifier, customer.OwnerId.ToString())],
                    "Test"
                )
            ),
        };
        context.Items[TenantIsolationMiddleware.TenantIdItemKey] = customer.TenantId.ToString();
        var controller = new EmploymentRelationshipsController(
            relationships,
            commercial: Service(billing)
        )
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };
        var ok = Assert.IsType<OkObjectResult>(await controller.ListAsync(null, 20, default));
        return Assert.Single(((EmploymentRelationshipCollectionResponse)ok.Value!).Items);
    }

    [Fact]
    // covers CSA-A06-02
    public async Task MyAgentsSaysPausedUntilTheDateBillingReportsWhileTheRelationshipStaysActive()
    {
        var a = await SeedAsync();
        _billing.Add(
            a,
            new JsonObject { ["state"] = "PAUSED", ["pauseEndsAt"] = "2027-01-20T00:00:00Z" }
        );

        var item = await ListedAsync(a);

        Assert.Equal("ACTIVE", item.LifecycleState);
        Assert.Equal("PAUSED", item.CommercialState);
        Assert.Equal(DateTimeOffset.Parse("2027-01-20T00:00:00Z"), item.CommercialStateUntil);
        Assert.Equal("PAUSED", item.AvailabilityState);
        Assert.Equal("Paused until 20 January 2027.", item.BillingSummary);
    }

    [Fact]
    public async Task MyAgentsSaysEndingOnTheDateBillingReports()
    {
        var a = await SeedAsync();
        _billing.Add(
            a,
            new JsonObject
            {
                ["state"] = "TERMINATING",
                ["termination"] = new JsonObject { ["endsAt"] = "2027-01-31T00:00:00Z" },
            }
        );

        var item = await ListedAsync(a);

        Assert.Equal("ACTIVE", item.LifecycleState);
        Assert.Equal("ENDING", item.CommercialState);
        Assert.Equal(DateTimeOffset.Parse("2027-01-31T00:00:00Z"), item.CommercialStateUntil);
        Assert.Equal("AVAILABLE", item.AvailabilityState);
        Assert.Equal("Ending on 31 January 2027.", item.BillingSummary);
    }

    [Fact]
    public async Task MyAgentsAddsNothingForAnActiveHireOrWhenBillingDoesNotAnswer()
    {
        var active = await SeedAsync();
        _billing.Add(active, Active());
        var paused = await SeedAsync();
        _billing.Add(paused, new JsonObject { ["state"] = "PAUSED" });

        var running = await ListedAsync(active);
        var unreachable = await ListedAsync(paused, new FakeBilling { Down = true });

        Assert.Null(running.CommercialState);
        Assert.Null(running.CommercialStateUntil);
        Assert.Null(unreachable.CommercialState);
        Assert.Equal("ACTIVE", unreachable.LifecycleState);
    }

    private static CustomerBillingController Controller(
        CustomerBillingService service,
        Customer customer,
        Guid participant,
        ILogger<CustomerBillingController>? logger = null
    )
    {
        var context = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                new ClaimsIdentity(
                    [new Claim(ClaimTypes.NameIdentifier, participant.ToString())],
                    "Test"
                )
            ),
        };
        context.Items[TenantIsolationMiddleware.TenantIdItemKey] = customer.TenantId.ToString();
        return new CustomerBillingController(
            service,
            logger ?? NullLogger<CustomerBillingController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };
    }

    private static async Task ExecuteAsync(NpgsqlConnection connection, string sql)
    {
        await using var command = new NpgsqlCommand(sql, connection);
        await command.ExecuteNonQueryAsync();
    }

    private static async Task ExecuteFileAsync(NpgsqlConnection connection, string path) =>
        await ExecuteAsync(connection, await File.ReadAllTextAsync(RepositoryPaths.Resolve(path)));
}
