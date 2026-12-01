// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R006
// constitutional_basis: C-023, C-026, C-059, C-063, C-083, C-084, C-085
using System.Diagnostics;
using System.Net.Sockets;
using System.Text.Json;
using FluentAssertions;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The customer billing gateway calls the real Billing private listener with the signed workload identity. Every
/// request body carries a digest the listener recomputes from its own parsed model (absent fields as null, keys
/// sorted); a gateway that signs the bytes in another order or shape is refused with 401, as the Workbench commercial
/// reader's command body would be. Here the preview and the command bodies are accepted and arrive intact.
/// </summary>
public sealed class CustomerBillingGatewayIntegrationTests : IDisposable
{
    private readonly string _temporary = Path.Join(
        Path.GetTempPath(),
        $"wc186-mtls-{Guid.NewGuid():N}"
    );
    private Process? _server;

    [Fact]
    public async Task SignedReadsPreviewsAndCommandsAreAcceptedByTheRealListener()
    {
        var root = RepositoryPaths.Root();
        var credentials = Path.Join(_temporary, "credentials");
        Bootstrap(root, credentials);
        var port = ReservePort();
        var server = StartServer(root, credentials, port);
        _server = server;
        await WaitForListenerAsync(port, server);
        using var identity = WorkloadIdentityClient.Load(credentials);
        using var gateway = new AuthenticatedCustomerBillingGateway(
            identity,
            new Uri($"https://127.0.0.1:{port}")
        );
        var caller = new CustomerBillingCaller(
            Guid.NewGuid(),
            Guid.NewGuid(),
            "actor-1",
            "EMPLOYER",
            Guid.NewGuid().ToString("D")
        );

        var summary = await gateway.GetBillingAsync(caller, CancellationToken.None);
        var billing = Assert.NotNull(summary);
        billing.GetProperty("signedTenant").GetGuid().Should().Be(caller.TenantId);
        billing.GetProperty("relationshipId").GetGuid().Should().Be(caller.RelationshipId);

        var terminate = await gateway.PreviewAsync(
            caller,
            "TERMINATE_RELATIONSHIP",
            null,
            null,
            CancellationToken.None
        );
        terminate!
            .Value.GetProperty("commandKind")
            .GetString()
            .Should()
            .Be("TERMINATE_RELATIONSHIP");
        var upgrade = await gateway.PreviewAsync(
            caller,
            "UPGRADE_PACKAGE",
            "GROWTH_LIVE",
            null,
            CancellationToken.None
        );
        upgrade!.Value.GetProperty("targetPackageCode").GetString().Should().Be("GROWTH_LIVE");
        var pause = await gateway.PreviewAsync(
            caller,
            "PAUSE_RELATIONSHIP",
            null,
            ["CONTENT_DRAFT", "INBOX"],
            CancellationToken.None
        );
        pause!
            .Value.GetProperty("componentIds")
            .EnumerateArray()
            .Select(item => item.GetString())
            .Should()
            .Equal("CONTENT_DRAFT", "INBOX");

        var projection = await gateway.GetProjectionAsync(caller, CancellationToken.None);
        projection!.Value.GetProperty("projectionVersion").GetString().Should().Be("projection-1");
        var key = Guid.NewGuid();
        var command = await gateway.SubmitAsync(
            caller,
            key,
            "projection-1",
            "DOWNGRADE_PACKAGE",
            "LITE_LIVE",
            null,
            CancellationToken.None
        );
        command.Should().NotBeNull();
        command!.Status.Should().Be("PENDING");
        command.CommandId.Should().NotBeEmpty();
        command
            .Outcome!.Value.GetProperty("outcomeVersion")
            .GetString()
            .Should()
            .Be($"projection-1|LITE_LIVE||{key:D}");

        var other = caller with { RelationshipId = Guid.NewGuid() };
        var otherSummary = await gateway.GetBillingAsync(other, CancellationToken.None);
        otherSummary!
            .Value.GetProperty("relationshipId")
            .GetGuid()
            .Should()
            .Be(other.RelationshipId);

        // The write is signed over its exact bytes, so a name the default JSON encoder would escape still verifies.
        var customer = Guid.NewGuid();
        var correlation = Guid.NewGuid().ToString("D");
        var body = new System.Text.Json.Nodes.JsonObject
        {
            ["address"] = "12 MG Road, Bengaluru",
            ["gstin"] = null,
            ["legalName"] = "A & B <Traders> Café + Co",
            ["stateCode"] = "29",
        }.ToJsonString();
        var saved = await gateway.PutProfileAsync(
            caller.TenantId,
            customer,
            "actor-1",
            correlation,
            body,
            CancellationToken.None
        );
        saved.Should().NotBeNull();
        saved!.Status.Should().Be(200);
        saved
            .Body!.Value.GetProperty("profile")
            .GetProperty("legalName")
            .GetString()
            .Should()
            .Be("A & B <Traders> Café + Co");
        var read = await gateway.GetProfileAsync(
            caller.TenantId,
            customer,
            "actor-1",
            correlation,
            CancellationToken.None
        );
        read!.Value.GetProperty("profile").GetProperty("stateCode").GetString().Should().Be("29");
        var otherTenant = await gateway.GetProfileAsync(
            Guid.NewGuid(),
            customer,
            "actor-1",
            correlation,
            CancellationToken.None
        );
        otherTenant!.Value.GetProperty("profile").ValueKind.Should().Be(JsonValueKind.Null);
        var refused = await gateway.PutProfileAsync(
            caller.TenantId,
            customer,
            "actor-1",
            correlation,
            """{"legalName":"Asha","stateCode":""}""",
            CancellationToken.None
        );
        refused!.Status.Should().Be(422);
        refused.ProblemCode.Should().Be("STATE_INVALID");
    }

