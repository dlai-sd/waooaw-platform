// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Constitutional basis: C-001, C-059, C-063, C-078

using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

/// <summary>The inference owner for a request that carries a trial model pass. The governed owner hands every such request here and answers no other way.</summary>
public interface ITrialPassInferenceOwner : IConversationInferenceOwner { }

/// <summary>
/// The model a trial pass is answered by: the Founder's own settings, never the caller's word. The provider must be one of the platform's hosted providers and,
/// when a generation is resolved, its active registry row with a credential; the rates are the Founder's approved rates for the trial (there is no per-token
/// rate record to derive them from). Anything missing or out of bounds means the pass cannot be answered and the planner falls back to its rules.
/// </summary>
public sealed record TrialPassInferenceOptions(
    string? ProviderName,
    string? Model,
    string Tier,
    string Region,
    long InputPaisePerMillion,
    long OutputPaisePerMillion
)
{
    public const string ProviderKey = "TrialModelPass:ProviderName";
    public const string ModelKey = "TrialModelPass:Model";
    public const string TierKey = "TrialModelPass:Tier";
    public const string RegionKey = "TrialModelPass:Region";
    public const string InputRateKey = "TrialModelPass:InputPaisePerMillion";
    public const string OutputRateKey = "TrialModelPass:OutputPaisePerMillion";
    public const string DefaultTier = "MID";
    public const string DefaultRegion = "provider-hosted";

    /// <summary>The languages the trial's reader and planner speak, as base codes (the Professional Runtime sends the part before the dash).</summary>
    public static readonly IReadOnlyList<string> Languages = ["en", "hi", "mr"];

    private static readonly Regex ModelName = new(
        "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$",
        RegexOptions.CultureInvariant,
        TimeSpan.FromMilliseconds(100)
    );

    public static TrialPassInferenceOptions From(IConfiguration configuration) =>
        From(configuration, "TrialModelPass");

    /// <summary>The two layers of an employed professional's reasoning loop that may each be bound to their own model (WC228-R007). Every other layer uses the single binding.</summary>
    public const string ReasonerLayer = "professional_reasoner";

    public const string GuardLayer = "professional_guard";

    /// <summary>
    /// The binding of one layer. With no setting under <c>TrialModelPass:Reasoner:</c> or <c>TrialModelPass:Guard:</c> the layer uses today's single binding, so an
    /// unset deployment is unchanged and removing the keys rolls the change back. A layer with any of its keys set takes everything from its own keys (no
    /// half-inherited binding: a different model with the other model's rates would mis-state its cost), and is not <see cref="Complete"/> until every one is valid.
    /// </summary>
    public static TrialPassInferenceOptions For(IConfiguration configuration, string? layerName)
    {
        var section = layerName switch
        {
            ReasonerLayer => "Reasoner",
            GuardLayer => "Guard",
            _ => null,
        };
        return section is not null && HasLayerSettings(configuration, section)
            ? From(configuration, $"TrialModelPass:{section}")
            : From(configuration);
    }

    /// <summary>Whether the layer has its own binding in the settings, complete or not.</summary>
    public static bool HasLayerSettings(IConfiguration configuration, string section) =>
        new[]
        {
            "ProviderName",
            "Model",
            "Tier",
            "Region",
            "InputPaisePerMillion",
            "OutputPaisePerMillion",
        }.Any(name =>
            !string.IsNullOrWhiteSpace(configuration[$"TrialModelPass:{section}:{name}"])
        );

    /// <summary>The single binding and every layer binding that is set: the trial model settings are met only when all of them are complete.</summary>
    public static bool AllComplete(IConfiguration configuration) =>
        From(configuration).Complete
        && new[] { ReasonerLayer, GuardLayer }.All(layer => For(configuration, layer).Complete);

    private static TrialPassInferenceOptions From(IConfiguration configuration, string prefix) =>
        new(
            configuration[$"{prefix}:ProviderName"]?.Trim(),
            configuration[$"{prefix}:Model"]?.Trim(),
            configuration[$"{prefix}:Tier"]?.Trim() is { Length: > 0 } tier ? tier : DefaultTier,
            configuration[$"{prefix}:Region"]?.Trim() is { Length: > 0 } region
                ? region
                : DefaultRegion,
            long.TryParse(configuration[$"{prefix}:InputPaisePerMillion"], out var input)
                ? input
                : 0,
            long.TryParse(configuration[$"{prefix}:OutputPaisePerMillion"], out var output)
                ? output
                : 0
        );

    public bool Complete =>
        HostedInferenceProviders.ForProvider(ProviderName) is not null
        && Model is not null
        && ModelName.IsMatch(Model)
        && Tier is "MID" or "FRONTIER"
        && Region.Length is >= 1 and <= 32
        && InputPaisePerMillion is >= 1 and <= 1_000_000_000
        && OutputPaisePerMillion is >= 1 and <= 1_000_000_000;
}

