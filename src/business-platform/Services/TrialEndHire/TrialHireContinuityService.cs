// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S04 induction continuity, S08 package suitability); validation/evidence/wc232/offices/EA-1-determination.md §4 (API05)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

/// <summary>A declaration the trial (or the hire itself) already stored, as a reference with its date. Nothing here is a copy of the declaration.</summary>
public sealed record StoredDeclarationRef(
    string ComponentKind,
    string OutputId,
    DateTimeOffset DeclaredAt,
    JsonElement? Recommendation
);

/// <summary>Reads, never writes, the latest stored declaration of the induction and package-fit components of one relationship.</summary>
public interface IStoredDeclarationReader
{
    Task<IReadOnlyList<StoredDeclarationRef>> LatestAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );
}

public sealed class EfStoredDeclarationReader(
    IDbContextFactory<ConversationStoreDbContext> conversations
) : IStoredDeclarationReader
{
    public static readonly string[] Kinds = ["PUZZLE", "PROFILE", "PLAN", "GOALS"];

    public async Task<IReadOnlyList<StoredDeclarationRef>> LatestAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var rows = await db
            .OutputDeclarations.AsNoTracking()
            .Where(row =>
                row.TenantId == tenantId
                && row.RelationshipId == relationshipId
                && Kinds.Contains(row.ComponentKind)
            )
            .OrderByDescending(row => row.DeclaredAt)
            .ThenByDescending(row => row.Sequence)
            .Take(100)
            .ToListAsync(cancellationToken);
        return rows.GroupBy(row => row.ComponentKind)
            .Select(group => group.First())
            .Select(row => new StoredDeclarationRef(
                row.ComponentKind,
                row.OutputId,
                row.DeclaredAt,
                RecommendationOf(row.DeclarationJson)
            ))
            .ToArray();
    }

    // The producer's recommendation object, handed on as it was stored (words only); a malformed row is "none", never an error.
    private static JsonElement? RecommendationOf(string declarationJson)
    {
        try
        {
            using var document = JsonDocument.Parse(declarationJson);
            return
                document.RootElement.ValueKind == JsonValueKind.Object
                && document.RootElement.TryGetProperty("data", out var data)
                && data.ValueKind == JsonValueKind.Object
                && data.TryGetProperty("recommendation", out var recommendation)
                && recommendation.ValueKind == JsonValueKind.Object
                ? recommendation.Clone()
                : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }
}

public sealed record ContinuityLink(
    string Kind,
    DateTimeOffset LinkedAt,
    Guid SourceTrialId,
    Guid TrialRelationshipId
);

public sealed record ContinuityItem(string Kind, string Ref, Guid SourceTrialId);

public sealed record ContinuityPiece(
    string Kind,
    string State,
    string OutputId,
    DateTimeOffset DeclaredAt,
    Guid SourceTrialId,
    Guid SourceRelationshipId
);

public sealed record TrialHireContinuity(
    bool TrialHire,
    ContinuityLink? Link,
    IReadOnlyList<ContinuityItem> Carried,
    IReadOnlyList<ContinuityPiece> Pieces
)
{
    public static readonly TrialHireContinuity None = new(false, null, [], []);
}

/// <summary>
/// What a hire relationship carries over from its trial, read from the records the delivered link and carry-over already wrote (WC220-R033,
/// R035): the link, the carried items by reference, and the latest induction and plan declarations of the trial as references with their date.
/// Read-only: nothing is created, copied, merged or scored, and a hire with no trial answers an empty continuity, not an error.
/// </summary>
public sealed class TrialHireContinuityService(
    ITrialHireLinkStore links,
    ICarryOverStore carry,
    IStoredDeclarationReader declarations
)
{
    public const int MaximumItems = 200;

    public async Task<TrialHireContinuity> ReadAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        var link = await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken);
        if (link is null || link.TenantId != tenantId)
            return TrialHireContinuity.None;
        var carried = (await carry.ListAsync(tenantId, hireRelationshipId, cancellationToken))
            .OrderBy(item => item.Kind, StringComparer.Ordinal)
            .ThenBy(item => item.SourceRef, StringComparer.Ordinal)
            .Take(MaximumItems)
            .Select(item => new ContinuityItem(item.Kind, item.SourceRef, link.TrialId))
            .ToArray();
        var pieces = (
            await declarations.LatestAsync(tenantId, link.TrialRelationshipId, cancellationToken)
        )
            .OrderBy(item => item.ComponentKind, StringComparer.Ordinal)
            .Select(item => new ContinuityPiece(
                item.ComponentKind,
                "REFERENCED_FROM_TRIAL",
                item.OutputId,
                item.DeclaredAt,
                link.TrialId,
                link.TrialRelationshipId
            ))
            .ToArray();
        return new TrialHireContinuity(
            true,
            new ContinuityLink(link.LinkKind, link.LinkedAt, link.TrialId, link.TrialRelationshipId),
            carried,
            pieces
        );
    }
}

