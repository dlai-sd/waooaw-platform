// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Constitutional basis: C-001, C-059, C-063, C-078

using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// WC223-R001: a trial pass is sufficient authority for exactly one governed generation and for nothing else. These tests drive the pass owner with the
/// real pass service and the in-memory pass store; each refusal is a request that must still be refused.
/// </summary>
public sealed partial class Wc223InferencePassTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Parent = Guid.NewGuid();
    private static readonly Guid Actor = Guid.NewGuid();
    private static readonly Guid Reservation = Guid.NewGuid();
    private static readonly Guid Execution = Guid.NewGuid();
    private static readonly string ParentDigest = "sha256:" + new string('a', 64);

    // The same layer text and digest are asserted by tests/ai-runtime/test_wc223_trial_pass.py, which is where the provider recomputes it.
    private const string GoldenText = "Reader \"layer\"\nनमस्ते § 100% \\ end";
    private const string GoldenDigest =
        "sha256:af1cbf6fa03a062aff7413ae1645e4398fb66ecca2140943c7acf28bfb88d21c";
    private const string LayerText = "You read the owner's words and answer in JSON.";

    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);
    private static readonly JsonSerializerOptions Strict = new(JsonSerializerDefaults.Web)
    {
        PropertyNameCaseInsensitive = false,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = new(2026, 12, 18, 9, 0, 0, TimeSpan.Zero);

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class Parents(JsonObject mandate) : ITrialPassParents
    {
        public Task<TrialPassParent?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid mandateId,
            CancellationToken ct
        ) =>
            Task.FromResult<TrialPassParent?>(
                tenantId == Tenant && relationshipId == Relationship && mandateId == Parent
                    ? new TrialPassParent(mandate, false)
                    : null
            );
    }

    private sealed class Layers : ITrialPassLayers
    {
        public string Text { get; set; } = LayerText;
        public string Status { get; set; } = "PUBLISHED";

        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult<PromptLayer?>(
                name is "skill_trial_planner" or "skill_trial_reader" && version == 1
                    ? new PromptLayer(
                        Guid.NewGuid(),
                        "L4",
                        name,
                        version,
                        Text,
                        "sha256:" + new string('b', 64),
                        Status,
                        "founder"
                    )
                    : null
            );
    }

    private sealed class Proof : ITrialReservationProof
    {
        public Task<long?> HeldPaiseAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid reservationId,
            CancellationToken ct
        ) => Task.FromResult<long?>(reservationId == Reservation ? 540 : null);
    }

    private sealed class Providers : ITrialPassProviders
    {
        public TrialPassProvider? Row { get; set; } =
            new(Guid.NewGuid(), null, "sarvam", "API_KEY", null, null, [], true, true);

        public Dictionary<string, TrialPassProvider?> ByName { get; } = [];

        public List<string> Asked { get; } = [];

        public Task<TrialPassProvider?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            string providerName,
            CancellationToken ct
        )
        {
            Asked.Add(providerName);
            return Task.FromResult(ByName.TryGetValue(providerName, out var row) ? row : Row);
        }
    }

    private sealed class Evidence : ITrialPassEvidence
    {
        public List<string> Actions { get; } = [];

        public List<JsonElement> Recorded { get; } = [];

        public Task<Guid> RecordAsync(
            InferenceCaller caller,
            ConversationInferenceRequest request,
            string action,
            Guid correlation,
            object parameters,
            CancellationToken ct
        )
        {
            Actions.Add(action);
            Recorded.Add(JsonSerializer.SerializeToElement(parameters, Web));
            return Task.FromResult(Guid.NewGuid());
        }
    }

    private sealed class Switches
    {
        public bool Planner { get; set; } = true;
        public bool Pass { get; set; } = true;
        public TrialPassInferenceOptions Options { get; set; } =
            new("sarvam", "sarvam-m", "MID", "provider-hosted", 30000, 120000);
    }

    private sealed record Wired(
        TrialPassInferenceOwner Owner,
        TrialModelPassService Passes,
        InMemoryTrialModelPassStore Store,
        Clock Clock,
        Layers Layers,
        Providers Providers,
        Evidence Evidence,
        Switches Switches
    );

    private static JsonObject ParentMandate() =>
        new()
        {
            ["schemaVersion"] = "1.0",
            ["mandateId"] = Parent.ToString("D"),
            ["mandateDigest"] = ParentDigest,
            ["tenantId"] = Tenant.ToString("D"),
            ["relationshipId"] = Relationship.ToString("D"),
            ["actorId"] = Actor.ToString("D"),
            ["actorRole"] = "EMPLOYER",
            ["agentInstanceId"] = Guid.NewGuid().ToString("D"),
            ["relationshipLifecycle"] = "TRIAL_ACTIVE",
            ["engagementMode"] = "TRIAL",
            ["professionalType"] = "digital-marketing-agent",
            ["skillId"] = "CUSTOMER_PROFILING",
            ["skillVersion"] = "1.0.0",
            ["inputSchemaDigest"] = "sha256:" + new string('c', 64),
            ["outputSchemaDigest"] = "sha256:" + new string('d', 64),
            ["approvalRefs"] = new JsonArray("ce-evidence:1"),
            ["stopped"] = false,
            ["stopEvidenceRef"] = null,
            ["permittedActions"] = new JsonArray("conversation.advise"),
            ["exclusions"] = new JsonArray(),
            ["deadline"] = "2026-12-18T10:00:00Z",
        };

    private static Wired Wire()
    {
        var clock = new Clock();
        var store = new InMemoryTrialModelPassStore();
        var layers = new Layers();
        var providers = new Providers();
        var evidence = new Evidence();
        var switches = new Switches();
        var passes = new TrialModelPassService(
            () =>
                new TrialModelPassOptions(
                    switches.Planner,
                    switches.Pass,
                    1000,
                    TimeSpan.FromSeconds(120)
                ),
            new Parents(ParentMandate()),
            layers,
            new Proof(),
            store,
            clock
        );
        var owner = new TrialPassInferenceOwner(
            passes,
            providers,
            evidence,
            () => switches.Options,
            NullLogger<TrialPassInferenceOwner>.Instance,
            clock
        );
        return new(owner, passes, store, clock, layers, providers, evidence, switches);
    }

    private static TrialModelPassRequest Mint(string layer = "skill_trial_reader@1") =>
        new(
            Tenant,
            Relationship,
            Parent,
            ParentDigest,
            "model:r1:0:0",
            Guid.NewGuid(),
            1,
            "tr_planner0",
            Reservation,
            540,
            layer
        );

    private sealed record Call(
        InferenceCaller Caller,
        ConversationInferenceRequest Request,
        TrialModelPassIssued Issued,
        TrialModelPassRequest Minted
    )
    {
        public ConversationInferenceRequest Settling(
            Guid? reservation = null,
            Guid? commercial = null,
            long input = 100,
            long output = 50
        ) =>
            Request with
            {
                ReservationId = reservation ?? Issued.PassId,
                CommercialReservationId = commercial ?? Reservation,
                InputTokens = input,
                OutputTokens = output,
            };
    }

    private static async Task<Call> MintedAsync(Wired wired, Guid? execution = null)
    {
        var minted = Mint();
        var issued = await wired.Passes.MintAsync(minted, default);
        return For(issued, minted, execution);
    }

    private static Call For(
        TrialModelPassIssued issued,
        TrialModelPassRequest minted,
        Guid? execution = null
    )
    {
        var mandate = JsonSerializer.Deserialize<OperationalMandateV1>(
            issued.Mandate.ToJsonString(),
            Web
        )!;
        var run = execution ?? Execution;
        var contribution = new Guid("00000000-0000-0000-0000-0000000000c1");
        var caller = new InferenceCaller(
            Tenant,
            Relationship,
            mandate.ActorId,
            mandate.ActorRole,
            contribution,
            run,
            mandate.IdempotencyIdentity
        );
        var request = new ConversationInferenceRequest(
            run,
            Guid.Empty,
            contribution,
            Relationship,
            new string('a', 64),
            new string('b', 64),
            "en",
            mandate,
            SkillCompletion: new ConversationInferenceSkillCompletionV1(
                minted.InvocationId,
                minted.StepNumber,
                minted.ToolRequestId,
                "CUSTOMER_PROFILING",
                "1.0.0",
                "TRIAL_READER"
            )
        );
        return new(caller, request, issued, minted);
    }

    private static async Task RefusedAsync(Func<Task> action) =>
        await Assert.ThrowsAsync<ConversationNotAccessibleException>(action);

    [Fact]
    public async Task AGoodPassIsAcceptedForOneGovernedGenerationAndTheSecondUseIsRefused()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        var binding = await wired.Owner.ResolveAsync(call.Caller, call.Request, default);
        var permit = await wired.Owner.ReserveAsync(call.Caller, call.Request, default);

        Assert.Equal(call.Issued.PassId, permit.ReservationId);
        Assert.Equal(Reservation, permit.CommercialReservationId);
        Assert.NotEqual(Guid.Empty, permit.EvidenceId);
        Assert.Equal(492m, permit.MaximumCostPaise);
        Assert.Equal(wired.Clock.Now.AddSeconds(25), permit.ExpiresAt);
        Assert.Equal(binding.GetRawText(), permit.Binding.GetRawText());
        Assert.Equal(new[] { "CONVERSATION_MODEL_RESERVATION" }, wired.Evidence.Actions.ToArray());

        // The execution that used the pass up still reads the same binding and settles; no one else, and not a second reserve.
        Assert.Equal(
            binding.GetRawText(),
            (await wired.Owner.ResolveAsync(call.Caller, call.Request, default)).GetRawText()
        );
        await wired.Owner.SettleAsync(call.Caller, call.Settling(), false, default);
        Assert.Equal(
            new[] { "CONVERSATION_MODEL_RESERVATION", "CONVERSATION_MODEL_USAGE" },
            wired.Evidence.Actions.ToArray()
        );
        await RefusedAsync(() => wired.Owner.ReserveAsync(call.Caller, call.Request, default));

        var other = For(call.Issued, call.Minted, Guid.NewGuid());
        await RefusedAsync(() => wired.Owner.ResolveAsync(other.Caller, other.Request, default));
        await RefusedAsync(() => wired.Owner.ReserveAsync(other.Caller, other.Request, default));
        await RefusedAsync(() =>
            wired.Owner.SettleAsync(other.Caller, other.Settling(), false, default)
        );
        Assert.Single(wired.Evidence.Actions, action => action == "CONVERSATION_MODEL_RESERVATION");
    }

    [Fact]
    public async Task TwoCallersRacingForOnePassNeverBothReserve()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 8)
                .Select(async _ =>
                {
                    try
                    {
                        await wired.Owner.ReserveAsync(call.Caller, call.Request, default);
                        return true;
                    }
                    catch (ConversationNotAccessibleException)
                    {
                        return false;
                    }
                })
        );

        Assert.Single(results, won => won);
        Assert.Single(wired.Evidence.Actions);
    }

    [Fact]
    public async Task TheBindingCarriesTheOnePromptDigestTheProviderRecomputesAndNotTheLayersTextDigest()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        var binding = await wired.Owner.ResolveAsync(call.Caller, call.Request, default);

        var expected = TrialModelPassService.ArtifactDigest(LayerText);
        Assert.Equal(expected, binding.GetProperty("promptDigest").GetString());
        Assert.NotEqual("sha256:" + new string('b', 64), expected);
        Assert.Equal(
            expected,
            call.Request.OperationalMandate.ConversationOperation!.PromptPolicy.Digest
        );
        Assert.Equal(expected, call.Request.OperationalMandate.PromptDigest);
        Assert.Equal("RAW_SYSTEM_DOUBLE_NEWLINE", binding.GetProperty("promptWrapper").GetString());
        Assert.Equal(LayerText, binding.GetProperty("systemPrompt").GetString());
        Assert.Equal("1", binding.GetProperty("promptVersion").GetString());
        Assert.Equal(
            call.Request.OperationalMandate.ConversationOperation.ModelPolicy.Digest,
            binding.GetProperty("modelPolicyDigest").GetString()
        );
        Assert.Equal(
            new[] { "en", "hi", "mr" },
            binding
                .GetProperty("languages")
                .EnumerateArray()
                .Select(value => value.GetString()!)
                .ToArray()
        );
        Assert.Equal(
            new[] { "digital-marketing-agent" },
            binding
                .GetProperty("domains")
                .EnumerateArray()
                .Select(value => value.GetString()!)
                .ToArray()
        );
        Assert.Equal("TRIAL", binding.GetProperty("resolvedPlanTier").GetString());
        Assert.Equal("2026-12-18T09:02:00Z", binding.GetProperty("expiresAt").GetString());
        // AI Runtime's binding model forbids any other field.
        Assert.Equal(28, binding.EnumerateObject().Count());
    }

    [Fact]
    public void ThePromptDigestIsWrittenAsPythonsCanonicalJsonWritesIt()
    {
        Assert.Equal(GoldenDigest, TrialModelPassService.ArtifactDigest(GoldenText));
    }

    [Fact]
    public async Task APassIsRefusedWhileEitherFounderSwitchIsOffAndWhenExpired()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        wired.Switches.Pass = false;
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, call.Request, default));
        wired.Switches.Pass = true;
        wired.Switches.Planner = false;
        await RefusedAsync(() => wired.Owner.ReserveAsync(call.Caller, call.Request, default));
        wired.Switches.Planner = true;

        wired.Clock.Now = wired.Clock.Now.AddSeconds(121);
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, call.Request, default));
        await RefusedAsync(() => wired.Owner.ReserveAsync(call.Caller, call.Request, default));
        Assert.Empty(wired.Evidence.Actions);
    }

    [Fact]
    public async Task ARequestForAnotherRelationshipTenantActorOrTurnIsRefused()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        await RefusedAsync(() =>
            wired.Owner.ResolveAsync(
                call.Caller with
                {
                    RelationshipId = Guid.NewGuid(),
                },
                call.Request,
                default
            )
        );
        await RefusedAsync(() =>
            wired.Owner.ResolveAsync(
                call.Caller with
                {
                    TenantId = Guid.NewGuid(),
                },
                call.Request,
                default
            )
        );
        await RefusedAsync(() =>
            wired.Owner.ResolveAsync(
                call.Caller with
                {
                    ActorId = Guid.NewGuid(),
                },
                call.Request,
                default
            )
        );
        await RefusedAsync(() =>
            wired.Owner.ResolveAsync(
                call.Caller with
                {
                    ExecutionId = Guid.NewGuid(),
                },
                call.Request,
                default
            )
        );
        var foreignSkill = call.Request with
        {
            SkillCompletion = call.Request.SkillCompletion! with { InvocationId = Guid.NewGuid() },
        };
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, foreignSkill, default));
        var conversation = call.Request with { ConversationId = Guid.NewGuid() };
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, conversation, default));
        var noBlock = call.Request with { SkillCompletion = null };
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, noBlock, default));
    }

    [Fact]
    public async Task APassWithAnotherMandateDigestOrAlteredTermsOrAnotherLifecycleIsRefused()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);
        var mandate = call.Request.OperationalMandate;

        var digest = call.Request with
        {
            OperationalMandate = mandate with { MandateDigest = "sha256:" + new string('f', 64) },
        };
        var raised = call.Request with
        {
            OperationalMandate = mandate with
            {
                TrialPass = JsonDocument
                    .Parse("""{"layer":"skill_trial_reader@1","ceilingPaise":9999}""")
                    .RootElement,
            },
        };
        var live = call.Request with
        {
            OperationalMandate = mandate with
            {
                RelationshipLifecycle = "ACTIVE",
                EngagementMode = "LIVE",
            },
        };
        var action = call.Request with
        {
            OperationalMandate = mandate with { PermittedActions = ["gbp.post.create"] },
        };
        var layer = call.Request with
        {
            OperationalMandate = mandate with
            {
                ConversationOperation = mandate.ConversationOperation! with
                {
                    PromptPolicy = mandate.ConversationOperation.PromptPolicy with
                    {
                        Ref = "skill_other",
                    },
                },
            },
        };

        foreach (var altered in new[] { digest, raised, live, action, layer })
            await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, altered, default));
        Assert.Empty(wired.Evidence.Actions);
    }

    [Fact]
    public async Task APassWhoseLayerIsNoLongerThePublishedOneIsRefused()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        wired.Layers.Text = LayerText + " Edited.";
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, call.Request, default));
        wired.Layers.Text = LayerText;
        wired.Layers.Status = "WITHDRAWN";
        await RefusedAsync(() => wired.Owner.ReserveAsync(call.Caller, call.Request, default));

        wired.Layers.Status = "PUBLISHED";
        await wired.Owner.ReserveAsync(call.Caller, call.Request, default);
    }

    [Fact]
    public async Task AnUnknownPassAndAPassOfAnotherRelationshipAreRefused()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);
        var mandate = call.Request.OperationalMandate;

        var unknown = call.Request with
        {
            OperationalMandate = mandate with { MandateId = Guid.NewGuid() },
        };
        await RefusedAsync(() => wired.Owner.ResolveAsync(call.Caller, unknown, default));

        var empty = Wire();
        await RefusedAsync(() => empty.Owner.ResolveAsync(call.Caller, call.Request, default));
    }

    [Fact]
    public async Task ACallThatCouldCostMoreThanTheCeilingIsRefusedWithoutUsingUpThePass()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);
        var normal = wired.Switches.Options;

        wired.Switches.Options = normal with { OutputPaisePerMillion = 900_000 };
        await RefusedAsync(() => wired.Owner.ReserveAsync(call.Caller, call.Request, default));
        Assert.Empty(wired.Evidence.Actions);

        wired.Switches.Options = normal;
        await wired.Owner.ReserveAsync(call.Caller, call.Request, default);
    }

    [Fact]
    public async Task WithoutAnActiveProviderWithACredentialOrCompleteSettingsNothingIsAnsweredAndNothingIsUsedUp()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);
        var normal = wired.Switches.Options;

        wired.Providers.Row = wired.Providers.Row! with { HasCredential = false };
        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            wired.Owner.ReserveAsync(call.Caller, call.Request, default)
        );
        wired.Providers.Row = wired.Providers.Row! with { HasCredential = true, TenantId = Tenant };
        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            wired.Owner.ResolveAsync(call.Caller, call.Request, default)
        );
        wired.Providers.Row = null;
        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            wired.Owner.ResolveAsync(call.Caller, call.Request, default)
        );
        wired.Providers.Row = new TrialPassProvider(
            Guid.NewGuid(),
            null,
            "sarvam",
            "API_KEY",
            null,
            null,
            [],
            true,
            true
        );
        wired.Switches.Options = normal with { Model = null };
        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            wired.Owner.ResolveAsync(call.Caller, call.Request, default)
        );
        wired.Switches.Options = normal with { ProviderName = "unknown" };
        await Assert.ThrowsAsync<ConversationExecutionUnavailableException>(() =>
            wired.Owner.ResolveAsync(call.Caller, call.Request, default)
        );

        wired.Switches.Options = normal;
        await wired.Owner.ReserveAsync(call.Caller, call.Request, default);
        Assert.Single(wired.Evidence.Actions);
    }

    [Fact]
    public async Task SettlingNeedsTheExecutionThatReservedTheRightIdentifiersAndACostInsideTheCeiling()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        await RefusedAsync(() =>
            wired.Owner.SettleAsync(call.Caller, call.Settling(), false, default)
        );
        await wired.Owner.ReserveAsync(call.Caller, call.Request, default);

        await RefusedAsync(() =>
            wired.Owner.SettleAsync(
                call.Caller,
                call.Settling(reservation: Guid.NewGuid()),
                false,
                default
            )
        );
        await RefusedAsync(() =>
            wired.Owner.SettleAsync(
                call.Caller,
                call.Settling(commercial: Guid.NewGuid()),
                false,
                default
            )
        );
        await Assert.ThrowsAsync<ConversationStateConflictException>(() =>
            wired.Owner.SettleAsync(call.Caller, call.Settling(input: 10_000_000), false, default)
        );
        await Assert.ThrowsAsync<ConversationStateConflictException>(() =>
            wired.Owner.SettleAsync(call.Caller, call.Request, false, default)
        );

        // A release carries no tokens and, like a settlement, may follow the pass's own expiry.
        wired.Clock.Now = wired.Clock.Now.AddMinutes(10);
        await wired.Owner.SettleAsync(
            call.Caller,
            call.Request with
            {
                ReservationId = call.Issued.PassId,
                CommercialReservationId = Reservation,
            },
            true,
            default
        );
        Assert.Equal("CONVERSATION_MODEL_PRE_DISPATCH_RELEASE", wired.Evidence.Actions[^1]);
    }

    [Fact]
    public async Task AReconcileNeverClaimsAReceiptAndTheContentReadRouteNeverServesAPass()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);
        await wired.Owner.ReserveAsync(call.Caller, call.Request, default);
        wired.Clock.Now = wired.Clock.Now.AddMinutes(10);

        var receipt = await wired.Owner.ReconcileAsync(call.Caller, call.Request, default);

        Assert.Equal("UNRESOLVED", receipt.State);
        Assert.Null(receipt.ReservationId);
        await RefusedAsync(() =>
            wired.Owner.ReadContentAsync(
                call.Caller,
                new ConversationInferenceContentReadRequest(call.Request, null!),
                default
            )
        );
        await RefusedAsync(() =>
            wired.Owner.ReconcileAsync(
                call.Caller with
                {
                    RelationshipId = Guid.NewGuid(),
                },
                call.Request,
                default
            )
        );
    }

    [Fact]
    public async Task APassRequestParsesThroughTheControllersStrictBody()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);

        var body = JsonSerializer.Serialize(call.Request, Web);
        var parsed = JsonSerializer.Deserialize<ConversationInferenceRequest>(body, Strict)!;

        Assert.Equal(Guid.Empty, parsed.ConversationId);
        Assert.Equal("tr_planner0", parsed.SkillCompletion!.ToolRequestId);
        Assert.NotNull(parsed.OperationalMandate.TrialPass);
        await wired.Owner.ResolveAsync(call.Caller, parsed, default);
    }

    private sealed class FakePassOwner : ITrialPassInferenceOwner
    {
        public int Calls { get; private set; }

        public Task<JsonElement> ResolveAsync(
            InferenceCaller caller,
            ConversationInferenceRequest request,
            CancellationToken ct
        )
        {
            Calls++;
            return Task.FromResult(JsonDocument.Parse("{}").RootElement.Clone());
        }

        public Task<ConversationInferencePermitV1> ReserveAsync(
            InferenceCaller caller,
            ConversationInferenceRequest request,
            CancellationToken ct
        ) => throw new NotImplementedException();

        public Task SettleAsync(
            InferenceCaller caller,
            ConversationInferenceRequest request,
            bool release,
            CancellationToken ct
        )
        {
            Calls++;
            return Task.CompletedTask;
        }

        public Task<ConversationInferenceReceiptV1> ReconcileAsync(
            InferenceCaller caller,
            ConversationInferenceRequest request,
            CancellationToken ct
        ) => throw new NotImplementedException();

        public Task<ConversationInferenceContentReadV1> ReadContentAsync(
            InferenceCaller caller,
            ConversationInferenceContentReadRequest request,
            CancellationToken ct
        ) => throw new NotImplementedException();
    }

    private static ConversationInferenceOwner Governed(ITrialPassInferenceOwner? pass) =>
        new(
            null!,
            null!,
            null!,
            null!,
            null!,
            null!,
            null!,
            new ConfigurationBuilder().Build(),
            TimeProvider.System,
            trialPass: pass
        );

    [Fact]
    public async Task OnlyARequestThatCarriesAPassReachesThePassOwnerAndNoPassOwnerMeansRefused()
    {
        var wired = Wire();
        var call = await MintedAsync(wired);
        var fake = new FakePassOwner();

        await Governed(fake).ResolveAsync(call.Caller, call.Request, default);
        await Governed(fake).SettleAsync(call.Caller, call.Request, true, default);
        Assert.Equal(2, fake.Calls);

        await RefusedAsync(() => Governed(null).ResolveAsync(call.Caller, call.Request, default));
        await RefusedAsync(() =>
            Governed(null).SettleAsync(call.Caller, call.Request, true, default)
        );
        await RefusedAsync(() =>
            Governed(fake)
                .ReadContentAsync(
                    call.Caller,
                    new ConversationInferenceContentReadRequest(call.Request, null!),
                    default
                )
        );

        // The same request with the pass taken out is the governed path's: it has no conversation and no skill-completion block there, so it is refused as before.
        var plain = call.Request with
        {
            OperationalMandate = call.Request.OperationalMandate with { TrialPass = null },
        };
        await Assert.ThrowsAsync<ConversationStateConflictException>(() =>
            Governed(fake).ResolveAsync(call.Caller, plain, default)
        );
        await Assert.ThrowsAsync<ConversationStateConflictException>(() =>
            Governed(fake).SettleAsync(call.Caller, plain, true, default)
        );
        Assert.Equal(2, fake.Calls);
    }
}
