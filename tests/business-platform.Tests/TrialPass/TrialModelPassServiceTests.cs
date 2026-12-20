// Implements: architecture/reference/components/ai-native-trial-trial-pass-proposal.md (WC220-R016, WC220-R018, WC220-R067)
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Text.Json.Nodes;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class TrialModelPassServiceTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Parent = Guid.NewGuid();
    private static readonly Guid Reservation = Guid.NewGuid();
    private static readonly string ParentDigest = "sha256:" + new string('a', 64);
    private static readonly string LayerDigest = "sha256:" + new string('b', 64);

    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = new(2026, 12, 18, 9, 0, 0, TimeSpan.Zero);

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class Parents(TrialPassParent? parent) : ITrialPassParents
    {
        public Task<TrialPassParent?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid mandateId,
            CancellationToken ct
        ) =>
            Task.FromResult(
                parent is not null
                && tenantId == Tenant
                && relationshipId == Relationship
                && mandateId == Parent
                    ? parent
                    : null
            );
    }

    private sealed class Layers(string status = "PUBLISHED", bool present = true) : ITrialPassLayers
    {
        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult(
                present && name == "skill_trial_planner" && version == 1
                    ? new PromptLayer(
                        Guid.NewGuid(),
                        "L4",
                        name,
                        version,
                        "text",
                        LayerDigest,
                        status,
                        "founder"
                    )
                    : null
            );
    }

    private sealed class Proof(long? held) : ITrialReservationProof
    {
        public Task<long?> HeldPaiseAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid reservationId,
            CancellationToken ct
        ) => Task.FromResult(reservationId == Reservation ? held : null);
    }

    private static JsonObject ParentMandate(
        string lifecycle = "TRIAL_ACTIVE",
        string mode = "TRIAL",
        bool stopped = false
    ) =>
        new()
        {
            ["schemaVersion"] = "1.0",
            ["mandateId"] = Parent.ToString("D"),
            ["mandateDigest"] = ParentDigest,
            ["tenantId"] = Tenant.ToString("D"),
            ["relationshipId"] = Relationship.ToString("D"),
            ["actorId"] = Guid.NewGuid().ToString("D"),
            ["actorRole"] = "OWNER",
            ["agentInstanceId"] = Guid.NewGuid().ToString("D"),
            ["relationshipLifecycle"] = lifecycle,
            ["engagementMode"] = mode,
            ["skillId"] = "CUSTOMER_PROFILING",
            ["skillVersion"] = "1.0.0",
            ["inputSchemaDigest"] = "sha256:" + new string('c', 64),
            ["outputSchemaDigest"] = "sha256:" + new string('d', 64),
            ["approvalRefs"] = new JsonArray("ce-evidence:1"),
            ["stopped"] = stopped,
            ["stopEvidenceRef"] = null,
            ["permittedActions"] = new JsonArray("conversation.advise"),
            ["exclusions"] = new JsonArray(),
            ["deadline"] = "2026-12-18T10:00:00Z",
        };

    private sealed record Wired(
        TrialModelPassService Service,
        InMemoryTrialModelPassStore Store,
        Clock Clock
    );

    private static Wired Wire(
        bool planner = true,
        bool pass = true,
        long? held = 540,
        TrialPassParent? parent = null,
        ITrialPassLayers? layers = null,
        long maximum = 1000
    )
    {
        var clock = new Clock();
        var store = new InMemoryTrialModelPassStore();
        var options = new TrialModelPassOptions(planner, pass, maximum, TimeSpan.FromSeconds(120));
        return new(
            new TrialModelPassService(
                () => options,
                new Parents(parent ?? new TrialPassParent(ParentMandate(), false)),
                layers ?? new Layers(),
                new Proof(held),
                store,
                clock
            ),
            store,
            clock
        );
    }

    private static TrialModelPassRequest Request(
        string turn = "model:r1:0:0",
        long paise = 540,
        string layer = "skill_trial_planner@1",
        string? digest = null
    ) =>
        new(
            Tenant,
            Relationship,
            Parent,
            digest ?? ParentDigest,
            turn,
            Guid.NewGuid(),
            1,
            "tr_planner0",
            Reservation,
            paise,
            layer
        );

    private static async Task<TrialModelPassCodes_> Refused(Func<Task> action)
    {
        var error = await Assert.ThrowsAsync<TrialModelPassException>(action);
        return new(error.Code);
    }

    private sealed record TrialModelPassCodes_(string Code);

    [Fact]
    public async Task AMintedPassIsScopedToTheRelationshipTheTurnTheLayerAndTheReservedPaise()
    {
        var wired = Wire();
        var request = Request();

        var issued = await wired.Service.MintAsync(request, default);

        Assert.Equal(540, issued.CeilingPaise);
        Assert.Equal(wired.Clock.Now.AddSeconds(120), issued.ExpiresAt);
        var mandate = issued.Mandate;
        Assert.Equal(Tenant.ToString("D"), mandate["tenantId"]!.GetValue<string>());
        Assert.Equal(Relationship.ToString("D"), mandate["relationshipId"]!.GetValue<string>());
        Assert.Equal("TRIAL_ACTIVE", mandate["relationshipLifecycle"]!.GetValue<string>());
        Assert.Equal(
            new[] { "llm.complete" },
            mandate["permittedActions"]!
                .AsArray()
                .Select(item => item!.GetValue<string>())
                .ToArray()
        );
        var operation = mandate["conversationOperation"]!.AsObject();
        Assert.Equal("SKILL_COMPLETION", operation["kind"]!.GetValue<string>());
        Assert.Equal("llm.complete", operation["governedAction"]!.GetValue<string>());
        Assert.Equal("skill_trial_planner", operation["promptPolicy"]!["ref"]!.GetValue<string>());
        Assert.Equal(
            TrialModelPassService.ArtifactDigest("text"),
            operation["promptPolicy"]!["digest"]!.GetValue<string>()
        );
        var terms = mandate["trialPass"]!.AsObject();
        Assert.Equal(540, terms["ceilingPaise"]!.GetValue<long>());
        Assert.Equal(request.TurnId, terms["turnId"]!.GetValue<string>());
        Assert.Equal(Reservation.ToString("D"), terms["reservationId"]!.GetValue<string>());
        Assert.Equal(
            TrialModelPassService.DigestOf(mandate),
            mandate["mandateDigest"]!.GetValue<string>()
        );
        Assert.StartsWith("sha256:", mandate["mandateDigest"]!.GetValue<string>());
    }

    [Fact]
    public async Task ThePassCarriesTheSameIdempotencyIdentityAiRuntimeDerivesFromTheSkillCompletionBinding()
    {
        var request = Request();
        var issued = await Wire().Service.MintAsync(request, default);

        var expected = InferenceKindAdmission.NameBased(
            $"waooaw:skill-completion:{request.InvocationId:D}:{request.StepNumber}:{request.ToolRequestId}"
        );

        Assert.Equal(
            expected.ToString("D"),
            issued.Mandate["idempotencyIdentity"]!.GetValue<string>()
        );
    }

    [Fact]
    public async Task TheSameTurnAskingAgainGetsTheSamePassAndAUsedOrExpiredOneIsNeverReissued()
    {
        var wired = Wire();
        var request = Request();
        var first = await wired.Service.MintAsync(request, default);

        var again = await wired.Service.MintAsync(request, default);
        Assert.Equal(first.PassId, again.PassId);
        Assert.Equal(first.Mandate.ToJsonString(), again.Mandate.ToJsonString());

        await wired.Service.VerifyAsync(
            Tenant,
            Relationship,
            first.Mandate,
            540,
            consume: true,
            default
        );
        Assert.Equal(
            TrialModelPassCodes.AlreadyUsed,
            (await Refused(() => wired.Service.MintAsync(request, default))).Code
        );

        var other = Wire();
        await other.Service.MintAsync(request, default);
        other.Clock.Now = other.Clock.Now.AddMinutes(5);
        Assert.Equal(
            TrialModelPassCodes.AlreadyUsed,
            (await Refused(() => other.Service.MintAsync(request, default))).Code
        );
    }

    [Fact]
    public async Task AMintIsRefusedWhileEitherFounderSwitchIsOff()
    {
        Assert.Equal(
            TrialModelPassCodes.Off,
            (await Refused(() => Wire(planner: false).Service.MintAsync(Request(), default))).Code
        );
        Assert.Equal(
            TrialModelPassCodes.Off,
            (await Refused(() => Wire(pass: false).Service.MintAsync(Request(), default))).Code
        );
    }

    [Fact]
    public async Task TheCeilingIsTheReservedPaiseAndNeverAboveWhatTheReservationHoldsOrTheMaximum()
    {
        Assert.Equal(
            TrialModelPassCodes.CeilingAboveReservation,
            (
                await Refused(() => Wire(held: 500).Service.MintAsync(Request(paise: 540), default))
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            (await Refused(() => Wire(held: null).Service.MintAsync(Request(), default))).Code
        );
        Assert.Equal(
            TrialModelPassCodes.CeilingTooHigh,
            (
                await Refused(() =>
                    Wire(held: 5000, maximum: 1000).Service.MintAsync(Request(paise: 2000), default)
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.RequestInvalid,
            (await Refused(() => Wire().Service.MintAsync(Request(paise: 0), default))).Code
        );
        Assert.Equal(
            300,
            (await Wire(held: 540).Service.MintAsync(Request(paise: 300), default)).CeilingPaise
        );
    }

    [Fact]
    public async Task OnlyThePlannersOwnLayerAndOnlyAPublishedOneIsNamed()
    {
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            (
                await Refused(() =>
                    Wire().Service.MintAsync(Request(layer: "skill_other@1"), default)
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            (
                await Refused(() =>
                    Wire(layers: new Layers(status: "DRAFT")).Service.MintAsync(Request(), default)
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.LayerUnknown,
            (
                await Refused(() =>
                    Wire(layers: new Layers(present: false)).Service.MintAsync(Request(), default)
                )
            ).Code
        );
    }

    [Fact]
    public async Task OnlyALiveTrialThatIsNotStoppedAndWhoseParentMatchesGetsAPass()
    {
        Assert.Equal(
            TrialModelPassCodes.NotTrial,
            (
                await Refused(() =>
                    Wire(parent: new TrialPassParent(ParentMandate("ACTIVE", "LIVE"), false))
                        .Service.MintAsync(Request(), default)
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.Stopped,
            (
                await Refused(() =>
                    Wire(parent: new TrialPassParent(ParentMandate(), true))
                        .Service.MintAsync(Request(), default)
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.Stopped,
            (
                await Refused(() =>
                    Wire(parent: new TrialPassParent(ParentMandate(stopped: true), false))
                        .Service.MintAsync(Request(), default)
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.ParentUnknown,
            (
                await Refused(() =>
                    Wire()
                        .Service.MintAsync(
                            Request(digest: "sha256:" + new string('f', 64)),
                            default
                        )
                )
            ).Code
        );
    }

    [Fact]
    public async Task APassIsAcceptedOnceAndASecondUseIsARefusedReplay()
    {
        var wired = Wire();
        var issued = await wired.Service.MintAsync(Request(), default);

        await wired.Service.VerifyAsync(
            Tenant,
            Relationship,
            issued.Mandate,
            100,
            consume: false,
            default
        );
        await wired.Service.VerifyAsync(
            Tenant,
            Relationship,
            issued.Mandate,
            540,
            consume: true,
            default
        );

        Assert.Equal(
            TrialModelPassCodes.Replayed,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        issued.Mandate,
                        100,
                        consume: true,
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.Replayed,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        issued.Mandate,
                        100,
                        consume: false,
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public async Task AMoreCostlyCallThanTheCeilingIsRefusedAndDoesNotUseUpThePass()
    {
        var wired = Wire();
        var issued = await wired.Service.MintAsync(Request(), default);

        Assert.Equal(
            TrialModelPassCodes.CeilingExceeded,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        issued.Mandate,
                        541,
                        consume: true,
                        default
                    )
                )
            ).Code
        );
        await wired.Service.VerifyAsync(
            Tenant,
            Relationship,
            issued.Mandate,
            540,
            consume: true,
            default
        );
    }

    [Fact]
    public async Task AnExpiredPassIsRefusedEvenForAnUntouchedOne()
    {
        var wired = Wire();
        var issued = await wired.Service.MintAsync(Request(), default);
        wired.Clock.Now = wired.Clock.Now.AddSeconds(121);

        Assert.Equal(
            TrialModelPassCodes.Expired,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        issued.Mandate,
                        10,
                        consume: true,
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public async Task AnAlteredPassAnotherRelationshipsPassAndAPassOutOfScopeAreRefused()
    {
        var wired = Wire();
        var issued = await wired.Service.MintAsync(Request(), default);

        var raised = (JsonObject)issued.Mandate.DeepClone();
        raised["trialPass"]!["ceilingPaise"] = 9999;
        Assert.Equal(
            TrialModelPassCodes.Tampered,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        raised,
                        9000,
                        consume: true,
                        default
                    )
                )
            ).Code
        );

        var forged = (JsonObject)issued.Mandate.DeepClone();
        forged["conversationOperation"]!["governedAction"] = "gbp.post.create";
        forged["mandateDigest"] = TrialModelPassService.DigestOf(forged);
        Assert.Equal(
            TrialModelPassCodes.Tampered,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        forged,
                        10,
                        consume: true,
                        default
                    )
                )
            ).Code
        );

        Assert.Equal(
            TrialModelPassCodes.Tampered,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Guid.NewGuid(),
                        issued.Mandate,
                        10,
                        consume: true,
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(
            TrialModelPassCodes.Tampered,
            (
                await Refused(() =>
                    wired.Service.VerifyAsync(
                        Tenant,
                        Relationship,
                        ParentMandate(),
                        10,
                        consume: true,
                        default
                    )
                )
            ).Code
        );
        await wired.Service.VerifyAsync(
            Tenant,
            Relationship,
            issued.Mandate,
            10,
            consume: true,
            default
        );
    }

    [Fact]
    public async Task WithTheSwitchOffNothingIsAcceptedEvenIfItWasMintedBefore()
    {
        var wired = Wire();
        var issued = await wired.Service.MintAsync(Request(), default);
        var off = new TrialModelPassService(
            () => new TrialModelPassOptions(true, false, 1000, TimeSpan.FromSeconds(120)),
            new Parents(null),
            new Layers(),
            new Proof(540),
            wired.Store,
            wired.Clock
        );

        Assert.Equal(
            TrialModelPassCodes.Off,
            (
                await Refused(() =>
                    off.VerifyAsync(
                        Tenant,
                        Relationship,
                        issued.Mandate,
                        10,
                        consume: true,
                        default
                    )
                )
            ).Code
        );
    }

    [Fact]
    public async Task WithNoReservationLookupWiredNoPassIsMintedBecauseACallersWordIsNotProof()
    {
        var clock = new Clock();
        var service = new TrialModelPassService(
            () => new TrialModelPassOptions(true, true, 1000, TimeSpan.FromSeconds(120)),
            new Parents(new TrialPassParent(ParentMandate(), false)),
            new Layers(),
            new UnconfiguredTrialReservationProof(),
            new InMemoryTrialModelPassStore(),
            clock
        );

        Assert.Equal(
            TrialModelPassCodes.ReservationUnproven,
            (await Refused(() => service.MintAsync(Request(), default))).Code
        );
    }

    [Theory]
    [InlineData(null, null, false)]
    [InlineData("true", null, false)]
    [InlineData(null, "true", false)]
    [InlineData("true", "true", true)]
    [InlineData("true", "TRUE", true)]
    [InlineData("true", "yes", false)]
    public void TheSettingIsOffByDefaultAndNeedsBothFounderSwitchesExactlyTrue(
        string? planner,
        string? pass,
        bool expected
    )
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [TrialPlannerSwitches.PlannerKey] = planner,
                    [TrialPlannerSwitches.ModelPassKey] = pass,
                }
            )
            .Build();

        Assert.Equal(expected, TrialPlannerSwitches.ModelPassOn(configuration));
        Assert.Equal(expected, TrialModelPassOptions.From(configuration).Enabled);
        Assert.Equal("trial_model_pass_enabled", TrialPlannerSwitches.ModelPass);
        Assert.Equal("TrialModelPass:Enabled", TrialPlannerSwitches.ModelPassKey);
    }

    [Fact]
    public void TheModelPassIsOnTheFounderScreenOffByDefaultAndNeedsThePlanner()
    {
        var definition = FounderSwitchCatalogue.Find(TrialPlannerSwitches.ModelPass);

        Assert.NotNull(definition);
        Assert.Equal("false", definition.DefaultValue);
        Assert.True(definition.AppliesLive);
        Assert.Contains(TrialPlannerSwitches.ModelPassKey, definition.BpConfigKeys);
        Assert.Contains(
            definition.Needs,
            need => need.Hard && need.Target == TrialPlannerSwitches.Planner
        );
    }
}
