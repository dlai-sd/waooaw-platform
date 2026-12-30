// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R041, WC219-R046, WC219-R049, WC219-R050
// Constitutional basis: C-023, C-041, C-059, C-062, C-063, ADR-068, ADR-069

using System.Reflection;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Messaging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Messaging;

public sealed class MessagingSafetyTests
{
    private static readonly Regex SecretLike = new(
        "token|secret|password|key|vault|credential|webhook",
        RegexOptions.IgnoreCase
    );

    private static string Step(string target, string content) =>
        $"{Guid.NewGuid():N}|{MsgKit.InstagramAccount}|{target}|{content}|";

    private static async Task<PublicationIntent> SeedAsync(
        MsgRig rig,
        MsgKit.Case item,
        string state,
        string? step
    )
    {
        var (intent, _) = await rig.Intents.BeginAsync(
            item.Request.TenantId,
            item.Request.RelationshipId,
            SandboxFamilies.Messaging,
            item.Request.Operation,
            item.Request.IdempotencyKey,
            item.Request.CanonicalRequestDigest,
            default
        );
        var saved = intent with
        {
            State = state,
            StepRef = step,
            UpdatedAt = rig.Clock.GetUtcNow(),
        };
        await rig.Intents.SaveAsync(saved, default);
        return saved;
    }

    [Fact]
    public async Task ATimeoutEntersReconcilingTheProviderIsReadFirstAndNothingIsResent()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Meta.TimeoutAfterSending = true;

        var timedOut = await rig.RunAsync(item);
        rig.Meta.TimeoutAfterSending = false;
        var waiting = await rig.RunAsync(item);
        await rig.Reconciler.SweepAsync(default);
        var settled = await rig.RunAsync(item);

        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(PublicationCodes.OutcomeUnknown, timedOut.Code);
        Assert.Equal(PublicationStates.Reconciling, waiting.Receipt.State);
        Assert.Equal(1, rig.Sends);
        Assert.True(rig.Meta.Finds >= 1);
        var intent = (await rig.IntentAsync(item.Request))!;
        Assert.Equal(PublicationStates.Published, intent.State);
        Assert.Equal("m_1", intent.PublicationRef);
        Assert.Equal(PublicationStates.Published, settled.Receipt.State);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task ATemplateThatTimedOutKeepsItsUnitHeldUntilTheProviderShowsTheSend()
    {
        var rig = new MsgRig();
        var item = MsgKit.TemplateSend();
        rig.WhatsApp.TimeoutAfterSending = true;

        var timedOut = await rig.RunAsync(item);

        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal("HELD", rig.Reservations.State[item.Request.IdempotencyKey]);

        await rig.Reconciler.SweepAsync(default);

        Assert.Equal("SETTLED", rig.Reservations.State[item.Request.IdempotencyKey]);
        Assert.Equal(1, rig.WhatsApp.Calls);
        Assert.Equal(1, rig.WhatsApp.Finds);
    }

