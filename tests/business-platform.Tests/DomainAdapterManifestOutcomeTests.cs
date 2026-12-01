// Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md sections A.7, A.8, A.9 and B (WC181-R001)
// Constitutional basis: C-023, C-049, C-059, C-063, ADR-046, ADR-057, ADR-059

using System.Net;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The manifest source tells an adapter outage apart from an adapter that does not hold the bound manifest version,
/// never caches a failure, and the adapter is one exact workload identity (F5, F7).
/// </summary>
public sealed class DomainAdapterManifestOutcomeTests : IDisposable
{
    private const string UnsupportedProblem =
        """{"type":"https://waooaw.test/problems/unsupported","title":"CONFIDENTIAL-TITLE","status":409,"code":"DOMAIN_EMPLOYMENT_VERSION_UNSUPPORTED","correlationId":"6c0e4d2a-3f0b-4a49-9d7e-2f0c1c5b8a11"}""";

    private readonly TestPki _pki = new();
    private readonly TestClock _logClock;
    private readonly WorkloadIdentityClient _identity;
    private readonly RecordingLogger _log = new();

    public DomainAdapterManifestOutcomeTests()
    {
        _logClock = new TestClock(_pki.Now);
        _identity = WorkloadIdentityClient.CreateReloadable(
            new WorkloadCredentialSettings("business-platform", TestPki.TrustDomain),
            new TestClock(_pki.Now)
        );
        var issued = _pki.Create(new CredentialOptions { Version = 7 });
        Assert.Equal("loaded", _identity.Apply(issued.Bundle, issued.Trust).Outcome);
    }

    [Fact]
    public async Task ASuccessfulReadReturnsTheDocumentAndIsCachedForTheProcessLifetime()
    {
        var calls = 0;
        using var source = Source(_ =>
        {
            calls++;
            return Json(HttpStatusCode.OK, """{"schemaVersion":"1.2"}""");
        });

        var first = await source.ReadAsync(Request(), CancellationToken.None);
        var second = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Null(first.Reason);
        Assert.Equal("1.2", first.Document!.RootElement.GetProperty("schemaVersion").GetString());
        Assert.Same(first.Document, second.Document);
        Assert.Equal(1, calls);
    }

    [Fact]
    public async Task AnUnsupportedVersionIsToldApartFromAnOutageLoggedWithoutContentAndLeavesNoDocument()
    {
        using var source = Source(_ => Json(HttpStatusCode.Conflict, UnsupportedProblem));

        var result = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Null(result.Document);
        Assert.Equal(AdmittedManifestReasons.VersionUnsupported, result.Reason);
        Assert.Equal("MANIFEST_VERSION_UNSUPPORTED", result.Reason);
        Assert.Null(await source.GetAsync(Request(), CancellationToken.None));
        var gap = Assert.Single(_log.Warnings);
        Assert.Contains("configuration_gap", gap);
        Assert.Contains("manifest_version_unsupported", gap);
        Assert.Contains("lead_generation", gap);
        Assert.DoesNotContain("CONFIDENTIAL-TITLE", gap);
        Assert.DoesNotContain(Tenant.ToString("D"), gap);
        Assert.DoesNotContain(Relationship.ToString("D"), gap);
    }

    [Fact]
    public async Task TheUnsupportedVersionGapIsLoggedOncePerHourAndPerVersion()
    {
        using var source = Source(_ => Json(HttpStatusCode.Conflict, UnsupportedProblem));

        await source.ReadAsync(Request(), CancellationToken.None);
        await source.ReadAsync(Request(), CancellationToken.None);
        Assert.Single(_log.Warnings);

        await source.ReadAsync(Request(manifestVersion: "m-2"), CancellationToken.None);
        Assert.Equal(2, _log.Warnings.Count);

        _logClock.Advance(TimeSpan.FromMinutes(59));
        await source.ReadAsync(Request(), CancellationToken.None);
        Assert.Equal(2, _log.Warnings.Count);

        _logClock.Advance(TimeSpan.FromMinutes(2));
        await source.ReadAsync(Request(), CancellationToken.None);
        Assert.Equal(3, _log.Warnings.Count);
    }

