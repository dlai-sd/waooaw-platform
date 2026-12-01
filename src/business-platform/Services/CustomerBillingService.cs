// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R007, WC186-R008, WC186-R014
// Constitutional basis: C-023, C-026, C-038, C-059, C-063, C-088, C-090

using System.Text.Json;
using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>A customer billing request that is refused with one plain code and HTTP status; nothing was changed.</summary>
public sealed class CustomerBillingException(int status, string code, string detail)
    : Exception(code)
{
    public int Status { get; } = status;
    public string Code { get; } = code;
    public string Detail { get; } = detail;
}

public sealed record CustomerBillingAccess(
    Guid TenantId,
    Guid ParticipantId,
    string ActorSubject,
    string CorrelationId
);

public sealed record CustomerBillingChange(
    string Kind,
    string? TargetPackageCode,
    IReadOnlyList<string>? ComponentIds
);

public sealed record CustomerBillingProfileInput(
    string? LegalName,
    string? Gstin,
    string? Address,
    string? StateCode
);

/// <summary>What billing says about a Hire that the relationship state does not: it is paused until a date, or ending on a date.</summary>
public sealed record CommercialLifecycle(string State, DateTimeOffset? Until)
{
    public const string Paused = "PAUSED";
    public const string Ending = "ENDING";
}

