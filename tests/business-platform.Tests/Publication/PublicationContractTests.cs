// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R013, WC217-R023, WC217-R024, WC217-R025, WC217-R026
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Reflection;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class PublicationContractTests
{
    private static readonly Regex SecretLike = new(
        "token|secret|password|key|vault|credential|webhook",
        RegexOptions.IgnoreCase
    );

    // An idempotency key is a request id, not a credential.
    private static readonly HashSet<string> NotACredential = ["IdempotencyKey"];

    private static readonly string[] FamilyNamespaces =
    [
        "Waooaw.BusinessPlatform.Services.Publication",
        "Waooaw.BusinessPlatform.Services.Google",
        "Waooaw.BusinessPlatform.Services.Booking",
        "Waooaw.BusinessPlatform.Services.Ads",
    ];

    // The Google custody component's own ports (its record store and its OAuth exchange) are the one place a secret is read; they are
    // not connection or family interfaces. The Google family interface is checked by GoogleConnectionTests.
    private static readonly HashSet<string> CustodyInternalPorts =
    [
        "IGoogleConnectionStore",
        "IGoogleOAuthClient",
    ];

    private static Type[] ConnectionAndFamilyInterfaces() =>
        [
            .. typeof(IMetaPublishConnection)
                .Assembly.GetTypes()
                .Where(type =>
                    type.IsInterface
                    && type.IsPublic
                    && FamilyNamespaces.Contains(type.Namespace)
                    && !CustodyInternalPorts.Contains(type.Name)
                ),
            typeof(ICustomerConnectionInterface),
        ];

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

    private static IEnumerable<string> Offences(Type contract)
    {
        foreach (var method in contract.GetMethods(BindingFlags.Public | BindingFlags.Instance))
        {
            if (SecretLike.IsMatch(method.Name))
                yield return $"{contract.Name}.{method.Name}";
            foreach (var returned in Unwrap(method.ReturnType))
            {
                if (
                    returned.IsPrimitive
                    || returned == typeof(string)
                    || returned.Namespace == "System"
                )
                    continue;
                foreach (
                    var property in returned.GetProperties(
                        BindingFlags.Public | BindingFlags.Instance
                    )
                )
                    if (
                        SecretLike.IsMatch(property.Name) && !NotACredential.Contains(property.Name)
                    )
                        yield return $"{contract.Name}.{method.Name} -> {returned.Name}.{property.Name}";
            }
        }
    }

    [Fact]
    public void NoConnectionOrFamilyInterfaceHasAMemberThatReturnsAKeyATokenAVaultPathOrAWebhookSecret()
    {
        var contracts = ConnectionAndFamilyInterfaces();

        var offences = contracts.SelectMany(Offences).ToArray();

        Assert.Contains(typeof(IMetaPublishConnection), contracts);
        Assert.Contains(typeof(IFamilyPreflight), contracts);
        Assert.Empty(offences);
    }

    [Fact]
    public void TheMetaCustodyComponentExposesNothingBeyondItsFamilyInterface()
    {
        var custody = typeof(ProviderCustodyMetaPublishConnection);
        var interfaceMethods = typeof(IMetaPublishConnection)
            .GetMethods()
            .Select(method => method.Name)
            .ToHashSet();

        var extra = custody
            .GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
            .Select(method => method.Name)
            .Where(name => !interfaceMethods.Contains(name))
            .ToArray();

        Assert.Empty(extra);
        Assert.Empty(Offences(custody));
    }

    [Fact]
    public void EveryProviderFacingMemberOfTheMetaFamilyTakesTheEngineClearanceFirstAndOnlyTheLocalReadinessReadDoesNot()
    {
        var methods = typeof(IMetaPublishConnection).GetMethods();

        var withoutClearance = methods
            .Where(method => method.GetParameters()[0].ParameterType != typeof(ExecutorClearance))
            .Select(method => method.Name)
            .ToArray();

        Assert.Equal([nameof(IMetaPublishConnection.GetReadinessAsync)], withoutClearance);
        Assert.Equal(5, methods.Length);
    }

    [Fact]
    public async Task AProviderCallWithoutAnEngineReferenceIsRefusedBeforeCustodyOrTheProviderIsTouched()
    {
        var custody = new ProviderCustodyMetaPublishConnection(
            new FakeConnections(),
            null!,
            Mock.Of<ISecretVault>(),
            new SocialPlatformRegistry([]),
            new FixedClock(PublicationKit.Now)
        );
        var tenant = PublicationKit.Tenant;
        var connection = PublicationKit.Connection;
        Func<ExecutorClearance, Task>[] calls =
        [
            clearance =>
                custody.CreateContainerAsync(
                    clearance,
                    tenant,
                    connection,
                    new MetaContainerSpec("IMAGE", "https://media.test/d/a", "Hello", false),
                    default
                ),
            clearance =>
                custody.GetContainerStatusAsync(clearance, tenant, connection, "9001", default),
            clearance =>
                custody.PublishContainerAsync(clearance, tenant, connection, "9001", default),
            clearance => custody.ReadMediaAsync(clearance, tenant, connection, "7001", default),
        ];
        ExecutorClearance[] noReference =
        [
            null!,
            new(Guid.Empty, ExecutorOperations.InstagramPostContent),
            new(PublicationKit.Decision, "made.up"),
        ];

        foreach (var call in calls)
        foreach (var clearance in noReference)
        {
            var refused = await Assert.ThrowsAsync<MetaPublishException>(() => call(clearance));

            Assert.Equal(MetaPublishFailure.NotAuthorized, refused.Failure);
        }
    }

    [Fact]
    public void OnlyTheAdsPauseOperationAndTheTwoAdsPauseMembersNameAPauseAndTheExceptionPathIsNotAnOperation()
    {
        // WC-218 (WC218-R041, WC218-R055): meta.ads.boost.pause is admitted under the ordinary rule (a decision of the engine). The named
        // exception of ADR-069 decision 6 is not an operation and no clearance can be made without a decision: it is a separate path of the
        // advertising executor, absent while AdsExecutor:SafeDirectionPause is off, and its own tests prove no other operation uses it.
        var operations = typeof(ExecutorOperations)
            .GetFields()
            .Where(field => field.IsLiteral)
            .Select(field => (string)field.GetRawConstantValue()!);
        var members = ConnectionAndFamilyInterfaces()
            .SelectMany(contract =>
                contract.GetMethods().Select(method => $"{contract.Name}.{method.Name}")
            );

        Assert.Equal(
            [ExecutorOperations.AdsBoostPause],
            operations.Where(operation =>
                operation.Contains("pause", StringComparison.OrdinalIgnoreCase)
            )
        );
        Assert.Equal(
            ["IAdsConnection.PauseBoostAsync", "IMetaAdsClient.PauseBoostAsync"],
            members.Where(name => name.Contains("Pause", StringComparison.Ordinal)).Order()
        );
        Assert.Empty(
            typeof(ExecutorClearance).GetFields(BindingFlags.Public | BindingFlags.Static)
        );
        Assert.Equal(
            [typeof(Guid), typeof(string)],
            typeof(ExecutorClearance)
                .GetConstructors()[0]
                .GetParameters()
                .Select(parameter => parameter.ParameterType)
        );
    }

    [Fact]
    public void EveryAdmittedOperationMapsToExactlyOneClosedEffectClass()
    {
        var operations = typeof(ExecutorOperations)
            .GetFields()
            .Where(field => field.IsLiteral)
            .Select(field => (string)field.GetRawConstantValue()!)
            .ToHashSet();
        var classes = typeof(EffectClasses)
            .GetFields()
            .Where(field => field.IsLiteral)
            .Select(field => (string)field.GetRawConstantValue()!)
            .ToHashSet();

        Assert.Equal(operations, ExecutorOperations.EffectClassOf.Keys.ToHashSet());
        Assert.All(
            ExecutorOperations.EffectClassOf.Values,
            effect => Assert.Contains(effect, classes)
        );
        // WC-219 (WC219-R037): the seven messaging operations join the thirteen of WC-217 and WC-218. The count leaves out email.send,
        // which the email executor of the same contract adds in its own edit.
        Assert.Equal(20, operations.Count(operation => operation != "email.send"));
        foreach (
            var reply in new[]
            {
                ExecutorOperations.InstagramCommentReply,
                ExecutorOperations.FacebookCommentReply,
            }
        )
            Assert.Equal(EffectClasses.PublicReply, ExecutorOperations.EffectClassOf[reply]);
        foreach (
            var message in new[]
            {
                ExecutorOperations.MetaPrivateReplySend,
                ExecutorOperations.InstagramDmReply,
                ExecutorOperations.FacebookMessengerReply,
                ExecutorOperations.WhatsAppSessionReply,
                ExecutorOperations.WhatsAppTemplateSend,
            }
        )
            Assert.Equal(EffectClasses.DirectMessage, ExecutorOperations.EffectClassOf[message]);
        foreach (
            var spending in new[]
            {
                ExecutorOperations.AdsBoostCreate,
                ExecutorOperations.AdsBoostActivate,
                ExecutorOperations.AdsBoostPause,
                ExecutorOperations.AdsBudgetUpdate,
            }
        )
            Assert.Equal(EffectClasses.Spend, ExecutorOperations.EffectClassOf[spending]);
        Assert.Equal(
            EffectClasses.PublicPost,
            ExecutorOperations.EffectClassOf[ExecutorOperations.InstagramPostContent]
        );
        Assert.Equal(
            EffectClasses.PublicPost,
            ExecutorOperations.EffectClassOf[ExecutorOperations.FacebookPostText]
        );
        Assert.Equal(
            EffectClasses.PublicPost,
            ExecutorOperations.EffectClassOf[ExecutorOperations.GbpPostCreate]
        );
        Assert.Equal(
            EffectClasses.PublicRecordEdit,
            ExecutorOperations.EffectClassOf[ExecutorOperations.GbpProfileUpdate]
        );
        Assert.Equal(
            EffectClasses.PublicReply,
            ExecutorOperations.EffectClassOf[ExecutorOperations.GbpReviewReply]
        );
        Assert.Equal(
            EffectClasses.Reservation,
            ExecutorOperations.EffectClassOf[ExecutorOperations.BookingHold]
        );
        Assert.Equal(
            EffectClasses.Reservation,
            ExecutorOperations.EffectClassOf[ExecutorOperations.BookingConfirm]
        );
        Assert.Equal(
            EffectClasses.Reservation,
            ExecutorOperations.EffectClassOf[ExecutorOperations.BookingCancel]
        );
        Assert.Equal(
            EffectClasses.MoneyRequest,
            ExecutorOperations.EffectClassOf[ExecutorOperations.PaymentLinkCreate]
        );
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("instagram.delete_content")]
    [InlineData("email.broadcast")] // WC-219 (WC219-R023) admits email.send; a name beside it stays unlisted
    [InlineData("meta.ads.boost.delete")]
    [InlineData("Instagram.Post_Content")]
    [InlineData("instagram.post_content ")]
    public void AMissingOrUnlistedOperationIsNotAdmitted(string? operation)
    {
        Assert.False(ExecutorOperations.IsAdmitted(operation));
    }

    [Fact]
    public void TheGuardKnowsExactlyTheSixFamiliesOfTheContract()
    {
        var families = typeof(SandboxFamilies)
            .GetFields()
            .Where(field => field.IsLiteral)
            .Select(field => (string)field.GetRawConstantValue()!)
            .Order()
            .ToArray();

        Assert.Equal(families, SandboxGuard.Families.Order().ToArray());
        Assert.Equal(6, families.Length);
    }

    [Fact]
    public void EveryPublicationBehaviourIsOffByDefaultAndTheRegistrationCarriesTheSevenChecksTheFamilyAndTheWorker()
    {
        var configuration = new ConfigurationBuilder().Build();
        var services = new ServiceCollection();

        services.AddWc217Publication(configuration);

        Assert.False(PublicationOptions.From(configuration).Enabled);
        Assert.Null(MediaDeliveryOptions.From(configuration).BaseUri);
        Assert.Equal(
            7,
            services.Count(descriptor => descriptor.ServiceType == typeof(IPreflightCheck))
        );
        Assert.Contains(
            services,
            descriptor =>
                descriptor.ServiceType == typeof(IFamilyPreflight)
                && descriptor.ImplementationType == typeof(MetaPublishFamilyPreflight)
        );
        Assert.Contains(
            services,
            descriptor =>
                descriptor.ServiceType == typeof(IHostedService)
                && descriptor.ImplementationType == typeof(ReconciliationWorker)
        );
        foreach (
            var service in new[]
            {
                typeof(ISandboxGuard),
                typeof(IExecutorPreflight),
                typeof(IClearingPreflight),
                typeof(IPublicationService),
                typeof(IPublicationIntentStore),
            }
        )
            Assert.Contains(services, descriptor => descriptor.ServiceType == service);
    }

    [Fact]
    public void TheLiftOfTheSandboxIsNeverEnabledByDefaultBecauseItsPrerequisitesAreClosed()
    {
        var services = new ServiceCollection();

        services.AddWc217Publication(new ConfigurationBuilder().Build());

        var lift = Assert.Single(
            services,
            descriptor => descriptor.ServiceType == typeof(ISandboxLiftPrerequisites)
        );
        Assert.Equal(typeof(ClosedSandboxLift), lift.ImplementationType);
    }
}
