// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, CE-2 (WC215-R006)
// Constitutional basis: C-005, C-023, C-027, C-059

using Waooaw.ConstitutionalEngine.Data.Entities;

namespace Waooaw.ConstitutionalEngine.Evaluators;

/// <summary>
/// Reads one evidence record by id, scoped to one tenant. A record of another tenant and an unknown id are
/// indistinguishable: both return null. An exception means the store could not answer; callers fail closed.
/// </summary>
public interface IEvidenceLookup
{
    Task<EvidenceRecord?> FindAsync(
        Guid tenantId,
        Guid evidenceId,
        CancellationToken cancellationToken
    );
}
