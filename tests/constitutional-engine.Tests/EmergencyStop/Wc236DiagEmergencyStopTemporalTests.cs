// Architecture-Asset: as-implemented-reference-architecture.md#12.5 | finding F8 | story S9 | characterisation: convert to desired-behaviour assertions when the story lands
// WC-236 diagnostic batch 1 (Constitutional Engine): emergency stop with and without a Temporal client. CHARACTERISATION tests.
// Each test asserts the ACTUAL behaviour of the UNCHANGED service and records the PREDICTION (reference architecture section 8 and 12.5) and
// the INVARIANT it relates to. Select with: dotnet test --filter "FullyQualifiedName~Wc236Diag".
// Level: the real ConstitutionalEngineService.TriggerEmergencyStop over EF InMemory stores (the CE test project has no PostgreSQL package; the
// relational dispatch-stop insert is exercised against real PostgreSQL in the Business Platform twin Wc236DiagStopReleasePostgresTests).
using FluentAssertions;
using Grpc.Core;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Temporalio.Client;
using Temporalio.Client.Interceptors;
using Waooaw.ConstitutionalEngine.Data;
using Waooaw.ConstitutionalEngine.EmergencyStop;
using Waooaw.ConstitutionalEngine.Evaluators;
using Waooaw.ConstitutionalEngine.Grpc;
using Waooaw.ConstitutionalEngine.Services;
using Waooaw.ConstitutionalEngine.Tests.Evaluators;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.EmergencyStop;

public sealed class Wc236DiagEmergencyStopTemporalTests
{
    private sealed class SignalInterceptor(Func<SignalWorkflowInput, Task> signal)
        : ClientOutboundInterceptor(null!)
    {
        public override Task SignalWorkflowAsync(SignalWorkflowInput input) => signal(input);
    }

    private static (
        IDbContextFactory<ConstitutionalDbContext>,
        IDbContextFactory<EmergencyStopDbContext>
    ) Factories()
    {
        var services = new ServiceCollection();
        services.AddDbContextFactory<ConstitutionalDbContext>(options =>
            options.UseInMemoryDatabase(Guid.NewGuid().ToString())
        );
        services.AddDbContextFactory<EmergencyStopDbContext>(options =>
            options.UseInMemoryDatabase(Guid.NewGuid().ToString())
        );
        var provider = services.BuildServiceProvider();
        return (
            provider.GetRequiredService<IDbContextFactory<ConstitutionalDbContext>>(),
            provider.GetRequiredService<IDbContextFactory<EmergencyStopDbContext>>()
        );
    }

    private static ConstitutionalEngineService Service(
        out IDbContextFactory<EmergencyStopDbContext> stops,
        ITemporalClient? temporal
    )
    {
        var (constitutional, emergency) = Factories();
        stops = emergency;
        var registryServices = new ServiceCollection();
        registryServices.AddLogging();
        registryServices.AddSingleton<EvaluatorRegistry>();
        return new ConstitutionalEngineService(
            registryServices.BuildServiceProvider().GetRequiredService<EvaluatorRegistry>(),
            NullLogger<ConstitutionalEngineService>.Instance,
            constitutional,
            emergency,
            temporal
        );
    }

    private static ITemporalClient WorkingTemporal(Func<SignalWorkflowInput, Task> signal)
    {
        var client = new Mock<ITemporalClient>();
        client.SetupGet(value => value.OutboundInterceptor).Returns(new SignalInterceptor(signal));
        client
            .Setup(value =>
                value.GetWorkflowHandle(It.IsAny<string>(), It.IsAny<string?>(), It.IsAny<string?>())
            )
            .Returns(
                (string id, string? runId, string? first) =>
                    new WorkflowHandle(client.Object, id, runId, null, first)
            );
        return client.Object;
    }

    private static EmergencyStopRequest Request(params Guid[] sessions)
    {
        var request = new EmergencyStopRequest
        {
            ContractId = Guid.NewGuid().ToString("D"),
            StoppedBy = Guid.NewGuid().ToString("D"),
        };
        request.ActiveSessionIds.AddRange(sessions.Select(value => value.ToString("D")));
        return request;
    }

    private static ServerCallContext Context() =>
        new FakeServerCallContext(new Metadata { { "x-tenant-id", Guid.NewGuid().ToString() } });

    [Fact]
    public async Task S1_WithNoTemporalClientEveryInFlightSessionIsReportedPendingAndTheEvidenceIsStillWritten()
    {
        // PREDICTION: with ITemporalClient null and in-flight sessions, CE returns a response whose PendingSessions equals all sessions
        // (so BP's gateway turns it into RpcException Unavailable and the relationship cannot reach StoppedEmergency).
        // INVARIANT: missing interruption capability is not a successful stop; evidence-first (C-023) holds regardless.
        // ACTUAL: CONFIRMED. The evidence row is persisted with TemporalSignalledAt null; the call itself does NOT throw.
        var sessions = new[] { Guid.NewGuid(), Guid.NewGuid() };
        var service = Service(out var stops, temporal: null);
        var response = await service.TriggerEmergencyStop(Request(sessions), Context());
        response.PendingSessions.Should().BeEquivalentTo(sessions.Select(value => value.ToString("D")));
        response.AffectedSessions.Should().HaveCount(2);
        response.EmergencyStopRecordId.Should().StartWith("EMERGENCY_STOP:");
        response.RecordedAt.Should().NotBeNull();
        await using var db = await stops.CreateDbContextAsync();
        var row = await db.EmergencyStopEvents.SingleAsync();
        row.TemporalSignalledAt.Should().BeNull();
        row.AffectedSessionIds.Should().BeEquivalentTo(sessions.Select(value => value.ToString("D")));
    }

