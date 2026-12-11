// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.5, §4.6 (WC216-R005, WC216-R006, WC216-R012, WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>consent.optin</c>: a customer message needs a live consent entry for that contact, channel and purpose, and no STOP.
/// A customer-initiated enquiry is consent to reply to that enquiry only; an imported list or the owner's declaration is never consent.
/// Email is marketing and is only sent from the business's own authenticated domain (<c>email.ownAuthenticatedDomains</c> of the rule set).
/// Dynamic: re-run at dispatch.
/// </summary>
public sealed class ConsentOptInCheck(IConsentReader consent, IContactThreadReader threads)
    : IPolicyCheck
{
    public const string CheckId = "consent.optin";
    private const string Cite = "interim rule, ADR-067 and ADR-068, PROPOSED; FD-19";

    public string Id => CheckId;
    public bool Dynamic => true;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (!PolicyRequests.IsCustomerMessage(request))
            return CheckOutcome.Pass(CheckId);
        if (string.IsNullOrWhiteSpace(request.ContactId))
            return CheckOutcome.Unavailable(CheckId, "contact_missing");
        var purpose = PolicyRequests.EffectivePurpose(request);
        if (purpose is null)
            return CheckOutcome.Unavailable(CheckId, "purpose_missing");

        var email = PolicyRequests.IsEmail(request);
        if (email)
        {
            var refused = CheckEmail(request, ruleSet);
            if (refused is not null)
                return refused;
        }

        var entries = await consent.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ContactId,
            ct
        );
        if (entries is null)
            return CheckOutcome.Unavailable(CheckId, "consent_reader_unavailable");

        if (!PolicyRequests.Is(purpose, PolicyRequests.Reply))
        {
            var thread = await threads.ReadAsync(
                request.TenantId,
                request.RelationshipId,
                request.ContactId,
                ct
            );
            if (thread is null)
                return CheckOutcome.Unavailable(CheckId, "contact_thread_unavailable");
            if (thread.StopReceived)
                return CheckOutcome.Fail(
                    CheckId,
                    PolicyVerdict.Block,
                    $"STOP received: marketing is revoked for this contact ({Cite}, rule 3)",
                    "stop_received"
                );
        }

        var enquiryRef = PolicyRequests.ContentString(request, "enquiryRef");
        var live = entries
            .Where(entry =>
                entry.Live
                && PolicyRequests.Is(entry.Channel, request.Channel)
                && PolicyRequests.Is(entry.Purpose, purpose)
            )
            .ToArray();
        var granted = live.Any(entry =>
            entry.Source == ConsentSources.ContactOptIn
            || (
                entry.Source == ConsentSources.CustomerInitiatedEnquiry
                && PolicyRequests.Is(purpose, PolicyRequests.Reply)
                && !string.IsNullOrEmpty(entry.EnquiryRef)
                && string.Equals(entry.EnquiryRef, enquiryRef, StringComparison.Ordinal)
            )
        );
        if (granted)
            return CheckOutcome.Pass(CheckId);

        if (
            entries.Any(entry =>
                entry.Source is ConsentSources.ImportedList or ConsentSources.OwnerDeclaration
            )
        )
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                $"an imported list or the owner's declaration is not consent ({Cite}, rule 4)",
                "consent_not_from_contact"
            );
        if (entries.Any(entry => entry.Source == ConsentSources.CustomerInitiatedEnquiry))
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                $"a customer-started chat is consent to reply to that enquiry only ({Cite}, rule 2)",
                "consent_missing"
            );
        return CheckOutcome.Fail(
            CheckId,
            PolicyVerdict.Block,
            $"no live consent entry for this contact, channel and purpose ({Cite}, rule 1)",
            "consent_missing"
        );
    }

    private static CheckOutcome? CheckEmail(PolicyCheckRequest request, PolicyRuleSet ruleSet)
    {
        if (!ruleSet.Reviewed && !PolicyRequests.OnPilotAllowList(request, ruleSet))
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                $"no email to customers beyond allow-listed pilot contacts while counsel has not reviewed ({Cite}, interim default)",
                "interim_no_email"
            );

        var sender =
            PolicyRequests.ContentString(request, "from")
            ?? PolicyRequests.ContentString(request, "sender");
        var domain = SenderDomain(sender);
        if (domain is null)
            return CheckOutcome.Unavailable(CheckId, "email_sender_missing");
        if (domain.Contains("waooaw", StringComparison.OrdinalIgnoreCase))
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                "the sender of a customer email is never a WAOOAW domain",
                "email_sender_platform_domain"
            );
        var own = PolicyJson.Strings(
            PolicyJson.Section(ruleSet.Body, "email"),
            "ownAuthenticatedDomains"
        );
        if (!own.Contains(domain, StringComparer.OrdinalIgnoreCase))
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                "the sender of a customer email is the business's own authenticated domain",
                "email_sender_not_own_domain"
            );
        return null;
    }

    private static string? SenderDomain(string? sender)
    {
        if (string.IsNullOrWhiteSpace(sender))
            return null;
        var at = sender.LastIndexOf('@');
        if (at < 0)
            return null;
        var domain = sender[(at + 1)..].Trim().TrimEnd('>', ' ');
        return domain.Length == 0 ? null : domain;
    }
}
