// Implements: work-contracts/WC-228-dma-intelligence-engineering.md (conditional layer selection: the active-goal check against the real Agent Operation table)
// Constitutional basis: C-059

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

/// <summary>The active-goal check on the real agent_operation_items table, as the application login with row security forced.</summary>
public sealed class Wc228ActiveGoalPostgresTests(HireChainDatabase database)
    : IClassFixture<HireChainDatabase>
{
    private static readonly Guid Tenant = Guid.Parse("00000228-0000-4000-8000-0000000000c1");
    private static readonly Guid Rel1 = Guid.Parse("00000228-0000-4000-8000-0000000000d1");
    private static readonly Guid Rel2 = Guid.Parse("00000228-0000-4000-8000-0000000000d2");
    private static readonly DateTimeOffset Now = new(2026, 12, 10, 6, 30, 0, TimeSpan.Zero);

    private static OperationItem Goal(
        Guid relationship,
        string state,
        string author,
        int version = 1
    ) =>
        new(
            Tenant,
            relationship,
            Guid.NewGuid(),
            OperationVocabulary.Kinds.Goal,
            null,
            null,
            null,
            "A goal",
            null,
            null,
            null,
            state,
            author,
            version,
            0,
            OperationVocabulary.Origins.Agent,
            null,
            null,
            null,
            null,
            null,
            JsonSerializer.SerializeToElement(new { skillId = "SKILL_ONE" }),
            Now,
            Now,
            "test"
        );

    [Fact]
    public async Task OnlyAConfirmedGoalOfThisRelationshipCountsAndHidingItEndsIt()
    {
        var store = new PostgresAgentOperationStore(
            new PooledDbContextFactory<ConversationStoreDbContext>(
                new DbContextOptionsBuilder<ConversationStoreDbContext>()
                    .UseNpgsql(database.RuntimeConnectionString)
                    .Options
            )
        );
        var check = new OperationActiveGoalCheck(store);
        await store.InsertAsync(Goal(Rel1, "PROPOSED", "AGENT_SUGGESTED"), default);
        var other = Goal(Rel2, "CONFIRMED", "CUSTOMER_EDITED");
        await store.InsertAsync(other, default);

        Assert.False(await check.HasActiveGoalAsync(Tenant, Rel1, default));
        Assert.True(await check.HasActiveGoalAsync(Tenant, Rel2, default));
        Assert.False(await check.HasActiveGoalAsync(Guid.NewGuid(), Rel2, default));

        var confirmed = Goal(Rel1, "CONFIRMED", "CUSTOMER_EDITED");
        await store.InsertAsync(confirmed, default);
        Assert.True(await check.HasActiveGoalAsync(Tenant, Rel1, default));

        Assert.True(
            await store.UpdateAsync(confirmed with { State = "HIDDEN", VersionNo = 2 }, 1, default)
        );
        Assert.False(await check.HasActiveGoalAsync(Tenant, Rel1, default));
        Assert.True(await check.HasActiveGoalAsync(Tenant, Rel2, default));
    }

    [Fact]
    public async Task APendingRevisionOnASingleConfirmedGoalDoesNotCountButAConfirmedGoalBesideAPendingOneDoes()
    {
        var store = new PostgresAgentOperationStore(
            new PooledDbContextFactory<ConversationStoreDbContext>(
                new DbContextOptionsBuilder<ConversationStoreDbContext>()
                    .UseNpgsql(database.RuntimeConnectionString)
                    .Options
            )
        );
        var check = new OperationActiveGoalCheck(store);
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        OperationItem Item(string state, string author) =>
            Goal(relationship, state, author) with
            {
                TenantId = tenant,
            };
        var single = Item("CONFIRMED", "CUSTOMER_EDITED");
        await store.InsertAsync(single, default);
        Assert.True(await check.HasActiveGoalAsync(tenant, relationship, default));

        Assert.True(
            await store.UpdateAsync(
                single with
                {
                    State = "PENDING_CONFIRMATION",
                    VersionNo = 2,
                },
                1,
                default
            )
        );
        Assert.False(await check.HasActiveGoalAsync(tenant, relationship, default));

        await store.InsertAsync(Item("CONFIRMED", "CUSTOMER_EDITED"), default);
        Assert.True(await check.HasActiveGoalAsync(tenant, relationship, default));
    }
}
