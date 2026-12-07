// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §5 and adr/ADR-055-synthetic-acceptance-tenants-and-evidence.md decision 4
// Constitutional basis: C-005 (Traffic Budget), C-059 (Implementation Traceability)

using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AcceptanceSynthetic;

public sealed class SyntheticWhatsAppMinuteLimitTests
{
    private static readonly Guid SyntheticTenant = Guid.NewGuid();

    private static WhatsAppActivationAuthority Authority(int perMinute = 6, int total = 200) =>
        new()
        {
            TenantId = Guid.NewGuid(),
            MaximumMessages = total,
            MaximumMessagesPerMinute = perMinute,
        };

    private static WhatsAppTrafficBudget Budget(bool enabled, int raised)
    {
        var registry = new FakeSyntheticAcceptanceRegistry();
        registry.TenantRuns[SyntheticTenant] = "run-1";
        return new WhatsAppTrafficBudget(
            null!,
            null!,
            TimeProvider.System,
            syntheticRegistry: registry,
            syntheticOptions: Options.Create(
                new AcceptanceSyntheticOptions
                {
                    Enabled = enabled,
                    WhatsAppMessagesPerMinute = raised,
                }
            )
        );
    }

    [Fact]
    public async Task A_synthetic_tenant_gets_the_higher_limit_and_a_real_tenant_keeps_the_activation_limit()
    {
        var budget = Budget(enabled: true, raised: 60);
        var authority = Authority();

        Assert.Equal(60, await budget.MinuteLimitAsync(authority, SyntheticTenant, default));
        Assert.Equal(6, await budget.MinuteLimitAsync(authority, Guid.NewGuid(), default));
    }

    [Theory]
    [InlineData(false, 60)]
    [InlineData(true, 0)]
    [InlineData(true, 6)]
    public async Task No_higher_limit_applies_when_the_registry_is_off_or_the_setting_is_not_higher(
        bool enabled,
        int raised
    ) =>
        Assert.Equal(
            6,
            await Budget(enabled, raised).MinuteLimitAsync(Authority(), SyntheticTenant, default)
        );

    [Fact]
    public async Task The_higher_limit_never_exceeds_the_activation_total()
    {
        var budget = Budget(enabled: true, raised: 600);

        Assert.Equal(
            40,
            await budget.MinuteLimitAsync(
                Authority(perMinute: 6, total: 40),
                SyntheticTenant,
                default
            )
        );
    }
}
