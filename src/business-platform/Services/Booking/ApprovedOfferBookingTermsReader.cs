// Implements: architecture/reference/components/dma-executors-pack.md §6.6 check 1, §6.11 GX-BKP-R002 (the approved terms and the owner's approved price list) (WC-218 package I; replaces the unconfigured reader)
// Constitutional basis: C-001, C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The terms of one approved booking request, read from the platform's own approval records and never from the caller: the artifact the
/// owner approved for that exact item version (it must be locked, of the booking kind, and carry the same digest as its link), and the
/// owner's price list from the <c>approved_offers</c> entries of the platform. Only the latest approved version of each offer counts, so a
/// superseded price is not in the list. A request whose artifact lacks any of the booking fields has no terms: nothing is guessed.
/// </summary>
public sealed class ApprovedOfferBookingTermsReader(
    IApprovedArtifactLinks links,
    RealWorkArtifactService artifacts,
    IApprovedOfferStore offers
) : IApprovedBookingTermsReader
{
    public const string BookingKind = "BOOKING_REQUEST";

    public async Task<ApprovedBookingTerms?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    )
    {
        var link = await links.FindAsync(tenantId, relationshipId, itemId, itemVersion, ct);
        if (
            link is null
            || !string.Equals(link.ArtifactType, BookingKind, StringComparison.Ordinal)
        )
            return null;
        var artifact = artifacts.Get(tenantId, relationshipId, link.ArtifactId);
        if (
            artifact is null
            || artifact.Status != ArtifactStatus.Locked
            || !string.Equals(artifact.Digest, link.ArtifactDigest, StringComparison.Ordinal)
        )
            return null;
        var rendering = BookingRendering.TryParse(artifact.Content);
        if (
            rendering is
            {
                ContactRef: { } contact,
                Service: { } service,
                SlotStart: { } slotStart,
                SlotEnd: { } slotEnd,
                PriceRef: { } priceRef,
                AmountMinor: { } amount,
                Currency: { } currency,
                PayeeAccountRef: { } payee,
                HoldExpiresAt: { } holdExpiresAt,
            }
        )
            return new ApprovedBookingTerms(
                contact,
                rendering.LeadCaseRef,
                service,
                slotStart,
                slotEnd,
                new ApprovedPrice(priceRef, amount, currency),
                payee,
                holdExpiresAt,
                link.ArtifactDigest,
                await PriceListAsync(tenantId, relationshipId, ct)
            );
        return null;
    }

    private async Task<IReadOnlyList<ApprovedPrice>> PriceListAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var latest = (await offers.ListAsync(tenantId, relationshipId, ct))
            .GroupBy(offer => offer.ItemId)
            .Select(group => group.OrderBy(offer => offer.ApprovedVersionNo).Last());
        var prices = new List<ApprovedPrice>();
        foreach (var offer in latest)
            if (
                offer.Terms.ValueKind == JsonValueKind.Object
                && offer.Terms.TryGetProperty("prices", out var list)
                && list.ValueKind == JsonValueKind.Array
            )
                foreach (var entry in list.EnumerateArray())
                    if (Price(entry) is { } price)
                        prices.Add(price);
        return prices;
    }

    private static ApprovedPrice? Price(JsonElement entry) =>
        entry.ValueKind == JsonValueKind.Object
        && entry.TryGetProperty("priceRef", out var reference)
        && reference.ValueKind == JsonValueKind.String
        && reference.GetString() is { Length: > 0 } priceRef
        && entry.TryGetProperty("amountMinor", out var amount)
        && amount.ValueKind == JsonValueKind.Number
        && amount.TryGetInt64(out var minor)
        && entry.TryGetProperty("currency", out var code)
        && code.ValueKind == JsonValueKind.String
        && code.GetString() is { Length: 3 } currency
            ? new ApprovedPrice(priceRef, minor, currency)
            : null;
}
