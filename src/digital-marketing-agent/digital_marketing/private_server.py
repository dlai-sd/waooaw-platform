"""Digital Marketing adapter private mutual-TLS listener: the Business Platform employment channel."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.1, A.2, A.5, A.6 and B.1
# Constitutional basis: C-002, C-003, C-005, C-023, C-035, C-059, C-063, C-065

from uuid import UUID

from fastapi import FastAPI
from runtime_contract.employment import (
    DependencyIsolationAssessment,
    DependencyIsolationRequest,
    EmploymentInterfaceManifest,
    InductionRequirementSet,
    MaterialChangeAssessment,
    MaterialChangeRequest,
    PerformanceAssessment,
    PlanValidationAssessment,
    PlanValidationRequest,
)
from runtime_contract.employment_http import context_unavailable, create_employment_app
from runtime_contract.private_listener import run_private_listener
from runtime_contract.runtime_workload_credentials import CredentialHolder

from .employment import DmaEmploymentSemantics


class ManifestOnlyEmploymentSemantics:
    """The manifest is live from the embedded artifact; the five relationship-context routes answer unavailable (ADR-059 A.6)."""

    def __init__(self, semantics: DmaEmploymentSemantics) -> None:
        self._semantics = semantics

    def manifest(self, agent_type: str, agent_version: str, manifest_version: str) -> EmploymentInterfaceManifest:
        return self._semantics.manifest(agent_type, agent_version, manifest_version)

    def induction_requirements(self, relationship_id: UUID, manifest_version: str) -> InductionRequirementSet:
        context_unavailable()

    def validate_plan(
        self, relationship_id: UUID, idempotency_key: UUID, request: PlanValidationRequest
    ) -> PlanValidationAssessment:
        context_unavailable()

    def classify_material_change(
        self, relationship_id: UUID, idempotency_key: UUID, request: MaterialChangeRequest
    ) -> MaterialChangeAssessment:
        context_unavailable()

    def evaluate_dependency_isolation(
        self, relationship_id: UUID, idempotency_key: UUID, request: DependencyIsolationRequest
    ) -> DependencyIsolationAssessment:
        context_unavailable()

    def performance_assessment(self, relationship_id: UUID, review_period_ref: str) -> PerformanceAssessment:
        context_unavailable()


def build_employment_semantics() -> ManifestOnlyEmploymentSemantics:
    return ManifestOnlyEmploymentSemantics(
        DmaEmploymentSemantics(context_unavailable, context_unavailable, context_unavailable, context_unavailable)
    )


def create_employment_service_app(holder: CredentialHolder) -> FastAPI:
    return create_employment_app(build_employment_semantics(), holder)


def main() -> None:
    run_private_listener(create_employment_service_app)


if __name__ == "__main__":
    main()
