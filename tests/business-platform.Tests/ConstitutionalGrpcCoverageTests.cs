// Implements: tests/QA-STRATEGY.md §5.1 Unit Tests
// constitutional_basis: C-023, C-036, C-059, C-076
using System.Buffers.Binary;
using System.Net;
using System.Security.Claims;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using Google.Protobuf;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Microsoft.AspNetCore.Server.Kestrel.Https;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.ConstitutionalEngine.Grpc;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class ConstitutionalGrpcCoverageTests
{
    [Fact]
    public async Task RawConstitutionalServers_RunConcurrentlyWithoutSharingAProductionEndpoint()
    {
        static ValidateActionResponse Allow(ValidateActionRequest _) =>
            new() { Decision = ValidationDecision.Allow };
        static RecordEvidenceResponse Record(RecordEvidenceRequest _) => new();

        await using var first = await RawConstitutionalServer.StartAsync(Allow, Record);
        await using var second = await RawConstitutionalServer.StartAsync(Allow, Record);

        Assert.NotEqual(first.Address, second.Address);
    }

    [Fact]
    public async Task RelationshipGateway_AllowsAndRecordsCanonicalEvidence()
    {
        var evidenceId = Guid.NewGuid();
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse
            {
                Decision = ValidationDecision.Allow,
                ConstitutionalBasis = "C-023; C-059",
            },
            _ => new RecordEvidenceResponse { EvidenceRecordId = evidenceId.ToString("D") }
        );
        var gateway = new RelationshipConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<RelationshipConstitutionalGateway>.Instance
        );

        var result = await gateway.AuthorizeAndRecordAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            "DMA",
            "TEST_ACTION",
            Guid.NewGuid(),
            new { value = "canonical" },
            CancellationToken.None
        );

        Assert.Equal(evidenceId, result);
        Assert.Equal(1, server.ValidateCalls);
        Assert.Equal(1, server.RecordCalls);
    }

    [Theory]
    [InlineData(ValidationDecision.Deny, "denied", "denied")]
    [InlineData(ValidationDecision.Escalate, "", "Escalate")]
    public async Task RelationshipGateway_RejectsNonAllowDecision(
        ValidationDecision decision,
        string reason,
        string expected
    )
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = decision, Reason = reason },
            _ => new RecordEvidenceResponse { EvidenceRecordId = Guid.NewGuid().ToString("D") }
        );
        var gateway = new RelationshipConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<RelationshipConstitutionalGateway>.Instance
        );

        var exception = await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() =>
            gateway.AuthorizeAndRecordAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "DMA",
                "TEST_ACTION",
                Guid.NewGuid(),
                new { },
                CancellationToken.None
            )
        );

        Assert.Contains(expected, exception.Message);
        Assert.Equal(0, server.RecordCalls);
    }

    [Fact]
    public async Task RelationshipGateway_RejectsInvalidEvidenceIdentifier()
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = ValidationDecision.Allow },
            _ => new RecordEvidenceResponse { EvidenceRecordId = "invalid" }
        );
        var gateway = new RelationshipConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<RelationshipConstitutionalGateway>.Instance
        );

        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            gateway.AuthorizeAndRecordAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "DMA",
                "TEST_ACTION",
                Guid.NewGuid(),
                new { },
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task TheExecuteStepIsSentWithTheExactEnvelope()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var artifactId = Guid.NewGuid();
        var approvalId = Guid.NewGuid();
        var scopeId = Guid.NewGuid();
        var digest = new string('a', 64);
        ValidateActionRequest? sent = null;
        string? tenantHeader = null;
        await using var server = await RawConstitutionalServer.StartAsync(
            request =>
            {
                sent = request;
                return new ValidateActionResponse { Decision = ValidationDecision.Allow };
            },
            _ => new RecordEvidenceResponse { EvidenceRecordId = Guid.NewGuid().ToString("D") },
            inspect: (context, _) => tenantHeader = context.Request.Headers["x-tenant-id"]
        );
        var gateway = new RelationshipConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<RelationshipConstitutionalGateway>.Instance
        );

        var allowed = await gateway.ValidateExecuteStepAsync(
            tenantId,
            relationshipId,
            artifactId,
            digest,
            "LOCKED",
            approvalId,
            scopeId,
            24,
            9,
            CancellationToken.None
        );

        Assert.Equal(artifactId, allowed);
        Assert.Equal(tenantId.ToString("D"), tenantHeader);
        Assert.NotNull(sent);
        Assert.Equal("REAL_WORK_EXECUTE_STEP", sent.ActionType);
        Assert.Equal(relationshipId.ToString("D"), sent.ContractId);
        Assert.Equal(9, sent.DecisionSpaceVersion);
        Assert.Equal(ApprovalType.CalendarAuthorized, sent.ApprovalType);
        Assert.Equal(DcmCategory.DeterministicRequired, sent.DcmCategory);
        var envelope = JsonDocument.Parse(sent.ActionParameters).RootElement;
        Assert.Equal(
            new[]
            {
                "approvalEvidenceId",
                "approvalWindowHours",
                "artifactDigest",
                "artifactId",
                "artifactStatus",
                "scopeEvidenceId",
            },
            envelope.EnumerateObject().Select(property => property.Name).Order().ToArray()
        );
        Assert.Equal(artifactId.ToString("D"), envelope.GetProperty("artifactId").GetString());
        Assert.Equal(digest, envelope.GetProperty("artifactDigest").GetString());
        Assert.Equal("LOCKED", envelope.GetProperty("artifactStatus").GetString());
        Assert.Equal(
            approvalId.ToString("D"),
            envelope.GetProperty("approvalEvidenceId").GetString()
        );
        Assert.Equal(scopeId.ToString("D"), envelope.GetProperty("scopeEvidenceId").GetString());
        Assert.Equal(24, envelope.GetProperty("approvalWindowHours").GetInt32());
        Assert.Equal(1, server.ValidateCalls);
        Assert.Equal(0, server.RecordCalls);

        await using var denying = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse
            {
                Decision = ValidationDecision.Deny,
                Reason = "EVIDENCE_NOT_FOUND",
            },
            _ => new RecordEvidenceResponse()
        );
        var denied = await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() =>
            new RelationshipConstitutionalGateway(
                Configuration(denying.Address),
                NullLogger<RelationshipConstitutionalGateway>.Instance
            ).ValidateExecuteStepAsync(
                tenantId,
                relationshipId,
                artifactId,
                digest,
                "LOCKED",
                approvalId,
                scopeId,
                24,
                9,
                CancellationToken.None
            )
        );
        Assert.Equal("EVIDENCE_NOT_FOUND", denied.Message);
        Assert.Equal(0, denying.RecordCalls);
    }

    [Fact]
    public async Task IdentityGateway_AllowsAndRecordsCanonicalEvidence()
    {
        var tenantId = Guid.NewGuid();
        var actionInstanceId = Guid.NewGuid();
        var evidenceId = Guid.NewGuid();
        await using var server = await RawConstitutionalServer.StartAsync(
            request =>
            {
                Assert.Equal(tenantId.ToString("D"), request.ContractId);
                Assert.Equal("IDENTITY_LOGIN", request.ActionType);
                Assert.Contains("canonical", request.ActionParameters, StringComparison.Ordinal);
                return new ValidateActionResponse
                {
                    Decision = ValidationDecision.Allow,
                    ConstitutionalBasis = "C-023; C-026",
                };
            },
            request =>
            {
                Assert.Equal(actionInstanceId.ToString("D"), request.ActionInstanceId);
                Assert.Equal("C-023; C-026", request.ConstitutionalBasis);
                return new RecordEvidenceResponse { EvidenceRecordId = evidenceId.ToString("D") };
            }
        );
        var gateway = new GrpcIdentityConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<GrpcIdentityConstitutionalGateway>.Instance
        );

        var result = await gateway.AuthorizeAndRecordAsync(
            tenantId,
            actionInstanceId,
            "IDENTITY_LOGIN",
            new { value = "canonical" },
            CancellationToken.None
        );

        Assert.Equal(evidenceId, result);
        Assert.Equal(1, server.ValidateCalls);
        Assert.Equal(1, server.RecordCalls);
    }

    [Fact]
    public async Task IdentityGateway_UsesAddressAndDefaultConstitutionalBasis()
    {
        var evidenceId = Guid.NewGuid();
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse
            {
                Decision = ValidationDecision.Allow,
                ConstitutionalBasis = " ",
            },
            request =>
            {
                Assert.Equal("C-023; C-026; WC-103", request.ConstitutionalBasis);
                return new RecordEvidenceResponse { EvidenceRecordId = evidenceId.ToString("D") };
            }
        );
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["ConstitutionalEngine:Address"] = server.Address.ToString(),
                }
            )
            .Build();
        var gateway = new GrpcIdentityConstitutionalGateway(
            configuration,
            NullLogger<GrpcIdentityConstitutionalGateway>.Instance
        );

        var result = await gateway.AuthorizeAndRecordAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            "IDENTITY_LOGOUT",
            new { },
            CancellationToken.None
        );

        Assert.Equal(evidenceId, result);
    }

    [Theory]
    [InlineData(ValidationDecision.Deny, "denied", "denied")]
    [InlineData(ValidationDecision.Escalate, "", "Escalate")]
    public async Task IdentityGateway_RejectsNonAllowDecision(
        ValidationDecision decision,
        string reason,
        string expected
    )
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = decision, Reason = reason },
            _ => new RecordEvidenceResponse { EvidenceRecordId = Guid.NewGuid().ToString("D") }
        );
        var gateway = new GrpcIdentityConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<GrpcIdentityConstitutionalGateway>.Instance
        );

        var exception = await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() =>
            gateway.AuthorizeAndRecordAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "IDENTITY_LOGIN",
                new { },
                CancellationToken.None
            )
        );

        Assert.Contains(expected, exception.Message);
        Assert.Equal(0, server.RecordCalls);
    }

    [Fact]
    public async Task IdentityGateway_MapsInvalidEvidenceIdentifierToUnavailable()
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = ValidationDecision.Allow },
            _ => new RecordEvidenceResponse { EvidenceRecordId = "invalid" }
        );
        var gateway = new GrpcIdentityConstitutionalGateway(
            Configuration(server.Address),
            NullLogger<GrpcIdentityConstitutionalGateway>.Instance
        );

        var exception = await Assert.ThrowsAsync<IdentityConstitutionalUnavailableException>(() =>
            gateway.AuthorizeAndRecordAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "IDENTITY_LOGIN",
                new { },
                CancellationToken.None
            )
        );

        Assert.IsType<InvalidOperationException>(exception.InnerException);
    }

    [Fact]
    public async Task IdentityGateway_RequiresConfiguredEndpoint()
    {
        var gateway = new GrpcIdentityConstitutionalGateway(
            new ConfigurationBuilder().Build(),
            NullLogger<GrpcIdentityConstitutionalGateway>.Instance
        );

        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            gateway.AuthorizeAndRecordAsync(
                Guid.NewGuid(),
                Guid.NewGuid(),
                "IDENTITY_LOGIN",
                new { },
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task SkillPublish_AllowsCreationThenRejectsDuplicateVersion()
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = ValidationDecision.Allow },
            _ => new RecordEvidenceResponse()
        );
        var options = new DbContextOptionsBuilder<SkillCatalogDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString("N"))
            .Options;
        var controller = new SkillsController(
            new DbFactory<SkillCatalogDbContext>(options),
            Configuration(server.Address),
            NullLogger<SkillsController>.Instance
        )
        {
            ControllerContext = FounderContext(),
        };
        var request = new PublishSkillRequest(
            "skill",
            "1",
            "Skill",
            JsonDocument.Parse("{\"schema\":1}").RootElement,
            ["CCT-1"]
        );

        var created = await controller.PublishSkillAsync(request, CancellationToken.None);
        var duplicate = await controller.PublishSkillAsync(request, CancellationToken.None);

        Assert.IsType<CreatedAtActionResult>(created);
        Assert.IsType<ConflictObjectResult>(duplicate);
    }

    [Theory]
    [InlineData(ValidationDecision.Deny)]
    [InlineData(ValidationDecision.Escalate)]
    public async Task SkillPublish_RejectsNonAllowDecision(ValidationDecision decision)
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse
            {
                Decision = decision,
                Reason = "outside authority",
                ConstitutionalBasis = "C-036",
            },
            _ => new RecordEvidenceResponse()
        );
        var options = new DbContextOptionsBuilder<SkillCatalogDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString("N"))
            .Options;
        var controller = new SkillsController(
            new DbFactory<SkillCatalogDbContext>(options),
            Configuration(server.Address),
            NullLogger<SkillsController>.Instance
        )
        {
            ControllerContext = FounderContext(),
        };

        var result = Assert.IsType<ObjectResult>(
            await controller.PublishSkillAsync(
                new PublishSkillRequest(
                    "skill",
                    "1",
                    "Skill",
                    JsonDocument.Parse("{}").RootElement,
                    ["CCT-1"]
                ),
                CancellationToken.None
            )
        );

        Assert.Equal(403, result.StatusCode);
    }

    [Theory]
    [InlineData(ValidationDecision.Allow, 201)]
    [InlineData(ValidationDecision.Deny, 403)]
    [InlineData(ValidationDecision.Unspecified, 503)]
    public async Task CustomerRegistration_MapsConstitutionalDecision(
        ValidationDecision decision,
        int expectedStatus
    )
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = decision },
            _ => new RecordEvidenceResponse()
        );
        var fixture = RelationshipFixture();
        var controller = CustomerController(fixture, server.Address);

        var result = await controller.RegisterCustomerAsync(
            new RegisterCustomerRequest(
                "Customer",
                "customer@example.com",
                fixture.TenantId.ToString("D")
            ),
            CancellationToken.None
        );

        var actualStatus = result switch
        {
            ForbidResult => StatusCodes.Status403Forbidden,
            ObjectResult objectResult => objectResult.StatusCode,
            _ => null,
        };
        Assert.Equal(expectedStatus, actualStatus);
    }

    [Theory]
    [InlineData(ValidationDecision.Allow, 200)]
    [InlineData(ValidationDecision.Deny, 403)]
    public async Task SkillAmendment_MapsConstitutionalDecision(
        ValidationDecision decision,
        int expectedStatus
    )
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse
            {
                Decision = decision,
                Reason = "policy",
                ConstitutionalBasis = "C-036",
            },
            _ => new RecordEvidenceResponse()
        );
        var fixture = RelationshipFixture();
        var controller = CustomerController(fixture, server.Address);

        var result = await controller.AmendContractAsync(
            new AmendContractRequest("contract", "skill", "1", "REMOVE"),
            CancellationToken.None
        );

        Assert.Equal(expectedStatus, Assert.IsAssignableFrom<ObjectResult>(result).StatusCode);
    }

    [Theory]
    [InlineData(ValidationDecision.Allow, true)]
    [InlineData(ValidationDecision.Deny, false)]
    public async Task EmploymentService_MapsRegistrationAndHireDecisions(
        ValidationDecision decision,
        bool expectedSuccess
    )
    {
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse { Decision = decision, Reason = "policy" },
            _ => new RecordEvidenceResponse()
        );
        var service = new EmploymentService(
            Configuration(server.Address),
            NullLogger<EmploymentService>.Instance
        );

        var registration = await service.RegisterCustomerAsync(
            new RegisterCustomerRequest(
                "Name\nQuoted",
                "customer\\\"@example.com",
                Guid.NewGuid().ToString()
            ),
            CancellationToken.None
        );
        var hire = await service.HireAgentAsync(
            new HireAgentRequest("contract", "DMA\t", "publish", "invalid", 100, "1\r"),
            CancellationToken.None
        );

        Assert.Equal(expectedSuccess, registration.Success);
        Assert.Equal(expectedSuccess, hire.Success);
        Assert.Equal(expectedSuccess, registration.CustomerId.HasValue);
        Assert.Equal(expectedSuccess, hire.AgentId.HasValue);
        Assert.Equal(expectedSuccess, hire.ProRataBillingStartDate.HasValue);
    }

    [Fact]
    public async Task CustomerDataErasure_WipesPayloadAndReturnsCeCertificate()
    {
        const string erasureOrderId = "DPDPA-ORDER-1";
        var tenantId = Guid.NewGuid();
        await using var server = await RawConstitutionalServer.StartAsync(
            _ => new ValidateActionResponse(),
            _ => new RecordEvidenceResponse(),
            request => new RecordErasureResponse
            {
                RecordsUpdated = request.TenantId == tenantId.ToString("D") ? 2 : 0,
            }
        );
        var options = new DbContextOptionsBuilder<PayloadStoreDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString("N"))
            .Options;
        await using (var db = new PayloadStoreDbContext(options))
        {
            db.OperationalPayloads.AddRange(
                Payload(tenantId),
                Payload(tenantId),
                Payload(Guid.NewGuid())
            );
            await db.SaveChangesAsync();
        }
        var controller = new CustomerDataController(
            new DbFactory<PayloadStoreDbContext>(options),
            new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        ["ConstitutionalEngine:GrpcAddress"] = server.Address.ToString(),
                    }
                )
                .Build(),
            NullLogger<CustomerDataController>.Instance
        )
        {
            ControllerContext = new ControllerContext
            {
                HttpContext = new DefaultHttpContext
                {
                    User = new ClaimsPrincipal(
                        new ClaimsIdentity([new Claim(ClaimTypes.Role, "founder")], "Test")
                    ),
                },
            },
        };

        var result = Assert.IsType<OkObjectResult>(
            await controller.EraseCustomerDataAsync(
                tenantId,
                erasureOrderId,
                CancellationToken.None
            )
        );

        var certificate = JsonSerializer.SerializeToElement(result.Value);
        Assert.Equal(2, certificate.GetProperty("records_wiped").GetInt32());
        Assert.Equal(2, certificate.GetProperty("ce_records_marked").GetInt32());
        await using var check = new PayloadStoreDbContext(options);
        Assert.All(
            await check
                .OperationalPayloads.Where(value => value.TenantId == tenantId)
                .ToListAsync(),
            value =>
            {
                Assert.Null(value.PayloadJson);
                Assert.NotNull(value.ErasedAt);
            }
        );
        Assert.Single(
            await check.OperationalPayloads.Where(value => value.ErasedAt == null).ToListAsync()
        );
    }

    private static IConfiguration Configuration(Uri address) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["ConstitutionalEngine:GrpcUrl"] = address.ToString(),
                }
            )
            .Build();

    private static ControllerContext FounderContext() =>
        new()
        {
            HttpContext = new DefaultHttpContext
            {
                User = new ClaimsPrincipal(
                    new ClaimsIdentity([new Claim("role", "founder")], "Test")
                ),
            },
        };

    private static RelationshipTestFixture RelationshipFixture()
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        return new(
            new EmploymentRelationshipService(
                factory,
                new RecordingRelationshipConstitutionalGateway(),
                NullLogger<EmploymentRelationshipService>.Instance
            ),
            Guid.NewGuid(),
            Guid.NewGuid()
        );
    }

    private static CustomersController CustomerController(
        RelationshipTestFixture fixture,
        Uri address
    )
    {
        var skillOptions = new DbContextOptionsBuilder<SkillCatalogDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString("N"))
            .Options;
        var controller = new CustomersController(
            Configuration(address),
            new DbFactory<SkillCatalogDbContext>(skillOptions),
            fixture.Service,
            NullLogger<CustomersController>.Instance
        );
        var context = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                new ClaimsIdentity(
                    [new Claim("participant_id", fixture.ParticipantId.ToString("D"))],
                    "Test"
                )
            ),
        };
        context.Items[TenantIsolationMiddleware.TenantIdItemKey] = fixture.TenantId.ToString("D");
        controller.ControllerContext = new ControllerContext { HttpContext = context };
        return controller;
    }

    private static OperationalPayload Payload(Guid tenantId) =>
        new()
        {
            Id = Guid.NewGuid(),
            PayloadRefId = Guid.NewGuid(),
            TenantId = tenantId,
            AgentInstanceId = "agent",
            ActionType = "TEST",
            PayloadJson = "{\"personal\":true}",
            PayloadBlobRef = "payload-ref",
        };

    private sealed record RelationshipTestFixture(
        EmploymentRelationshipService Service,
        Guid TenantId,
        Guid ParticipantId
    );

    private sealed class DbFactory<TContext>(DbContextOptions<TContext> options)
        : IDbContextFactory<TContext>
        where TContext : DbContext
    {
        public TContext CreateDbContext() =>
            (TContext)Activator.CreateInstance(typeof(TContext), options)!;
    }
}

