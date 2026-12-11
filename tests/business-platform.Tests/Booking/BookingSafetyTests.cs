// Implements: architecture/reference/components/dma-executors-pack.md §6.11 GX-BKP-R008, GX-BKP-R009 (WC217-R053, WC217-R054)
// Constitutional basis: C-023, C-041, C-059, C-063, C-088

using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

public sealed class BookingSafetyTests
{
    private const string Namespace = "Waooaw.BusinessPlatform.Services.Booking";

    private static readonly Regex SecretNames = new(
        "key|secret|token|credential|password|vault|signing",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant
    );

    [Fact]
    public void R053_NoMemberOfTheBookingTypesReturnsAKeyASecretATokenOrAWebhookSecret()
    {
        var types = typeof(BookingExecutor)
            .Assembly.GetTypes()
            .Where(type => type.Namespace == Namespace && type.IsPublic)
            .Append(typeof(PaymentWebhookController))
            .ToArray();
        Assert.True(types.Length > 20);

        foreach (var type in types)
        {
            var members = type.GetMembers(
                    BindingFlags.Public
                        | BindingFlags.Instance
                        | BindingFlags.Static
                        | BindingFlags.DeclaredOnly
                )
                .Where(member => member is MethodInfo { IsSpecialName: false } or PropertyInfo);
            Assert.DoesNotContain(members, member => SecretNames.IsMatch(member.Name));
        }

        foreach (
            var port in types.Where(type =>
                type.IsInterface
                || type.Name.EndsWith("Request", StringComparison.Ordinal)
                || type.Name.EndsWith("Result", StringComparison.Ordinal)
            )
        )
            Assert.DoesNotContain(
                port.GetProperties(),
                property => SecretNames.IsMatch(property.Name)
            );
    }