    [Fact]
    public async Task AProviderThatCannotBeReadKeepsTheIntentWaitingAndSendsNothing()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        rig.Meta.TimeoutAfterSending = true;
        await rig.RunAsync(item);
        rig.Meta.ThrowOnFind = true;

        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PublicationStates.Reconciling, (await rig.IntentAsync(item.Request))!.State);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AnUnknownOutcomeBlocksAReplacementForTheSameTargetAndTheSameRequest()
    {
        var rig = new MsgRig();
        var item = MsgKit.CommentReply();
        rig.Meta.TimeoutAfterSending = true;
        rig.Meta.HideReplies = true;
        await rig.RunAsync(item);

        await rig.Reconciler.SweepAsync(default);
        var beforeGiveUp = (await rig.IntentAsync(item.Request))!.State;
        rig.Clock.Advance(TimeSpan.FromHours(25));
        await rig.Reconciler.SweepAsync(default);
        var after = (await rig.IntentAsync(item.Request))!;
        rig.Meta.TimeoutAfterSending = false;
        var same = await rig.RunAsync(item);
        var replacement = await rig.RunAsync(
            MsgKit.CommentReply("A replacement answer.", digest: new string('2', 64))
        );

        Assert.Equal(PublicationStates.Reconciling, beforeGiveUp);
        Assert.Equal(PublicationStates.OutcomeUnknown, after.State);
        Assert.Equal(PublicationStates.OutcomeUnknown, same.Receipt.State);
        Assert.Equal(PublicationCodes.OutcomeUnknown, replacement.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AReplyTheProviderLaterShowsSettlesTheClaimSoNoSecondReplyFollows()
    {
        var rig = new MsgRig();
        var item = MsgKit.CommentReply();
        rig.Meta.TimeoutAfterSending = true;
        await rig.RunAsync(item);
        rig.Meta.TimeoutAfterSending = false;

        await rig.Reconciler.SweepAsync(default);
        var second = await rig.RunAsync(
            MsgKit.CommentReply("Another answer.", digest: new string('2', 64))
        );

        Assert.Equal(MessagingCodes.CommentAlreadyReplied, second.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task ARequestThatWasOnTheWireWhenTheHostStoppedIsNeverSentAgain()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        await SeedAsync(
            rig,
            item,
            PublicationStates.Dispatching,
            Step(MsgKit.Thread, MsgKit.TextDigest(MsgKit.Text))
        );

        var result = await rig.RunAsync(item);

        Assert.Equal(PublicationStates.Reconciling, result.Receipt.State);
        Assert.Equal(0, rig.Sends);
        Assert.Equal(PublicationStates.Reconciling, (await rig.IntentAsync(item.Request))!.State);
    }

    [Fact]
    public async Task AnAbandonedRequestIsTakenOverOnlyAfterItsInFlightWindow()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        await SeedAsync(rig, item, PublicationStates.Requested, null);

        var young = await rig.RunAsync(item);
        rig.Clock.Advance(TimeSpan.FromMinutes(6));
        var old = await rig.RunAsync(item);

        Assert.Equal(MessagingCodes.RequestInFlight, young.Code);
        Assert.True(old.Succeeded, old.Code);
        Assert.Equal(1, rig.Sends);
    }

    [Fact]
    public async Task AReconcilingIntentWithNoStepIsCalledUnknownAtTheGiveUpTimeAndIsNeverSent()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        await SeedAsync(rig, item, PublicationStates.Reconciling, null);
        var garbled = MsgKit.DirectReply(digest: new string('2', 64));
        await SeedAsync(rig, garbled, PublicationStates.Reconciling, "not-a-step");

        await rig.Reconciler.SweepAsync(default);
        var young = (await rig.IntentAsync(item.Request))!.State;
        rig.Clock.Advance(TimeSpan.FromHours(25));
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PublicationStates.Reconciling, young);
        Assert.Equal(
            PublicationStates.OutcomeUnknown,
            (await rig.IntentAsync(item.Request))!.State
        );
        Assert.Equal(
            PublicationStates.OutcomeUnknown,
            (await rig.IntentAsync(garbled.Request))!.State
        );
        Assert.Equal(0, rig.Sends + rig.Meta.Finds);
    }

    [Fact]
    public async Task AnIntentOfAnotherFamilyOrOperationIsLeftAloneAndAnOffExecutorDoesNotSweep()
    {
        var rig = new MsgRig();
        var (other, _) = await rig.Intents.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.Messaging,
            "made.up",
            "other-key",
            "d",
            default
        );
        await rig.Intents.SaveAsync(other with { State = PublicationStates.Reconciling }, default);
        var off = new MsgRig(
            new MessagingOptions(
                false,
                "development",
                TimeSpan.FromMinutes(1),
                TimeSpan.FromHours(24),
                TimeSpan.Zero,
                TimeSpan.FromMinutes(5)
            )
        );
        var item = MsgKit.DirectReply();
        await SeedAsync(off, item, PublicationStates.Reconciling, Step(MsgKit.Thread, "x"));

        await rig.Reconciler.SweepAsync(default);
        await off.Reconciler.SweepAsync(default);

        Assert.Equal(0, rig.Meta.Finds);
        Assert.Equal(0, off.Meta.Finds);
    }

    [Fact]
    public async Task ASenderConnectionWhoseNumberIsOneOfOurEnvironmentNumbersIsRefused()
    {
        var rig = new MsgRig();
        rig.Readiness.SenderNumber = MsgKit.EnvironmentNumber;
        var bySender = await rig.RunAsync(MsgKit.Session());
        rig.Readiness.SenderNumber = MsgKit.Number;
        var byTarget = await rig.RunAsync(
            MsgKit.Build(
                ExecutorOperations.WhatsAppTemplateSend,
                MessagingChannels.WhatsApp,
                MsgKit.EnvironmentNumber,
                MsgKit.Contact,
                null,
                null,
                null,
                enquiry: "enquiry-1",
                template: MsgKit.Booking(),
                digest: new string('2', 64)
            )
        );

        Assert.Equal(MessagingCodes.OwnNumberNotAllowed, bySender.Code);
        Assert.Equal(MessagingCodes.OwnNumberNotAllowed, byTarget.Code);
        Assert.Equal(0, rig.Sends);
    }

    [Fact]
    public async Task ANumberThatCannotBeClassifiedOrAConnectionThatIsNotTheBusinessesOwnIsRefused()
    {
        var unknown = new MsgRig();
        unknown.Numbers.Unknown = true;
        var notOwned = new MsgRig();
        notOwned.Readiness.BusinessOwned = false;
        var states = new Dictionary<string, string>
        {
            [MessagingConnectionStates.NeedsRepair] = PublicationCodes.NeedsRepair,
            [MessagingConnectionStates.ScopeMissing] = PublicationCodes.ScopeMissing,
            [MessagingConnectionStates.NeedsConnection] = PublicationCodes.NeedsConnection,
        };

        Assert.Equal(
            PublicationCodes.NotConfigured,
            (await unknown.RunAsync(MsgKit.Session())).Code
        );
        Assert.Equal(
            PublicationCodes.AccountUnsupported,
            (await notOwned.RunAsync(MsgKit.Session())).Code
        );
        foreach (var (state, code) in states)
        {
            var rig = new MsgRig();
            rig.Readiness.State = state;
            Assert.Equal(code, (await rig.RunAsync(MsgKit.DirectReply())).Code);
        }
        var broken = new MsgRig();
        broken.Readiness.Throws = true;
        Assert.Equal(
            PublicationCodes.NeedsConnection,
            (await broken.RunAsync(MsgKit.DirectReply())).Code
        );
    }

    [Fact]
    public async Task TheDirectoryThatReadsTheOwnerChannelBindingAnswersOnlyWithIdentifiersAndFailsToUnknown()
    {
        var binding = new Mock<IWhatsAppWebhookCredentials>();
        binding
            .Setup(credentials => credentials.ReadSenderBindingAsync(default))
            .ReturnsAsync(
                new WhatsAppProviderBinding
                {
                    Environment = "demo",
                    BindingVersion = "1",
                    AppId = "app",
                    WabaId = "waba-1",
                    PhoneNumberId = MsgKit.EnvironmentNumber,
                    RecipientPhoneNumber = "000",
                    RecipientBindingDigest = "digest",
                    ApiVersion = "v1",
                    AuthorityReference = "authority",
                    ValidFrom = MsgKit.Now,
                    ExpiresAt = MsgKit.Now.AddDays(1),
                }
            );
        var directory = new SenderBindingEnvironmentNumbers(binding.Object);
        var broken = new Mock<IWhatsAppWebhookCredentials>();
        broken
            .Setup(credentials => credentials.ReadSenderBindingAsync(default))
            .ThrowsAsync(new InvalidOperationException("vault unreachable"));

        Assert.True(await directory.IsEnvironmentNumberAsync(MsgKit.EnvironmentNumber, default));
        Assert.True(await directory.IsEnvironmentNumberAsync("waba-1", default));
        Assert.False(await directory.IsEnvironmentNumberAsync(MsgKit.Number, default));
        Assert.Null(
            await new SenderBindingEnvironmentNumbers(broken.Object).IsEnvironmentNumberAsync(
                MsgKit.Number,
                default
            )
        );
        Assert.Null(
            await new UnconfiguredEnvironmentNumberDirectory().IsEnvironmentNumberAsync(
                MsgKit.Number,
                default
            )
        );
    }

    [Fact]
    public void TheExecutorAndItsPreflightNeverTouchTheOwnerChannelSender()
    {
        var types = new[] { typeof(MessagingExecutor), typeof(MessagingFamilyPreflight) }
            .SelectMany(type => type.GetConstructors())
            .SelectMany(constructor => constructor.GetParameters())
            .Select(parameter => parameter.ParameterType.Name)
            .ToArray();

        Assert.DoesNotContain(types, name => name.Contains("Outbox", StringComparison.Ordinal));
        Assert.DoesNotContain(
            types,
            name => name.Contains("ProviderAdapter", StringComparison.Ordinal)
        );
        Assert.DoesNotContain(
            types,
            name => name.Contains("Credentials", StringComparison.Ordinal)
        );
        Assert.DoesNotContain(
            types,
            name => name.Contains("CapabilityGate", StringComparison.Ordinal)
        );
    }

    [Fact]
    public async Task AThreadOnAnotherFamilyIsNotTouchedByTheMessagingChecks()
    {
        var log = new List<string>();
        var rig = new MsgRig();
        var policy = new MessagingPolicyPort(new FakePolicy(log), rig.Gate, null, rig.Approvals);
        var cost = new MessagingCostReservationPort(
            new FakeCost(log),
            rig.Reservations,
            rig.Catalog,
            rig.Templates
        );
        var other = MsgKit.Session().Request with { Family = SandboxFamilies.Ads };

        Assert.True((await policy.CheckAsync(other, default)).Passed);
        Assert.True((await cost.CheckAsync(other, default)).Passed);
        Assert.Equal(["policy", "cost"], log);
        Assert.Empty(rig.Reservations.Units);
    }

    [Fact]
    // covers CSA-A02-03
    public async Task AKillSwitchAnEmergencyStopOrAnUnreadableSwitchStopsDispatch()
    {
        var held = new MsgRig();
        held.Stop.State = new PublicationStopState(true, false, false);
        var emergency = new MsgRig();
        emergency.Stop.State = new PublicationStopState(false, false, true);
        var unknown = new MsgRig();
        unknown.Stop.State = new PublicationStopState(false, true, false);
        var broken = new MsgRig();
        broken.Stop.Throws = true;

        Assert.Equal(PublicationCodes.KillSwitch, (await held.RunAsync(MsgKit.DirectReply())).Code);
        Assert.Equal(
            PublicationCodes.Stopped,
            (await emergency.RunAsync(MsgKit.DirectReply())).Code
        );
        Assert.Equal(
            PublicationCodes.KillSwitchUnknown,
            (await unknown.RunAsync(MsgKit.DirectReply())).Code
        );
        Assert.Equal(
            PublicationCodes.KillSwitchUnknown,
            (await broken.RunAsync(MsgKit.DirectReply())).Code
        );
        Assert.Equal(0, held.Sends + emergency.Sends + unknown.Sends + broken.Sends);
    }

    [Fact]
    public async Task TheSandboxGuardRunsAtCheckFiveBeforeAnyClientCallAndOnlyAllowListedTargetsAreUsed()
    {
        var allowed = new MsgRig();
        var sent = await allowed.RunAsync(MsgKit.DirectReply());
        var refused = new MsgRig(allowed: ["another-account"]);
        var blocked = await refused.RunAsync(MsgKit.DirectReply());
        var empty = new MsgRig(allowed: []);
        var none = await empty.RunAsync(MsgKit.Session());

        Assert.True(sent.Succeeded, sent.Code);
        Assert.True(
            allowed.Log.IndexOf("sandbox") < allowed.Log.FindIndex(e => e.StartsWith("client."))
        );
        Assert.Equal(PublicationCodes.SandboxOnly, blocked.Code);
        Assert.Contains("sandbox", refused.Log);
        Assert.Equal(PublicationCodes.SandboxOnly, none.Code);
        Assert.Equal(0, refused.Sends + empty.Sends);
    }

    [Fact]
    public async Task AGuardThatCannotAnswerRefusesAndTheSettingsDecideWhichAccountsAndNumbersAreAllowed()
    {
        var broken = new Mock<ISandboxGuard>();
        broken
            .Setup(guard =>
                guard.CheckAsync(
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ThrowsAsync(new InvalidOperationException("allow-list unreadable"));
        var rig = new MsgRig();
        var preflight = new MessagingFamilyPreflight(
            broken.Object,
            rig.Readiness,
            rig.Numbers,
            rig.MsgApprovals,
            rig.Meta,
            rig.WhatsApp,
            rig.Options
        );
        var item = MsgKit.DirectReply();
        rig.Use(item);
        var configured = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["Sandbox:AllowMessaging"] = $"{MsgKit.InstagramAccount}, {MsgKit.Number}",
                }
            )
            .Build();
        var guard = new SandboxGuard(
            new FakeMetaSandbox(),
            new ConfigurationSandboxAllowLists(configured),
            new ClosedSandboxLift()
        );
        var absent = new SandboxGuard(
            new FakeMetaSandbox(),
            new ConfigurationSandboxAllowLists(new ConfigurationBuilder().Build()),
            new ClosedSandboxLift()
        );

        var refusal = await preflight.CheckTargetAsync(item.Request, default);

        Assert.Equal(PublicationCodes.SandboxOnly, refusal.Code);
        Assert.True(
            (
                await guard.CheckAsync(
                    SandboxFamilies.Messaging,
                    SandboxTargetKinds.Account,
                    MsgKit.InstagramAccount,
                    default
                )
            ).Allowed
        );
        Assert.True(
            (
                await guard.CheckAsync(
                    SandboxFamilies.Messaging,
                    SandboxTargetKinds.Number,
                    MsgKit.Number,
                    default
                )
            ).Allowed
        );
        Assert.False(
            (
                await guard.CheckAsync(
                    SandboxFamilies.Messaging,
                    SandboxTargetKinds.Number,
                    MsgKit.EnvironmentNumber,
                    default
                )
            ).Allowed
        );
        Assert.False(
            (
                await absent.CheckAsync(
                    SandboxFamilies.Messaging,
                    SandboxTargetKinds.Account,
                    MsgKit.InstagramAccount,
                    default
                )
            ).Allowed
        );
    }

    [Fact]
    public void NoMemberOfAnyMessagingInterfaceReturnsAKeyATokenAVaultPathOrAWebhookSecret()
    {
        var interfaces = typeof(IMessagingConnection)
            .Assembly.GetTypes()
            .Where(type =>
                type.IsInterface
                && type.IsPublic
                && type.Namespace == "Waooaw.BusinessPlatform.Services.Messaging"
            )
            .ToArray();

        var offences = new List<string>();
        foreach (var contract in interfaces)
        foreach (var method in contract.GetMethods())
        {
            if (SecretLike.IsMatch(method.Name))
                offences.Add($"{contract.Name}.{method.Name}");
            foreach (var returned in Unwrap(method.ReturnType))
            {
                if (returned.IsPrimitive || returned.Namespace == "System")
                    continue;
                offences.AddRange(
                    returned
                        .GetProperties()
                        .Where(property => SecretLike.IsMatch(property.Name))
                        .Select(property => $"{contract.Name}.{method.Name} -> {property.Name}")
                );
            }
        }

        Assert.Contains(typeof(IMetaMessagingClient), interfaces);
        Assert.Contains(typeof(IWhatsAppBusinessClient), interfaces);
        Assert.Contains(typeof(IMessagingConnection), interfaces);
        Assert.Empty(offences);
    }

    private static IEnumerable<Type> Unwrap(Type type)
    {
        if (!type.IsGenericType)
        {
            yield return type;
            yield break;
        }
        foreach (var argument in type.GetGenericArguments())
        foreach (var inner in Unwrap(argument))
            yield return inner;
    }

    [Fact]
    public void NoSourceFileOfTheMessagingExecutorHoldsATokenAKeyOrAPassword()
    {
        var folder = Path.GetDirectoryName(
            RepositoryPaths.Resolve("src/business-platform/Services/Messaging/MessagingExecutor.cs")
        )!;
        var patterns = new[]
        {
            new Regex(
                "(api[_-]?key|secret|password|bearer|access_token|authorization)\\s*[:=]\\s*\"[^\"]{4,}\"",
                RegexOptions.IgnoreCase
            ),
            new Regex("-----BEGIN"),
            new Regex("EAA[A-Za-z0-9]{20,}"),
            new Regex("AKIA[0-9A-Z]{16}"),
            new Regex("https?://[^\"\\s]*[?&](token|key|secret)=", RegexOptions.IgnoreCase),
        };

        var files = Directory.GetFiles(folder, "*.cs");
        var hits = files
            .SelectMany(file =>
                patterns
                    .Where(pattern => pattern.IsMatch(File.ReadAllText(file)))
                    .Select(pattern => $"{Path.GetFileName(file)}: {pattern}")
            )
            .ToArray();

        Assert.True(files.Length >= 8);
        Assert.Empty(hits);
    }

    [Fact]
    public async Task EveryLogLineTheExecutorWritesNamesOnlyCodesAndStatesNeverTextOrTargets()
    {
        var logger = new CapturingLogger<MessagingExecutor>();
        var rig = new MsgRig();
        var executor = new MessagingExecutor(
            rig.Chain,
            rig.Intents,
            rig.Meta,
            rig.WhatsApp,
            rig.Gate,
            rig.Templates,
            rig.Reservations,
            rig.Canceller,
            rig.Options,
            rig.Clock,
            logger
        );
        var item = MsgKit.DirectReply("A very private sentence.");
        rig.Use(item);
        rig.Meta.TimeoutAfterSending = true;

        await executor.ExecuteAsync(item.Request, default);

        Assert.NotEmpty(logger.Lines);
        Assert.All(
            logger.Lines,
            line =>
            {
                Assert.DoesNotContain("private sentence", line, StringComparison.Ordinal);
                Assert.DoesNotContain(MsgKit.Thread, line, StringComparison.Ordinal);
                Assert.DoesNotContain(MsgKit.Contact, line, StringComparison.Ordinal);
            }
        );
    }

    private sealed class CapturingLogger<T> : ILogger<T>
    {
        public List<string> Lines { get; } = [];

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) => Lines.Add(formatter(state, exception));
    }

    [Theory]
    [InlineData(null, false)]
    [InlineData("", false)]
    [InlineData("false", false)]
    [InlineData("yes", false)]
    [InlineData("TRUE", true)]
    public async Task TheMessagingExecutorIsOffUnlessTheFlagIsExactlyTrueAndAnOffExecutorSendsNothing(
        string? value,
        bool enabled
    )
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { [MessagingOptions.EnabledKey] = value }
            )
            .Build();
        var options = MessagingOptions.From(configuration, null);
        var rig = new MsgRig(options);

        var result = await rig.RunAsync(MsgKit.DirectReply());

        Assert.Equal(enabled, options.Enabled);
        Assert.Equal(enabled, result.Succeeded);
        if (!enabled)
        {
            Assert.Equal(PublicationCodes.NotConfigured, result.Code);
            Assert.Equal(0, rig.Sends);
            Assert.DoesNotContain(
                rig.Log,
                entry => entry.StartsWith("client.", StringComparison.Ordinal)
            );
        }
        Assert.Equal(TimeSpan.FromSeconds(60), options.SweepInterval);
        Assert.Equal(string.Empty, options.Environment);
    }

    [Fact]
    public async Task AFamilyPartThatIsOffRefusesTheConnectionCheckAndAnUnlistedOperation()
    {
        var rig = new MsgRig();
        var item = MsgKit.DirectReply();
        var off = new MessagingFamilyPreflight(
            new Mock<ISandboxGuard>().Object,
            rig.Readiness,
            rig.Numbers,
            rig.MsgApprovals,
            rig.Meta,
            rig.WhatsApp,
            rig.Options with
            {
                Enabled = false,
            }
        );
        var on = new MessagingFamilyPreflight(
            new Mock<ISandboxGuard>().Object,
            rig.Readiness,
            rig.Numbers,
            rig.MsgApprovals,
            rig.Meta,
            rig.WhatsApp,
            rig.Options
        );

        Assert.Equal(
            PublicationCodes.NotConfigured,
            (await off.CheckConnectionAsync(item.Request, default)).Code
        );
        Assert.Equal(
            PublicationCodes.NotConfigured,
            (
                await on.CheckConnectionAsync(item.Request with { Operation = "made.up" }, default)
            ).Code
        );
        Assert.Equal(
            PublicationCodes.ScopeTargetChanged,
            (await on.CheckTargetAsync(item.Request with { Operation = "made.up" }, default)).Code
        );
        Assert.Equal(
            PublicationCodes.ScopeTargetChanged,
            (
                await on.CheckTargetAsync(
                    item.Request with
                    {
                        TargetKind = SandboxTargetKinds.Number,
                    },
                    default
                )
            ).Code
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            (await on.CheckConnectionAsync(item.Request with { Rendering = default }, default)).Code
        );
        Assert.Equal(
            PublicationCodes.InvalidRequest,
            (await on.CheckTargetAsync(item.Request with { Rendering = default }, default)).Code
        );
        Assert.Equal(SandboxFamilies.Messaging, on.Family);
    }

    [Fact]
    public async Task WithNothingConnectedBothClientsAreModeNoneAndEveryCallFailsClosed()
    {
        var meta = new UnconfiguredMetaMessagingClient();
        var whatsApp = new UnconfiguredWhatsAppBusinessClient();
        var clearance = new ExecutorClearance(PublicationKit.Decision, "x");
        var send = new MessagingSendCall(Guid.Empty, Guid.Empty, "a", "t", "text", "i");
        var template = new WhatsAppTemplateCall(
            Guid.Empty,
            Guid.Empty,
            "n",
            "c",
            "t",
            "en",
            new Dictionary<string, string>(),
            TemplateCategories.Utility,
            "i"
        );
        var find = new MessagingFindCall(Guid.Empty, Guid.Empty, "a", "t", "x");

        Assert.Equal("NONE", meta.Mode);
        Assert.Equal("NONE", whatsApp.Mode);
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            meta.ReplyToCommentAsync(clearance, send, default)
        );
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            meta.SendPrivateReplyAsync(clearance, send, default)
        );
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            meta.ReplyToMessageAsync(clearance, send, default)
        );
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            meta.FindOurReplyAsync(clearance, find, default)
        );
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            whatsApp.SendSessionReplyAsync(clearance, send, default)
        );
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            whatsApp.SendTemplateAsync(clearance, template, default)
        );
        await Assert.ThrowsAsync<MessagingNotConfiguredException>(() =>
            whatsApp.FindOurReplyAsync(clearance, find, default)
        );
        Assert.Null(
            await new UnconfiguredMessagingApprovalReader().ReadAsync(
                Guid.Empty,
                Guid.Empty,
                Guid.Empty,
                1,
                default
            )
        );
        Assert.Null(
            await new UnavailableMessagingTargetReader().ReadAsync(
                Guid.Empty,
                Guid.Empty,
                "c",
                "o",
                "t",
                default
            )
        );
        Assert.Null(
            await new UnconfiguredMessagingTemplateRegistry().FindAsync(
                Guid.Empty,
                Guid.Empty,
                "n",
                "en",
                default
            )
        );
        Assert.Null(
            await new UnavailableMessagingRuleSetSource().ReadAsync(Guid.Empty, Guid.Empty, default)
        );
        Assert.Equal(
            MessagingConnectionStates.NeedsConnection,
            (
                await new UnconfiguredMessagingConnectionReadiness().GetFactsAsync(
                    Guid.Empty,
                    Guid.Empty,
                    "c",
                    "a",
                    "o",
                    default
                )
            ).State
        );
        Assert.False(
            (
                await new UnconfiguredMessagingUnitReservations().ReserveAsync(
                    new MessagingReservationRequest(Guid.Empty, Guid.Empty, "r", "u"),
                    default
                )
            ).Reserved
        );
        await new UnconfiguredMessagingUnitReservations().SettleAsync(
            Guid.Empty,
            Guid.Empty,
            "r",
            default
        );
        await new UnconfiguredMessagingUnitReservations().ReleaseAsync(
            Guid.Empty,
            Guid.Empty,
            "r",
            default
        );
        Assert.False(
            await new UnregisteredMessagingThreadCatalogUnits().IsRegisteredAsync("u", default)
        );
        Assert.Equal(
            0,
            await new NoQueuedMessages().CancelMarketingAsync(Guid.Empty, Guid.Empty, "c", default)
        );
    }

    [Fact]
    public async Task TheRuleSetSourceOfThePolicyGroupReturnsThePublishedSetAndNullWhenNoneIsUsable()
    {
        var store = new InMemoryRuleSetStore();
        var repository = new RuleSetRepository(
            store,
            new PolicyOptions(true, "platform.policy", TimeSpan.Zero),
            TimeProvider.System
        );
        var source = new PolicyMessagingRuleSetSource(repository);

        Assert.Null(
            await source.ReadAsync(PublicationKit.Tenant, PublicationKit.Relationship, default)
        );

        store.Seed(
            new StoredRuleSet(
                Guid.NewGuid(),
                "platform.policy",
                "1",
                RuleSetStatuses.Published,
                CounselStatuses.NotReviewed,
                System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                    MsgKit.RuleSetBody()
                ),
                "founder",
                MsgKit.Now,
                "digest",
                MsgKit.Now
            )
        );
        var published = await source.ReadAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            default
        );

        Assert.NotNull(published);
        Assert.False(published.Reviewed);

        store.Seed(
            new StoredRuleSet(
                Guid.NewGuid(),
                "platform.policy",
                "2",
                RuleSetStatuses.Published,
                null,
                System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>("{}"),
                "founder",
                MsgKit.Now.AddDays(1),
                "digest",
                MsgKit.Now
            )
        );
        Assert.Null(
            await source.ReadAsync(PublicationKit.Tenant, PublicationKit.Relationship, default)
        );
    }

    [Fact]
    public async Task TheRegistrationDecoratesChecksTwoAndThreeOnceAndLeavesEveryOtherFamilyToItsOwnPort()
    {
        var log = new List<string>();
        var services = BaseServices(log, new Dictionary<string, string?>());

        services.AddWc219Messaging(new ConfigurationBuilder().Build());
        services.AddWc219Messaging(new ConfigurationBuilder().Build());
        await using var provider = services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true }
        );
        await using var scope = provider.CreateAsyncScope();
        var policy = scope.ServiceProvider.GetRequiredService<IPublicationPolicyPort>();
        var cost = scope.ServiceProvider.GetRequiredService<ICostReservationPort>();
        var other = MsgKit.Session().Request with { Family = SandboxFamilies.Ads };
        var session = MsgKit.Session().Request;

        Assert.Single(services, d => d.ServiceType == typeof(IPublicationPolicyPort));
        Assert.Single(services, d => d.ServiceType == typeof(ICostReservationPort));
        Assert.IsType<MessagingPolicyPort>(policy);
        Assert.IsType<MessagingCostReservationPort>(cost);
        Assert.True((await policy.CheckAsync(other, default)).Passed);
        Assert.True((await cost.CheckAsync(other, default)).Passed);
        Assert.Equal(["policy", "cost"], log);
        Assert.Equal(
            MessagingCodes.TargetUnavailable,
            (await policy.CheckAsync(session, default)).Code
        );
        Assert.Equal(MessagingCodes.PriceUnknown, (await cost.CheckAsync(session, default)).Code);
        Assert.Equal("NONE", provider.GetRequiredService<IMetaMessagingClient>().Mode);
        Assert.Equal("NONE", provider.GetRequiredService<IWhatsAppBusinessClient>().Mode);
        Assert.False(provider.GetRequiredService<MessagingOptions>().Enabled);
        Assert.Contains(
            scope.ServiceProvider.GetServices<IFamilyPreflight>(),
            family => family is MessagingFamilyPreflight
        );
        Assert.IsType<MessagingExecutor>(
            scope.ServiceProvider.GetRequiredService<IMessagingConnection>()
        );
        Assert.IsType<UnconfiguredEnvironmentNumberDirectory>(
            provider.GetRequiredService<IEnvironmentNumberDirectory>()
        );
        Assert.IsType<UnavailableMessagingRuleSetSource>(
            provider.GetRequiredService<IMessagingRuleSetSource>()
        );
        var refused = await scope
            .ServiceProvider.GetRequiredService<IMessagingConnection>()
            .SendWhatsAppSessionReplyAsync(session, default);
        Assert.Equal(PublicationCodes.NotConfigured, refused.Code);
        Assert.NotNull(scope.ServiceProvider.GetRequiredService<MessagingReconciler>());
    }

    [Fact]
    public async Task TheRegistrationUsesTheOwnerChannelBindingAndThePolicyRuleSetsWhenTheyAreRegistered()
    {
        var log = new List<string>();
        var services = BaseServices(log, new Dictionary<string, string?>());
        services.AddSingleton(new Mock<IWhatsAppWebhookCredentials>().Object);
        services.AddSingleton(
            new RuleSetRepository(
                new InMemoryRuleSetStore(),
                new PolicyOptions(true, "platform.policy", TimeSpan.Zero),
                TimeProvider.System
            )
        );

        services.AddWc219Messaging(new ConfigurationBuilder().Build());
        await using var provider = services.BuildServiceProvider();

        Assert.IsType<SenderBindingEnvironmentNumbers>(
            provider.GetRequiredService<IEnvironmentNumberDirectory>()
        );
        Assert.IsType<PolicyMessagingRuleSetSource>(
            provider.GetRequiredService<IMessagingRuleSetSource>()
        );
    }

    [Fact]
    public async Task TheSweepWorkerDoesNothingWhileOffAndRunsAPassWhileOn()
    {
        var log = new List<string>();
        var offCounting = new CountingIntents(new InMemoryPublicationIntentStore());
        var off = BaseServices(log, new Dictionary<string, string?>(), offCounting);
        off.AddWc219Messaging(new ConfigurationBuilder().Build());
        await using var offProvider = off.BuildServiceProvider();
        var offWorker = offProvider
            .GetServices<IHostedService>()
            .OfType<MessagingSweepWorker>()
            .Single();
        await offWorker.StartAsync(default);
        await Task.Delay(100);
        await offWorker.StopAsync(default);

        var counting = new CountingIntents(new InMemoryPublicationIntentStore());
        var on = BaseServices(log, new Dictionary<string, string?>(), counting);
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { [MessagingOptions.EnabledKey] = "true" }
            )
            .Build();
        on.AddWc219Messaging(configuration);
        await using var onProvider = on.BuildServiceProvider();
        var worker = onProvider
            .GetServices<IHostedService>()
            .OfType<MessagingSweepWorker>()
            .Single();

        await worker.StartAsync(default);
        for (var wait = 0; wait < 100 && counting.Lists == 0; wait++)
            await Task.Delay(50);
        await worker.StopAsync(default);

        Assert.Equal(0, offCounting.Lists);
        Assert.True(counting.Lists >= 1);
    }

    private static ServiceCollection BaseServices(
        List<string> log,
        Dictionary<string, string?> settings,
        IPublicationIntentStore? intents = null
    )
    {
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<IConfiguration>(
            new ConfigurationBuilder().AddInMemoryCollection(settings).Build()
        );
        services.AddSingleton<IPublicationIntentStore>(
            intents ?? new InMemoryPublicationIntentStore()
        );
        services.AddScoped<IExecutorPreflight, PassAllPreflight>();
        services.AddScoped<IPublicationApprovalReader, FakeApprovals>();
        services.AddScoped<IPublicationPolicyPort>(_ => new FakePolicy(log));
        services.AddScoped<ICostReservationPort>(_ => new FakeCost(log));
        services.AddSingleton(new Mock<ISandboxGuard>().Object);
        return services;
    }

    private sealed class CountingIntents(IPublicationIntentStore inner) : IPublicationIntentStore
    {
        public int Lists { get; private set; }

        public Task<(PublicationIntent Intent, bool Created)> BeginAsync(
            Guid tenantId,
            Guid relationshipId,
            string family,
            string operation,
            string idempotencyKey,
            string requestDigest,
            CancellationToken ct
        ) =>
            inner.BeginAsync(
                tenantId,
                relationshipId,
                family,
                operation,
                idempotencyKey,
                requestDigest,
                ct
            );

        public Task SaveAsync(PublicationIntent intent, CancellationToken ct) =>
            inner.SaveAsync(intent, ct);

        public Task<PublicationIntent?> FindAsync(
            Guid tenantId,
            string idempotencyKey,
            CancellationToken ct
        ) => inner.FindAsync(tenantId, idempotencyKey, ct);

        public Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
            string family,
            CancellationToken ct
        )
        {
            Lists++;
            return inner.ListReconcilingAsync(family, ct);
        }
    }
}
