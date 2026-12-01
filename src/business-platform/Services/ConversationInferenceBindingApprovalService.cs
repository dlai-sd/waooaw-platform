// Implements: work-contracts/WC-134-runtime-generation-and-reconciliation-policy.md §3, §9.1
// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1, D9
// Constitutional basis: C-023, C-026, C-059, C-062, C-063
using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>The prompt artifact the binding carries; its digest must equal the digest the admitted skill declares.</summary>
public sealed record InferencePromptArtifactV1(string? SystemPrompt, string? Wrapper);

/// <summary>
/// What a Founder approves for one relationship and one admitted skill. The provider must be the platform's active
/// hosted provider; the model, region and tier must be inside the admitted model policy; the rates are the Founder's
/// approved rates (the platform holds no per-token rate record to derive them from).
/// </summary>
public sealed record ConversationInferenceApprovalRequest(
    string? SkillId,
    string? ProviderName,
    string? Model,
    string? Tier,
    string? Region,
    IReadOnlyList<string>? Languages,
    long InputPaisePerMillion,
    long OutputPaisePerMillion,
    DateTimeOffset ValidUntil,
    InferencePromptArtifactV1? PromptPolicy,
    JsonElement ModelPolicy,
    string? Reason
);

public sealed record ConversationInferenceApprovalResult(
    string Outcome,
    Guid BindingId,
    string BindingDigest,
    Guid ApprovalId,
    DateTimeOffset ExpiresAt,
    string SkillId,
    string ProviderName,
    string Model
);

public sealed record ConversationInferenceBindingView(
    Guid BindingId,
    string SkillId,
    string SkillVersion,
    int ConfigurationRevision,
    bool Active,
    string BindingDigest,
    string ProviderId,
    string Model,
    DateTimeOffset ExpiresAt,
    Guid ApprovalId,
    string? ApprovedBy,
    DateTimeOffset? ApprovedAt
);

public sealed class ConversationInferenceApprovalException(int status, string code, string message)
    : Exception(message)
{
    public int Status { get; } = status;
    public string Code { get; } = code;
}