/// <summary>
/// What a paying customer sees of billing and may do about it. Membership and role come from the relationship
/// participants; every figure comes from the billing owner over the signed workload path, and the customer's token
/// is never sent to it. The account owner (the relationship's Employer) pays, changes, pauses and terminates;
/// any other participant only reads.
/// </summary>
public sealed class CustomerBillingService(
    EmploymentRelationshipService relationships,
    ICustomerBillingGateway billing,
    IProfessionalCatalog catalog,
    PackageCatalogService packages,
    RelationshipEvidenceService evidence
)
{
    public const string SchemaVersion = "1.0";
    public const int MaximumRelationships = 50;
    public const string BillingUnavailable =
        "Billing did not answer. Nothing was changed; please try again in a moment.";

    private static readonly IReadOnlyDictionary<string, string> CommandKinds = new Dictionary<
        string,
        string
    >(StringComparer.Ordinal)
    {
        ["PAUSE"] = "PAUSE_RELATIONSHIP",
        ["RESUME"] = "RESUME_RELATIONSHIP",
        ["TERMINATE"] = "TERMINATE_RELATIONSHIP",
        ["UPGRADE"] = "UPGRADE_PACKAGE",
        ["DOWNGRADE"] = "DOWNGRADE_PACKAGE",
    };

    private static readonly IReadOnlyDictionary<string, string> Reasons = new Dictionary<
        string,
        string
    >(StringComparer.Ordinal)
    {
        ["NO_ACTIVE_PERIOD"] =
            "Your plan is not running right now, so this change is not available.",
        ["TARGET_PACKAGE_UNKNOWN"] = "That plan is not available.",
        ["TARGET_PACKAGE_UNCHANGED"] = "You are already on that plan.",
        ["TARGET_PACKAGE_NOT_DEARER"] = "That plan costs less. Choose a downgrade instead.",
        ["TARGET_PACKAGE_NOT_CHEAPER"] = "That plan costs more. Choose an upgrade instead.",
        ["COMPONENT_NOT_IN_PACKAGE"] = "Part of your selection is not in your plan.",
        ["RELATIONSHIP_TERMINATED"] = "This Hire has ended.",
        ["RELATIONSHIP_TERMINATING"] = "This Hire is already ending, so it will not renew.",
        ["POLICY_ABSENT"] = "Plan changes are paused while billing rules are being set up.",
    };

    private static readonly HashSet<EmploymentRelationshipState> HiredStates =
    [
        EmploymentRelationshipState.Configuring,
        EmploymentRelationshipState.ContractPendingAcceptance,
        EmploymentRelationshipState.ContractAcceptedPendingPayment,
        EmploymentRelationshipState.ActivationPending,
        EmploymentRelationshipState.Active,
        EmploymentRelationshipState.Paused,
        EmploymentRelationshipState.StoppedEmergency,
        EmploymentRelationshipState.Terminated,
    ];

    public async Task<JsonObject> OverviewAsync(CustomerBillingAccess access, CancellationToken ct)
    {
        var page = await relationships.ListAuthorizedAsync(
            access.TenantId,
            access.ParticipantId,
            null,
            MaximumRelationships,
            ct
        );
        var hires = new JsonArray();
        foreach (
            var relationship in page
                .Items.Where(item => HiredStates.Contains(item.Relationship.State))
                .Select(item => item.Relationship)
        )
        {
            var role = await relationships.GetActiveRoleAsync(
                access.TenantId,
                relationship.RelationshipId,
                access.ParticipantId,
                ct
            );
            if (role is null)
                continue;
            var caller = Caller(access, relationship.RelationshipId, role.Value);
            var owner = role == RelationshipParticipantRole.Employer;
            var summary = await billing.GetBillingAsync(caller, ct);
            var started = summary is { } read && StateOf(read) != "NOT_STARTED";
            if (
                !started
                && summary is not null
                && relationship.State == EmploymentRelationshipState.Terminated
            )
                continue;
            var projection = started ? await billing.GetProjectionAsync(caller, ct) : null;
            hires.Add(
                new JsonObject
                {
                    ["relationshipId"] = relationship.RelationshipId,
                    ["agentName"] =
                        catalog.GetDisclosure(relationship.ProfessionalType)?.DisplayName
                        ?? relationship.ProfessionalType,
                    ["relationshipState"] = RelationshipStateCodec.ToDatabase(relationship.State),
                    ["canManage"] = owner,
                    ["billingAvailable"] = summary is not null,
                    ["billing"] = summary is { } available ? Shape(available, owner) : null,
                    ["allowance"] = projection is { } usage ? Allowance(usage) : null,
                }
            );
        }
        var documents = await billing.ListDocumentsAsync(
            access.TenantId,
            access.ActorSubject,
            access.CorrelationId,
            ct
        );
        return new JsonObject
        {
            ["schemaVersion"] = SchemaVersion,
            ["hires"] = hires,
            ["documentsAvailable"] = documents is not null,
            ["documents"] = documents is { } list ? Documents(list) : new JsonArray(),
        };
    }

    /// <summary>
    /// Billing's own word on which of these Hires are paused or ending, read over the same signed path as the billing
    /// page; a Hire billing does not report, or cannot be reached for, is simply absent and keeps its relationship state.
    /// </summary>
    public async Task<IReadOnlyDictionary<Guid, CommercialLifecycle>> CommercialLifecyclesAsync(
        CustomerBillingAccess access,
        IReadOnlyCollection<Guid> relationshipIds,
        CancellationToken ct
    )
    {
        var callers = new List<CustomerBillingCaller>();
        foreach (var relationshipId in relationshipIds.Distinct())
        {
            var role = await relationships.GetActiveRoleAsync(
                access.TenantId,
                relationshipId,
                access.ParticipantId,
                ct
            );
            if (role is not null)
                callers.Add(Caller(access, relationshipId, role.Value));
        }
        var summaries = await Task.WhenAll(
            callers.Select(async caller =>
                (caller, summary: await billing.GetBillingAsync(caller, ct))
            )
        );
        var lifecycles = new Dictionary<Guid, CommercialLifecycle>();
        foreach (var (caller, summary) in summaries)
            if (summary is { } read && LifecycleOf(read) is { } lifecycle)
                lifecycles[caller.RelationshipId] = lifecycle;
        return lifecycles;
    }

    internal static CommercialLifecycle? LifecycleOf(JsonElement summary) =>
        StateOf(summary) switch
        {
            "PAUSED" => new CommercialLifecycle(
                CommercialLifecycle.Paused,
                Moment(summary, "pauseEndsAt")
            ),
            "TERMINATING" => new CommercialLifecycle(
                CommercialLifecycle.Ending,
                summary.TryGetProperty("termination", out var termination)
                    ? Moment(termination, "endsAt")
                    : null
            ),
            _ => null,
        };

    private static DateTimeOffset? Moment(JsonElement element, string name) =>
        DateTimeOffset.TryParse(
            Text(element, name),
            System.Globalization.CultureInfo.InvariantCulture,
            System.Globalization.DateTimeStyles.AssumeUniversal,
            out var moment
        )
            ? moment
            : null;

    public async Task<JsonObject> DocumentAsync(
        CustomerBillingAccess access,
        Guid documentId,
        CancellationToken ct
    )
    {
        var read =
            await billing.GetDocumentAsync(
                access.TenantId,
                access.ActorSubject,
                access.CorrelationId,
                documentId,
                ct
            )
            ?? throw new CustomerBillingException(
                404,
                "DOCUMENT_NOT_FOUND",
                "That document was not found."
            );
        if (
            !read.TryGetProperty("document", out var document)
            || !read.TryGetProperty("readable", out var readable)
        )
            throw new CustomerBillingException(
                404,
                "DOCUMENT_NOT_FOUND",
                "That document was not found."
            );
        return new JsonObject
        {
            ["documentNumber"] = Text(document, "documentNumber"),
            ["documentKind"] = Text(document, "documentKind"),
            ["contentType"] = Text(readable, "contentType"),
            ["body"] = Text(readable, "body"),
        };
    }

    public async Task<JsonObject> ProfileAsync(CustomerBillingAccess access, CancellationToken ct)
    {
        var read =
            await billing.GetProfileAsync(
                access.TenantId,
                access.ParticipantId,
                access.ActorSubject,
                access.CorrelationId,
                ct
            ) ?? throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
        return ProfileBody(read);
    }

    public async Task<JsonObject> SaveProfileAsync(
        CustomerBillingAccess access,
        CustomerBillingProfileInput input,
        CancellationToken ct
    )
    {
        var body = new JsonObject
        {
            ["address"] = input.Address,
            ["gstin"] = input.Gstin,
            ["legalName"] = input.LegalName ?? string.Empty,
            ["stateCode"] = input.StateCode ?? string.Empty,
        }.ToJsonString();
        var written =
            await billing.PutProfileAsync(
                access.TenantId,
                access.ParticipantId,
                access.ActorSubject,
                access.CorrelationId,
                body,
                ct
            ) ?? throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
        if (written.Status == 200 && written.Body is { } saved)
            return ProfileBody(saved);
        if (
            written.ProblemCode is { } code
            && ProfileRefusals.TryGetValue(code, out var refusal)
            && written.Status is 409 or 422
        )
            throw new CustomerBillingException(written.Status, code, refusal);
        throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
    }

    private static JsonObject ProfileBody(JsonElement read)
    {
        JsonNode? profile = null;
        if (
            read.TryGetProperty("profile", out var stored)
            && stored.ValueKind == JsonValueKind.Object
        )
            profile = new JsonObject
            {
                ["legalName"] = Text(stored, "legalName"),
                ["gstin"] = Text(stored, "gstin"),
                ["address"] = Text(stored, "address"),
                ["stateCode"] = Text(stored, "stateCode"),
                ["updatedAt"] = Text(stored, "updatedAt"),
            };
        return new JsonObject { ["schemaVersion"] = SchemaVersion, ["profile"] = profile };
    }

    private static readonly IReadOnlyDictionary<string, string> ProfileRefusals = new Dictionary<
        string,
        string
    >(StringComparer.Ordinal)
    {
        ["LEGAL_NAME_REQUIRED"] = "Enter the name your invoice should carry.",
        ["LEGAL_NAME_INVALID"] = "That name cannot be used on an invoice.",
        ["STATE_INVALID"] = "Choose your state.",
        ["GSTIN_INVALID"] = "That GSTIN is not valid. Check it or leave it empty.",
        ["GSTIN_STATE_MISMATCH"] = "That GSTIN does not belong to the state you chose.",
        ["ADDRESS_INVALID"] = "That address cannot be used on an invoice.",
        ["BILLING_PROFILE_INVALID"] = "The billing details could not be understood.",
        ["PROFILE_NOT_OWNED"] = "These billing details cannot be changed from this account.",
    };

    public async Task<JsonObject> ConsequenceAsync(
        CustomerBillingAccess access,
        Guid relationshipId,
        CustomerBillingChange change,
        CancellationToken ct
    )
    {
        var caller = await OwnerCallerAsync(access, relationshipId, ct);
        var kind = CommandKind(change);
        var consequence =
            await billing.PreviewAsync(
                caller,
                kind,
                change.TargetPackageCode,
                change.ComponentIds,
                ct
            ) ?? throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
        return Humanized(JsonNode.Parse(consequence.GetRawText())!.AsObject());
    }

    public async Task<JsonObject> ChangeAsync(
        CustomerBillingAccess access,
        Guid relationshipId,
        Guid idempotencyKey,
        CustomerBillingChange change,
        bool acknowledged,
        CancellationToken ct
    )
    {
        var caller = await OwnerCallerAsync(access, relationshipId, ct);
        var kind = CommandKind(change);
        if (!acknowledged)
            throw new CustomerBillingException(
                400,
                "CONSEQUENCE_NOT_ACKNOWLEDGED",
                "Please read what will happen and confirm it before we make this change."
            );
        var projection = await billing.GetProjectionAsync(caller, ct);
        var version =
            projection is { } read
            && read.TryGetProperty("projectionVersion", out var value)
            && value.ValueKind == JsonValueKind.String
                ? value.GetString()!
                : null;
        // A termination never waits for a current projection (the billing owner allows it in any state); every other change does.
        if (version is null && kind != "TERMINATE_RELATIONSHIP")
            throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
        var result =
            await billing.SubmitAsync(
                caller,
                idempotencyKey,
                version ?? "none",
                kind,
                change.TargetPackageCode,
                change.ComponentIds,
                ct
            ) ?? throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
        if (result.Status == "CONFLICT")
            throw new CustomerBillingException(
                409,
                "BILLING_CHANGED",
                "Your billing changed while you were looking at this. Please look again before confirming."
            );
        var outcome = result.Outcome;
        var response = new JsonObject
        {
            ["schemaVersion"] = SchemaVersion,
            ["commandId"] = result.CommandId == Guid.Empty ? null : result.CommandId,
            ["commandKind"] = kind,
            ["status"] = result.Status,
            ["replayed"] = result.Replayed,
            ["effectiveAt"] = Pass(outcome, "effectiveAt"),
            ["creditFeePaise"] = Pass(outcome, "creditFeePaise"),
            ["refundFeePaise"] = Pass(outcome, "refundFeePaise"),
            ["proratedFeeDifferencePaise"] = Pass(outcome, "proratedFeeDifferencePaise"),
            ["exportAvailableUntil"] = Pass(outcome, "exportAvailableUntil"),
        };
        var reason = outcome is { } resolved ? Text(resolved, "blockedReason") : result.ProblemCode;
        if (!string.IsNullOrEmpty(reason))
            response["blockedReason"] = Reason(reason);
        return response;
    }

    public async Task<JsonObject> PlansAsync(
        CustomerBillingAccess access,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        await OwnerCallerAsync(access, relationshipId, ct);
        var relationship =
            await relationships.GetAsync(access.TenantId, relationshipId, ct) ?? throw NotFound();
        var plans = new JsonArray();
        if (relationship.ProfessionalVersion is { } version)
            try
            {
                var listed = await packages.ListAsync(
                    access.TenantId,
                    access.ActorSubject,
                    relationship.ProfessionalType,
                    version,
                    null,
                    PackageCatalogService.MaximumLimit,
                    access.CorrelationId,
                    ct
                );
                foreach (var item in listed.Items)
                    plans.Add(
                        new JsonObject
                        {
                            ["packageCode"] = item.PackageCode,
                            ["displayName"] = item.DisplayName,
                            ["priceInclGstPaise"] = item.PriceInclGstPaise,
                            ["billingPeriodDays"] = item.BillingPeriodDays,
                        }
                    );
            }
            catch (Exception exception)
                when (exception
                        is PackageCatalogUnavailableException
                            or PackageCatalogCursorException
                )
            {
                throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
            }
        return new JsonObject { ["schemaVersion"] = SchemaVersion, ["plans"] = plans };
    }

    public async Task<JsonObject> ExportAsync(
        CustomerBillingAccess access,
        Guid relationshipId,
        Guid idempotencyKey,
        string purpose,
        CancellationToken ct
    )
    {
        var role =
            await relationships.GetActiveRoleAsync(
                access.TenantId,
                relationshipId,
                access.ParticipantId,
                ct
            ) ?? throw NotFound();
        var summary =
            await billing.GetBillingAsync(Caller(access, relationshipId, role), ct)
            ?? throw new CustomerBillingException(503, "BILLING_UNAVAILABLE", BillingUnavailable);
        var window = summary.TryGetProperty("exportWindow", out var read) ? read : default;
        var state = window.ValueKind == JsonValueKind.Object ? Text(window, "state") : null;
        var until =
            window.ValueKind == JsonValueKind.Object ? Text(window, "availableUntil") : null;
        if (state == "CLOSED")
            throw new CustomerBillingException(
                410,
                "EXPORT_WINDOW_CLOSED",
                $"The export of this ended Hire was available for 90 days, until {until}. That time has passed."
            );
        var result = await evidence.CreateExportAsync(
            access.TenantId,
            relationshipId,
            access.ParticipantId,
            idempotencyKey,
            purpose,
            ct
        );
        return new JsonObject
        {
            ["schemaVersion"] = SchemaVersion,
            ["exportId"] = result.ExportId,
            ["status"] = result.Status,
            ["downloadUrl"] = DownloadPath(relationshipId, result.ExportId),
            ["downloadLinkExpiresAt"] = result.ExpiresAt,
            ["exportAvailableUntil"] = until,
            ["documentSha256"] = result.DocumentSha256,
            ["replayed"] = result.Replayed,
        };
    }

    /// <summary>The customer fetches the export through their signed-in session; the signed link is for API clients.</summary>
    public static string DownloadPath(Guid relationshipId, Guid exportId) =>
        $"/api/billing/relationships/{relationshipId:D}/evidence-exports/{exportId:D}";

    public async Task<JsonObject> GetExportAsync(
        CustomerBillingAccess access,
        Guid relationshipId,
        Guid exportId,
        CancellationToken ct
    )
    {
        RelationshipEvidenceExportResult? result;
        try
        {
            result = await evidence.GetExportAsync(
                access.TenantId,
                relationshipId,
                access.ParticipantId,
                exportId,
                ct
            );
        }
        catch (KeyNotFoundException)
        {
            throw NotFound();
        }
        if (result is null)
            throw NotFound();
        return new JsonObject
        {
            ["schemaVersion"] = SchemaVersion,
            ["exportId"] = result.ExportId,
            ["status"] = result.Status,
            ["documentSha256"] = result.DocumentSha256,
            ["document"] = JsonNode.Parse(result.DocumentJson),
        };
    }

    private async Task<CustomerBillingCaller> OwnerCallerAsync(
        CustomerBillingAccess access,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var role =
            await relationships.GetActiveRoleAsync(
                access.TenantId,
                relationshipId,
                access.ParticipantId,
                ct
            ) ?? throw NotFound();
        if (role != RelationshipParticipantRole.Employer)
            throw new CustomerBillingException(
                403,
                "ONLY_THE_ACCOUNT_OWNER",
                "Only the account owner who hired this agent can change, pause or end the plan."
            );
        return Caller(access, relationshipId, role);
    }

    private static CustomerBillingException NotFound() =>
        new(404, "RELATIONSHIP_NOT_FOUND", "That Hire was not found.");

    private static CustomerBillingCaller Caller(
        CustomerBillingAccess access,
        Guid relationshipId,
        RelationshipParticipantRole role
    ) =>
        new(
            access.TenantId,
            relationshipId,
            access.ActorSubject,
            RelationshipRoleCodec.ToDatabase(role),
            access.CorrelationId
        );

    private static string CommandKind(CustomerBillingChange change)
    {
        if (!CommandKinds.TryGetValue(change.Kind, out var kind))
            throw new CustomerBillingException(
                400,
                "CHANGE_NOT_SUPPORTED",
                "That change is not supported."
            );
        var needsTarget = kind is "UPGRADE_PACKAGE" or "DOWNGRADE_PACKAGE";
        if (needsTarget != !string.IsNullOrWhiteSpace(change.TargetPackageCode))
            throw new CustomerBillingException(
                400,
                "CHANGE_NOT_SUPPORTED",
                needsTarget ? "Choose the plan to change to." : "This change does not take a plan."
            );
        return kind;
    }

    private static string? StateOf(JsonElement summary) =>
        summary.ValueKind == JsonValueKind.Object ? Text(summary, "state") : null;

    private static string? Text(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object
        && element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static JsonNode? Pass(JsonElement? outcome, string name) =>
        outcome is { ValueKind: JsonValueKind.Object } root
        && root.TryGetProperty(name, out var value)
        && value.ValueKind != JsonValueKind.Null
            ? JsonNode.Parse(value.GetRawText())
            : null;

    private static string Reason(string code) =>
        Reasons.TryGetValue(code, out var words)
            ? words
            : "This change is not available right now.";

    /// <summary>The billing owner's figures as the page shows them; only the account owner receives the order a payment needs.</summary>
    private static JsonNode Shape(JsonElement summary, bool owner)
    {
        var shaped = JsonNode.Parse(summary.GetRawText())!.AsObject();
        if (!owner && shaped["renewal"] is JsonObject renewal)
            renewal["order"] = null;
        return shaped;
    }

    private static JsonObject Allowance(JsonElement projection)
    {
        var result = new JsonObject
        {
            ["used"] = Text(projection, "actuals"),
            ["left"] = Text(projection, "allowance"),
            ["components"] = new JsonArray(),
        };
        if (
            projection.TryGetProperty("wallet", out var wallet)
            && wallet.ValueKind == JsonValueKind.Object
            && wallet.TryGetProperty("components", out var components)
            && components.ValueKind == JsonValueKind.Array
        )
            result["components"] = JsonNode.Parse(components.GetRawText());
        return result;
    }

    private static JsonArray Documents(JsonElement list)
    {
        var items = new JsonArray();
        if (
            list.ValueKind != JsonValueKind.Object
            || !list.TryGetProperty("documents", out var documents)
            || documents.ValueKind != JsonValueKind.Array
        )
            return items;
        foreach (var document in documents.EnumerateArray())
            items.Add(
                new JsonObject
                {
                    ["documentId"] = Text(document, "documentId"),
                    ["documentNumber"] = Text(document, "documentNumber"),
                    ["documentKind"] = Text(document, "documentKind"),
                    ["issuedAt"] = Text(document, "issuedAt"),
                    ["totalPaise"] =
                        document.TryGetProperty("totalPaise", out var total)
                        && total.ValueKind == JsonValueKind.Number
                            ? JsonNode.Parse(total.GetRawText())
                            : null,
                    ["originalDocumentId"] = Text(document, "originalDocumentId"),
                }
            );
        return items;
    }

    private static JsonObject Humanized(JsonObject consequence)
    {
        if (
            consequence["blockedReason"] is JsonValue reason
            && reason.TryGetValue(out string? code)
        )
            consequence["blockedReasonText"] = Reason(code);
        return consequence;
    }
}
