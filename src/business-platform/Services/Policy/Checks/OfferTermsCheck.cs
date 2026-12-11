// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §10 GI-R006 (WC216-R013, WC216-R018)
// Constitutional basis: C-001, C-048, C-049, C-059, C-063

using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>offer.terms</c>: every price, percentage and discount a text states must come from an offer the owner approved (the
/// <c>approved_offers</c> entries of WC-215). A figure or a discount that is in none of them is an extra discount or a changed price and goes to
/// the owner (<c>HOLD_FOR_OWNER</c>) with a one-screen summary. A text that states none passes without reading the list.
/// </summary>
public sealed partial class OfferTermsCheck(IApprovedOfferStore? offers) : IPolicyCheck
{
    public const string CheckId = "offer.terms";

    public string Id => CheckId;
    public bool Dynamic => false;

    [GeneratedRegex(
        @"(?:₹|\brs\.?|\binr)\s*(?<n>\d[\d,]*(?:\.\d+)?)|(?<n>\d[\d,]*(?:\.\d+)?)\s*(?:rs\b|rupees?\b|inr\b)|(?<n>\d+(?:\.\d+)?)\s*(?:%|percent\b|per cent\b)",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant
    )]
    private static partial Regex Figure();

    [GeneratedRegex(
        @"\b(?:discounts?|cashback|freebie|complimentary|special price|(?:\d+\s*%|percent|per cent)\s*off|free of charge|for free)\b",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant
    )]
    private static partial Regex DiscountWord();

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        var figures = Figures(request.Text);
        var discounts = DiscountWord().Matches(request.Text).Select(match => match.Value).ToArray();
        if (figures.Count == 0 && discounts.Length == 0)
            return CheckOutcome.Pass(CheckId);
        if (offers is null)
            return CheckOutcome.Unavailable(CheckId, "offer_list_unavailable");

        var approved = await offers.ListAsync(request.TenantId, request.RelationshipId, ct);
        var approvedFigures = new HashSet<decimal>();
        var approvedText = new List<string>();
        foreach (var offer in approved)
            Collect(offer.Terms, approvedFigures, approvedText);

        var unapproved = figures
            .Where(figure => !approvedFigures.Contains(figure))
            .Select(figure => figure.ToString("0.##", CultureInfo.InvariantCulture))
            .Distinct()
            .ToArray();
        var unapprovedDiscounts =
            figures.Count > 0
                ? []
                : discounts
                    .Where(word =>
                        !approvedText.Any(text =>
                            text.Contains(word, StringComparison.OrdinalIgnoreCase)
                        )
                    )
                    .Distinct(StringComparer.OrdinalIgnoreCase)
                    .ToArray();
        if (unapproved.Length == 0 && unapprovedDiscounts.Length == 0)
            return CheckOutcome.Pass(CheckId);

        var what =
            unapproved.Length > 0
                ? $"the figure {string.Join(", ", unapproved)} is not in your approved offers"
                : $"\"{unapprovedDiscounts[0]}\" is not in your approved offers";
        return CheckOutcome.Fail(
            CheckId,
            PolicyVerdict.HoldForOwner,
            "price and offer must match the owner's approved list; any extra discount goes to the owner",
            "offer_not_approved",
            handover: new PolicyHandover(
                $"The reply says something about price that you have not approved: {what}. Nothing is sent until you decide.",
                ["KEEP_APPROVED_TERMS", "EDIT_THE_REPLY", "APPROVE_THIS_OFFER"]
            )
        );
    }

    private static HashSet<decimal> Figures(string text)
    {
        var found = new HashSet<decimal>();
        foreach (Match match in Figure().Matches(text))
            if (TryNumber(match.Groups["n"].Value, out var number))
                found.Add(number);
        return found;
    }

    private static bool TryNumber(string raw, out decimal number) =>
        decimal.TryParse(
            raw.Replace(",", string.Empty, StringComparison.Ordinal),
            NumberStyles.AllowDecimalPoint,
            CultureInfo.InvariantCulture,
            out number
        );

    /// <summary>Every number and every figure written inside a string of the approved terms, and every string for the discount words.</summary>
    private static void Collect(JsonElement element, HashSet<decimal> figures, List<string> text)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Number when element.TryGetDecimal(out var number):
                figures.Add(number);
                break;
            case JsonValueKind.String:
                var value = element.GetString() ?? string.Empty;
                text.Add(value);
                if (TryNumber(value, out var parsed))
                    figures.Add(parsed);
                figures.UnionWith(Figures(value));
                break;
            case JsonValueKind.Array:
                foreach (var item in element.EnumerateArray())
                    Collect(item, figures, text);
                break;
            case JsonValueKind.Object:
                foreach (var property in element.EnumerateObject())
                    Collect(property.Value, figures, text);
                break;
        }
    }
}
