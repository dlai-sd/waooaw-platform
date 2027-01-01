// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §7 (WC220-R031 to WC220-R036, WC220-R048, WC220-R055, WC220-R057)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

internal sealed class TestClock(DateTimeOffset start) : TimeProvider
{
    public DateTimeOffset Now { get; set; } = start;

    public override DateTimeOffset GetUtcNow() => Now;
}

internal static class Kit
{
    public static readonly DateTimeOffset T0 = new(2026, 12, 18, 9, 30, 0, TimeSpan.Zero);
    public static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    public static readonly Guid OtherTenant = Guid.Parse("22222222-2222-4222-8222-222222222222");
    public const string ProfessionalType = "DIGITAL_MARKETING_LOCAL_SERVICE";

    public static IConfiguration Config(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.Select(item => new KeyValuePair<string, string?>(item.Key, item.Value))
            )
            .Build();

    public static IOptions<TrialEndOptions> Retention(int days = 90) =>
        Microsoft.Extensions.Options.Options.Create(new TrialEndOptions { RetentionDays = days });

    public static TrialBillingStatus Status(
        Guid trialId,
        string status,
        DateTimeOffset endsAt,
        int? daysLeft = null
    ) => new(trialId, status, endsAt.AddDays(-14), endsAt, endsAt.ToString("yyyy-MM-dd"), daysLeft);

    public static TrialBinding Binding(
        Guid trialId,
        Guid relationshipId,
        Guid? tenant = null,
        string type = ProfessionalType,
        string? version = "1.0.0"
    ) => new(tenant ?? Tenant, relationshipId, Tenant, trialId, type, version, T0.AddDays(-14), T0);

    /// <summary>Every property name of a JSON document, at any depth, for the redaction scans.</summary>
    public static IReadOnlyList<string> PropertyNames(object value)
    {
        using var document = JsonDocument.Parse(
            JsonSerializer.Serialize(value, new JsonSerializerOptions(JsonSerializerDefaults.Web))
        );
        var names = new List<string>();
        void Walk(JsonElement element)
        {
            if (element.ValueKind == JsonValueKind.Object)
                foreach (var property in element.EnumerateObject())
                {
                    names.Add(property.Name);
                    Walk(property.Value);
                }
            else if (element.ValueKind == JsonValueKind.Array)
                foreach (var item in element.EnumerateArray())
                    Walk(item);
        }
        Walk(document.RootElement);
        return names;
    }
}

internal sealed class FakeBilling : ITrialBillingReader
{
    public TrialBillingStatus? Status { get; set; }
    public HireReadiness? Readiness { get; set; } = new(true, "OPEN");
    public HireStartRecord? Start { get; set; }
    public long? RemainingPaise { get; set; }
    public IReadOnlyList<TrialCostRow>? Cost { get; set; } = [];
    public IReadOnlyList<TrialHireMode>? Modes { get; set; } = [];
    public int CeilingCalls { get; private set; }

    public Task<IReadOnlyList<TrialHireMode>?> GetHireModesAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken ct
    ) => Task.FromResult(Modes);

    public Task<TrialBillingStatus?> GetStatusAsync(
        Guid customerId,
        Guid trialId,
        CancellationToken ct
    ) => Task.FromResult(Status);

    public Task<HireReadiness?> GetHireReadinessAsync(string agentType, CancellationToken ct) =>
        Task.FromResult(Readiness);

    public Task<HireStartRecord?> GetHireStartAsync(
        string paymentReference,
        CancellationToken ct
    ) => Task.FromResult(Start);

    public Task<TrialCeilingUsage?> GetCeilingAsync(
        long ceilingPaise,
        long firstSlicePaise,
        CancellationToken ct
    )
    {
        CeilingCalls++;
        return Task.FromResult<TrialCeilingUsage?>(
            RemainingPaise is { } remaining
                ? new TrialCeilingUsage(Kit.T0, ceilingPaise, 0, 0, remaining, firstSlicePaise)
                : null
        );
    }

    public Task<IReadOnlyList<TrialCostRow>?> GetAcquisitionCostAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken ct
    ) => Task.FromResult(Cost);
}

internal sealed class FakeBindings : ITrialBindingLookup
{
    public List<TrialBinding> Items { get; } = [];

    public Task<TrialBinding?> ByRelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        Task.FromResult(
            Items.FirstOrDefault(item =>
                item.TenantId == tenantId && item.RelationshipId == relationshipId
            )
        );

    public Task<TrialBinding?> ByTrialAsync(Guid tenantId, Guid trialId, CancellationToken ct) =>
        Task.FromResult(
            Items.FirstOrDefault(item => item.TenantId == tenantId && item.TrialId == trialId)
        );
}

