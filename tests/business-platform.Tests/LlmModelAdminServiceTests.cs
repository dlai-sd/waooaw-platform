// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R001, WC198-R002, WC198-R003
// constitutional_basis: C-023, C-051, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class LlmModelAdminServiceTests : IAsyncLifetime
{
    private const string ModelsInit =
        "infrastructure/postgres/init/99zzzzzzzz-wc198-01-llm-models.sql";
    private ProviderRegistryDatabase _db = null!;
    private LlmModelAdminService _service = null!;
    private Guid _google;
    private Guid _meta;

    public async Task InitializeAsync()
    {
        _db = await ProviderRegistryDatabase.CreateAsync();
        await _db.ApplyAsync(ModelsInit);
        _service = new LlmModelAdminService(_db.Factory(), TimeProvider.System);
        _google = await IdAsync("google");
        _meta = await IdAsync("meta");
    }

    public async Task DisposeAsync() => await _db.DisposeAsync();

    private Task<Guid> IdAsync(string name) =>
        _db.ScalarAsync<Guid>(
            $"SELECT id FROM business.provider_configs WHERE provider_name = '{name}' AND tenant_id IS NULL"
        );

    private LlmModelRequest Request(
        string name = "Gemini Flash",
        string version = "2.0",
        string tier = "FREE",
        bool enabled = true,
        bool trial = false,
        string? endpoint = null,
        Guid? provider = null
    ) =>
        new(
            provider ?? _google,
            name,
            version,
            endpoint,
            tier,
            enabled,
            trial,
            "Good for first questions"
        );

    private async Task<ProviderAdminException> RefusedAsync(Func<Task> action)
    {
        var failure = await Assert.ThrowsAsync<ProviderAdminException>(action);
        return failure;
    }

    [Fact]
    public async Task TheInitFileCanBeAppliedAgainWithoutChangingAnything()
    {
        await _service.CreateAsync(Request(), "founder-1", CancellationToken.None);

        await _db.ApplyAsync(ModelsInit);

        (await _service.ListAsync(CancellationToken.None)).Should().HaveCount(1);
    }

    [Fact]
    public async Task AModelIsListedWithItsProviderAndHoldsNoSecret()
    {
        var created = await _service.CreateAsync(
            Request(endpoint: "https://generativelanguage.googleapis.com/v1"),
            "founder-1",
            CancellationToken.None
        );

        var listed = (await _service.ListAsync(CancellationToken.None)).Single();

        listed.ModelId.Should().Be(created.ModelId);
        listed.ProviderName.Should().Be("google");
        listed.CostTier.Should().Be("FREE");
        listed.EndpointUrl.Should().Be("https://generativelanguage.googleapis.com/v1");
        typeof(LlmModelSummary)
            .GetProperties()
            .Select(property => property.Name.ToLowerInvariant())
            .Should()
            .NotContain(name =>
                name.Contains("secret") || name.Contains("key") || name.Contains("credential")
            );
    }

    [Theory]
    [InlineData("http://insecure.example/v1")]
    [InlineData("https://user:password@example.org/v1")]
    [InlineData("not a url")]
    public async Task AnEndpointThatIsNotPlainHttpsIsRefused(string endpoint)
    {
        var failure = await RefusedAsync(() =>
            _service.CreateAsync(Request(endpoint: endpoint), "founder-1", CancellationToken.None)
        );

        failure.Status.Should().Be(400);
        failure.Code.Should().Be("MODEL_INVALID");
    }

    [Fact]
    public async Task ABadTierAMissingNameAnUnknownProviderAndANonLanguageProviderAreRefused()
    {
        foreach (
            var request in new[]
            {
                Request(tier: "CHEAP"),
                Request(name: " "),
                Request(provider: Guid.NewGuid()),
                Request(provider: _meta),
            }
        )
        {
            var failure = await RefusedAsync(() =>
                _service.CreateAsync(request, "founder-1", CancellationToken.None)
            );
            failure.Code.Should().Be("MODEL_INVALID");
        }
        (await _service.ListAsync(CancellationToken.None)).Should().BeEmpty();
    }

    [Fact]
    public async Task OnlyOneModelIsTheTrialDefaultAndSettingANewOneClearsTheOldOne()
    {
        var first = await _service.CreateAsync(
            Request(trial: true),
            "founder-1",
            CancellationToken.None
        );
        var second = await _service.CreateAsync(
            Request(name: "Gemini Pro", trial: true),
            "founder-1",
            CancellationToken.None
        );

        var listed = await _service.ListAsync(CancellationToken.None);

        listed
            .Where(model => model.TrialDefault)
            .Select(model => model.ModelId)
            .Should()
            .Equal(second.ModelId);
        listed.Single(model => model.ModelId == first.ModelId).TrialDefault.Should().BeFalse();
    }

    [Fact]
    public async Task AModelThatIsSwitchedOffCannotBeTheDefaultAndSwitchingItOffEndsItsDefault()
    {
        var refused = await RefusedAsync(() =>
            _service.CreateAsync(
                Request(enabled: false, trial: true),
                "founder-1",
                CancellationToken.None
            )
        );
        refused.Code.Should().Be("MODEL_INVALID");

        var created = await _service.CreateAsync(
            Request(trial: true),
            "founder-1",
            CancellationToken.None
        );
        var updated = await _service.UpdateAsync(
            created.ModelId,
            new LlmModelRequest(null, null, null, null, null, false, null, null),
            "founder-1",
            CancellationToken.None
        );

        updated.Enabled.Should().BeFalse();
        updated.TrialDefault.Should().BeFalse();
    }

    [Fact]
    public async Task TheSameNameAndVersionForAProviderIsAConflict()
    {
        await _service.CreateAsync(Request(), "founder-1", CancellationToken.None);

        var failure = await RefusedAsync(() =>
            _service.CreateAsync(Request(), "founder-1", CancellationToken.None)
        );

        failure.Status.Should().Be(409);
        failure.Code.Should().Be("MODEL_CONFLICT");
    }

    [Fact]
    public async Task ACustomerSeesOnlySwitchedOnModelsWithTheTrialDefaultFirstAndNoEndpoint()
    {
        await _service.CreateAsync(
            Request(name: "Claude Sonnet", version: "4", tier: "HIGH"),
            "founder-1",
            CancellationToken.None
        );
        await _service.CreateAsync(
            Request(name: "Hidden", enabled: false, endpoint: "https://internal.example/v1"),
            "founder-1",
            CancellationToken.None
        );
        await _service.CreateAsync(Request(trial: true), "founder-1", CancellationToken.None);

        var visible = await _service.ListEnabledAsync(CancellationToken.None);

        visible.Select(model => model.DisplayName).Should().Equal("Gemini Flash", "Claude Sonnet");
        visible[0].TrialDefault.Should().BeTrue();
        visible[1].CostTier.Should().Be("HIGH");
        typeof(CustomerModelSummary)
            .GetProperties()
            .Select(property => property.Name)
            .Should()
            .BeEquivalentTo(
                "ModelId",
                "DisplayName",
                "Version",
                "CostTier",
                "Guidance",
                "TrialDefault"
            );
    }

    [Fact]
    public async Task AnUnknownModelCannotBeChangedOrDeletedAndADeletedOneIsGone()
    {
        var missing = Guid.NewGuid();
        (
            await RefusedAsync(() =>
                _service.UpdateAsync(missing, Request(), "founder-1", CancellationToken.None)
            )
        )
            .Status.Should()
            .Be(404);
        (await RefusedAsync(() => _service.DeleteAsync(missing, CancellationToken.None)))
            .Status.Should()
            .Be(404);

        var created = await _service.CreateAsync(Request(), "founder-1", CancellationToken.None);
        await _service.DeleteAsync(created.ModelId, CancellationToken.None);

        (await _service.ListAsync(CancellationToken.None)).Should().BeEmpty();
    }
}