    [Theory]
    [InlineData(HttpStatusCode.ServiceUnavailable)]
    [InlineData(HttpStatusCode.InternalServerError)]
    [InlineData(HttpStatusCode.NotFound)]
    [InlineData(HttpStatusCode.Unauthorized)]
    [InlineData(HttpStatusCode.Forbidden)]
    public async Task AnOutageOrAnAuthorizationFailureIsUnavailableAndIsNeverCached(
        HttpStatusCode status
    )
    {
        var answers = new Queue<HttpStatusCode>([status, HttpStatusCode.OK]);
        using var source = Source(_ => Json(answers.Dequeue(), """{"ok":true}"""));

        var failed = await source.ReadAsync(Request(), CancellationToken.None);
        var recovered = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Null(failed.Document);
        Assert.Equal(AdmittedManifestReasons.Unavailable, failed.Reason);
        Assert.Equal("MANIFEST_UNAVAILABLE", failed.Reason);
        Assert.True(recovered.Document!.RootElement.GetProperty("ok").GetBoolean());
        Assert.Empty(_log.Warnings);
    }

    [Fact]
    public async Task ACallerTraceIdThatIsNotAUuidIsReplacedAndAUuidIsKept()
    {
        var seen = new List<string>();
        using var source = Source(message =>
        {
            seen.Add(message.Headers.GetValues("X-Correlation-ID").Single());
            return Json(HttpStatusCode.OK, """{"ok":true}""");
        });
        var kept = Guid.NewGuid().ToString("D");

        await source.ReadAsync(Request(), CancellationToken.None);
        await source.ReadAsync(
            Request(manifestVersion: "m-2", correlation: kept),
            CancellationToken.None
        );

        Assert.True(Guid.TryParse(seen[0], out _));
        Assert.NotEqual("corr-1", seen[0]);
        Assert.Equal(kept, seen[1]);
    }

    [Fact]
    public async Task ARejectedRequestShapeIsLoggedWithoutContentAndNeverCached()
    {
        var answers = new Queue<HttpStatusCode>([
            HttpStatusCode.UnprocessableEntity,
            HttpStatusCode.OK,
        ]);
        using var source = Source(_ =>
            Json(answers.Dequeue(), """{"detail":"CONFIDENTIAL-DETAIL"}""")
        );

        var failed = await source.ReadAsync(Request(), CancellationToken.None);
        var recovered = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Equal(AdmittedManifestReasons.Unavailable, failed.Reason);
        Assert.NotNull(recovered.Document);
        var warning = Assert.Single(_log.Warnings);
        Assert.Contains("manifest_request_invalid", warning);
        Assert.DoesNotContain("CONFIDENTIAL-DETAIL", warning);
    }

    [Theory]
    [InlineData("""{"code":"DOMAIN_EMPLOYMENT_CONFLICT"}""")]
    [InlineData("not json")]
    [InlineData("")]
    [InlineData("[]")]
    public async Task AConflictThatIsNotTheUnsupportedVersionProblemIsAnOutage(string body)
    {
        using var source = Source(_ => Json(HttpStatusCode.Conflict, body));

        var result = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Equal(AdmittedManifestReasons.Unavailable, result.Reason);
        Assert.Empty(_log.Warnings);
    }

    [Fact]
    public async Task ATimeoutOrATransportFailureIsUnavailableAndTheNextReadRecovers()
    {
        var step = 0;
        using var source = Source(_ =>
            ++step switch
            {
                1 => throw new TaskCanceledException("timed out"),
                2 => throw new HttpRequestException("connection refused"),
                _ => Json(HttpStatusCode.OK, """{"ok":true}"""),
            }
        );

        var timeout = await source.ReadAsync(Request(), CancellationToken.None);
        var refused = await source.ReadAsync(Request(), CancellationToken.None);
        var recovered = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Equal(AdmittedManifestReasons.Unavailable, timeout.Reason);
        Assert.Equal(AdmittedManifestReasons.Unavailable, refused.Reason);
        Assert.NotNull(recovered.Document);
    }