/// <summary>A platform provider registry row: what the inference owner checks before it names the provider in a binding.</summary>
public sealed record TrialPassProvider(
    Guid Id,
    Guid? TenantId,
    string ProviderName,
    string AuthMethod,
    string? Endpoint,
    string? IdentityUri,
    IReadOnlyList<string> Scopes,
    bool Active,
    bool HasCredential
);

public interface ITrialPassProviders
{
    /// <summary>The platform's own active row for the provider name, or null.</summary>
    Task<TrialPassProvider?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string providerName,
        CancellationToken ct
    );
}

/// <summary>The constitutional evidence of one governed step. Every step of a pass is recorded as the governed path records its own.</summary>
public interface ITrialPassEvidence
{
    Task<Guid> RecordAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        string action,
        Guid correlation,
        object parameters,
        CancellationToken ct
    );
}

public sealed class ConstitutionalTrialPassEvidence(
    IConfiguration configuration,
    ConversationInferenceEvidence inner,
    IRelationshipConstitutionalGateway gateway
) : ITrialPassEvidence
{
    /// <summary>
    /// With a credentials folder the step is recorded exactly as the governed owner records it (signed to the engine's private inference listener).
    /// With Key Vault credentials (no folder, as on Demo) that listener is not deployed, so the delivered relationship gateway records the same step
    /// under a TRIAL_MODEL_PASS_ action name: the trial's model step is never unrecorded, but the engine's per-call Conversation Stop fence for
    /// CONVERSATION_MODEL_ actions does not apply (the planner's stop barrier and the live trial mandate still do).
    /// </summary>
    public Task<Guid> RecordAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        string action,
        Guid correlation,
        object parameters,
        CancellationToken ct
    ) =>
        configuration["WAOOAW_WORKLOAD_CREDENTIALS"] is { Length: > 0 }
            ? inner.RecordAsync(caller, request, action, correlation, parameters, ct)
            : gateway.AuthorizeAndRecordAsync(
                caller.TenantId,
                caller.RelationshipId,
                request.OperationalMandate.ProfessionalType,
                action.Replace(
                    "CONVERSATION_MODEL_",
                    // WC236-R002: a hire's advice-only profiling turn is recorded under its own action name, never the trial's.
                    request.OperationalMandate.BudgetAllowanceRef.StartsWith(
                        OperationalMandateResolver.HireAdvisoryBudgetPrefix,
                        StringComparison.Ordinal
                    )
                        ? "HIRE_PROFILING_PASS_"
                        : "TRIAL_MODEL_PASS_",
                    StringComparison.Ordinal
                ),
                correlation,
                parameters,
                request.OperationalMandate.DecisionSpaceRevision,
                ct
            );
}

