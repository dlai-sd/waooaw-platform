// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R013, R014
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-055

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record SeedPlanItem(
    string Key,
    string Kind,
    string? LevelId,
    string Title,
    string? Body
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record SeedOperationRequest(
    Guid RelationshipId,
    IReadOnlyList<string>? Labels,
    IReadOnlyList<SeedPlanItem>? Items,
    bool? ExpectProfileGate = null
);

public sealed record SeededPlanItem(
    int Number,
    Guid ItemId,
    string Kind,
    string Title,
    int VersionNo
);

public sealed record SeedOperationResult(
    Guid TenantId,
    int LabelsConfirmed,
    int ItemsStored,
    IReadOnlyList<SeededPlanItem> Items
);

public sealed record RecordedOutboundMessage(long Sequence, string Text, DateTimeOffset RecordedAt);

/// <summary>A refusal the acceptance route turns into a problem response.</summary>
public sealed class AcceptanceSeedException(int status, string code) : Exception(code)
{
    public int Status { get; } = status;
    public string Code { get; } = code;
}

/// <summary>
/// Writes the business profile and a small plan for one synthetic customer through the same operation commands the
/// agent and the customer use, and reads back the text the platform recorded for WhatsApp. It exists only where the
/// environment is local or demo, only for a tenant registered to the named run, and never for a real customer.
/// </summary>
public sealed class AcceptanceOperationSeeder(
    ISyntheticAcceptanceRegistry registry,
    EmploymentRelationshipService relationships,
    AgentOperationService operation,
    IDbContextFactory<ConversationStoreDbContext> conversations,
    IConfiguration configuration,
    WorkflowTenantScope? tenantScope = null
)
{
    public const int MaximumLabels = 8;
    public const int MaximumItems = 5;
    public const int MaximumMessages = 50;
    public const string OriginPrefix = "SYNTHETIC:";
    public const string ActorPrefix = "ACCEPTANCE:";

    public static bool SeedingAllowedIn(string? environment) => environment is "local" or "demo";

    public bool SeedingAllowed =>
        SeedingAllowedIn(configuration["IdentityEnvironment:Environment"]);

    private async Task RequireRunTenantAsync(string runId, Guid tenantId, CancellationToken ct)
    {
        if (!SeedingAllowed)
            throw new AcceptanceSeedException(404, "ACCEPTANCE_OPERATION_SEED_DISABLED");
        if (
            !string.Equals(
                await registry.FindTenantRunAsync(tenantId, ct),
                runId,
                StringComparison.Ordinal
            )
        )
            throw new AcceptanceSeedException(403, "ACCEPTANCE_TENANT_NOT_IN_RUN");
    }

    public async Task<SeedOperationResult> SeedAsync(
        string runId,
        SeedOperationRequest request,
        CancellationToken ct
    )
    {
        if (!SeedingAllowed)
            throw new AcceptanceSeedException(404, "ACCEPTANCE_OPERATION_SEED_DISABLED");
        var labels = request.Labels ?? [];
        var items = request.Items ?? [];
        if (labels.Count > MaximumLabels || items.Count > MaximumItems)
            throw new AcceptanceSeedException(400, "ACCEPTANCE_REQUEST_INVALID");
        // The tenant is found server-side among the tenants labelled for this run, so a relationship of any other tenant,
        // and any real customer, can never be named; the web never exposes a tenant or participant identifier.
        // Row security hides every tenant table unless the tenant is declared, and this route has no customer request tenant,
        // so each lookup and the seeding itself run inside the tenant scope of a tenant already proven to belong to the run.
        Guid? tenantId = null;
        foreach (var candidate in await registry.FindRunTenantsAsync(runId, ct))
        {
            using var candidateScope = tenantScope?.Begin(candidate);
            if (await relationships.GetAsync(candidate, request.RelationshipId, ct) is not null)
            {
                tenantId = candidate;
                break;
            }
        }
        if (tenantId is not { } tenant)
            throw new AcceptanceSeedException(403, "ACCEPTANCE_TENANT_NOT_IN_RUN");
        using var seedScope = tenantScope?.Begin(tenant);
        var caller = new OperationCaller(
            tenant,
            request.RelationshipId,
            Guid.Empty,
            ActorPrefix + runId,
            WorkbenchAudiences.FromRole(RelationshipParticipantRole.RelationshipManager),
            new WorkbenchContext(
                tenant,
                request.RelationshipId,
                ActorPrefix + runId,
                Guid.Empty,
                RelationshipParticipantRole.RelationshipManager,
                WorkbenchAudiences.FromRole(RelationshipParticipantRole.RelationshipManager),
                Guid.NewGuid().ToString("D")
            )
        );
        var frame = await operation.GetFrameAsync(caller, null, ct);
        if (!frame.ModesDeclared)
            throw new AcceptanceSeedException(409, "ACCEPTANCE_AGENT_DECLARES_NO_OPERATION");
        var declaration = frame;
        var origin = OriginPrefix + runId;
        var confirmed = 0;
        if (labels.Count > 0)
        {
            // The seed fills every required field of the shared list from the first title, so the profile can reach READY.
            var seedTitle = labels[0];
            await operation.ProposeAsync(
                caller,
                ProfileFieldCatalog
                    .Fields.Where(field => field.Required)
                    .Select(
                        (field, index) =>
                            new OperationProposal(
                                $"seed-label-{index + 1}",
                                OperationVocabulary.Kinds.ProfileLabel,
                                null,
                                null,
                                null,
                                $"{field.Label}: {seedTitle}",
                                null,
                                null,
                                null,
                                origin,
                                "Synthetic acceptance seed.",
                                1,
                                null,
                                null,
                                ProfileFieldCatalog.PayloadFor(field)
                            )
                    )
                    .ToArray(),
                ct
            );
            foreach (
                var label in (
                    await operation.ListAsync(caller, OperationVocabulary.Kinds.ProfileLabel, ct)
                ).Where(label => label.State == OperationVocabulary.States.Inferred)
            )
            {
                await operation.ConfirmLabelAsync(caller, label.ItemId, null, null, ct);
                confirmed++;
            }
            foreach (var platform in declaration.Platforms)
                await operation.AnswerPlatformAsync(
                    caller,
                    platform.PlatformId,
                    OperationVocabulary.Presence.NotPresent,
                    null,
                    ct
                );
        }
        var stored = 0;
        if (items.Count > 0)
        {
            var firstLevel = declaration.PlanLevels.FirstOrDefault()?.LevelId;
            var platformId = declaration.Platforms.FirstOrDefault()?.PlatformId;
            var proposals = new List<OperationProposal>();
            foreach (var item in items)
            {
                var isContent = item.Kind == OperationVocabulary.Kinds.Content;
                if (!isContent && item.Kind != OperationVocabulary.Kinds.PlanNode)
                    throw new AcceptanceSeedException(400, "ACCEPTANCE_REQUEST_INVALID");
                proposals.Add(
                    new OperationProposal(
                        item.Key,
                        item.Kind,
                        null,
                        isContent ? null : item.LevelId ?? firstLevel,
                        null,
                        item.Title,
                        item.Body,
                        null,
                        null,
                        origin,
                        "Synthetic acceptance seed.",
                        null,
                        isContent ? platformId : null,
                        null,
                        isContent
                            ? JsonSerializer.SerializeToElement(
                                new
                                {
                                    reviewChecks = new[]
                                    {
                                        new { checkId = "CLAIMS", passed = true },
                                    },
                                }
                            )
                            : null
                    )
                );
            }
            var outcome = await operation.ProposeAsync(caller, proposals, ct);
            // The agent's refusal while the profile is unconfirmed is the behaviour J4 exercises: the refusal has already raised the
            // profile signal and posted the notice, so the caller may ask for it to be reported as stored 0 instead of an error.
            var expectedGate =
                request.ExpectProfileGate == true
                && outcome.Refused.All(refusal => refusal.Code == AgentOperationCodes.GateBlocked);
            if (outcome.Refused.Count > 0 && !expectedGate)
                throw new AcceptanceSeedException(
                    409,
                    "ACCEPTANCE_SEED_REFUSED_" + outcome.Refused[0].Code
                );
            stored = outcome.Stored;
        }
        var snapshot = await operation.GetPlanSnapshotAsync(caller, ct);
        return new SeedOperationResult(
            tenant,
            confirmed,
            stored,
            snapshot
                .Waiting.Select(item => new SeededPlanItem(
                    item.Number,
                    item.ItemId,
                    item.Kind,
                    item.Title,
                    item.VersionNo
                ))
                .ToArray()
        );
    }

    /// <summary>What the platform recorded for WhatsApp replies to the tenant, oldest first; delivery to non-sandbox numbers is suppressed.</summary>
    public async Task<IReadOnlyList<RecordedOutboundMessage>> ReadOutboundAsync(
        string runId,
        Guid tenantId,
        int limit,
        CancellationToken ct
    )
    {
        await RequireRunTenantAsync(runId, tenantId, ct);
        using var readScope = tenantScope?.Begin(tenantId);
        await using var db = await conversations.CreateDbContextAsync(ct);
        var rows = await db
            .Messages.AsNoTracking()
            .Where(message =>
                message.TenantId == tenantId
                && message.Channel == "WHATSAPP"
                && (message.Actor == "SYSTEM" || message.Actor == "PROFESSIONAL")
            )
            .OrderByDescending(message => message.Sequence)
            .Take(Math.Clamp(limit, 1, MaximumMessages))
            .ToListAsync(ct);
        return rows.OrderBy(message => message.Sequence)
            .Select(message => new RecordedOutboundMessage(
                message.Sequence,
                TextOf(message.ContentJson),
                message.AcceptedAt
            ))
            .ToArray();
    }

    // Blocks are stored by more than one writer, some camelCase and some PascalCase.
    private static string TextOfBlock(JsonElement block) =>
        block.TryGetProperty("text", out var lower) ? lower.GetString() ?? ""
        : block.TryGetProperty("Text", out var upper) ? upper.GetString() ?? ""
        : "";

    private static string TextOf(string contentJson)
    {
        try
        {
            using var document = JsonDocument.Parse(contentJson);
            return string.Join(
                "\n",
                document
                    .RootElement.EnumerateArray()
                    .Select(block => TextOfBlock(block))
                    .Where(text => text.Length > 0)
            );
        }
        catch (JsonException)
        {
            return string.Empty;
        }
    }
}
