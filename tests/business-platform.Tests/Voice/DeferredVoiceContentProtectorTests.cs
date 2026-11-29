// Implements: adr/ADR-058-optional-modalities-never-gate-the-core-conversation.md §Decision 3, 4 and 6
// constitutional_basis: C-049, C-059, C-063

using System.Security.Cryptography;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Voice;

public sealed class DeferredVoiceContentProtectorTests
{
    private static readonly string ValidKey = Convert.ToBase64String(
        Enumerable.Range(1, 32).Select(value => (byte)value).ToArray()
    );

    // Demo incident: no Azure environment carried Voice:ContentEncryptionKey, and building the services the
    // conversation controller needs threw "Voice:ContentEncryptionKey is required." on every read.
    [Fact]
    public void ConversationDependenciesResolveWithoutAVoiceKey()
    {
        using var provider = BuildConversationDependencies(Configure(null));

        using var scope = provider.CreateScope();
        var voiceService = scope.ServiceProvider.GetRequiredService<VoiceContributionService>();

        Assert.NotNull(voiceService);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("not-base64!")]
    [InlineData("c2hvcnQ=")]
    public void AMissingOrInvalidKeyOnlyMakesVoiceUnavailable(string? configured)
    {
        var protector = ResolveProtector(Configure(configured));

        Assert.Throws<VoiceUnavailableException>(() => protector.Protect("text"));
        Assert.Throws<VoiceUnavailableException>(() => protector.Unprotect("AAAA"));
    }

    [Fact]
    public void AValidKeyRoundTripsWithTheExistingFormat()
    {
        var configuration = Configure(ValidKey);
        var protector = ResolveProtector(configuration);

        var ciphertext = protector.Protect("sensitive transcript");

        Assert.DoesNotContain("sensitive transcript", ciphertext);
        Assert.Equal("sensitive transcript", protector.Unprotect(ciphertext));
        Assert.Equal(
            "sensitive transcript",
            new AesVoiceContentProtector(configuration).Unprotect(ciphertext)
        );
        Assert.Throws<CryptographicException>(() =>
            protector.Unprotect(Convert.ToBase64String(new byte[28]))
        );
    }

    [Theory]
    [InlineData(null, "Missing")]
    [InlineData("not-base64!", "Invalid")]
    public void StartupReportsTheKindOfFindingWithoutTheValue(string? configured, string kind)
    {
        var logger = new CapturingLogger();

        VoiceContentKey.LogStartupFinding(Configure(configured), logger);

        var message = Assert.Single(logger.Messages);
        Assert.Contains(kind, message);
        if (configured is not null)
            Assert.DoesNotContain(configured, message);
    }

    [Fact]
    public void StartupIsSilentWhenTheKeyIsAvailable()
    {
        var logger = new CapturingLogger();

        VoiceContentKey.LogStartupFinding(Configure(ValidKey), logger);

        Assert.Empty(logger.Messages);
    }

    private static IConfiguration Configure(string? key) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { [VoiceContentKey.ConfigurationKey] = key }
            )
            .Build();

    private static IVoiceContentProtector ResolveProtector(IConfiguration configuration) =>
        BuildConversationDependencies(configuration).GetRequiredService<IVoiceContentProtector>();

    private static ServiceProvider BuildConversationDependencies(IConfiguration configuration)
    {
        var services = new ServiceCollection();
        services.AddSingleton(configuration);
        services.AddVoiceContentProtection();
        services.AddSingleton<IDbContextFactory<VoiceContributionDbContext>>(
            new InMemoryVoiceFactory(Guid.NewGuid().ToString("N"))
        );
        services.AddSingleton<IDbContextFactory<EmploymentRelationshipDbContext>>(
            new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"))
        );
        services.AddScoped<IRelationshipConstitutionalGateway>(
            _ => new RecordingRelationshipConstitutionalGateway()
        );
        services.AddSingleton<IVoiceMediaGateway, UnconfiguredVoiceMediaGateway>();
        services.AddSingleton<IVoiceTranscriptionGateway, UnconfiguredVoiceTranscriptionGateway>();
        services.AddScoped<VoiceContributionService>();
        return services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateOnBuild = true, ValidateScopes = true }
        );
    }

    private sealed class CapturingLogger : ILogger
    {
        public List<string> Messages { get; } = [];

        public IDisposable? BeginScope<TState>(TState state)
            where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(
            LogLevel logLevel,
            EventId eventId,
            TState state,
            Exception? exception,
            Func<TState, Exception?, string> formatter
        ) => Messages.Add(formatter(state, exception));
    }
}