    [Fact]
    public async Task R053_NoSecretReachesAReceiptALogAnEventAnAlertANoticeOrTheIntentStore()
    {
        const string signing = "sentinel-signing-material-217";
        var configured = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [ConfiguredPaymentWebhookVerifier.SigningSetting] = signing,
                }
            )
            .Build();
        var rig = new BookingRig();
        var receiverLog = new CollectingLogger<PaymentWebhookReceiver>();
        var receiver = new PaymentWebhookReceiver(
            new ConfiguredPaymentWebhookVerifier(configured),
            new NeutralPaymentEventParser(),
            rig.Holds,
            rig.Intents,
            rig.Settlement,
            rig.Options,
            rig.Clock,
            receiverLog
        );
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var link = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(held.BookingRef!.Value),
            default
        );
        var body = BookingRig.Event("evt-1", NeutralPaymentEventParser.Paid, "pay_1", 1);
        var signature = Convert.ToHexStringLower(
            HMACSHA256.HashData(Encoding.UTF8.GetBytes(signing), body)
        );
        var forged = await receiver.ReceiveAsync(body, "forged", default);
        var applied = await receiver.ReceiveAsync(body, signature, default);

        var everything = JsonSerializer.Serialize(
            new
            {
                held,
                link,
                forged,
                applied,
                intents = rig.Intents.All,
                alerts = rig.Alerts.Sent,
                notices = rig.Outbound.Queued,
                requests = rig.Payments.Requests,
                executorLog = rig.ExecutorLog.Messages,
                receiverLog = receiverLog.Messages,
                hold = await rig.Holds.GetAsync(
                    BookingRig.Tenant,
                    BookingRig.Relationship,
                    held.BookingRef!.Value,
                    default
                ),
            }
        );
        Assert.Equal(WebhookStatuses.Applied, applied.Status);
        Assert.DoesNotContain(signing, everything);
        Assert.DoesNotContain(signature, everything);
        Assert.DoesNotMatch("rzp_(live|test)_|whsec_|BEGIN [A-Z ]*PRIVATE KEY", everything);
    }

    [Fact]
    public void R053_TheBookingSourceAndMigrationHoldNoSecretPattern()
    {
        var root = RepositoryPaths.Root();
        var files = Directory
            .GetFiles(Path.Combine(root, "src/business-platform/Services/Booking"), "*.cs")
            .Append(
                Path.Combine(root, "src/business-platform/Controllers/PaymentWebhookController.cs")
            )
            .Append(
                RepositoryPaths.Resolve(
                    "infrastructure/postgres/init/99zzzzzzzz-wc217-03-booking-holds.sql"
                )
            )
            .ToArray();
        Assert.True(files.Length >= 12);
        var pattern = new Regex(
            "rzp_(live|test)_[A-Za-z0-9]{6,}|whsec_|sk_live_|BEGIN [A-Z ]*PRIVATE KEY|(secret|apikey|password)\\s*[:=]\\s*\"[^\"]{8,}\"",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant
        );

        foreach (var file in files)
            Assert.False(pattern.IsMatch(File.ReadAllText(file)), file);
    }

    [Theory]
    [InlineData("production", "LIVE", "LIVE", null)]
    [InlineData("demo", "TEST", "TEST", null)]
    [InlineData("uat", "TEST", "TEST", null)]
    [InlineData("demo", "LIVE", "LIVE", BookingCodes.GatewayModeEnvironmentMismatch)]
    [InlineData("uat", "LIVE", "LIVE", BookingCodes.GatewayModeEnvironmentMismatch)]
    [InlineData("production", "TEST", "TEST", BookingCodes.GatewayModeEnvironmentMismatch)]
    [InlineData("demo", "", "NONE", BookingCodes.GatewayModeUnknown)]
    [InlineData("production", "SANDBOX", "TEST", BookingCodes.GatewayModeUnknown)]
    [InlineData("demo", "TEST", "LIVE", BookingCodes.GatewayProviderModeMismatch)]
    [InlineData("production", "LIVE", "TEST", BookingCodes.GatewayProviderModeMismatch)]
    [InlineData("demo", "TEST", "NONE", BookingCodes.GatewayProviderModeMismatch)]
    public void R054_AGatewayModeThatDoesNotMatchTheEnvironmentIsAMismatch(
        string environment,
        string configured,
        string provider,
        string? expected
    )
    {
        Assert.Equal(expected, PaymentGatewayModeCheck.Evaluate(environment, configured, provider));
        if (expected is null)
            PaymentGatewayModeCheck.Require(environment, configured, provider);
        else
            Assert.Equal(
                expected,
                Assert
                    .Throws<PaymentGatewayModeException>(() =>
                        PaymentGatewayModeCheck.Require(environment, configured, provider)
                    )
                    .Code
            );
    }

    [Fact]
    public async Task R054_ForAMismatchStartUpStopsOnlyWhileTheExecutorIsOn()
    {
        var live = new FakePayments([]) { Mode = "LIVE" };
        var on = new BookingStartupCheck(
            new BookingOptions(true, "demo", "LIVE", TimeSpan.FromSeconds(60)),
            live
        );
        var off = new BookingStartupCheck(
            new BookingOptions(false, "demo", "LIVE", TimeSpan.FromSeconds(60)),
            live
        );
        var nothingConnected = new BookingStartupCheck(
            new BookingOptions(true, "demo", "TEST", TimeSpan.FromSeconds(60)),
            new UnconfiguredPaymentProviderClient()
        );
        var agreeing = new BookingStartupCheck(
            new BookingOptions(true, "demo", "TEST", TimeSpan.FromSeconds(60)),
            new FakePayments([]) { Mode = "TEST" }
        );

        var stopped = await Assert.ThrowsAsync<PaymentGatewayModeException>(() =>
            on.StartAsync(default)
        );
        var unconnected = await Assert.ThrowsAsync<PaymentGatewayModeException>(() =>
            nothingConnected.StartAsync(default)
        );
        await off.StartAsync(default);
        await agreeing.StartAsync(default);

        Assert.Equal(BookingCodes.GatewayModeEnvironmentMismatch, stopped.Code);
        Assert.Equal(BookingCodes.GatewayProviderModeMismatch, unconnected.Code);
    }

    [Fact]
    public async Task R054_TheExecutorRefusesToRunWhileTheModeDisagreesOrTheSwitchIsOff()
    {
        var mismatched = new BookingRig(environment: "demo", mode: "LIVE");
        var off = new BookingRig(enabled: false);

        var refused = await mismatched.Executor.HoldBookingAsync(mismatched.HoldRequest(), default);
        var disabled = await off.Executor.HoldBookingAsync(off.HoldRequest(), default);
        await mismatched.Reconciler.SweepAsync(default);

        Assert.Equal(BookingCodes.PaymentAccountNotReady, refused.Code);
        Assert.Equal(PublicationCodes.NotConfigured, disabled.Code);
        Assert.Equal(0, mismatched.Chain.Runs);
        Assert.Equal(0, mismatched.Payments.ProviderCalls);
        Assert.Equal(0, off.Payments.ProviderCalls);
        Assert.Equal(
            BookingCodes.PaymentAccountNotReady,
            (await mismatched.Family.CheckConnectionAsync(mismatched.HoldRequest(), default)).Code
        );
    }

    [Fact]
    public async Task R054_TheSettingsDefaultToOffAndAnUnconnectedProviderCannotRunWhenSwitchedOn()
    {
        var empty = new ConfigurationBuilder().Build();
        var off = BookingOptions.From(empty, "Production");
        var on = BookingOptions.From(
            new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        [BookingOptions.EnabledKey] = "true",
                        [BookingOptions.GatewayModeKey] = "live",
                    }
                )
                .Build(),
            "Production"
        );
        Assert.False(off.Enabled);
        Assert.Equal("production", off.Environment);
        Assert.Equal(string.Empty, off.GatewayMode);
        Assert.True(on.Enabled);
        Assert.Equal("LIVE", on.GatewayMode);

        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<ISandboxGuard>(new FakeGuard([]));
        services.AddSingleton<IPublicationIntentStore>(new FakeIntents());
        services.AddSingleton<IExecutorPreflight>(
            new FakeChain(
                new PaymentFamilyPreflight(
                    new FakeGuard([]),
                    new FakeReadiness(),
                    new FakePayments([]),
                    new InMemoryBookingHoldStore(),
                    off
                ),
                new FakeIntents(),
                []
            )
        );
        services.AddWc217Booking(empty);
        using var provider = services.BuildServiceProvider();

        var client = provider.GetRequiredService<IPaymentProviderClient>();
        var hosted = provider.GetServices<IHostedService>().OfType<BookingStartupCheck>().Single();
        await hosted.StartAsync(default);
        Assert.Equal("NONE", client.Mode);
        Assert.IsType<PaymentFamilyPreflight>(
            Assert.Single(provider.GetServices<IFamilyPreflight>())
        );
        Assert.NotNull(provider.GetRequiredService<IBookingPaymentConnection>());
        Assert.NotNull(provider.GetRequiredService<PaymentWebhookReceiver>());
        await Assert.ThrowsAsync<PaymentGatewayModeException>(() =>
            new BookingStartupCheck(on, client).StartAsync(default)
        );
    }
}