/// <summary>
/// WC223-R001. A valid, unexpired, unused trial model pass (Founder switches on, a live trial mandate, a real billing reservation as its ceiling, one turn,
/// one published layer) is sufficient authority for exactly one governed generation and for nothing else. The binding is not read from an approved
/// per-relationship row: it is derived here from the pass's own stored row, the layer it names as published now, the platform's provider registry row and the
/// Founder's trial model settings, and it expires with the pass. The pass is used up in the reserve step, in one statement, for the one execution that
/// reserves; resolve, settle, release and reconcile answer only that execution. The spend itself stays on the billing reservation the pass is bound to.
/// A request without a pass never reaches this class.
/// </summary>
public sealed class TrialPassInferenceOwner(
    TrialModelPassService passes,
    ITrialPassProviders providers,
    ITrialPassEvidence evidence,
    Func<TrialPassInferenceOptions> optionsSource,
    ILogger<TrialPassInferenceOwner> logger,
    TimeProvider clock,
    Func<string?, TrialPassInferenceOptions>? layerOptionsSource = null
) : ITrialPassInferenceOwner
{
    /// <summary>The binding for the layer the pass names: its own when the platform settings hold one (WC228-R007), otherwise the single binding.</summary>
    private TrialPassInferenceOptions OptionsFor(TrialPassInferenceGrant grant) =>
        layerOptionsSource is null ? optionsSource() : layerOptionsSource(grant.Layer.Name);

    public const string ReservationAction = "CONVERSATION_MODEL_RESERVATION";
    public const string UsageAction = "CONVERSATION_MODEL_USAGE";
    public const string ReleaseAction = "CONVERSATION_MODEL_PRE_DISPATCH_RELEASE";
    public const int MaximumInputTokens = 8192;
    public const int MaximumOutputTokens = 2048;

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public async Task<JsonElement> ResolveAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        CancellationToken ct
    )
    {
        var grant = await AuthorizeAsync(caller, request, TrialPassInferencePhase.Resolve, ct);
        return (await BindAsync(caller, grant, ct)).Binding;
    }

    public async Task<ConversationInferencePermitV1> ReserveAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        CancellationToken ct
    )
    {
        var grant = await AuthorizeAsync(caller, request, TrialPassInferencePhase.Resolve, ct);
        var (binding, options) = await BindAsync(caller, grant, ct);
        var maximum = ConversationInferenceOwner.Cost(
            options.InputPaisePerMillion,
            options.OutputPaisePerMillion,
            MaximumInputTokens,
            MaximumOutputTokens
        );
        // The worst case of one call must fit inside what the billing reservation holds for this pass.
        if (maximum > grant.Record.CeilingPaise)
            throw Refuse(TrialModelPassCodes.CeilingExceeded);
        try
        {
            await passes.ConsumeForInferenceAsync(grant, request.ExecutionId, ct);
        }
        catch (TrialModelPassException refused)
        {
            throw Refuse(refused.Code);
        }
        var evidenceId = await evidence.RecordAsync(
            caller,
            request,
            ReservationAction,
            request.ExecutionId,
            new
            {
                relationship_id = caller.RelationshipId.ToString("D"),
                request.ExecutionId,
                request.RequestDigest,
                authority = "trial-pass",
                passId = grant.Record.PassId,
                passDigest = grant.Record.MandateDigest,
                billingReservationId = grant.Record.ReservationId,
                ceilingPaise = grant.Record.CeilingPaise,
                maximumCostPaise = maximum,
                maximumInputTokens = MaximumInputTokens,
                maximumOutputTokens = MaximumOutputTokens,
                promptDigest = grant.PromptDigest,
                layer = grant.Layer.Pin,
                providerId = options.ProviderName,
                model = options.Model,
                bindingId = binding.GetProperty("bindingId").GetGuid(),
            },
            ct
        );
        if (evidenceId == Guid.Empty)
            throw new IdentityConstitutionalUnavailableException(
                "Model reservation evidence is unavailable."
            );
        // AI Runtime admits a dispatch only inside thirty seconds of the permit, like the governed owner's own permit; the pass itself lives longer.
        var now = clock.GetUtcNow();
        var permitExpires =
            grant.Record.ExpiresAt < now.AddSeconds(25)
                ? grant.Record.ExpiresAt
                : now.AddSeconds(25);
        return new ConversationInferencePermitV1(
            grant.Record.PassId,
            grant.Record.ReservationId,
            evidenceId,
            maximum,
            permitExpires,
            binding
        );
    }

    public async Task SettleAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        bool release,
        CancellationToken ct
    )
    {
        if (
            request.ReservationId is not { } reservation
            || request.CommercialReservationId is not { } commercial
            || !release
                && (request.InputTokens is null or < 0 || request.OutputTokens is null or < 0)
            || release && (request.InputTokens is not null || request.OutputTokens is not null)
        )
            throw new ConversationStateConflictException();
        // Financial steps stay possible after the pass expires, but only for the execution that used it.
        var grant = await AuthorizeAsync(caller, request, TrialPassInferencePhase.Settle, ct);
        if (reservation != grant.Record.PassId || commercial != grant.Record.ReservationId)
            throw Refuse("TRIAL_PASS_RESERVATION_DIFFERS");
        decimal actual = 0;
        if (!release)
        {
            var options = OptionsFor(grant);
            if (!options.Complete)
                throw new ConversationExecutionUnavailableException();
            actual = ConversationInferenceOwner.Cost(
                options.InputPaisePerMillion,
                options.OutputPaisePerMillion,
                request.InputTokens!.Value,
                request.OutputTokens!.Value
            );
            if (actual > grant.Record.CeilingPaise)
                throw new ConversationStateConflictException();
        }
        var evidenceId = await evidence.RecordAsync(
            caller,
            request,
            release ? ReleaseAction : UsageAction,
            grant.Record.PassId,
            new
            {
                relationship_id = caller.RelationshipId.ToString("D"),
                request.ExecutionId,
                request.RequestDigest,
                authority = "trial-pass",
                passId = grant.Record.PassId,
                billingReservationId = grant.Record.ReservationId,
                request.InputTokens,
                request.OutputTokens,
                actualPaise = actual,
                ceilingPaise = grant.Record.CeilingPaise,
                release,
            },
            ct
        );
        if (evidenceId == Guid.Empty)
            throw new IdentityConstitutionalUnavailableException(
                "Model usage evidence is unavailable."
            );
    }

    /// <summary>A pass keeps no financial receipt of its own (the billing reservation is the record), so a reconcile never claims one and never permits another attempt.</summary>
    public async Task<ConversationInferenceReceiptV1> ReconcileAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        CancellationToken ct
    )
    {
        if (request.InputTokens is not null || request.OutputTokens is not null)
            throw new ConversationStateConflictException();
        await AuthorizeAsync(caller, request, TrialPassInferencePhase.Inspect, ct);
        return new ConversationInferenceReceiptV1("UNRESOLVED");
    }

    public Task<ConversationInferenceContentReadV1> ReadContentAsync(
        InferenceCaller caller,
        ConversationInferenceContentReadRequest request,
        CancellationToken ct
    ) => throw new ConversationNotAccessibleException();

    private async Task<TrialPassInferenceGrant> AuthorizeAsync(
        InferenceCaller caller,
        ConversationInferenceRequest request,
        TrialPassInferencePhase phase,
        CancellationToken ct
    )
    {
        RequireIdentity(caller, request);
        var mandate = request.OperationalMandate;
        TrialPassInferenceGrant grant;
        try
        {
            grant = await passes.AuthorizeInferenceAsync(
                caller.TenantId,
                caller.RelationshipId,
                mandate.MandateId,
                mandate.MandateDigest,
                request.ExecutionId,
                phase,
                ct
            );
        }
        catch (TrialModelPassException refused)
        {
            throw Refuse(refused.Code);
        }
        // The request's mandate is only a copy: it must say exactly what the stored pass says, so that AI Runtime decides with the issued terms.
        var issued =
            JsonSerializer.Deserialize<OperationalMandateV1>(grant.Record.MandateJson, Json)
            ?? throw new ConversationStateConflictException();
        if (Normalised(mandate) != Normalised(issued))
            throw Refuse("TRIAL_PASS_MANDATE_DIFFERS");
        return grant;
    }

    private static string Normalised(OperationalMandateV1 mandate) =>
        AgentAdmissionCanonicalizer.Digest(JsonSerializer.SerializeToElement(mandate, Json));

    /// <summary>One generation, one skill-completion step, one relationship, one actor, never a batch or a conversation turn.</summary>
    private void RequireIdentity(InferenceCaller caller, ConversationInferenceRequest request)
    {
        var mandate = request.OperationalMandate;
        var block = request.SkillCompletion;
        if (
            request.ConversationId != Guid.Empty
            || request.Batch is not null
            || block is null
            || request.ExecutionId != caller.ExecutionId
            || request.ContributionRef != caller.ContributionId
            || request.RelationshipRef != caller.RelationshipId
            || mandate.IdempotencyIdentity != caller.IdempotencyKey
            || request.ContributionRef == mandate.IdempotencyIdentity
            || mandate.TenantId != caller.TenantId
            || mandate.RelationshipId != caller.RelationshipId
            || mandate.ActorId != caller.ActorId
            || mandate.ActorRole != caller.Role
            || mandate.ConversationOperation?.Kind != InferenceKindAdmission.SkillCompletion
            || request.RequestDigest.Length != 64
            || request.InputDigest.Length != 64
            || InferenceKindAdmission.NameBased(
                $"waooaw:skill-completion:{block.InvocationId:D}:{block.StepNumber}:{block.ToolRequestId}"
            ) != mandate.IdempotencyIdentity
        )
            throw Refuse("TRIAL_PASS_REQUEST_DIFFERS");
    }

    private async Task<(JsonElement Binding, TrialPassInferenceOptions Options)> BindAsync(
        InferenceCaller caller,
        TrialPassInferenceGrant grant,
        CancellationToken ct
    )
    {
        var options = OptionsFor(grant);
        var hosted = HostedInferenceProviders.ForProvider(options.ProviderName);
        if (!options.Complete || hosted is null)
        {
            logger.LogWarning(
                "A trial pass binding was refused: the trial model settings are incomplete (provider {Provider}, hosted {Hosted}, model set {ModelSet}, tier {Tier}, rates {Input} and {Output}).",
                options.ProviderName,
                hosted is not null,
                options.Model is not null,
                options.Tier,
                options.InputPaisePerMillion,
                options.OutputPaisePerMillion
            );
            throw new ConversationExecutionUnavailableException();
        }
        var provider = await providers.FindAsync(
            caller.TenantId,
            caller.RelationshipId,
            hosted.ProviderName,
            ct
        );
        // The same test the governed owner applies to a hosted provider: the platform's own active API-key row, at the adapter's fixed host, with a credential.
        if (
            provider is null
            || !provider.Active
            || provider.AuthMethod != "API_KEY"
            || provider.TenantId is not null
            || provider.IdentityUri is not null
            || provider.Endpoint is not null && provider.Endpoint != hosted.Endpoint
            || !provider.HasCredential
        )
        {
            logger.LogWarning(
                "A trial pass binding was refused: the provider row (found {Found}, active {Active}, method {Method}, tenant scoped {TenantScoped}, identity set {Identity}, endpoint set {Endpoint}, credential {Credential}) does not meet the hosted rule.",
                provider is not null,
                provider?.Active,
                provider?.AuthMethod,
                provider?.TenantId is not null,
                provider?.IdentityUri is not null,
                provider?.Endpoint is not null,
                provider?.HasCredential
            );
            throw new ConversationExecutionUnavailableException();
        }
        var operation = grant.Mandate["conversationOperation"]!;
        var rateDigest = AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    schemaVersion = "1.0",
                    currency = "INR",
                    rounding = "CEIL_COMPONENT_PER_MILLION",
                    inputPaisePerMillion = options.InputPaisePerMillion,
                    outputPaisePerMillion = options.OutputPaisePerMillion,
                },
                Json
            )
        );
        var model = options.Model!;
        var binding = JsonSerializer.SerializeToElement(
            new
            {
                bindingId = InferenceKindAdmission.NameBased(
                    $"waooaw:trial-pass-binding:{grant.Record.PassId:D}"
                ),
                providerId = hosted.ProviderName,
                providerIdentityUri = hosted.IdentityUri,
                adapter = hosted.Adapter,
                endpoint = hosted.Endpoint,
                model,
                modelDigest = PinDigest("HOSTED_MODEL_PIN", hosted.ProviderName, model),
                tokenizerDigest = PinDigest(
                    "HOSTED_TOKENIZER_FAMILY",
                    hosted.ProviderName,
                    ConversationInferenceBindingApprovalService.HostedTokenizerVersion
                ),
                tokenizerVersion = ConversationInferenceBindingApprovalService.HostedTokenizerVersion,
                region = options.Region,
                tier = options.Tier,
                languages = TrialPassInferenceOptions.Languages,
                domains = new[] { grant.Mandate["professionalType"]!.GetValue<string>() },
                planTiers = new[] { "TRIAL" },
                resolvedPlanTier = "TRIAL",
                mandatoryTiers = new[] { options.Tier },
                residencyRegions = new[] { options.Region },
                institutionalBoundary = true,
                configurationDigest = HostedInferenceProviders.ConfigurationDigest(
                    provider.Id,
                    provider.ProviderName,
                    provider.AuthMethod,
                    provider.Endpoint,
                    provider.IdentityUri,
                    provider.Scopes
                ),
                rateDigest,
                inputPaisePerMillion = options.InputPaisePerMillion,
                outputPaisePerMillion = options.OutputPaisePerMillion,
                systemPrompt = grant.PromptText,
                promptVersion = operation["promptPolicy"]!["version"]!.GetValue<string>(),
                promptDigest = grant.PromptDigest,
                promptWrapper = TrialModelPassService.PromptWrapper,
                modelPolicyDigest = operation["modelPolicy"]!["digest"]!.GetValue<string>(),
                expiresAt = grant.Record.ExpiresAt.UtcDateTime.ToString(
                    "yyyy-MM-dd'T'HH:mm:ss'Z'",
                    CultureInfo.InvariantCulture
                ),
            },
            Json
        );
        return (binding, options);
    }

    private static string PinDigest(string kind, string provider, string value) =>
        AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    schemaVersion = "1.0",
                    kind,
                    provider,
                    value,
                },
                Json
            )
        );

    private ConversationNotAccessibleException Refuse(string code)
    {
        logger.LogInformation("A trial pass inference call was refused with {Code}.", code);
        return new ConversationNotAccessibleException();
    }
}
