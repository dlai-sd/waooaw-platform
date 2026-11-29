// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R008
// Constitutional basis: C-059 (Implementation Traceability), C-023

using System.Text.RegularExpressions;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// A Trial or Hire admission read that takes "the first row" must say which row (EF Core warning 10103 on Demo,
/// three times per Trial). A key that is truly unique uses SingleOrDefaultAsync instead.
/// </summary>
public sealed partial class AdmissionQueryOrderingTests
{
    private static readonly string[] AdmissionPathFiles =
    [
        "src/business-platform/Controllers/AcquisitionController.cs",
        "src/business-platform/Services/EmploymentRelationshipService.cs",
        "src/business-platform/Services/RelationshipTrialService.cs",
        "src/business-platform/Services/MyAgentsSelectionService.cs",
        "src/business-platform/Services/AgentAdmissionService.cs",
        "src/business-platform/Services/EmploymentContractAcceptanceService.cs",
        "src/business-platform/Services/EmploymentWorkspaceBootstrapper.cs",
        "src/business-platform/Services/HireQuoteService.cs",
        "src/business-platform/Services/PlatformApprovals/PlatformProfessionalApprovalService.cs",
    ];

    // A statement may be listed here only with the reason its first row is deterministic. Empty on purpose.
    private static readonly string[] Justified = [];

    [GeneratedRegex(@"\.(?:FirstOrDefaultAsync|FirstAsync)\s*\(")]
    private static partial Regex FirstRow();

    [GeneratedRegex(@"\.OrderBy(?:Descending)?\s*\(|\borderby\b")]
    private static partial Regex Ordering();

    private static IEnumerable<string> UnorderedFirstRows(string source) =>
        source
            .Split(';')
            .Where(statement => FirstRow().IsMatch(statement) && !Ordering().IsMatch(statement))
            .Where(statement =>
                !Justified.Any(fragment => statement.Contains(fragment, StringComparison.Ordinal))
            )
            .Select(statement => statement.Trim());

    [Fact]
    public void NoAdmissionPathQueryTakesTheFirstRowWithoutSayingWhichOne()
    {
        var offenders = AdmissionPathFiles.SelectMany(path =>
            UnorderedFirstRows(File.ReadAllText(RepositoryPaths.Resolve(path)))
                .Select(statement => $"{path}: {statement.ReplaceLineEndings(" ")}")
        );

        Assert.Empty(offenders);
    }

    [Fact]
    public void TheScannerFlagsAnUnorderedFirstRowAndAcceptsAnOrderedOne()
    {
        const string unordered = """
            var row = await db.Rows.Where(x => x.TenantId == tenantId).FirstOrDefaultAsync(ct);
            """;
        const string ordered = """
            var row = await db.Rows.Where(x => x.TenantId == tenantId)
                .OrderByDescending(x => x.CreatedAt)
                .FirstOrDefaultAsync(ct);
            var unique = await db.Rows.Where(x => x.Id == id).SingleOrDefaultAsync(ct);
            """;

        Assert.Single(UnorderedFirstRows(unordered));
        Assert.Empty(UnorderedFirstRows(ordered));
    }
}
