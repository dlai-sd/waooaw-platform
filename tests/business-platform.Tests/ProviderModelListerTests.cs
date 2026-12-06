// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-023, C-049, C-059, C-063

using FluentAssertions;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class ProviderModelListerTests
{
    [Fact]
    public void ReadsTheOpenAiAndAnthropicShapeWithIdsAndNamesOnly()
    {
        var models = ProviderModelLister.Parse(
            """{"data":[{"id":"gpt-6-luna","owned_by":"openai"},{"id":"claude-haiku-5-5","display_name":"Claude Haiku 5.5"},{"id":"bad id!"}]}"""
        );

        models
            .Should()
            .Equal(
                new ProviderModelEntry("claude-haiku-5-5", "Claude Haiku 5.5"),
                new ProviderModelEntry("gpt-6-luna", null)
            );
    }

    [Fact]
    public void ReadsTheGoogleShapeKeepingOnlyModelsThatGenerateText()
    {
        var models = ProviderModelLister.Parse(
            """
            {"models":[
              {"name":"models/gemini-4-hydrogen","displayName":"Gemini 4 Hydrogen","supportedGenerationMethods":["generateContent"]},
              {"name":"models/text-embedding-9","supportedGenerationMethods":["embedContent"]}
            ]}
            """
        );

        models.Should().Equal(new ProviderModelEntry("gemini-4-hydrogen", "Gemini 4 Hydrogen"));
    }

    [Theory]
    [InlineData("not json")]
    public void RefusesAnAnswerItCannotRead(string body)
    {
        var act = () => ProviderModelLister.Parse(body);

        act.Should()
            .Throw<ProviderAdminException>()
            .Which.Code.Should()
            .Be("MODEL_LIST_UNAVAILABLE");
    }

    [Fact]
    public void AsksAnthropicAndGoogleForTheWholeListInOneAnswer()
    {
        ProviderModelLister
            .WithPageSize("anthropic", new Uri("https://api.anthropic.com/v1/models"))
            .Query.Should()
            .Be("?limit=1000");
        ProviderModelLister
            .WithPageSize("openai", new Uri("https://api.openai.com/v1/models"))
            .Query.Should()
            .BeEmpty();
    }

    [Fact]
    public async Task ReadsTheSavedKeyFromTheVaultAndNeverReturnsIt()
    {
        await using var db = await ProviderRegistryDatabase.CreateAsync();
        var providerId = await db.ScalarAsync<Guid>(
            "SELECT id FROM business.provider_configs WHERE provider_name = 'openai' AND tenant_id IS NULL"
        );
        var vault = new KeyVault { Value = "synthetic-key-value" };
        var fetcher = new Fetcher("""{"data":[{"id":"gpt-6-luna"}]}""");
        var lister = new ProviderModelLister(
            db.Factory(),
            vault,
            fetcher,
            NullLogger<ProviderModelLister>.Instance
        );

        var noKey = async () => await lister.ListAsync(providerId, default);
        (await noKey.Should().ThrowAsync<ProviderAdminException>())
            .Which.Code.Should()
            .Be("MODEL_LIST_NO_CREDENTIAL");

        await db.ExecuteAsync(
            $"""
            INSERT INTO business.provider_credential_versions
                (provider_config_id, version_no, vault_secret_name, vault_secret_version, status, test_outcome, created_by_subject)
            VALUES ('{providerId}', 1, 'provider-openai', 'a1b2c3d4e5f60718293a4b5c6d7e8f90', 'ACTIVE', 'PASSED', 'founder-1');
            UPDATE business.provider_configs SET active_credential_version_id =
                (SELECT id FROM business.provider_credential_versions WHERE provider_config_id = '{providerId}')
                WHERE id = '{providerId}';
            """
        );
        var list = await lister.ListAsync(providerId, default);

        list.ProviderName.Should().Be("openai");
        list.Models.Should().Equal(new ProviderModelEntry("gpt-6-luna", null));
        fetcher.CredentialSeen.Should().Be("synthetic-key-value");
        fetcher.UriSeen!.Host.Should().Be("api.openai.com");
        System.Text.Json.JsonSerializer.Serialize(list).Should().NotContain("synthetic-key-value");
    }

    [Fact]
    public async Task ARowWithoutAListAddressIsTypedByHand()
    {
        await using var db = await ProviderRegistryDatabase.CreateAsync();
        var sarvam = await db.ScalarAsync<Guid>(
            "SELECT id FROM business.provider_configs WHERE provider_name = 'sarvam' AND tenant_id IS NULL"
        );
        await db.ExecuteAsync(
            "UPDATE business.provider_configs SET test_url = NULL WHERE provider_name = 'sarvam'"
        );
        var lister = new ProviderModelLister(
            db.Factory(),
            new KeyVault(),
            new Fetcher("{}"),
            NullLogger<ProviderModelLister>.Instance
        );

        var act = async () => await lister.ListAsync(sarvam, default);

        (await act.Should().ThrowAsync<ProviderAdminException>())
            .Which.Code.Should()
            .Be("MODEL_LIST_NOT_SUPPORTED");
    }

    private sealed class Fetcher(string body) : IProviderModelFetcher
    {
        public string? CredentialSeen { get; private set; }
        public Uri? UriSeen { get; private set; }

        public Task<string> GetBodyAsync(
            ProviderTestTarget target,
            Uri uri,
            string credential,
            CancellationToken ct
        )
        {
            CredentialSeen = credential;
            UriSeen = uri;
            return Task.FromResult(body);
        }
    }

    private sealed class KeyVault : ISecretVault
    {
        public string? Value { get; init; }

        public Task<string> SetSecretAsync(string secretName, string value, CancellationToken ct) =>
            Task.FromResult("version00000001");

        public Task<string?> GetSecretAsync(
            string secretName,
            string? version,
            CancellationToken ct
        ) => Task.FromResult(Value);

        public Task DeleteSecretAsync(string secretName, CancellationToken ct) =>
            Task.CompletedTask;
    }
}
