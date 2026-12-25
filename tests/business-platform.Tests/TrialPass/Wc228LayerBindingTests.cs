// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R007 (A7: the reasoner and the guard each bound to their own model)
// Constitutional basis: C-001, C-059, C-063, C-078

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed partial class Wc223InferencePassTests
{
    // The harness mints the reader and the planner layers; the per-layer mechanism keys on the layer name the pass carries, so these two stand in for the two
    // employed layers (the names of the employed layers themselves are covered by the configuration tests below).
    private static readonly TrialPassInferenceOptions Sarvam = new(
        "sarvam",
        "sarvam-m",
        "MID",
        "provider-hosted",
        30000,
        120000
    );

    private static readonly TrialPassInferenceOptions OpenAi = new(
        "openai",
        "gpt-4o-mini",
        "MID",
        "provider-hosted",
        1250,
        5000
    );

    private static TrialPassProvider Row(string name) =>
        new(Guid.NewGuid(), null, name, "API_KEY", null, null, [], true, true);

    private static TrialPassInferenceOwner Layered(
        Wired wired,
        Func<string?, TrialPassInferenceOptions> layers
    ) =>
        new(
            wired.Passes,
            wired.Providers,
            wired.Evidence,
            () => wired.Switches.Options,
            NullLogger<TrialPassInferenceOwner>.Instance,
            wired.Clock,
            layers
        );

    private static async Task<Call> MintedForAsync(Wired wired, string layer, string turn)
    {
        var minted = Mint(layer) with { TurnId = turn, InvocationId = Guid.NewGuid() };
        var issued = await wired.Passes.MintAsync(minted, default);
        return For(issued, minted);
    }

    private static string ModelOf(JsonElement binding) => binding.GetProperty("model").GetString()!;

    private static IConfiguration Settings(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.Select(value => new KeyValuePair<string, string?>(value.Key, value.Value))
            )
            .Build();

    private static readonly (string, string)[] Single =
    [
        ("TrialModelPass:ProviderName", "google"),
        ("TrialModelPass:Model", "gemini-2.5-flash"),
        ("TrialModelPass:InputPaisePerMillion", "2500"),
        ("TrialModelPass:OutputPaisePerMillion", "20000"),
    ];

    [Fact]
    public async Task EachLayerIsBoundToItsOwnProviderModelAndRatesAndTheSettlementUsesThoseRates()
    {
        var wired = Wire();
        wired.Providers.ByName["sarvam"] = Row("sarvam");
        wired.Providers.ByName["openai"] = Row("openai");
        var owner = Layered(wired, layer => layer == "skill_trial_planner" ? OpenAi : Sarvam);
        var reader = await MintedForAsync(wired, "skill_trial_reader@1", "model:r1:0:0");
        var planner = await MintedForAsync(wired, "skill_trial_planner@1", "model:r1:1:0");

        var readerBinding = await owner.ResolveAsync(reader.Caller, reader.Request, default);
        var plannerPermit = await owner.ReserveAsync(planner.Caller, planner.Request, default);
        var readerPermit = await owner.ReserveAsync(reader.Caller, reader.Request, default);

        Assert.Equal("sarvam-m", ModelOf(readerBinding));
        Assert.Equal("gpt-4o-mini", ModelOf(plannerPermit.Binding));
        Assert.Equal("openai", plannerPermit.Binding.GetProperty("providerId").GetString());
        // each worst case is priced at its own layer's rates: 8192 in and 2048 out
        Assert.Equal(492m, readerPermit.MaximumCostPaise);
        Assert.Equal(11m + 11m, plannerPermit.MaximumCostPaise);
        Assert.NotEqual(
            readerBinding.GetProperty("rateDigest").GetString(),
            plannerPermit.Binding.GetProperty("rateDigest").GetString()
        );
        Assert.Contains("openai", wired.Providers.Asked);
        Assert.Contains("sarvam", wired.Providers.Asked);

        await owner.SettleAsync(
            planner.Caller,
            planner.Settling(input: 100_000, output: 10_000),
            false,
            default
        );
        await owner.SettleAsync(
            reader.Caller,
            reader.Settling(input: 1_000, output: 1_000),
            false,
            default
        );

        var usage = wired
            .Evidence.Recorded.Where(item => item.TryGetProperty("actualPaise", out _))
            .ToList();
        Assert.Equal(
            new[] { 175m, 150m },
            usage.Select(item => item.GetProperty("actualPaise").GetDecimal()).ToArray()
        );
    }

    [Fact]
    public async Task TheReservationEvidenceNamesTheLayerTheProviderAndTheModelTheCallWasBoundTo()
    {
        var wired = Wire();
        wired.Providers.ByName["openai"] = Row("openai");
        var owner = Layered(wired, _ => OpenAi);
        var call = await MintedForAsync(wired, "skill_trial_planner@1", "model:r1:1:0");

        await owner.ReserveAsync(call.Caller, call.Request, default);

        var reservation = Assert.Single(wired.Evidence.Recorded);
        Assert.Equal("skill_trial_planner@1", reservation.GetProperty("layer").GetString());
        Assert.Equal("openai", reservation.GetProperty("providerId").GetString());
        Assert.Equal("gpt-4o-mini", reservation.GetProperty("model").GetString());
    }

    [Fact]
    public async Task WithoutALayerSettingTheOneBindingServesEveryLayerAsBefore()
    {
        var wired = Wire();
        var plain = wired.Owner;
        var unset = Layered(wired, layer => TrialPassInferenceOptions.For(Settings(Single), layer));
        wired.Switches.Options = new(
            "google",
            "gemini-2.5-flash",
            "MID",
            "provider-hosted",
            2500,
            20000
        );
        wired.Providers.ByName["google"] = Row("google");
        var first = await MintedForAsync(wired, "skill_trial_reader@1", "model:r1:0:0");
        var second = await MintedForAsync(wired, "skill_trial_planner@1", "model:r1:1:0");

        var viaPlain = await plain.ResolveAsync(first.Caller, first.Request, default);
        var viaLayered = await unset.ResolveAsync(first.Caller, first.Request, default);
        var other = await unset.ResolveAsync(second.Caller, second.Request, default);

        Assert.Equal(
            viaPlain.GetProperty("rateDigest").GetString(),
            viaLayered.GetProperty("rateDigest").GetString()
        );
        Assert.Equal(ModelOf(viaPlain), ModelOf(viaLayered));
        Assert.Equal(ModelOf(viaLayered), ModelOf(other));
    }

    [Fact]
    public async Task ALayersProviderThatIsNotUsableRefusesThatLayerAloneAndTheUnconsumedPassCanStillBeUsedOnceFixed()
    {
        var wired = Wire();
        wired.Providers.ByName["sarvam"] = Row("sarvam");
        wired.Providers.ByName["openai"] = null;
        var owner = Layered(wired, layer => layer == "skill_trial_planner" ? OpenAi : Sarvam);
        var reader = await MintedForAsync(wired, "skill_trial_reader@1", "model:r1:0:0");
        var planner = await MintedForAsync(wired, "skill_trial_planner@1", "model:r1:1:0");

        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            owner.ReserveAsync(planner.Caller, planner.Request, default)
        );
        Assert.NotNull(await owner.ReserveAsync(reader.Caller, reader.Request, default));

        wired.Providers.ByName["openai"] = Row("openai");
        Assert.NotNull(await owner.ReserveAsync(planner.Caller, planner.Request, default));
    }

    [Fact]
    public async Task AnIncompleteLayerBindingIsRefusedNeverHalfInheritedFromTheSingleBinding()
    {
        var wired = Wire();
        var owner = Layered(
            wired,
            layer =>
                TrialPassInferenceOptions.For(
                    Settings([.. Single, ("TrialModelPass:Guard:Model", "gpt-4o-mini")]),
                    "professional_guard"
                )
        );
        var call = await MintedForAsync(wired, "skill_trial_reader@1", "model:r1:0:0");

        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            owner.ResolveAsync(call.Caller, call.Request, default)
        );
    }

    [Fact]
    public async Task ALayersWorstCaseAboveTheTurnsCeilingIsRefusedBeforeTheUseOfThePassAndAnOverspendIsNotSettled()
    {
        var wired = Wire();
        wired.Providers.ByName["openai"] = Row("openai");
        var dear = OpenAi with { InputPaisePerMillion = 100_000, OutputPaisePerMillion = 400_000 };
        var owner = Layered(wired, _ => dear);
        var call = await MintedForAsync(wired, "skill_trial_planner@1", "model:r1:1:0");

        await RefusedAsync(() => owner.ReserveAsync(call.Caller, call.Request, default));
        Assert.Empty(wired.Evidence.Actions);

        var fits = Layered(wired, _ => OpenAi);
        Assert.NotNull(await fits.ReserveAsync(call.Caller, call.Request, default));
        await Assert.ThrowsAsync<ConversationStateConflictException>(() =>
            owner.SettleAsync(
                call.Caller,
                call.Settling(input: 8_192, output: 2_048),
                false,
                default
            )
        );
    }

    [Fact]
    public void AGuardOrReasonerBindingOfItsOwnIsReadFromItsOwnKeysAndRemovingThemRestoresTheSingleBinding()
    {
        var withGuard = Settings([
            .. Single,
            ("TrialModelPass:Guard:ProviderName", "openai"),
            ("TrialModelPass:Guard:Model", "gpt-4o-mini"),
            ("TrialModelPass:Guard:InputPaisePerMillion", "1250"),
            ("TrialModelPass:Guard:OutputPaisePerMillion", "5000"),
        ]);

        var guard = TrialPassInferenceOptions.For(withGuard, "professional_guard");
        var reasoner = TrialPassInferenceOptions.For(withGuard, "professional_reasoner");
        var planner = TrialPassInferenceOptions.For(withGuard, "skill_trial_planner");
        var rolledBack = TrialPassInferenceOptions.For(Settings(Single), "professional_guard");

        Assert.Equal(
            ("openai", "gpt-4o-mini", 1250L, 5000L),
            (
                guard.ProviderName,
                guard.Model,
                guard.InputPaisePerMillion,
                guard.OutputPaisePerMillion
            )
        );
        Assert.True(guard.Complete);
        Assert.Equal("gemini-2.5-flash", reasoner.Model);
        Assert.Equal("gemini-2.5-flash", planner.Model);
        Assert.Equal("gemini-2.5-flash", rolledBack.Model);
        Assert.True(TrialPassInferenceOptions.AllComplete(withGuard));
        Assert.True(TrialPassInferenceOptions.AllComplete(Settings(Single)));
    }

    [Theory]
    [InlineData("ProviderName", "openai")]
    [InlineData("Model", "gpt-4o-mini")]
    [InlineData("InputPaisePerMillion", "1250")]
    public void ALayerWithOnlySomeOfItsKeysSetIsNotCompleteAndTheTrialModelSettingsAreNotMet(
        string name,
        string value
    )
    {
        var settings = Settings([.. Single, ($"TrialModelPass:Reasoner:{name}", value)]);

        Assert.True(TrialPassInferenceOptions.HasLayerSettings(settings, "Reasoner"));
        Assert.False(TrialPassInferenceOptions.For(settings, "professional_reasoner").Complete);
        Assert.False(TrialPassInferenceOptions.AllComplete(settings));
        Assert.True(TrialPassInferenceOptions.For(settings, "professional_guard").Complete);
    }
}
