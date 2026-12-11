// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §10 GI-R004 (WC216-R013, WC216-R016)
// Constitutional basis: C-048, C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>channel.window</c>: a free-form WhatsApp message needs the customer's last inbound message inside the service window, and an
/// Instagram private reply inside its window. Both lengths are rule-set data (<c>channelWindows.whatsappHours</c>,
/// <c>channelWindows.instagramPrivateReplyHours</c>), never code. A template send (<c>content.templateId</c>) is allowed outside the window.
/// Outside the window the outcome is <c>BLOCK</c> with the approved template (<c>channelWindows.approvedTemplateId</c>) as the alternative.
/// Dynamic: re-run at dispatch.
/// </summary>
public sealed class ChannelWindowCheck(IContactThreadReader threads) : IPolicyCheck
{
    public const string CheckId = "channel.window";

    public string Id => CheckId;
    public bool Dynamic => true;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        var whatsapp = PolicyRequests.Is(request.Channel, "whatsapp");
        var instagram = PolicyRequests.Is(request.Channel, "instagram");
        if (!(whatsapp || instagram) || !PolicyRequests.IsCustomerMessage(request))
            return CheckOutcome.Pass(CheckId);
        if (!string.IsNullOrWhiteSpace(PolicyRequests.ContentString(request, "templateId")))
            return CheckOutcome.Pass(CheckId);
        if (string.IsNullOrWhiteSpace(request.ContactId))
            return CheckOutcome.Unavailable(CheckId, "contact_missing");

        var windows = PolicyJson.Section(ruleSet.Body, "channelWindows");
        if (
            !PolicyJson.TryNumber(
                windows,
                whatsapp ? "whatsappHours" : "instagramPrivateReplyHours",
                out var hours
            )
        )
            return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);

        var thread = await threads.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ContactId,
            ct
        );
        if (thread is null)
            return CheckOutcome.Unavailable(CheckId, "contact_thread_unavailable");

        if (
            thread.LastInboundAt is { } lastInbound
            && request.When >= lastInbound
            && request.When - lastInbound <= TimeSpan.FromHours(hours)
        )
            return CheckOutcome.Pass(CheckId);

        return CheckOutcome.Fail(
            CheckId,
            PolicyVerdict.Block,
            whatsapp
                ? "the customer-service window is closed: only an approved template may be sent"
                : "the private-reply window is closed: only an approved template may be sent",
            "window_closed",
            alternatives:
            [
                new PolicyAlternative(
                    "APPROVED_TEMPLATE",
                    PolicyJson.String(windows, "approvedTemplateId")
                ),
            ]
        );
    }
}