    [Fact]
    public async Task AnUnsupportedVersionIsNeverCachedSoAFixedAdapterIsReadOnTheNextRead()
    {
        var answers = new Queue<HttpResponseMessage>([
            Json(HttpStatusCode.Conflict, UnsupportedProblem),
            Json(HttpStatusCode.OK, """{"ok":true}"""),
        ]);
        using var source = Source(_ => answers.Dequeue());

        var unsupported = await source.ReadAsync(Request(), CancellationToken.None);
        var fixedAdapter = await source.ReadAsync(Request(), CancellationToken.None);

        Assert.Equal(AdmittedManifestReasons.VersionUnsupported, unsupported.Reason);
        Assert.Null(fixedAdapter.Reason);
        Assert.NotNull(fixedAdapter.Document);
    }

    [Fact]
    public async Task ARequestWithoutALoadedCredentialIsLeftToTheOwnerGatewayGuard()
    {
        using var unloaded = WorkloadIdentityClient.CreateReloadable(
            new WorkloadCredentialSettings("business-platform", TestPki.TrustDomain),
            new TestClock(_pki.Now)
        );
        using var source = new DomainAdapterExperienceManifestSource(
            unloaded,
            new HttpClient(new StubHandler(_ => Json(HttpStatusCode.OK, "{}"))),
            _log,
            _logClock
        );

        await Assert.ThrowsAsync<WorkloadCredentialsUnavailableException>(() =>
            source.ReadAsync(Request(), CancellationToken.None)
        );
    }

    [Fact]
    public async Task ReadOutcomeUsesTheReasonOfASourceThatCanSayWhy()
    {
        var source = new Mock<IAdmittedExperienceManifestSource>();
        source
            .Setup(item => item.ReadAsync(It.IsAny<AdmittedManifestRequest>(), default))
            .ReturnsAsync(AdmittedManifestResult.VersionUnsupported);

        var result = await source.Object.ReadOutcomeAsync(Request(), CancellationToken.None);

        Assert.Equal(AdmittedManifestReasons.VersionUnsupported, result.Reason);
    }

    [Fact]
    public async Task ReadOutcomeFallsBackToTheDocumentReadOfASourceThatCannotSayWhy()
    {
        using var document = JsonDocument.Parse("""{"ok":true}""");
        var found = new Mock<IAdmittedExperienceManifestSource>();
        found
            .Setup(item => item.GetAsync(It.IsAny<AdmittedManifestRequest>(), default))
            .ReturnsAsync(document);
        var missing = new Mock<IAdmittedExperienceManifestSource>();

        var withDocument = await found.Object.ReadOutcomeAsync(Request(), CancellationToken.None);
        var withoutDocument = await missing.Object.ReadOutcomeAsync(
            Request(),
            CancellationToken.None
        );

        Assert.Same(document, withDocument.Document);
        Assert.Null(withDocument.Reason);
        Assert.Null(withoutDocument.Document);
        Assert.Equal(AdmittedManifestReasons.Unavailable, withoutDocument.Reason);
    }

    [Fact]
    public async Task TheUnconfiguredSourceReportsUnavailable()
    {
        var source = new UnconfiguredAdmittedExperienceManifestSource();

        Assert.Equal(
            AdmittedManifestReasons.Unavailable,
            (await source.ReadOutcomeAsync(Request(), CancellationToken.None)).Reason
        );
    }

