// Implements: architecture/reference/components/dma-executors-pack.md §7.5, §7.6 check 3, §7.9, §7.11 GX-MSG-R012 (WC219-R048)
// Constitutional basis: C-043, C-051, C-059, C-063, ADR-053, ADR-066

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

public sealed record MessagingReservationRequest(
    Guid TenantId,
    Guid RelationshipId,
    string ReservationRef,
    string Unit
);

public sealed record MessagingReservationDecision(bool Reserved, string? Code)
{
    public static MessagingReservationDecision Refuse(string code) => new(false, code);
}

/// <summary>
/// Check 3 for a WhatsApp send: one unit is reserved before the call, settled after it and released when the call is refused outright
/// (pack M). A reservation is keyed by the request, so a replay finds what it already took and never takes it twice.
/// </summary>
public interface IMessagingUnitReservations
{
    Task<MessagingReservationDecision> ReserveAsync(
        MessagingReservationRequest request,
        CancellationToken ct
    );

    Task SettleAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        CancellationToken ct
    );

    Task ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        CancellationToken ct
    );
}

public sealed class UnconfiguredMessagingUnitReservations : IMessagingUnitReservations
{
    public Task<MessagingReservationDecision> ReserveAsync(
        MessagingReservationRequest request,
        CancellationToken ct
    ) => Task.FromResult(MessagingReservationDecision.Refuse(PublicationCodes.NotConfigured));

    public Task SettleAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        CancellationToken ct
    ) => Task.CompletedTask;

    public Task ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        CancellationToken ct
    ) => Task.CompletedTask;
}

/// <summary>The Thread Catalog as the messaging executor reads it: is a unit registered. A unit that is not registered has no price, so nothing is sent.</summary>
public interface IMessagingThreadCatalogUnits
{
    Task<bool> IsRegisteredAsync(string unit, CancellationToken ct);
}

public sealed class UnregisteredMessagingThreadCatalogUnits : IMessagingThreadCatalogUnits
{
    public Task<bool> IsRegisteredAsync(string unit, CancellationToken ct) =>
        Task.FromResult(false);
}

/// <summary>Which unit a WhatsApp send uses. Comment and direct-message replies on Instagram and Facebook carry model units only (fact 13).</summary>
public static class MessagingUnitSelector
{
    public static string? UnitFor(
        string operation,
        ApprovedMessagingTemplate? template,
        string purpose
    ) =>
        operation switch
        {
            ExecutorOperations.WhatsAppSessionReply => MessagingUnits.ServiceReply,
            ExecutorOperations.WhatsAppTemplateSend when template is null => null,
            ExecutorOperations.WhatsAppTemplateSend => IsMarketing(template, purpose)
                ? MessagingUnits.TemplateMarketing
                : MessagingUnits.TemplateUtility,
            _ => null,
        };

    /// <summary>Mixed content is marketing: a template, or a purpose, that promotes anything makes the whole send marketing.</summary>
    public static bool IsMarketing(ApprovedMessagingTemplate? template, string purpose) =>
        (template?.IsMarketing ?? false)
        || string.Equals(purpose, MessagingPurposes.Marketing, StringComparison.Ordinal);
}

/// <summary>Whether a template and the values sent with it match what the owner approved: the name, the locale and exactly the declared variables.</summary>
public static class MessagingTemplateRules
{
    private const int MaxVariableLength = 1024;

    public static bool Matches(ApprovedMessagingTemplate template, MessagingTemplateRef sent)
    {
        if (
            !template.Approved
            || !string.Equals(template.Name, sent.Name, StringComparison.Ordinal)
            || !string.Equals(template.Locale, sent.Locale, StringComparison.Ordinal)
            || template.Variables.Count != sent.Variables.Count
        )
            return false;
        return template.Variables.All(name =>
            sent.Variables.TryGetValue(name, out var value)
            && !string.IsNullOrWhiteSpace(value)
            && value.Length <= MaxVariableLength
            && !value.Contains('\n', StringComparison.Ordinal)
            && !value.Contains('\t', StringComparison.Ordinal)
        );
    }
}

/// <summary>
/// Check 3 for the messaging family: a WhatsApp send reserves its unit, and a unit with no Thread Catalog entry is <c>price_unknown</c>.
/// Every other family goes to the port that was registered before, so this stays one decoration over the family-blind check.
/// </summary>
public sealed class MessagingCostReservationPort(
    ICostReservationPort inner,
    IMessagingUnitReservations reservations,
    IMessagingThreadCatalogUnits units,
    IMessagingTemplateRegistry templates
) : ICostReservationPort
{
    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (request.Family != SandboxFamilies.Messaging)
            return await inner.CheckAsync(request, ct);
        if (!MessagingOperations.IsWhatsApp(request.Operation))
            return PreflightResult.Pass;
        var rendering = MessagingRendering.TryParse(request.Rendering);
        if (rendering is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        ApprovedMessagingTemplate? template = null;
        if (MessagingOperations.IsTemplate(request.Operation))
        {
            if (rendering.Template is not { } sent)
                return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
            template = await templates.FindAsync(
                request.TenantId,
                request.RelationshipId,
                sent.Name,
                sent.Locale,
                ct
            );
            if (template is null || !MessagingTemplateRules.Matches(template, sent))
                return PreflightResult.Refuse(MessagingCodes.TemplateNotApproved);
        }
        var unit = MessagingUnitSelector.UnitFor(
            request.Operation,
            template,
            rendering.EffectivePurpose
        );
        if (unit is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (!await units.IsRegisteredAsync(unit, ct))
            return PreflightResult.Refuse(MessagingCodes.PriceUnknown);
        var decision = await reservations.ReserveAsync(
            new MessagingReservationRequest(
                request.TenantId,
                request.RelationshipId,
                request.IdempotencyKey,
                unit
            ),
            ct
        );
        return decision.Reserved
            ? PreflightResult.Pass
            : PreflightResult.Refuse(decision.Code ?? PublicationCodes.NotConfigured);
    }
}
