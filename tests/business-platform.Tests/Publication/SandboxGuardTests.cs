// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R011, WC217-R019, WC217-R024
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class SandboxGuardTests
{
    private sealed class Lift(params string[] families) : ISandboxLiftPrerequisites
    {
        public Task<bool> AllMetAsync(string family, CancellationToken ct) =>
            Task.FromResult(families.Contains(family));
    }

    private sealed class Lists(Dictionary<string, string[]?> values) : ISandboxAllowLists
    {
        public IReadOnlyList<string>? For(string family) => values.GetValueOrDefault(family);
    }

    private static SandboxGuard Guard(
        FakeMetaSandbox? meta = null,
        ISandboxAllowLists? lists = null,
        ISandboxLiftPrerequisites? lift = null
    ) =>
        new(
            meta ?? new FakeMetaSandbox(),
            lists ?? new NoAllowLists(),
            lift ?? new ClosedSandboxLift()
        );

    private static readonly (string Family, string Kind)[] Targets =
    [
        (SandboxFamilies.MetaPublish, SandboxTargetKinds.Account),
        (SandboxFamilies.GoogleProfile, SandboxTargetKinds.GbpLocation),
        (SandboxFamilies.Payment, SandboxTargetKinds.PayeeAccount),
        (SandboxFamilies.Messaging, SandboxTargetKinds.Account),
        (SandboxFamilies.Email, "RECIPIENT_DOMAIN"),
        (SandboxFamilies.Ads, "AD_ACCOUNT"),
    ];

    public static IEnumerable<object[]> EveryFamily() =>
        Targets.Select(target => new object[] { target.Family, target.Kind });

    [Fact]
    public async Task MetaPublishIsTodaysPublishSandboxOnlyAndSandboxAccountIdsUnchanged()
    {
        var settings = new FakeMetaSandbox { SandboxOnly = true, AccountIds = ["page-1"] };
        var guard = Guard(settings);

        var inList = await guard.CheckAsync(
            SandboxFamilies.MetaPublish,
            SandboxTargetKinds.Account,
            "page-1",
            default
        );
        var outside = await guard.CheckAsync(
            SandboxFamilies.MetaPublish,
            SandboxTargetKinds.Account,
            "page-2",
            default
        );

        Assert.True(inList.Allowed);
        Assert.False(outside.Allowed);
        Assert.Equal(PublicationCodes.SandboxOnly, outside.Code);
    }

    [Fact]
    public async Task TheMetaAliasReadsTheFoundersAgentOperationSettingsThemselves()
    {
        var store = new InMemoryAgentOperationStore();
        var guard = new SandboxGuard(
            new AgentOperationMetaSandboxSettings(store),
            new NoAllowLists(),
            new ClosedSandboxLift()
        );

        var byDefault = await guard.CheckAsync(
            SandboxFamilies.MetaPublish,
            SandboxTargetKinds.Account,
            "page-1",
            default
        );
        await store.SaveSettingsAsync(
            AgentOperationSettings.Default with
            {
                SandboxAccountIds = ["page-1"],
            },
            "founder",
            default
        );
        var listed = await guard.CheckAsync(
            SandboxFamilies.MetaPublish,
            SandboxTargetKinds.Account,
            "page-1",
            default
        );

        Assert.False(byDefault.Allowed);
        Assert.True(listed.Allowed);
    }

    [Theory]
    [MemberData(nameof(EveryFamily))]
    public async Task EveryFamilyRefusesByDefaultWhenTheSettingIsAbsent(string family, string kind)
    {
        var verdict = await Guard().CheckAsync(family, kind, "any-target", default);

        Assert.False(verdict.Allowed);
        Assert.Equal(PublicationCodes.SandboxOnly, verdict.Code);
    }

    [Theory]
    [MemberData(nameof(EveryFamily))]
    public async Task EveryFamilyRefusesWhenItsSettingCannotBeRead(string family, string kind)
    {
        var guard = Guard(
            new FakeMetaSandbox { Throws = true },
            new Lists(Targets.ToDictionary(target => target.Family, _ => (string[]?)null))
        );

        var verdict = await guard.CheckAsync(family, kind, "any-target", default);

        Assert.False(verdict.Allowed);
        Assert.Equal(PublicationCodes.SandboxOnly, verdict.Code);
    }

    [Fact]
    public async Task AnUnknownFamilyOrTargetKindOrAnEmptyTargetIsRefused()
    {
        var guard = Guard(new FakeMetaSandbox { AccountIds = ["page-1"] });

        Assert.False(
            (
                await guard.CheckAsync("MADE_UP", SandboxTargetKinds.Account, "page-1", default)
            ).Allowed
        );
        Assert.False(
            (
                await guard.CheckAsync(
                    SandboxFamilies.MetaPublish,
                    SandboxTargetKinds.GbpLocation,
                    "page-1",
                    default
                )
            ).Allowed
        );
        Assert.False(
            (
                await guard.CheckAsync(
                    SandboxFamilies.MetaPublish,
                    SandboxTargetKinds.Account,
                    " ",
                    default
                )
            ).Allowed
        );
    }

    [Fact]
    public async Task ALiftOrAnAllowListOfOneFamilyNeverLiftsAnother()
    {
        var lists = new Lists(
            new Dictionary<string, string[]?>
            {
                [SandboxFamilies.GoogleProfile] = ["loc-1"],
                [SandboxFamilies.Payment] = [],
            }
        );
        var guard = Guard(new FakeMetaSandbox { SandboxOnly = true, AccountIds = [] }, lists);

        var google = await guard.CheckAsync(
            SandboxFamilies.GoogleProfile,
            SandboxTargetKinds.GbpLocation,
            "loc-1",
            default
        );
        var payment = await guard.CheckAsync(
            SandboxFamilies.Payment,
            SandboxTargetKinds.PayeeAccount,
            "loc-1",
            default
        );
        var meta = await guard.CheckAsync(
            SandboxFamilies.MetaPublish,
            SandboxTargetKinds.Account,
            "loc-1",
            default
        );

        Assert.True(google.Allowed);
        Assert.False(payment.Allowed);
        Assert.False(meta.Allowed);
    }

    [Fact]
    public void TheAllowListsOfTheOtherFamiliesAreReadFromTheirOwnConfigurationKeys()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["Sandbox:AllowGoogleProfile"] = "loc-1, loc-2",
                    ["Sandbox:AllowPayment:0"] = "payee-1",
                }
            )
            .Build();
        var lists = new ConfigurationSandboxAllowLists(configuration);

        Assert.Equal(
            "Sandbox:AllowGoogleProfile",
            ConfigurationSandboxAllowLists.KeyFor(SandboxFamilies.GoogleProfile)
        );
        Assert.Equal(
            "Sandbox:AllowPayment",
            ConfigurationSandboxAllowLists.KeyFor(SandboxFamilies.Payment)
        );
        Assert.Equal(["loc-1", "loc-2"], lists.For(SandboxFamilies.GoogleProfile));
        Assert.Equal(["payee-1"], lists.For(SandboxFamilies.Payment));
        Assert.Empty(lists.For(SandboxFamilies.Email)!);
    }

    [Fact]
    public async Task ThePublishingLiftIsNotHonouredUntilCe2TheCustodyDecisionAndAPilotOwnerAreAllMet()
    {
        var lifted = new FakeMetaSandbox { SandboxOnly = false, AccountIds = [] };

        var closed = await Guard(lifted)
            .CheckAsync(
                SandboxFamilies.MetaPublish,
                SandboxTargetKinds.Account,
                "any-page",
                default
            );
        var otherFamilyOnly = await Guard(lifted, null, new Lift(SandboxFamilies.GoogleProfile))
            .CheckAsync(
                SandboxFamilies.MetaPublish,
                SandboxTargetKinds.Account,
                "any-page",
                default
            );
        var met = await Guard(lifted, null, new Lift(SandboxFamilies.MetaPublish))
            .CheckAsync(
                SandboxFamilies.MetaPublish,
                SandboxTargetKinds.Account,
                "any-page",
                default
            );

        Assert.False(closed.Allowed);
        Assert.False(otherFamilyOnly.Allowed);
        Assert.True(met.Allowed);
    }

    [Fact]
    public async Task TheSettingsLiftNeedsTheEnginePassedTheFabricatedEvidenceCanaryBeforeItIsSaved()
    {
        var harness = new Harness();

        var refused = await Assert.ThrowsAsync<AgentOperationException>(() =>
            harness.Service.SaveSettingsAsync(
                "founder",
                AgentOperationSettings.Default with
                {
                    PublishSandboxOnly = false,
                },
                default
            )
        );

        Assert.Equal(PublishGuardCodes.EvidenceVerificationRequired, refused.Code);
        Assert.True((await harness.Service.GetSettingsAsync(default)).PublishSandboxOnly);
    }

    [Fact]
    public async Task NoConfigurationKeyLiftsAFamilyBecauseTheGuardReadsOnlyAllowLists()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["Sandbox:LiftGoogleProfile"] = "true",
                    ["Sandbox:GoogleProfile"] = "off",
                }
            )
            .Build();
        var guard = Guard(lists: new ConfigurationSandboxAllowLists(configuration));

        var verdict = await guard.CheckAsync(
            SandboxFamilies.GoogleProfile,
            SandboxTargetKinds.GbpLocation,
            "loc-9",
            default
        );

        Assert.False(verdict.Allowed);
    }

    [Fact]
    public async Task APublicationRefusedBySandboxNeverReachesTheProviderAndTheGuardIsAskedBeforeAnyProviderClient()
    {
        var rig = new PublicationRig();
        rig.SandboxSettings.AccountIds = ["another-page"];

        var outcome = await rig.PublishAsync();

        Assert.Equal(PublicationCodes.SandboxOnly, outcome.Receipt.Code);
        Assert.Equal(PublicationStates.Blocked, outcome.Receipt.State);
        Assert.Empty(rig.Meta.Created);
        Assert.Empty(rig.Meta.StatusReads);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.StartsWith("provider.", StringComparison.Ordinal)
        );
        Assert.Equal(
            "Publishing is limited to test accounts in this environment.",
            outcome.OwnerMessage
        );
    }
}
