"""Packet-owned outcome proof: evidence model, verdict logic and replayable chain. Reusable; it imports nothing from any skill."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §1 to §11
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R033
# Constitutional basis: C-049, C-059, C-062

from .chain import ChainError, ChainEvent, Correction, EventType, EvidenceChain, Writer
from .compare import normalise, texts_equal
from .evidence import (
    ActorEvidence,
    ApprovedTarget,
    EvidenceError,
    EvidenceKind,
    NonExecutionEvidence,
    ObservationKind,
    OwnerExecutionClaim,
    ProposedContent,
    ProviderPending,
    ProviderRejection,
    RelationshipStoppedError,
    SyntheticEvidenceError,
    UntrustedText,
    digest_of,
)
from .observation import Observation, ObservationContext, Origin, Session
from .target import TargetIdentity
from .verdict import (
    OBSERVATION_DEADLINE,
    UNATTRIBUTED,
    Diagnostic,
    ExperimentEvidence,
    ExperimentStatus,
    OutcomeScore,
    Verdict,
    VerdictRecord,
    claim_customer_outcome_proof,
    evaluate,
)

# The packet declares no tool and makes no model call: it only compares evidence it is given.
PACKET_DECLARED_TOOLS: tuple[str, ...] = ()

__all__ = [
    "OBSERVATION_DEADLINE",
    "PACKET_DECLARED_TOOLS",
    "UNATTRIBUTED",
    "ActorEvidence",
    "ApprovedTarget",
    "ChainError",
    "ChainEvent",
    "Correction",
    "Diagnostic",
    "EventType",
    "EvidenceChain",
    "EvidenceError",
    "EvidenceKind",
    "ExperimentEvidence",
    "ExperimentStatus",
    "NonExecutionEvidence",
    "Observation",
    "ObservationContext",
    "ObservationKind",
    "Origin",
    "OutcomeScore",
    "OwnerExecutionClaim",
    "ProposedContent",
    "ProviderPending",
    "ProviderRejection",
    "RelationshipStoppedError",
    "Session",
    "SyntheticEvidenceError",
    "TargetIdentity",
    "UntrustedText",
    "Verdict",
    "VerdictRecord",
    "Writer",
    "claim_customer_outcome_proof",
    "digest_of",
    "evaluate",
    "normalise",
    "texts_equal",
]