internal sealed class RawConstitutionalServer : IAsyncDisposable
{
    private const string ServicePath = "/constitutional.v1.ConstitutionalService/";
    private readonly WebApplication _application;
    private readonly Action<HttpContext, byte[]>? _inspect;

    private RawConstitutionalServer(
        WebApplication application,
        Uri address,
        Action<HttpContext, byte[]>? inspect
    )
    {
        _application = application;
        Address = address;
        _inspect = inspect;
    }

    public Uri Address { get; }
    public int ValidateCalls { get; private set; }
    public int RecordCalls { get; private set; }

    public static async Task<RawConstitutionalServer> StartAsync(
        Func<ValidateActionRequest, ValidateActionResponse> validate,
        Func<RecordEvidenceRequest, RecordEvidenceResponse> record,
        Func<RecordErasureRequest, RecordErasureResponse>? erase = null,
        X509Certificate2? serverCertificate = null,
        X509Certificate2? clientCertificate = null,
        Action<HttpContext, byte[]>? inspect = null,
        X509Certificate2Collection? serverCertificateChain = null
    )
    {
        var listener = new System.Net.Sockets.TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        var port = ((IPEndPoint)listener.LocalEndpoint).Port;
        listener.Stop();
        var builder = WebApplication.CreateSlimBuilder();
        // The test host runs from the build output, which carries the production appsettings.json;
        // its Kestrel endpoint (0.0.0.0:5001) would otherwise be bound by every server instance.
        builder.Configuration.Sources.Clear();
        builder.WebHost.ConfigureKestrel(options =>
            options.Listen(
                IPAddress.Loopback,
                port,
                listen =>
                {
                    listen.Protocols = HttpProtocols.Http2;
                    if (serverCertificate is not null)
                        listen.UseHttps(
                            new HttpsConnectionAdapterOptions
                            {
                                ServerCertificate = serverCertificate,
                                ServerCertificateChain = serverCertificateChain,
                                ClientCertificateMode = ClientCertificateMode.RequireCertificate,
                                ClientCertificateValidation = (certificate, _, _) =>
                                    clientCertificate is not null
                                    && certificate
                                        .RawData.AsSpan()
                                        .SequenceEqual(clientCertificate.RawData),
                            }
                        );
                }
            )
        );
        var application = builder.Build();
        var scheme = serverCertificate is null ? "http" : "https";
        var server = new RawConstitutionalServer(
            application,
            new Uri($"{scheme}://127.0.0.1:{port}"),
            inspect
        );
        application.MapPost(
            ServicePath + "ValidateAction",
            context =>
                server.ReplyAsync(
                    context,
                    ValidateActionRequest.Parser,
                    request =>
                    {
                        server.ValidateCalls++;
                        return validate(request);
                    }
                )
        );
        application.MapPost(
            ServicePath + "RecordEvidence",
            context =>
                server.ReplyAsync(
                    context,
                    RecordEvidenceRequest.Parser,
                    request =>
                    {
                        server.RecordCalls++;
                        return record(request);
                    }
                )
        );
        application.MapPost(
            ServicePath + "RecordErasure",
            context =>
                server.ReplyAsync(
                    context,
                    RecordErasureRequest.Parser,
                    request => erase?.Invoke(request) ?? new RecordErasureResponse()
                )
        );
        await application.StartAsync();
        return server;
    }

    private async Task ReplyAsync<TRequest, TResponse>(
        HttpContext context,
        MessageParser<TRequest> parser,
        Func<TRequest, TResponse> responseFactory
    )
        where TRequest : IMessage<TRequest>
        where TResponse : IMessage<TResponse>
    {
        var header = new byte[5];
        await context.Request.Body.ReadExactlyAsync(header);
        var payload = new byte[BinaryPrimitives.ReadInt32BigEndian(header.AsSpan(1))];
        await context.Request.Body.ReadExactlyAsync(payload);
        _inspect?.Invoke(context, payload);
        var response = responseFactory(parser.ParseFrom(payload)).ToByteArray();
        var frame = new byte[response.Length + 5];
        BinaryPrimitives.WriteInt32BigEndian(frame.AsSpan(1, 4), response.Length);
        response.CopyTo(frame.AsSpan(5));
        context.Response.ContentType = "application/grpc";
        context.Response.DeclareTrailer("grpc-status");
        await context.Response.Body.WriteAsync(frame);
        context.Response.AppendTrailer("grpc-status", "0");
    }

    public async ValueTask DisposeAsync() => await _application.DisposeAsync();
}
