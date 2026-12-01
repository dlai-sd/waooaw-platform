// Implements: work-contracts/WC-134-runtime-generation-and-reconciliation-policy.md §3, §9.1
// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1, D9
// Constitutional basis: C-023, C-059, C-062, C-063
using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// A hosted model provider the platform reaches through AI Runtime with a Founder-managed Key Vault API key. Its host is
/// the one AI Runtime allows for the adapter (src/ai-runtime/providers/hosted/base.py HOSTED_ADAPTER_HOSTS); the two
/// lists must stay equal. A hosted provider is not a mutual-TLS institutional socket and carries no endpoint, identity
/// or scope of its own in the provider registry.
/// </summary>
internal sealed record HostedInferenceProvider(
    string Adapter,
    string ProviderName,
    string Host,
    string DefaultTier
)
{
    public string Endpoint => $"https://{Host}";

    public string IdentityUri => $"spiffe://hosted.waooaw.internal/provider/{ProviderName}";
}

internal static class HostedInferenceProviders
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private static readonly HostedInferenceProvider[] All =
    [
        new("SARVAM_HOSTED", "sarvam", "api.sarvam.ai", "MID"),
        new("OPENAI_HOSTED", "openai", "api.openai.com", "MID"),
        new("ANTHROPIC_HOSTED", "anthropic", "api.anthropic.com", "MID"),
        new("GOOGLE_HOSTED", "google", "generativelanguage.googleapis.com", "MID"),
    ];

    public static HostedInferenceProvider? ForAdapter(string? adapter) =>
        All.SingleOrDefault(value =>
            string.Equals(value.Adapter, adapter, StringComparison.Ordinal)
        );

    public static HostedInferenceProvider? ForProvider(string? providerName) =>
        All.SingleOrDefault(value =>
            string.Equals(value.ProviderName, providerName, StringComparison.Ordinal)
        );

    /// <summary>The digest a binding records for the provider registry row it was approved against.</summary>
    public static string ConfigurationDigest(
        Guid id,
        string providerName,
        string authMethod,
        string? endpoint,
        string? identityUri,
        IEnumerable<string> scopes
    ) =>
        AgentAdmissionCanonicalizer.Digest(
            JsonSerializer.SerializeToElement(
                new
                {
                    id,
                    providerName,
                    authMethod,
                    endpoint,
                    identityUri,
                    scopes = scopes.Order(StringComparer.Ordinal).ToArray(),
                },
                Json
            )
        );
}
