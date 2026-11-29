// Implements: adr/ADR-058-optional-modalities-never-gate-the-core-conversation.md §Decision 3, 4 and 6
// Constitutional basis: C-049, C-059, C-063

using System.Security.Cryptography;

namespace Waooaw.BusinessPlatform.Services;

public enum VoiceContentKeyState
{
    Available,
    Missing,
    Invalid,
}

public static class VoiceContentKey
{
    public const string ConfigurationKey = "Voice:ContentEncryptionKey";

    public static VoiceContentKeyState Inspect(IConfiguration configuration)
    {
        var configured = configuration[ConfigurationKey];
        if (string.IsNullOrWhiteSpace(configured))
            return VoiceContentKeyState.Missing;
        try
        {
            var key = Convert.FromBase64String(configured);
            var valid = key.Length == 32;
            CryptographicOperations.ZeroMemory(key);
            return valid ? VoiceContentKeyState.Available : VoiceContentKeyState.Invalid;
        }
        catch (FormatException)
        {
            return VoiceContentKeyState.Invalid;
        }
    }

    // Reports the kind of finding only; the configured value is never read into the log.
    public static void LogStartupFinding(IConfiguration configuration, ILogger logger)
    {
        var state = Inspect(configuration);
        if (state != VoiceContentKeyState.Available)
            logger.LogWarning(
                "Voice content key is {VoiceContentKeyState}; voice is not available. Text conversation is unaffected.",
                state
            );
    }
}

/// <summary>
/// Resolves the voice content key on first use so that a missing or invalid key can only make voice
/// unavailable. The core text conversation never constructs or depends on a working key.
/// </summary>
public sealed class DeferredVoiceContentProtector(IConfiguration configuration)
    : IVoiceContentProtector
{
    private readonly Lazy<AesVoiceContentProtector?> _protector = new(
        () =>
            VoiceContentKey.Inspect(configuration) == VoiceContentKeyState.Available
                ? new AesVoiceContentProtector(configuration)
                : null,
        LazyThreadSafetyMode.ExecutionAndPublication
    );

    public string Protect(string plaintext) =>
        (_protector.Value ?? throw new VoiceUnavailableException()).Protect(plaintext);

    public string Unprotect(string ciphertext) =>
        (_protector.Value ?? throw new VoiceUnavailableException()).Unprotect(ciphertext);
}

public static class VoiceContentProtectionServiceCollectionExtensions
{
    public static IServiceCollection AddVoiceContentProtection(this IServiceCollection services) =>
        services.AddSingleton<IVoiceContentProtector>(provider => new DeferredVoiceContentProtector(
            provider.GetRequiredService<IConfiguration>()
        ));
}