/// <summary>The package a hire was quoted at, from the quote locked on the acquisition intent that created the relationship (null when none).</summary>
public interface IHiredPackageSource
{
    Task<string?> PackageCodeAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );
}

public sealed class QuotedHiredPackageSource(EmploymentContractService contracts)
    : IHiredPackageSource
{
    public async Task<string?> PackageCodeAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var terms = await contracts.GetQuotedTermsAsync(tenantId, relationshipId, cancellationToken);
        return terms is null || string.IsNullOrWhiteSpace(terms.BundleTier) || terms.BundleTier == "LEGACY"
            ? null
            : terms.BundleTier;
    }
}

public static class PackageFitStates
{
    public const string Recommended = "RECOMMENDED";
    public const string Consistent = "CONSISTENT";
    public const string Differs = "DIFFERS";
    public const string NotAssessed = "HIRED_PACKAGE_NOT_ASSESSED";
    public const string NoRecommendation = "NO_RECOMMENDATION_YET";
}

public sealed record PackageFitSource(
    string ComponentKind,
    string OutputId,
    DateTimeOffset DeclaredAt,
    string Relationship,
    Guid? SourceTrialId
);

public sealed record PackageFitView(
    string State,
    string? HiredPackageCode,
    JsonElement? Recommendation,
    JsonElement? HiredFit,
    PackageFitSource? Source
);

/// <summary>
/// Joins two existing reads and nothing else: the recommendation the producer stored (its pick, fit words and reasons) and the package the hire
/// was quoted at. The only comparison is equality of the two package codes. No score, price, capacity or direction is computed, and a hired
/// package that differs from the pick is shown with the producer's own reasons, never as a nudge.
/// </summary>
public sealed class PackageFitService(
    ITrialHireLinkStore links,
    IStoredDeclarationReader declarations,
    IHiredPackageSource hired
)
{
    public async Task<PackageFitView> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        var hiredCode = await hired.PackageCodeAsync(tenantId, relationshipId, cancellationToken);
        var link = await links.ByHireAsync(tenantId, relationshipId, cancellationToken);
        var own = await declarations.LatestAsync(tenantId, relationshipId, cancellationToken);
        var (kept, origin) = Newest(own, "SELF");
        if (kept is null && link is not null && link.TenantId == tenantId)
            (kept, origin) = Newest(
                await declarations.LatestAsync(
                    tenantId,
                    link.TrialRelationshipId,
                    cancellationToken
                ),
                "TRIAL"
            );
        if (kept?.Recommendation is not { } recommendation)
            return new PackageFitView(
                PackageFitStates.NoRecommendation,
                hiredCode,
                null,
                null,
                null
            );
        var source = new PackageFitSource(
            kept.ComponentKind,
            kept.OutputId,
            kept.DeclaredAt,
            origin,
            origin == "TRIAL" ? link?.TrialId : null
        );
        if (hiredCode is null)
            return new PackageFitView(PackageFitStates.Recommended, null, recommendation, null, source);
        var hiredFit = FitOf(recommendation, hiredCode);
        var pick =
            recommendation.TryGetProperty("recommendedCode", out var code)
            && code.ValueKind == JsonValueKind.String
                ? code.GetString()
                : null;
        var state =
            pick is null || hiredFit is null
                ? PackageFitStates.NotAssessed
                : string.Equals(pick, hiredCode, StringComparison.Ordinal)
                    ? PackageFitStates.Consistent
                    : PackageFitStates.Differs;
        return new PackageFitView(state, hiredCode, recommendation, hiredFit, source);
    }

    private static (StoredDeclarationRef? Kept, string Origin) Newest(
        IReadOnlyList<StoredDeclarationRef> items,
        string origin
    ) =>
        (
            items
                .Where(item => item.Recommendation is not null)
                .OrderByDescending(item => item.DeclaredAt)
                .FirstOrDefault(),
            origin
        );

    private static JsonElement? FitOf(JsonElement recommendation, string packageCode)
    {
        if (
            !recommendation.TryGetProperty("fits", out var fits)
            || fits.ValueKind != JsonValueKind.Array
        )
            return null;
        foreach (var fit in fits.EnumerateArray())
            if (
                fit.ValueKind == JsonValueKind.Object
                && fit.TryGetProperty("packageCode", out var item)
                && item.ValueKind == JsonValueKind.String
                && string.Equals(item.GetString(), packageCode, StringComparison.Ordinal)
            )
                return fit.Clone();
        return null;
    }
}