internal sealed class MemoryHireLinks : ITrialHireLinkStore
{
    public List<TrialHireLink> Items { get; } = [];

    public Task<bool> AddAsync(TrialHireLink link, CancellationToken ct)
    {
        if (
            Items.Any(item =>
                item.TenantId == link.TenantId
                && (
                    item.HireRelationshipId == link.HireRelationshipId
                    || item.TrialId == link.TrialId
                )
            )
        )
            return Task.FromResult(false);
        Items.Add(link);
        return Task.FromResult(true);
    }

    public Task<bool> MarkCarryCompletedAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        var index = Items.FindIndex(item =>
            item.TenantId == tenantId
            && item.HireRelationshipId == hireRelationshipId
            && item.CarryCompletedAt is null
        );
        if (index < 0)
            return Task.FromResult(false);
        Items[index] = Items[index] with { CarryCompletedAt = at };
        return Task.FromResult(true);
    }

    public Task<IReadOnlyList<TrialHireLink>> PendingCarryAsync(int limit, CancellationToken ct) =>
        Task.FromResult<IReadOnlyList<TrialHireLink>>(
            Items.Where(item => item.CarryCompletedAt is null).Take(limit).ToArray()
        );

    public Task<TrialHireLink?> ByHireAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken ct
    ) =>
        Task.FromResult(
            Items.FirstOrDefault(item =>
                item.TenantId == tenantId && item.HireRelationshipId == hireRelationshipId
            )
        );

    public Task<TrialHireLink?> ByTrialAsync(Guid tenantId, Guid trialId, CancellationToken ct) =>
        Task.FromResult(
            Items.FirstOrDefault(item => item.TenantId == tenantId && item.TrialId == trialId)
        );

    public Task<IReadOnlyList<TrialHireLink>> ListAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<TrialHireLink>>(
            Items.Where(item => item.LinkedAt >= from && item.LinkedAt < to).ToArray()
        );
}

internal sealed class MemoryCarryOver : ICarryOverStore
{
    public List<(Guid Trial, Guid Hire, string Kind, string Ref)> Items { get; } = [];

    public Task<bool> RecordAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid hireRelationshipId,
        string itemKind,
        string sourceRef,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        var row = (trialRelationshipId, hireRelationshipId, itemKind, sourceRef);
        if (Items.Contains(row))
            return Task.FromResult(false);
        Items.Add(row);
        return Task.FromResult(true);
    }

    public Task<IReadOnlyList<(string Kind, string SourceRef)>> ListAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<(string Kind, string SourceRef)>>(
            Items
                .Where(item => item.Hire == hireRelationshipId)
                .Select(item => (item.Kind, item.Ref))
                .ToArray()
        );
}

internal sealed class MemoryRetentionStore : ITrialRetentionStore
{
    public List<TrialRetentionMark> Items { get; } = [];

    public Task<bool> MarkAsync(TrialRetentionMark mark, CancellationToken ct)
    {
        if (
            Items.Any(item =>
                item.TenantId == mark.TenantId
                && item.TrialRelationshipId == mark.TrialRelationshipId
            )
        )
            return Task.FromResult(false);
        Items.Add(mark);
        return Task.FromResult(true);
    }

    public Task<TrialRetentionMark?> GetAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        CancellationToken ct
    ) =>
        Task.FromResult(
            Items.FirstOrDefault(item =>
                item.TenantId == tenantId && item.TrialRelationshipId == trialRelationshipId
            )
        );

    public Task<TrialRetentionMark?> GetByTrialAsync(
        Guid tenantId,
        Guid trialId,
        CancellationToken ct
    ) =>
        Task.FromResult(
            Items.FirstOrDefault(item => item.TenantId == tenantId && item.TrialId == trialId)
        );

    public Task SetStateAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        string state,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        var index = Items.FindIndex(item =>
            item.TenantId == tenantId && item.TrialRelationshipId == trialRelationshipId
        );
        if (index >= 0)
            Items[index] = Items[index] with
            {
                State = state,
                PurgedAt = state == TrialRetentionStates.Purged ? at : Items[index].PurgedAt,
            };
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<TrialRetentionMark>> DueAsync(
        DateTimeOffset now,
        int limit,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<TrialRetentionMark>>(
            Items
                .Where(item =>
                    item.State == TrialRetentionStates.Retained && item.RetainUntil <= now
                )
                .OrderBy(item => item.RetainUntil)
                .Take(limit)
                .ToArray()
        );
}

internal sealed class MemoryQueue : ITrialQueueStore
{
    public List<TrialQueueEntry> Items { get; } = [];

    public Task<TrialQueueEntry?> GetByIntentAsync(Guid intentId, CancellationToken ct) =>
        Task.FromResult(Items.FirstOrDefault(item => item.IntentId == intentId));