    [Fact]
    public async Task S1_WithNoTemporalClientAndNoInFlightExecutionsTheStopReportsNoPendingSessionsSoItCanComplete()
    {
        // PREDICTION (refinement of section 12.5): the 'pending' outcome needs in-flight executions; with none, the null client is not visible.
        // ACTUAL: CONFIRMED. PendingSessions is empty, so BP may confirm the stop: the deployed no-client CE completes a stop only when
        // there is nothing in flight. INVARIANT: none violated, but it shows the no-client defect is invisible until an execution exists.
        var service = Service(out _, temporal: null);
        var response = await service.TriggerEmergencyStop(Request(), Context());
        response.PendingSessions.Should().BeEmpty();
        response.AffectedSessions.Should().BeEmpty();
    }

    [Fact]
    public async Task S1_WithAWorkingTemporalStubEverySessionIsSignalledAndNoneIsPending()
    {
        // PREDICTION: with a working client, all sessions are signalled, none pending, TemporalSignalledAt set (BP can then reach StoppedEmergency).
        // ACTUAL: CONFIRMED. NOTE the signal target is a workflow id equal to the execution/session id; whether a conversation workflow with that
        // id exists in the deployed system is not exercised here (a NotFound is tolerated by CE, see the next test).
        var signalled = new List<string>();
        var sessions = new[] { Guid.NewGuid(), Guid.NewGuid() };
        var service = Service(
            out var stops,
            WorkingTemporal(input =>
            {
                signalled.Add(input.Id);
                return Task.CompletedTask;
            })
        );
        var response = await service.TriggerEmergencyStop(Request(sessions), Context());
        response.PendingSessions.Should().BeEmpty();
        signalled.Should().BeEquivalentTo(sessions.Select(value => value.ToString("D")));
        await using var db = await stops.CreateDbContextAsync();
        (await db.EmergencyStopEvents.SingleAsync()).TemporalSignalledAt.Should().NotBeNull();
    }

    [Fact]
    public async Task S1_ATemporalSignalFailureKeepsThatSessionPendingWhileANotFoundWorkflowIsNotPending()
    {
        // PREDICTION: a generic signal failure is pending; a NotFound workflow is treated as 'no active workflow' and is NOT pending.
        // ACTUAL: CONFIRMED. INVARIANT: a session whose workflow is NotFound (for instance an in-flight HTTP call to AIR with no workflow under that id)
        // is reported as handled although nothing was interrupted: 'signalled or absent' is not 'halted'.
        var failing = Guid.NewGuid();
        var missing = Guid.NewGuid();
        // Warm-up outside the assertion: the service's own 100 ms budget is measured from the first call and a cold failure path exceeds it.
        try
        {
            await Service(out _, WorkingTemporal(_ => throw new InvalidOperationException("warm")))
                .TriggerEmergencyStop(Request(Guid.NewGuid()), Context());
        }
        catch (RpcException) { }
        var service = Service(
            out _,
            WorkingTemporal(input =>
            {
                if (input.Id == failing.ToString("D"))
                    throw new InvalidOperationException("signal failed");
                throw new Temporalio.Exceptions.RpcException(
                    Temporalio.Exceptions.RpcException.StatusCode.NotFound,
                    "Workflow absent",
                    null
                );
            })
        );
        var response = await service.TriggerEmergencyStop(Request(failing, missing), Context());
        response.PendingSessions.Should().BeEquivalentTo(new[] { failing.ToString("D") });
    }

    [Fact]
    public void S1_TheConstitutionalEngineProgramRegistersNoTemporalClient()
    {
        // PREDICTION: CE's Program.cs registers no ITemporalClient (and no Temporal setting is bound), so the deployed client is null.
        // ACTUAL: CONFIRMED by source inspection (a static test: Program.cs never mentions Temporal). The deployed configuration is not exercised.
        var program = File.ReadAllText(Locate("src/constitutional-engine/Program.cs"));
        program.Should().NotContainEquivalentOf("temporal");
    }

    private static string Locate(string relative, [System.Runtime.CompilerServices.CallerFilePath] string source = "")
    {
        var directory = new DirectoryInfo(Path.GetDirectoryName(source)!);
        while (directory is not null && !File.Exists(Path.Combine(directory.FullName, relative)))
            directory = directory.Parent;
        return directory is null
            ? throw new FileNotFoundException(relative)
            : Path.Combine(directory.FullName, relative);
    }
}
