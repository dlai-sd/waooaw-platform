// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC-220 D16)
// Constitutional basis: C-001, C-023, C-026, C-059

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AiNativeTrial;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AiNativeTrial;

public sealed class RegisteredBusinessReaderTests
{
    [Theory]
    [InlineData("  Rupali \t Beauty\nStudio  ", "Beauty artist", "Rupali Beauty Studio", "Beauty artist")]
    [InlineData("<b>Glow</b> Studio", "Salon\u0007", "bGlow/b Studio", "Salon")]
    [InlineData("Glow Studio", "   ", "Glow Studio", null)]
    public void CustomerTextIsKeptAsPlainText(
        string name,
        string type,
        string? expectedName,
        string? expectedType
    )
    {
        var cleaned = RegisteredBusinessReader.Clean(name, type);
        Assert.Equal(expectedName, cleaned?.Name);
        Assert.Equal(expectedType, cleaned?.Type);
    }

    [Fact]
    public void NothingLeftMeansNothingIsSent()
    {
        Assert.Null(RegisteredBusinessReader.Clean(null, " \t"));
    }

    [Fact]
    public void TextIsBoundedToTheRegistrationLimits()
    {
        var cleaned = RegisteredBusinessReader.Clean(new string('a', 400), new string('b', 400));
        Assert.Equal(RegisteredBusinessReader.MaximumNameCharacters, cleaned!.Name!.Length);
        Assert.Equal(RegisteredBusinessReader.MaximumTypeCharacters, cleaned.Type!.Length);
    }

    [Fact]
    public async Task AReadThatFailsOrFindsNoAccountLeavesTheFieldsOutAndNeverThrows()
    {
        var options = new DbContextOptionsBuilder<ConversationStoreDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString())
            .Options;
        var withAccount = Guid.NewGuid();
        var withoutAccount = Guid.NewGuid();
        await using (var seed = new ConversationStoreDbContext(options))
        {
            seed.Executions.AddRange(
                new ConversationExecution
                {
                    MessageId = withAccount,
                    RuntimeAccountId = Guid.NewGuid(),
                },
                new ConversationExecution { MessageId = withoutAccount }
            );
            await seed.SaveChangesAsync();
        }
        var reader = new RegisteredBusinessReader(new Factory(options));

        // The in-memory store has no identity function, so the lookup itself fails; an unbound execution never reaches it.
        Assert.Null(await reader.ReadAsync(withAccount, CancellationToken.None));
        Assert.Null(await reader.ReadAsync(withoutAccount, CancellationToken.None));
        Assert.Null(await reader.ReadAsync(Guid.NewGuid(), CancellationToken.None));
    }

    private sealed class Factory(DbContextOptions<ConversationStoreDbContext> options)
        : IDbContextFactory<ConversationStoreDbContext>
    {
        public ConversationStoreDbContext CreateDbContext() => new(options);
    }
}
