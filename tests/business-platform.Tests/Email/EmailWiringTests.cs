// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023, WC219-R026, WC219-R027, WC219-R033, WC219-R036
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using FluentAssertions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

public sealed class EmailWiringTests
{
    private static IConfiguration Config(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.ToDictionary(item => item.Key, item => (string?)item.Value)
            )
            .Build();

    private sealed class CountingCost : ICostReservationPort
    {
        public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct) =>
            Task.FromResult(PreflightResult.Refuse("previous_cost_port"));
    }

    private sealed class PreviousPolicy : IPublicationPolicyPort
    {
        public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct) =>
            Task.FromResult(PreflightResult.Refuse("previous_policy_port"));
    }

    private static ServiceCollection Base(EmailRig? rig = null)
    {
        rig ??= new EmailRig();
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<IPublicationIntentStore>(rig.Store);
        services.AddSingleton<ISandboxGuard>(rig.Guard);
        services.AddSingleton<IPublicationStopReader>(rig.Stop);
        services.AddScoped<IExecutorPreflight>(_ => rig.Chain);
        services.AddScoped<IPublicationApprovalReader>(_ => rig.ItemApprovals);
        return services;
    }

    [Fact]
    public async Task WithNothingConfiguredTheExecutorIsOffAndEveryDefaultFailsClosed()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var services = Base();
        services.AddWc219Email(Config());
        services.AddWc219Email(Config());
        using var provider = services.BuildServiceProvider();
        await using var scope = provider.CreateAsyncScope();
        var resolved = scope.ServiceProvider;
        var rig = new EmailRig();

        var result = await resolved
            .GetRequiredService<EmailExecutor>()
            .ExecuteAsync(new EmailExecuteCommand(rig.Request, PublicationKit.Decision), default);

        result.Summary.Code.Should().Be(PublicationCodes.NotConfigured);
        resolved.GetRequiredService<EmailOptions>().Enabled.Should().BeFalse();
        var client = resolved.GetRequiredService<IEmailProviderClient>();
        client.Should().BeOfType<UnconfiguredEmailProviderClient>();
        resolved.GetRequiredService<IEmailProviderReader>().Should().BeSameAs(client);
        var send = () =>
            client.SendEmailAsync(
                new EmailSendCall(
                    PublicationKit.Tenant,
                    "s",
                    "a@b.example",
                    "c@d.example",
                    "c***",
                    "h",
                    "s",
                    "b",
                    [],
                    "https://u.example/x",
                    "k",
                    "t",
                    Guid.NewGuid()
                ),
                default
            );
        (await send.Should().ThrowAsync<EmailClientException>())
            .Which.Failure.Should()
            .Be(EmailClientFailure.NotConfigured);
        var lookup = () =>
            client.GetEmailStatusAsync(
                new EmailStatusQuery(PublicationKit.Tenant, "s", "k", null),
                default
            );
        await lookup.Should().ThrowAsync<EmailClientException>();
        client.SupportsLookup.Should().BeFalse();
        var verify = () =>
            resolved
                .GetRequiredService<IEmailSenderVerifier>()
                .VerifyAsync(PublicationKit.Tenant, "s", default);
        await verify.Should().ThrowAsync<EmailClientException>();

        (
            await resolved
                .GetRequiredService<IEmailRecipientDirectory>()
                .ResolveAsync(PublicationKit.Tenant, PublicationKit.Relationship, "c1", default)
        )
            .Should()
            .BeNull();
        (await resolved.GetRequiredService<IEmailApprovalReader>().ReadAsync(rig.Request, default))
            .Should()
            .BeNull();
        (
            await resolved
                .GetRequiredService<IEmailOfferTerms>()
                .IsCurrentAsync(PublicationKit.Tenant, PublicationKit.Relationship, "o", default)
        )
            .Should()
            .BeNull();
        (
            await resolved
                .GetRequiredService<IEmailThreadCatalogUnits>()
                .IsRegisteredAsync(EmailUnits.Message, default)
        )
            .Should()
            .BeFalse();
        var ledger = resolved.GetRequiredService<IEmailConsentLedgerWriter>();
        await (
            (Func<Task>)(
                () =>
                    ledger.RecordStopAsync(
                        PublicationKit.Tenant,
                        PublicationKit.Relationship,
                        "c1",
                        "s",
                        default
                    )
            )
        )
            .Should()
            .ThrowAsync<InvalidOperationException>();
        await (
            (Func<Task>)(
                () =>
                    ledger.SuppressAsync(
                        PublicationKit.Tenant,
                        PublicationKit.Relationship,
                        "c1",
                        "s",
                        default
                    )
            )
        )
            .Should()
            .ThrowAsync<InvalidOperationException>();
        resolved
            .GetRequiredService<EmailUnsubscribeLinks>()
            .UrlFor(PublicationKit.Tenant, PublicationKit.Relationship, "c1")
            .Should()
            .BeNull();
        (await resolved.GetRequiredService<EmailReconciler>().RunOnceAsync(default)).Should().Be(0);
        (
            await resolved
                .GetRequiredService<EmailUnsubscribeReceiver>()
                .UnsubscribeAsync("x", default)
        )
            .Status.Should()
            .Be(EmailReceiverStatuses.Refused);
        (await resolved.GetRequiredService<EmailEventReceiver>().ReceiveAsync([1], "x", default))
            .Status.Should()
            .Be(EmailReceiverStatuses.Refused);
        provider
            .GetServices<IHostedService>()
            .Should()
            .ContainSingle(item => item is EmailSweepWorker);
    }

    [Fact]
    public async Task TheFamilyPartAndThePortsAreRegisteredOnceAndOtherFamiliesKeepThePortsTheyHad()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var services = Base();
        services.AddScoped<ICostReservationPort, CountingCost>();
        services.AddScoped<IPublicationPolicyPort>(_ => new PreviousPolicy());
        services.AddWc219Email(Config());
        services.AddWc219Email(Config());

        services.Should().ContainSingle(d => d.ServiceType == typeof(ICostReservationPort));
        services.Should().ContainSingle(d => d.ServiceType == typeof(IPublicationPolicyPort));
        services
            .Should()
            .ContainSingle(d =>
                d.ServiceType == typeof(IFamilyPreflight)
                && d.ImplementationType == typeof(EmailFamilyPreflight)
            );
        using var provider = services.BuildServiceProvider();
        await using var scope = provider.CreateAsyncScope();
        var cost = scope.ServiceProvider.GetRequiredService<ICostReservationPort>();
        var policy = scope.ServiceProvider.GetRequiredService<IPublicationPolicyPort>();
        var other = PublicationKit.Request();

        cost.Should().BeOfType<EmailCostReservationPort>();
        policy.Should().BeOfType<EmailPolicyPort>();
        (await cost.CheckAsync(other, default)).Code.Should().Be("previous_cost_port");
        (await cost.CheckAsync(new EmailRig().Request, default))
            .Code.Should()
            .Be(EmailCodes.PriceUnknown);
        (await policy.CheckAsync(other, default)).Code.Should().Be("previous_policy_port");
        // With the policy service unreadable, a recipient is refused for the consent nobody could read.
        var child = new EmailRig().Request with
        {
            Rendering = EmailRendering.WithRecipient(
                new EmailRig().Request.Rendering,
                EmailKit.Recipient("c1").Reference
            ),
        };
        (await policy.CheckAsync(child, default)).Code.Should().Be(EmailCodes.ConsentUnavailable);
    }

    [Fact]
    public async Task WhenNoPortWasRegisteredBeforeOtherFamiliesAreNotChargedAndPolicyKeepsItsOwnDefault()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var bare = new ServiceCollection();
        bare.AddLogging();
        bare.AddScoped<IPublicationApprovalReader>(_ => new EmailRig().ItemApprovals);
        bare.AddWc219Email(Config());
        var withPolicy = new ServiceCollection();
        withPolicy.AddLogging();
        withPolicy.AddScoped<IPublicationApprovalReader>(_ => new EmailRig().ItemApprovals);
        withPolicy.AddSingleton<IPolicyCheckService>(new FakePolicyService { Enabled = false });
        withPolicy.AddWc219Email(Config());

        await using var one = bare.BuildServiceProvider().CreateAsyncScope();
        await using var two = withPolicy.BuildServiceProvider().CreateAsyncScope();
        var other = PublicationKit.Request();

        (
            await one
                .ServiceProvider.GetRequiredService<ICostReservationPort>()
                .CheckAsync(other, default)
        )
            .Passed.Should()
            .BeTrue();
        // Another family with no port before it and no policy service is refused, as the publish pipeline refuses it.
        (
            await one
                .ServiceProvider.GetRequiredService<IPublicationPolicyPort>()
                .CheckAsync(other, default)
        )
            .Code.Should()
            .Be(PublicationCodes.PolicyBlocked);
        (
            await two
                .ServiceProvider.GetRequiredService<IPublicationPolicyPort>()
                .CheckAsync(other, default)
        )
            .Passed.Should()
            .BeTrue();
    }

    [Fact]
    public async Task APortRegisteredByTypeInstanceOrFactoryIsKeptForOtherFamilies()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var byType = new ServiceCollection();
        byType.AddLogging();
        byType.AddSingleton<ICostReservationPort, CountingCost>();
        byType.AddScoped<IPublicationApprovalReader>(_ => new EmailRig().ItemApprovals);
        byType.AddWc219Email(Config());
        var byInstance = new ServiceCollection();
        byInstance.AddLogging();
        byInstance.AddSingleton<ICostReservationPort>(new CountingCost());
        byInstance.AddScoped<IPublicationApprovalReader>(_ => new EmailRig().ItemApprovals);
        byInstance.AddWc219Email(Config());

        foreach (var services in new[] { byType, byInstance })
        {
            await using var scope = services.BuildServiceProvider().CreateAsyncScope();
            (
                await scope
                    .ServiceProvider.GetRequiredService<ICostReservationPort>()
                    .CheckAsync(PublicationKit.Request(), default)
            )
                .Code.Should()
                .Be("previous_cost_port");
        }
    }

    [Fact]
    public async Task TheRealOwnerActsAndTheApprovedOffersAreReadWhenThePlatformHasThem()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var services = Base();
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
        var decisions = new RealWorkDecisionService(
            ledger,
            artifacts,
            Mock.Of<IRelationshipConstitutionalGateway>(),
            TimeProvider.System
        );
        services.AddSingleton(artifacts);
        services.AddSingleton(decisions);
        services.AddSingleton<IApprovedArtifactLinks>(new FixedLinks(null));
        services.AddSingleton<IApprovedOfferStore>(new InMemoryApprovedOfferStore());
        services.AddWc219Email(Config());
        using var provider = services.BuildServiceProvider();
        await using var scope = provider.CreateAsyncScope();

        scope
            .ServiceProvider.GetRequiredService<IEmailApprovalReader>()
            .Should()
            .BeOfType<RealWorkEmailApprovalReader>();
        scope
            .ServiceProvider.GetRequiredService<IEmailOfferTerms>()
            .Should()
            .BeOfType<ApprovedOfferEmailTerms>();
    }

    private sealed class FixedLinks(ApprovedArtifactLink? link) : IApprovedArtifactLinks
    {
        public Task<ApprovedArtifactLink?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            CancellationToken ct
        ) => Task.FromResult(link);
    }

    [Fact]
    public async Task BothOwnerActsAreReadFromTheDecisionRecordWithTheSenderAndDaysConfirmed()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var clock = new EmailClock(EmailKit.Now);
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, clock);
        var gateway = new Mock<IRelationshipConstitutionalGateway>();
        gateway
            .Setup(item =>
                item.AuthorizeAndRecordAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<Guid>(),
                    It.IsAny<object>(),
                    It.IsAny<int>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(() => Guid.NewGuid());
        var decisions = new RealWorkDecisionService(ledger, artifacts, gateway.Object, clock);
        var proposed = artifacts.Propose(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            new ArtifactProposal(
                "MESSAGE_OUTBOUND",
                JsonSerializer.SerializeToElement(new { subject = "Winter offer" }),
                "An email to your regulars."
            )
        );
        var link = new ApprovedArtifactLink(
            proposed.ArtifactId,
            proposed.Digest,
            "MESSAGE_OUTBOUND"
        );
        var reader = new RealWorkEmailApprovalReader(new FixedLinks(link), decisions);
        var request = EmailKit.Request(digest: proposed.Digest);
        var actor = Guid.NewGuid();

        (await reader.ReadAsync(request, default)).Should().BeNull();
        await decisions.ApproveAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            actor,
            "professional",
            proposed.ArtifactId,
            proposed.Digest,
            Guid.NewGuid(),
            1,
            default
        );
        (await reader.ReadAsync(request, default)).Should().BeNull();
        clock.Value = EmailKit.Now.AddMinutes(20);
        var day = DateOnly.FromDateTime(EmailKit.Now.UtcDateTime);
        await decisions.ConfirmScopeAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            actor,
            "professional",
            proposed.ArtifactId,
            proposed.Digest,
            Guid.NewGuid(),
            1,
            new ScopeBinding("EMAIL", EmailKit.SenderRef, day, day.AddDays(1)),
            default
        );

        var approval = await reader.ReadAsync(request, default);

        approval.Should().NotBeNull();
        approval!.ApprovedAt.Should().Be(EmailKit.Now);
        approval.ScopeConfirmedAt.Should().Be(EmailKit.Now.AddMinutes(20));
        approval.SenderIdentityRef.Should().Be(EmailKit.SenderRef);
        approval.WindowStart.Should().Be(day);
        approval.WindowEnd.Should().Be(day.AddDays(1));
        // Another digest, or no link at all, is no approval.
        (await reader.ReadAsync(EmailKit.Request(digest: new string('9', 64)), default))
            .Should()
            .BeNull();
        (
            await new RealWorkEmailApprovalReader(new FixedLinks(null), decisions).ReadAsync(
                request,
                default
            )
        )
            .Should()
            .BeNull();
    }

    [Fact]
    public async Task AnOfferIsCurrentOnlyWhileItIsTheLatestApprovedVersionOfItsItem()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var store = new InMemoryApprovedOfferStore();
        var item = Guid.NewGuid();
        var first = Guid.NewGuid();
        var second = Guid.NewGuid();
        ApprovedOffer Offer(Guid offer, int version) =>
            new(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                offer,
                item,
                version,
                new string('a', 64),
                JsonSerializer.SerializeToElement(new { price = 1 }),
                Guid.NewGuid(),
                Guid.NewGuid(),
                EmailKit.Now
            );
        await store.RecordAsync(Offer(first, 1), default);
        var terms = new ApprovedOfferEmailTerms(store);

        (
            await terms.IsCurrentAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                first.ToString(),
                default
            )
        )
            .Should()
            .BeTrue();
        await store.RecordAsync(Offer(second, 2), default);
        (
            await terms.IsCurrentAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                first.ToString(),
                default
            )
        )
            .Should()
            .BeFalse();
        (
            await terms.IsCurrentAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                second.ToString(),
                default
            )
        )
            .Should()
            .BeTrue();
        (
            await terms.IsCurrentAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                Guid.NewGuid().ToString(),
                default
            )
        )
            .Should()
            .BeFalse();
        (
            await terms.IsCurrentAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                "not-a-guid",
                default
            )
        )
            .Should()
            .BeFalse();
    }

    [Fact]
    public async Task ThePolicyPortFailsClosedWithoutAPolicyServiceAnApprovalOrARecipient()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        var child = rig.Request with
        {
            Rendering = EmailRendering.WithRecipient(
                rig.Request.Rendering,
                EmailKit.Recipient("c1").Reference
            ),
        };
        EmailPolicyPort Port(IPolicyCheckService? service, FakeApprovals? approvals = null) =>
            new(
                new FakePolicy([]),
                rig.Consent,
                rig.Threads,
                approvals ?? rig.ItemApprovals,
                new EmailRecheckNotes(),
                rig.Clock,
                service
            );

        (await Port(null).CheckAsync(child, default))
            .Code.Should()
            .Be(PublicationCodes.PolicyBlocked);
        var unapproved = new FakeApprovals
        {
            Facts = new PublicationApprovalFacts(false, 0, null, null),
        };
        (await Port(rig.PolicyService, unapproved).CheckAsync(child, default))
            .Code.Should()
            .Be(PublicationCodes.NotApproved);
        (await Port(rig.PolicyService).CheckAsync(rig.Request, default))
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
        (await Port(rig.PolicyService).CheckAsync(child, default)).Passed.Should().BeTrue();
    }

    [Fact]
    public async Task TheSweepWorkerSettlesATimedOutSendOnItsIntervalAndSurvivesAFailedSweep()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.Timeout;
        await rig.SendAsync(["c1"]);
        rig.Client.Lookup = EmailLookupState.Accepted;
        rig.Client.LookupRef = "msg-late";
        var options = rig.Options with { SweepInterval = TimeSpan.FromMilliseconds(20) };

        var services = new ServiceCollection();
        services.AddLogging();
        services.AddScoped(_ => new EmailReconciler(rig.Store, rig.Client, options, rig.Clock));
        using var provider = services.BuildServiceProvider();
        using var worker = new EmailSweepWorker(
            provider.GetRequiredService<IServiceScopeFactory>(),
            options
        );
        await worker.StartAsync(default);
        PublicationIntent? intent = null;
        for (
            var attempt = 0;
            attempt < 100 && intent?.State != PublicationStates.Published;
            attempt++
        )
        {
            await Task.Delay(50);
            intent = await rig.IntentOfAsync("c1");
        }
        await worker.StopAsync(default);

        intent!.State.Should().Be(PublicationStates.Published);

        // A sweep that throws is logged and the worker keeps its interval; an executor that is off never starts one.
        var failing = new ServiceCollection();
        failing.AddLogging();
        failing.AddScoped<EmailReconciler>(_ => throw new InvalidOperationException("store down"));
        using var failingProvider = failing.BuildServiceProvider();
        using var survivor = new EmailSweepWorker(
            failingProvider.GetRequiredService<IServiceScopeFactory>(),
            options
        );
        await survivor.StartAsync(default);
        await Task.Delay(120);
        await survivor.StopAsync(default);
        using var off = new EmailSweepWorker(
            failingProvider.GetRequiredService<IServiceScopeFactory>(),
            options with
            {
                Enabled = false,
            }
        );
        await off.StartAsync(default);
        await off.ExecuteTask!;
        await off.StopAsync(default);
    }
}