    private Process StartServer(string root, string credentials, int port)
    {
        Directory.CreateDirectory(_temporary);
        var start = new ProcessStartInfo
        {
            FileName = "python3",
            WorkingDirectory = root,
            RedirectStandardError = true,
            UseShellExecute = false,
        };
        start.ArgumentList.Add(
            Path.Join(root, "tests/billing-engine/wc186_customer_billing_server.py")
        );
        start.Environment["WAOOAW_WORKLOAD_CREDENTIALS"] = credentials;
        start.Environment["WBE_PRIVATE_PORT"] = port.ToString();
        start.Environment["DATABASE_URL"] =
            $"sqlite+aiosqlite:///{Path.Join(_temporary, "wbe.db")}";
        return Process.Start(start)
            ?? throw new InvalidOperationException("Could not start WBE private listener");
    }

    private static async Task WaitForListenerAsync(int port, Process server)
    {
        for (var attempt = 0; attempt < 600; attempt++)
        {
            if (server.HasExited)
                throw new InvalidOperationException(await server.StandardError.ReadToEndAsync());
            try
            {
                using var client = new TcpClient();
                await client.ConnectAsync("127.0.0.1", port);
                return;
            }
            catch (SocketException)
            {
                await Task.Delay(50);
            }
        }
        server.Kill(entireProcessTree: true);
        throw new TimeoutException(
            $"WBE private listener did not start: {await server.StandardError.ReadToEndAsync()}"
        );
    }

    private static void Bootstrap(string root, string credentials)
    {
        var start = new ProcessStartInfo
        {
            FileName = "python3",
            RedirectStandardError = true,
            UseShellExecute = false,
        };
        start.ArgumentList.Add(Path.Join(root, "scripts/bootstrap_workload_identity.py"));
        start.ArgumentList.Add("--registry");
        start.ArgumentList.Add(Path.Join(root, "infrastructure/workload-identity/registry.yaml"));
        start.ArgumentList.Add("--environment");
        start.ArgumentList.Add("ci");
        start.ArgumentList.Add("--output");
        start.ArgumentList.Add(credentials);
        using var process =
            Process.Start(start)
            ?? throw new InvalidOperationException("Could not bootstrap identity");
        process.WaitForExit();
        process.ExitCode.Should().Be(0, process.StandardError.ReadToEnd());
    }

    private static int ReservePort()
    {
        using var listener = new TcpListener(System.Net.IPAddress.Loopback, 0);
        listener.Start();
        return ((System.Net.IPEndPoint)listener.LocalEndpoint).Port;
    }

    public void Dispose()
    {
        if (_server is { HasExited: false })
            _server.Kill(entireProcessTree: true);
        if (Directory.Exists(_temporary))
            Directory.Delete(_temporary, recursive: true);
    }
}
