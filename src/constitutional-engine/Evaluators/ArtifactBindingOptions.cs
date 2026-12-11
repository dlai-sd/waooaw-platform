// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Backward compatibility and flags (WC215-R004)
// Constitutional basis: C-023, C-059, C-063

namespace Waooaw.ConstitutionalEngine.Evaluators;

/// <summary>
/// The two Constitutional Engine hardening switches, bound from the <c>ArtifactBinding</c> configuration section
/// (feature settings <c>ce_artifact_binding_strict_decisions</c> and <c>ce_artifact_binding_verify_evidence</c>).
/// Both are off by default, which keeps the evaluator exactly as it was before WC-215.
/// </summary>
public sealed class ArtifactBindingOptions
{
    public const string SectionName = "ArtifactBinding";

    /// <summary>CE-1: a decision action must be customer explicit, deterministic and name its actor.</summary>
    public bool StrictDecisions { get; set; }

    /// <summary>CE-2: an execute step must be backed by two genuine, bound and fresh evidence records.</summary>
    public bool VerifyEvidence { get; set; }
}
