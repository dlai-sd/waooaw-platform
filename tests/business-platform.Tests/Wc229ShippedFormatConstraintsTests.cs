// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.4 (WC229-R045)
// Authored with the implementation; executed in the consolidated verification phase.

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229ShippedFormatConstraintsTests
{
    private static string File()
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);
        while (
            directory is not null
            && !Directory.Exists(Path.Join(directory.FullName, "architecture"))
        )
            directory = directory.Parent;
        return Path.Join(
            directory!.FullName,
            "src/digital-marketing-agent/integration/business-platform/format-constraints/publication-format-constraints.v1.json"
        );
    }

    private static FormatEvaluation Evaluate(string family, string operation, int length) =>
        FormatConstraintEngine.Evaluate(
            new FileFormatConstraintSource(File()).Current,
            family,
            operation,
            JsonSerializer.SerializeToElement(new { text = new string('a', length) }),
            new DateOnly(2026, 12, 29)
        );

    [Fact]
    public void AWhatsAppSessionTextOverTheVerifiedLimitIsRefusedAndTheLimitItselfPasses()
    {
        Assert.True(Evaluate("MESSAGING", "whatsapp.session.reply", 4096).Passed);
        var over = Evaluate("MESSAGING", "whatsapp.session.reply", 4097);
        Assert.False(over.Passed);
        Assert.Equal("FORMAT_TEXT_TOO_LONG", over.Code);
    }

    [Fact]
    public void AChannelWhoseLimitIsUndocumentedIsNotLimitedByAnInventedNumber()
    {
        Assert.True(Evaluate("GOOGLE_PROFILE", "gbp.post.create", 100_000).Passed);
        Assert.True(Evaluate("MESSAGING", "instagram.dm.reply", 100_000).Passed);
    }

    [Fact]
    public void TheDefinitionIsReadableAndItsVerificationExpiresSoAStaleOneIsDisclosedNotEnforced()
    {
        var stale = FormatConstraintEngine.Evaluate(
            new FileFormatConstraintSource(File()).Current,
            "MESSAGING",
            "whatsapp.session.reply",
            JsonSerializer.SerializeToElement(new { text = new string('a', 5000) }),
            new DateOnly(2027, 7, 1)
        );
        Assert.True(stale.Passed);
        Assert.Contains(
            stale.Disclosures,
            text => text.StartsWith("FORMAT_CONSTRAINTS_NOT_VERIFIED")
        );
    }
}