    [Fact]
    public void TheSingleAdmittedAdapterIsTheExactDmaIdentityAndTheGenericOneIsRefused()
    {
        Assert.Equal("domain-adapter-dma", WorkloadTargets.DomainAdapter);
        Assert.Contains(WorkloadTargets.DomainAdapter, WorkloadCredentialVerifier.OptionalTargets);
        Assert.DoesNotContain("domain-adapter", WorkloadCredentialVerifier.OptionalTargets);
        Assert.Equal(
            TestPki.Identity("domain-adapter-dma"),
            ReadyTargetIdentity(WorkloadTargets.DomainAdapter)
        );

        using var client = _identity.CreateClient(
            new Uri("https://ca-demo-dma:8444"),
            WorkloadTargets.DomainAdapter
        );
        Assert.Equal(new Uri("https://ca-demo-dma:8444"), client.BaseAddress);
        Assert.Throws<InvalidOperationException>(() =>
            _identity.CreateClient(new Uri("https://ca-demo-dma:8444"), "domain-adapter")
        );
    }

    [Fact]
    public async Task AnAdapterThatIsUnreachableReadsUnavailableAndTheOtherLinksAreUnaffected()
    {
        var state = new OwnerLinkState();
        var ownIdentity = _identity.GetOwnIdentityUri()!;
        using var prober = new OwnerLinkProber(
            _identity,
            state,
            [
                new OwnerLinkTarget("billing", "billing-engine", new Uri("https://billing.test")),
                new OwnerLinkTarget(
                    "domain-adapter",
                    WorkloadTargets.DomainAdapter,
                    new Uri("https://ca-demo-dma:8444")
                ),
            ],
            (uri, target) =>
                new HttpClient(
                    new StubHandler(_ =>
                        target == WorkloadTargets.DomainAdapter
                            ? throw new HttpRequestException("connection refused")
                            : Json(
                                HttpStatusCode.OK,
                                $$"""{"status":"ok","peer_identity_uri":"{{ownIdentity}}"}"""
                            )
                    )
                )
                {
                    BaseAddress = uri,
                }
        );

        await prober.ProbeAllAsync(CancellationToken.None);

        var snapshot = state.Snapshot();
        Assert.Equal("UNAVAILABLE", snapshot["domain-adapter"]);
        Assert.Equal("READY", snapshot["billing"]);
        Assert.True(state.AnyUnavailable);
    }

    [Fact]
    public async Task AnAdapterWithoutAnAddressReadsUnconfiguredAndIsNeverProbed()
    {
        var state = new OwnerLinkState();
        using var prober = new OwnerLinkProber(
            _identity,
            state,
            [new OwnerLinkTarget("domain-adapter", WorkloadTargets.DomainAdapter, null)],
            (_, _) => throw new InvalidOperationException("must not be built")
        );

        await prober.ProbeAllAsync(CancellationToken.None);

        Assert.Equal("UNCONFIGURED", state.Snapshot()["domain-adapter"]);
    }

    public void Dispose()
    {
        _identity.Dispose();
        _pki.Dispose();
    }

    private static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Relationship = Guid.Parse("22222222-2222-4222-8222-222222222222");

    private static AdmittedManifestRequest Request(
        string manifestVersion = "m-1",
        string correlation = "corr-1"
    ) =>
        new(
            "lead_generation",
            "1.0.0",
            manifestVersion,
            "participant-1",
            "EMPLOYER",
            Tenant,
            Relationship,
            correlation
        );

    private string ReadyTargetIdentity(string target) => _identity.GetIdentityUri(target);

    private DomainAdapterExperienceManifestSource Source(
        Func<HttpRequestMessage, HttpResponseMessage> send
    ) =>
        new(
            _identity,
            new HttpClient(new StubHandler(send))
            {
                BaseAddress = new Uri("https://ca-demo-dma:8444"),
            },
            _log,
            _logClock
        );

    private static HttpResponseMessage Json(HttpStatusCode status, string body) =>
        new(status) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    private sealed class StubHandler(Func<HttpRequestMessage, HttpResponseMessage> send)
        : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        ) => Task.FromResult(send(request));
    }

    private sealed class RecordingLogger : ILogger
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
            if (logLevel == LogLevel.Warning)
                Warnings.Add(formatter(state, exception));
        }
    }
}