    public Task<TrialQueueEntry> EnqueueAsync(TrialQueueEntry entry, CancellationToken ct)
    {
        var existing = Items.FirstOrDefault(item => item.IntentId == entry.IntentId);
        if (existing is not null)
            return Task.FromResult(existing);
        Items.Add(entry);
        return Task.FromResult(entry);
    }

    public Task<int> PositionAsync(Guid intentId, CancellationToken ct)
    {
        var mine = Items.FirstOrDefault(item => item.IntentId == intentId);
        return Task.FromResult(
            mine is null
                ? 1
                : Items.Count(item =>
                    item.Status == TrialQueueStatuses.Queued && item.QueuedAt < mine.QueuedAt
                ) + 1
        );
    }

    public Task<int> CountWaitingAsync(CancellationToken ct) =>
        Task.FromResult(Items.Count(item => item.Status == TrialQueueStatuses.Queued));

    public Task<int> CountReadyAsync(CancellationToken ct) =>
        Task.FromResult(Items.Count(item => item.Status == TrialQueueStatuses.Ready));

    public Task<IReadOnlyList<TrialQueueEntry>> OldestQueuedAsync(
        int limit,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<TrialQueueEntry>>(
            Items
                .Where(item => item.Status == TrialQueueStatuses.Queued)
                .OrderBy(item => item.QueuedAt)
                .Take(limit)
                .ToArray()
        );

    public Task<IReadOnlyList<TrialQueueEntry>> ExpiredAsync(
        DateTimeOffset now,
        int limit,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<TrialQueueEntry>>(
            Items
                .Where(item => item.Status == TrialQueueStatuses.Queued && item.ExpiresAt <= now)
                .Take(limit)
                .ToArray()
        );

    public Task MarkAsync(Guid queueId, string status, DateTimeOffset at, CancellationToken ct)
    {
        var index = Items.FindIndex(item => item.QueueId == queueId);
        if (index >= 0 && Items[index].Status != TrialQueueStatuses.Ended)
            Items[index] = Items[index] with { Status = status };
        return Task.CompletedTask;
    }
}

internal sealed class MemoryFunnel : ITrialFunnelStore
{
    public List<(string Name, string Step, string? Domain, string? Path)> Items { get; } = [];

    public Task AppendAsync(
        string eventName,
        string step,
        string? domainTag,
        string? pathTag,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        Items.Add((eventName, step, domainTag, pathTag));
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<FunnelCount>> CountAsync(
        DateTimeOffset from,
        DateTimeOffset to,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<FunnelCount>>(
            Items
                .GroupBy(item => (item.Name, item.Step, item.Path))
                .Select(group => new FunnelCount(
                    group.Key.Name,
                    group.Key.Step,
                    group.Key.Path,
                    group.Count()
                ))
                .ToArray()
        );
}

internal sealed class FakeErasure : ITrialErasure
{
    public List<(Guid Tenant, Guid Relationship, string RequestedBy)> Calls { get; } = [];

    public Task<int> EraseAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        string requestedBy,
        CancellationToken ct
    )
    {
        Calls.Add((tenantId, trialRelationshipId, requestedBy));
        return Task.FromResult(1);
    }
}

internal sealed class FakePreviews(params string[] refs) : ITrialPreviewSource
{
    public Task<IReadOnlyList<string>> RefsAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyList<string>>(refs);
}

internal sealed class FakeEvidence(StoryEvidence evidence) : IStoryEvidenceSource
{
    public Task<StoryEvidence> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult(evidence);
}

internal sealed class FakeGoalPort : IHireGoalPort
{
    public string State { get; set; } = "Active";
    public List<HirePlanGoal> Goals { get; } = [];
    public List<(Guid Key, string WorkspaceVersion, Guid GoalId)> Verified { get; } = [];

    public Task<HireRelationshipState?> RelationshipAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        Task.FromResult<HireRelationshipState?>(new HireRelationshipState(State, "relationship-7"));

    public Task<IReadOnlyList<HirePlanGoal>> GoalsAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyList<HirePlanGoal>>(Goals.ToArray());

    public Task VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid actorParticipantId,
        Guid idempotencyKey,
        string workspaceVersion,
        HirePlanGoal goal,
        CancellationToken ct
    )
    {
        Verified.Add((idempotencyKey, workspaceVersion, goal.GoalId));
        var index = Goals.FindIndex(item => item.GoalId == goal.GoalId);
        Goals[index] = goal with { Verified = true };
        return Task.CompletedTask;
    }
}

internal sealed class FakeContribution(long? paise) : IMonthlyContributionSource
{
    public Task<long?> MonthlyContributionPaiseAsync(string agentType, CancellationToken ct) =>
        Task.FromResult(paise);
}
