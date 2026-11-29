"""Employment interface routes of Agent Runtime Adapter Contract v1, registered only where an authorizer is supplied."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.5; adr/ADR-049-agent-runtime-adapter-transport-and-isolation.md
# Constitutional basis: C-002, C-003, C-005, C-023, C-035, C-059, C-063, C-065

from __future__ import annotations

from collections.abc import Awaitable, Callable
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request

from .employment import (
    DependencyIsolationAssessment,
    DependencyIsolationRequest,
    EmploymentDomainSemantics,
    EmploymentInterfaceManifest,
    InductionRequirementSet,
    MaterialChangeAssessment,
    MaterialChangeRequest,
    PerformanceAssessment,
    PlanValidationAssessment,
    PlanValidationRequest,
)


def register_employment_routes(
    app: FastAPI,
    employment_semantics: EmploymentDomainSemantics | None,
    employment_authorizer: Callable[[Request], Awaitable[None]] | None,
) -> None:
    def configured_employment_semantics() -> EmploymentDomainSemantics:
        if employment_semantics is None:
            raise HTTPException(status_code=503, detail="DOMAIN_SEMANTICS_UNAVAILABLE")
        return employment_semantics

    async def require_employment_envelope(request: Request) -> None:
        if employment_authorizer is None:
            raise HTTPException(status_code=503, detail="DOMAIN_AUTHORIZATION_UNAVAILABLE")
        await employment_authorizer(request)

    employment_dependencies = [Depends(require_employment_envelope)]

    @app.get(
        "/internal/v1/employment-interface/manifest",
        response_model=EmploymentInterfaceManifest,
        dependencies=employment_dependencies,
    )
    async def employment_manifest(
        agent_type: str = Query(alias="agentType", min_length=1, max_length=100),
        agent_version: str = Query(alias="agentVersion", min_length=1, max_length=64),
        manifest_version: str = Query(alias="manifestVersion", min_length=1, max_length=64),
        _correlation_id: UUID = Header(alias="X-Correlation-Id"),
    ) -> EmploymentInterfaceManifest:
        return configured_employment_semantics().manifest(
            agent_type,
            agent_version,
            manifest_version,
        )

    @app.get(
        "/internal/v1/relationships/{relationship_id}/employment/induction-requirements",
        response_model=InductionRequirementSet,
        dependencies=employment_dependencies,
    )
    async def employment_induction_requirements(
        relationship_id: UUID,
        manifest_version: str = Query(alias="manifestVersion", min_length=1, max_length=64),
        _correlation_id: UUID = Header(alias="X-Correlation-Id"),
    ) -> InductionRequirementSet:
        return configured_employment_semantics().induction_requirements(
            relationship_id,
            manifest_version,
        )

    @app.post(
        "/internal/v1/relationships/{relationship_id}/employment/plan-validation",
        response_model=PlanValidationAssessment,
        dependencies=employment_dependencies,
    )
    async def employment_plan_validation(
        relationship_id: UUID,
        request: PlanValidationRequest,
        idempotency_key: UUID = Header(alias="Idempotency-Key"),
        _correlation_id: UUID = Header(alias="X-Correlation-Id"),
    ) -> PlanValidationAssessment:
        return configured_employment_semantics().validate_plan(
            relationship_id,
            idempotency_key,
            request,
        )

    @app.post(
        "/internal/v1/relationships/{relationship_id}/employment/material-change-classification",
        response_model=MaterialChangeAssessment,
        dependencies=employment_dependencies,
    )
    async def employment_material_change(
        relationship_id: UUID,
        request: MaterialChangeRequest,
        idempotency_key: UUID = Header(alias="Idempotency-Key"),
        _correlation_id: UUID = Header(alias="X-Correlation-Id"),
    ) -> MaterialChangeAssessment:
        return configured_employment_semantics().classify_material_change(
            relationship_id,
            idempotency_key,
            request,
        )

    @app.post(
        "/internal/v1/relationships/{relationship_id}/employment/dependency-isolation",
        response_model=DependencyIsolationAssessment,
        dependencies=employment_dependencies,
    )
    async def employment_dependency_isolation(
        relationship_id: UUID,
        request: DependencyIsolationRequest,
        idempotency_key: UUID = Header(alias="Idempotency-Key"),
        _correlation_id: UUID = Header(alias="X-Correlation-Id"),
    ) -> DependencyIsolationAssessment:
        return configured_employment_semantics().evaluate_dependency_isolation(
            relationship_id,
            idempotency_key,
            request,
        )

    @app.get(
        "/internal/v1/relationships/{relationship_id}/employment/performance-assessments/{review_period_ref}",
        response_model=PerformanceAssessment,
        dependencies=employment_dependencies,
    )
    async def employment_performance_assessment(
        relationship_id: UUID,
        review_period_ref: str,
        _correlation_id: UUID = Header(alias="X-Correlation-Id"),
    ) -> PerformanceAssessment:
        return configured_employment_semantics().performance_assessment(
            relationship_id,
            review_period_ref,
        )
