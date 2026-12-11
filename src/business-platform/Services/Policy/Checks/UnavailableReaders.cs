// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §7, §8 (WC216-R013, WC216-R015)
// Constitutional basis: C-048, C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// The fail-closed default of every reader of group J until WC-219 supplies the real one: <c>null</c> means unavailable, so the checks that
/// need it hold the item and never allow it (pack I section 8).
/// </summary>
public sealed class UnavailableConsentReader : IConsentReader
{
    public Task<IReadOnlyList<ConsentEntry>?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) => Task.FromResult<IReadOnlyList<ConsentEntry>?>(null);
}

public sealed class UnavailableContactThreadReader : IContactThreadReader
{
    public Task<ContactThread?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) => Task.FromResult<ContactThread?>(null);
}

public sealed class UnavailableActionPermissionReader : IActionPermissionReader
{
    public Task<bool?> IsGrantedAsync(
        Guid tenantId,
        Guid relationshipId,
        string operation,
        CancellationToken ct
    ) => Task.FromResult<bool?>(null);
}

public sealed class UnavailableLikenessConsentReader : ILikenessConsentReader
{
    public Task<bool?> HasLiveConsentAsync(
        Guid tenantId,
        Guid relationshipId,
        string consentRef,
        CancellationToken ct
    ) => Task.FromResult<bool?>(null);
}