/// <summary>
/// The one governed writer of the per-relationship inference binding the conversation inference owner requires. It
/// derives every coordinate the owner matches (admission, revision, contract, configuration revision, skill, prompt and
/// model-policy references) from the relationship's own records, verifies the submitted prompt and model-policy
/// artifacts against the digests the admitted skill declares, and stores the binding and its approval record through
/// the bp_owner function business.approve_conversation_inference_binding. The caller (a Founder with a fresh strong
/// sign-in) is authorised by the controller; nothing here is seeded from source.
/// </summary>
public sealed class ConversationInferenceBindingApprovalService(
    IDbContextFactory<EmploymentRelationshipDbContext> relationships,
    TimeProvider clock
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);
    private static readonly Regex Language = new(
        "^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?$",
        RegexOptions.CultureInvariant,
        TimeSpan.FromMilliseconds(100)
    );
    private static readonly string[] Wrappers =
    [
        "RAW_SYSTEM_DOUBLE_NEWLINE",
        "RAW_SYSTEM_CANONICAL_HISTORY_V1",
    ];

    public const int MaximumValidityDays = 90;

    public async Task<ConversationInferenceApprovalResult> ApproveAsync(
        Guid tenantId,
        Guid relationshipId,
        ConversationInferenceApprovalRequest request,
        string approvedBy,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var input = Validate(request, approvedBy, now);
        await using var db = await relationships.CreateDbContextAsync(ct);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT set_config('app.current_tenant_id',{tenantId.ToString("D")},true)",
            ct
        );

        var relationship =
            await db
                .EmploymentRelationships.AsNoTracking()
                .SingleOrDefaultAsync(
                    value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                    ct
                )
            ?? throw new ConversationInferenceApprovalException(
                404,
                "RELATIONSHIP_NOT_FOUND",
                "The relationship does not exist."
            );
        if (
            relationship.State
                is not (
                    EmploymentRelationshipState.Active
                    or EmploymentRelationshipState.TrialActive
                )
            || relationship.StoppedAt.HasValue
            || !relationship.ProfessionalAdmissionId.HasValue
            || !relationship.AcceptedContractId.HasValue
        )
            throw new ConversationInferenceApprovalException(
                409,
                "RELATIONSHIP_NOT_ACTIVE",
                "Only a running relationship with an accepted contract can be approved."
            );

        var admission = await db
            .AgentAdmissions.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == relationship.ProfessionalAdmissionId.Value
                    && value.State == AgentAdmissionState.Active,
                ct
            );
        var admissionRevision = admission is null
            ? null
            : await db
                .AgentAdmissionRevisions.AsNoTracking()
                .SingleOrDefaultAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.AdmissionId == admission.AdmissionId
                        && value.Revision == admission.CurrentRevision,
                    ct
                );
        var runtimeBinding = await db
            .AgentSkillRuntimeBindings.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.AdmissionId == relationship.ProfessionalAdmissionId.Value
                    && value.SkillId == input.SkillId
                    && value.SupersededAt == null,
                ct
            );
        var skill = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .SingleOrDefaultAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.SkillId == input.SkillId
                    && value.Status == "ACCEPTED",
                ct
            );
        if (
            admission?.AdmissionContentDigest is null
            || admission.ArtifactDigest is null
            || admissionRevision is null
            || runtimeBinding is null
            || skill is null
            || skill.SkillVersion != runtimeBinding.SkillVersion
            || skill.Applicability != "APPLICABLE"
            || skill.AuthorityState is not ("GRANTED" or "CONSTRAINED")
        )
            throw new ConversationInferenceApprovalException(
                409,
                "NO_ACTIVE_ADMITTED_SKILL",
                "The skill has no accepted, current binding to an active admission in this relationship."
            );

        var operation = AdmittedOperation(admissionRevision.AdmissionContentJson, skill);
        if (operation is null)
            throw new ConversationInferenceApprovalException(
                409,
                "SKILL_HAS_NO_CONVERSATION_OPERATION",
                "The admitted skill does not declare a PROFESSIONAL_RESPONSE conversation operation."
            );
        var (conversation, permittedActions) = operation.Value;
        if (
            !conversation.Matches(
                permittedActions,
                ["UNDECLARED_ACTION"],
                runtimeBinding.InputSchemaDigest,
                runtimeBinding.OutputSchemaDigest,
                runtimeBinding.PromptVersion,
                runtimeBinding.PromptDigest
            )
        )
            throw new ConversationInferenceApprovalException(
                409,
                "SKILL_HAS_NO_CONVERSATION_OPERATION",
                "The declared conversation operation does not match the skill's runtime binding."
            );

        var promptDigest = AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    schemaVersion = "1.0",
                    systemPrompt = input.Prompt.SystemPrompt,
                    wrapper = input.Prompt.Wrapper,
                },
                Json
            )
        );
        if (
            promptDigest != conversation.PromptPolicy.Digest
            || AgentAdmissionCanonicalizer.Digest(request.ModelPolicy)
                != conversation.ModelPolicy.Digest
        )
            throw new ConversationInferenceApprovalException(
                422,
                "ARTIFACT_DIGEST_MISMATCH",
                "The submitted prompt or model policy is not the artifact the admitted skill declares."
            );
        RequirePolicyAdmits(request.ModelPolicy, conversation.GovernedAction, input);

        var hosted = HostedInferenceProviders.ForProvider(input.ProviderName)!;
        var provider = await db
            .Database.SqlQuery<ProviderRow>(
                $"""
                SELECT id AS "Id", provider_name AS "ProviderName", auth_method AS "AuthMethod",
                    mcp_server_url AS "Endpoint", provider_identity_uri AS "IdentityUri",
                    scope_set AS "Scopes", active AS "Active",
                    active_credential_version_id IS NOT NULL AS "HasCredential"
                FROM business.provider_configs
                WHERE provider_name = {input.ProviderName} AND tenant_id IS NULL
                FOR SHARE
                """
            )
            .SingleOrDefaultAsync(ct);
        if (
            provider is null
            || !provider.Active
            || provider.AuthMethod != "API_KEY"
            || !provider.HasCredential
            || provider.IdentityUri is not null
            || provider.Endpoint is not null && provider.Endpoint != hosted.Endpoint
        )
            throw new ConversationInferenceApprovalException(
                409,
                "PROVIDER_NOT_ACTIVE",
                "The provider is not an active platform provider with a credential."
            );

        var configurationRevision = await db
            .RelationshipSkillDecisions.AsNoTracking()
            .CountAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                ct
            );
        var plan = relationship.State == EmploymentRelationshipState.TrialActive ? "TRIAL" : "HIRE";
        var identity = new Identity(
            tenantId,
            relationshipId,
            relationship.ProfessionalAdmissionId.Value,
            admission.CurrentRevision,
            configurationRevision,
            input.SkillId,
            skill.SkillVersion,
            runtimeBinding.PromptDigest,
            conversation.ModelPolicy.Digest
        );
        if (configurationRevision < 1 || admission.CurrentRevision < 1)
            throw new ConversationInferenceApprovalException(
                409,
                "NO_ACTIVE_ADMITTED_SKILL",
                "The relationship has no skill decision to approve against."
            );
        var bindingId =
            await db
                .Database.SqlQuery<Guid?>(
                    $"""
                    SELECT binding_id AS "Value" FROM business.conversation_inference_bindings
                    WHERE tenant_id={identity.TenantId} AND relationship_id={identity.RelationshipId}
                        AND admission_id={identity.AdmissionId} AND admission_revision={identity.AdmissionRevision}
                        AND configuration_revision={identity.ConfigurationRevision}
                        AND skill_id={identity.SkillId} AND skill_version={identity.SkillVersion}
                        AND prompt_digest={identity.PromptDigest}
                        AND model_policy_digest={identity.ModelPolicyDigest}
                    """
                )
                .SingleOrDefaultAsync(ct)
            ?? Guid.NewGuid();

        var rateDigest = AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    schemaVersion = "1.0",
                    currency = "INR",
                    rounding = "CEIL_COMPONENT_PER_MILLION",
                    inputPaisePerMillion = input.InputRate,
                    outputPaisePerMillion = input.OutputRate,
                },
                Json
            )
        );
        var binding = JsonSerializer.SerializeToElement(
            new
            {
                bindingId,
                providerId = hosted.ProviderName,
                providerIdentityUri = hosted.IdentityUri,
                adapter = hosted.Adapter,
                endpoint = hosted.Endpoint,
                model = input.Model,
                modelDigest = PinDigest("HOSTED_MODEL_PIN", hosted.ProviderName, input.Model),
                tokenizerDigest = PinDigest(
                    "HOSTED_TOKENIZER_FAMILY",
                    hosted.ProviderName,
                    HostedTokenizerVersion
                ),
                tokenizerVersion = HostedTokenizerVersion,
                region = input.Region,
                tier = input.Tier,
                languages = input.Languages,
                domains = new[] { admission.ProfessionalTypeId },
                planTiers = new[] { plan },
                resolvedPlanTier = plan,
                mandatoryTiers = new[] { input.Tier },
                residencyRegions = new[] { input.Region },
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
                inputPaisePerMillion = input.InputRate,
                outputPaisePerMillion = input.OutputRate,
                systemPrompt = input.Prompt.SystemPrompt,
                promptVersion = runtimeBinding.PromptVersion,
                promptDigest = runtimeBinding.PromptDigest,
                promptWrapper = input.Prompt.Wrapper,
                modelPolicyDigest = conversation.ModelPolicy.Digest,
                expiresAt = input.ValidUntil.ToString(
                    "yyyy-MM-dd'T'HH:mm:ss'Z'",
                    CultureInfo.InvariantCulture
                ),
            },
            Json
        );
        var bindingDigest = AgentAdmissionCanonicalizer.Digest(binding);
        var requestDigest = AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    tenantId,
                    relationshipId,
                    skillId = input.SkillId,
                    provider = hosted.ProviderName,
                    model = input.Model,
                    tier = input.Tier,
                    region = input.Region,
                    languages = input.Languages,
                    input.InputRate,
                    input.OutputRate,
                    validUntil = input.ValidUntil.ToString(
                        "yyyy-MM-dd'T'HH:mm:ss'Z'",
                        CultureInfo.InvariantCulture
                    ),
                    promptDigest,
                    modelPolicyDigest = conversation.ModelPolicy.Digest,
                },
                Json
            )
        );
        var approvalId = Guid.NewGuid();
        var approvedAt = now.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture);
        var evidenceDigest = AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    approvalId,
                    tenantId,
                    relationshipId,
                    bindingId,
                    bindingDigest,
                    requestDigest,
                    approvedBy,
                    approvedAt,
                },
                Json
            )
        );

        ApprovalRow row;
        try
        {
            row = await db
                .Database.SqlQuery<ApprovalRow>(
                    $"""
                    SELECT result_outcome AS "Outcome", result_binding_id AS "BindingId",
                        result_binding_digest AS "BindingDigest", result_evidence_id AS "ApprovalId",
                        result_expires_at AS "ExpiresAt"
                    FROM business.approve_conversation_inference_binding(
                        {tenantId}, {relationshipId}, {approvalId}, {bindingId},
                        {identity.AdmissionId}, {relationship.AcceptedContractId.Value},
                        {identity.ConfigurationRevision}, {identity.AdmissionRevision},
                        {admission.ProfessionalTypeId}, {admission.ProfessionalVersion},
                        {identity.SkillId}, {identity.SkillVersion},
                        {conversation.PromptPolicy.Ref}, {runtimeBinding.PromptVersion}, {identity.PromptDigest},
                        {conversation.ModelPolicy.Ref}, {conversation.ModelPolicy.Version}, {identity.ModelPolicyDigest},
                        {binding.GetRawText()}::jsonb, {bindingDigest}, {requestDigest}, {evidenceDigest},
                        {approvedBy}, {now}, {input.Reason})
                    """
                )
                .SingleAsync(ct);
        }
        catch (PostgresException failure)
            when (failure.SqlState == PostgresErrorCodes.UniqueViolation)
        {
            throw new ConversationInferenceApprovalException(
                409,
                "INFERENCE_BINDING_CONFLICT",
                "A different approval is already active for this skill; wait for it to expire or be deactivated."
            );
        }
        catch (PostgresException failure)
            when (failure.SqlState == PostgresErrorCodes.InvalidParameterValue)
        {
            throw new ConversationInferenceApprovalException(
                422,
                "INVALID_APPROVAL",
                "The approval was refused as malformed or already expired."
            );
        }
        await transaction.CommitAsync(ct);
        return new ConversationInferenceApprovalResult(
            row.Outcome,
            row.BindingId,
            row.BindingDigest,
            row.ApprovalId,
            row.ExpiresAt,
            input.SkillId,
            hosted.ProviderName,
            input.Model
        );
    }

    public async Task<IReadOnlyList<ConversationInferenceBindingView>> ListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        await using var db = await relationships.CreateDbContextAsync(ct);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT set_config('app.current_tenant_id',{tenantId.ToString("D")},true)",
            ct
        );
        var rows = await db
            .Database.SqlQuery<ListRow>(
                $"""
                SELECT binding.binding_id AS "BindingId", binding.skill_id AS "SkillId",
                    binding.skill_version AS "SkillVersion", binding.configuration_revision AS "ConfigurationRevision",
                    binding.active AS "Active", binding.binding_digest AS "BindingDigest",
                    binding.binding_json ->> 'providerId' AS "ProviderId", binding.binding_json ->> 'model' AS "Model",
                    (binding.binding_json ->> 'expiresAt')::timestamptz AS "ExpiresAt",
                    binding.approved_evidence_id AS "ApprovalId", approval.approved_by_subject AS "ApprovedBy",
                    approval.approved_at AS "ApprovedAt"
                FROM business.conversation_inference_bindings AS binding
                LEFT JOIN business.conversation_inference_binding_approvals AS approval
                    ON approval.tenant_id = binding.tenant_id AND approval.approval_id = binding.approved_evidence_id
                WHERE binding.tenant_id = {tenantId} AND binding.relationship_id = {relationshipId}
                ORDER BY binding.skill_id, binding.configuration_revision DESC
                """
            )
            .ToListAsync(ct);
        return rows.Select(value => new ConversationInferenceBindingView(
                value.BindingId,
                value.SkillId,
                value.SkillVersion,
                value.ConfigurationRevision,
                value.Active,
                value.BindingDigest,
                value.ProviderId,
                value.Model,
                value.ExpiresAt,
                value.ApprovalId,
                value.ApprovedBy,
                value.ApprovedAt
            ))
            .ToList();
    }

    internal const string HostedTokenizerVersion = "HOSTED_CONSERVATIVE_BYTES_V1";

    // A hosted provider publishes no weight or tokenizer artifact. These digests name the pinned provider and model
    // (and the conservative token estimate AI Runtime applies); they are not digests of weights.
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

    private sealed record ValidInput(
        string SkillId,
        string ProviderName,
        string Model,
        string Tier,
        string Region,
        string[] Languages,
        long InputRate,
        long OutputRate,
        DateTimeOffset ValidUntil,
        InferencePromptArtifactV1 Prompt,
        string? Reason
    );

    private sealed record Identity(
        Guid TenantId,
        Guid RelationshipId,
        Guid AdmissionId,
        int AdmissionRevision,
        int ConfigurationRevision,
        string SkillId,
        string SkillVersion,
        string PromptDigest,
        string ModelPolicyDigest
    );

    private static ValidInput Validate(
        ConversationInferenceApprovalRequest request,
        string approvedBy,
        DateTimeOffset now
    )
    {
        var hosted = HostedInferenceProviders.ForProvider(request.ProviderName);
        var tier = request.Tier ?? hosted?.DefaultTier;
        var languages = request
            .Languages?.Select(value => value.Trim())
            .Distinct(StringComparer.Ordinal)
            .Order(StringComparer.Ordinal)
            .ToArray();
        var validUntil = request.ValidUntil.ToUniversalTime();
        validUntil = new DateTimeOffset(
            validUntil.Year,
            validUntil.Month,
            validUntil.Day,
            validUntil.Hour,
            validUntil.Minute,
            validUntil.Second,
            TimeSpan.Zero
        );
        if (
            string.IsNullOrWhiteSpace(approvedBy)
            || approvedBy.Length > 254
            || string.IsNullOrWhiteSpace(request.SkillId)
            || request.SkillId.Length > 200
            || hosted is null
            || string.IsNullOrWhiteSpace(request.Model)
            || !Regex.IsMatch(
                request.Model,
                "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$",
                RegexOptions.CultureInvariant,
                TimeSpan.FromMilliseconds(100)
            )
            || tier is not ("MID" or "FRONTIER")
            || string.IsNullOrWhiteSpace(request.Region)
            || request.Region.Length > 32
            || languages is null
            || languages.Length is < 1 or > 20
            || languages.Any(value => !Language.IsMatch(value) || value.Length > 16)
            || request.InputPaisePerMillion is < 1 or > 1_000_000_000
            || request.OutputPaisePerMillion is < 1 or > 1_000_000_000
            || validUntil <= now
            || validUntil > now.AddDays(MaximumValidityDays)
            || request.PromptPolicy is null
            || string.IsNullOrWhiteSpace(request.PromptPolicy.SystemPrompt)
            || request.PromptPolicy.SystemPrompt.Length > 32_000
            || !Wrappers.Contains(request.PromptPolicy.Wrapper)
            || request.ModelPolicy.ValueKind != JsonValueKind.Object
            || request.Reason is { Length: > 500 }
        )
            throw new ConversationInferenceApprovalException(
                422,
                "INVALID_APPROVAL",
                "The approval request is incomplete or outside the allowed bounds."
            );
        return new ValidInput(
            request.SkillId,
            hosted.ProviderName,
            request.Model,
            tier,
            request.Region,
            languages,
            request.InputPaisePerMillion,
            request.OutputPaisePerMillion,
            validUntil,
            request.PromptPolicy,
            string.IsNullOrWhiteSpace(request.Reason) ? null : request.Reason.Trim()
        );
    }

    private static void RequirePolicyAdmits(
        JsonElement policy,
        string governedAction,
        ValidInput input
    )
    {
        static bool Lists(JsonElement policy, string name, string value) =>
            policy.TryGetProperty(name, out var list)
            && list.ValueKind == JsonValueKind.Array
            && list.EnumerateArray()
                .Any(item => item.ValueKind == JsonValueKind.String && item.GetString() == value);
        static bool Bound(JsonElement policy, string name, long maximum) =>
            policy.TryGetProperty(name, out var value)
            && value.ValueKind == JsonValueKind.Number
            && value.TryGetInt64(out var number)
            && number >= 1
            && number <= maximum;
        if (
            !Lists(policy, "permittedActions", governedAction)
            || !Lists(policy, "allowedTiers", input.Tier)
            || !Lists(policy, "allowedProviders", input.ProviderName)
            || !Lists(policy, "allowedRegions", input.Region)
            || !Lists(policy, "allowedModels", input.Model)
            || !policy.TryGetProperty("allowedFallbacks", out var fallbacks)
            || fallbacks.ValueKind != JsonValueKind.Array
            || fallbacks.GetArrayLength() != 0
            || !Bound(policy, "maximumPromptTokens", 8192)
            || !Bound(policy, "maximumOutputTokens", 2048)
            || !Bound(policy, "attemptTimeoutSeconds", 30)
        )
            throw new ConversationInferenceApprovalException(
                422,
                "POLICY_DOES_NOT_ADMIT",
                "The admitted model policy does not allow this provider, model, region, tier or action."
            );
    }

    private static (
        ConversationOperationBindingV1 Operation,
        string[] PermittedActions
    )? AdmittedOperation(string admissionContentJson, RelationshipSkillConfiguration skill)
    {
        using var document = JsonDocument.Parse(admissionContentJson);
        var admitted = document
            .RootElement.GetProperty("skillManifest")
            .EnumerateArray()
            .SingleOrDefault(value =>
                value.GetProperty("skillId").GetString() == skill.SkillId
                && value.GetProperty("skillVersion").GetString() == skill.SkillVersion
            );
        if (
            admitted.ValueKind == JsonValueKind.Undefined
            || !admitted.TryGetProperty("conversationOperation", out var operationJson)
        )
            return null;
        try
        {
            var operation = ConversationOperationBindingV1.Parse(operationJson);
            return operation.Kind == "PROFESSIONAL_RESPONSE"
                ? (
                    operation,
                    admitted
                        .GetProperty("constitutionalActions")
                        .EnumerateArray()
                        .Select(value => value.GetString()!)
                        .ToArray()
                )
                : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private sealed class ProviderRow
    {
        public Guid Id { get; init; }
        public string ProviderName { get; init; } = "";
        public string AuthMethod { get; init; } = "";
        public string? Endpoint { get; init; }
        public string? IdentityUri { get; init; }
        public string[] Scopes { get; init; } = [];
        public bool Active { get; init; }
        public bool HasCredential { get; init; }
    }

    private sealed class ApprovalRow
    {
        public string Outcome { get; init; } = "";
        public Guid BindingId { get; init; }
        public string BindingDigest { get; init; } = "";
        public Guid ApprovalId { get; init; }
        public DateTimeOffset ExpiresAt { get; init; }
    }

    private sealed class ListRow
    {
        public Guid BindingId { get; init; }
        public string SkillId { get; init; } = "";
        public string SkillVersion { get; init; } = "";
        public int ConfigurationRevision { get; init; }
        public bool Active { get; init; }
        public string BindingDigest { get; init; } = "";
        public string ProviderId { get; init; } = "";
        public string Model { get; init; } = "";
        public DateTimeOffset ExpiresAt { get; init; }
        public Guid ApprovalId { get; init; }
        public string? ApprovedBy { get; init; }
        public DateTimeOffset? ApprovedAt { get; init; }
    }
}
