# Implements: architecture/reference/components/professional-runtime.md
# Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R009
# Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Constitutional basis: C-001, C-059, C-101
# constitutional_basis: C-025 (PAAS exclusive), C-001 (Emergency Stop ≤250ms),
#   C-059, C-063, ADR-015 (Temporal), ADR-018 (Emergency Stop signal)

import asyncio
import logging
import os
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from temporalio.api.workflowservice.v1 import DescribeNamespaceRequest
from temporalio.client import Client as TemporalClient
from temporalio.client import TLSConfig
from temporalio.service import RPCError
from temporalio.worker import Worker

from constitutional_gateway import GrpcConversationConstitutionalGateway
from routers.conversation_execution import (
    TEMPORAL_TASK_QUEUE,
    problem_response,
)
from routers.conversation_execution import router as conversation_execution_router
from routers.conversation_models import ExecutionProblemCode, HealthResponse
from routers.emergency_stop import KeycloakJWTValidator
from routers.emergency_stop import router as emergency_stop_router
from routers.sessions import router as sessions_router
from routers.voice_orchestration import (
    ConstitutionalVoiceStopAuthority,
    HttpAirTranscriptionClient,
    UnavailableAirClient,
    UnavailableStopAuthority,
)
from routers.voice_orchestration import router as voice_orchestration_router
from relationship_workspace import configure_relationship_workspace, service_link_router
from relationship_workspace import router as relationship_workspace_router
from standing_event_turns import router as standing_event_turns_router
from employment_protocol import configure_employment_protocol
from employment_air_gateway import EmploymentAirGateway
from adapter_gateway_factory import build_adapter_gateway
from real_work_gateway import BusinessPlatformRealWorkGateway
from trial_induction import AdapterTrialInductionClient, workload_uri_from_credentials
from spend_client import WbeSpendClient
from activities.conversation_dispatch import ConversationDispatchActivity
from workflows.conversation_execution_workflow import ConversationExecutionWorkflow
from relationship_workspace import DATABASE_URL_ENVIRONMENT
from routers.schedule import router as schedule_router
from scheduler.owner_notice import build_owner_notification_declarer
from scheduler.proactive_wiring import proactive_builder
from scheduler.runtime import build_booking_store, build_scheduler_worker, compose_scheduler
from scheduler.settings import ScheduleSettingsError, scheduler_enabled
from media_wiring import build_media_tool_handlers
from runtime_switches import PlatformSwitchesClient, RuntimeSwitches
from trial_planner_runtime import build_trial_planner_hook
from scheduler.stop_barrier import RunContextRegistry, ScheduledStopBarrier

logger = logging.getLogger(__name__)


async def connect_temporal_client() -> TemporalClient:
    """Connect to self-hosted Temporal or Temporal Cloud using canonical environment names."""
    cloud_namespace = os.getenv("TEMPORAL_CLOUD_NAMESPACE")
    address = (
        os.getenv("TEMPORAL_ADDRESS")
        or os.getenv("TEMPORAL_CLOUD_ADDRESS")
        or (cloud_namespace if cloud_namespace and ":" in cloud_namespace else None)
        or "localhost:7233"
    )
    namespace = (
        os.getenv("TEMPORAL_NAMESPACE")
        or os.getenv("TEMPORAL_CLOUD_NAMESPACE_NAME")
        or (cloud_namespace if cloud_namespace and ":" not in cloud_namespace else None)
        or "default"
    )
    certificate_path = os.getenv("TEMPORAL_CLOUD_CERT_PATH")
    private_key_path = os.getenv("TEMPORAL_CLOUD_KEY_PATH")
    if bool(certificate_path) != bool(private_key_path):
        raise ValueError("Temporal Cloud certificate and key paths must be configured together")
    tls = None
    if certificate_path and private_key_path:
        certificate, private_key = await asyncio.gather(
            asyncio.to_thread(Path(certificate_path).read_bytes),
            asyncio.to_thread(Path(private_key_path).read_bytes),
        )
        tls = TLSConfig(
            client_cert=certificate,
            client_private_key=private_key,
        )
    return await TemporalClient.connect(address, namespace=namespace, tls=tls)


async def recover_temporal_worker(application: FastAPI, stop: asyncio.Event) -> None:
    """Connect Temporal in the background so dependency recovery never blocks HTTP startup."""
    startup_attempts = int(os.getenv("TEMPORAL_STARTUP_ATTEMPTS", "20"))
    startup_interval = float(os.getenv("TEMPORAL_STARTUP_INTERVAL_SECONDS", "5"))
    for attempt in range(1, startup_attempts + 1):
        if stop.is_set():
            return
        try:
            temporal = await connect_temporal_client()
            await temporal.workflow_service.describe_namespace(
                DescribeNamespaceRequest(namespace=temporal.namespace),
            )
            worker = Worker(
                temporal,
                task_queue=TEMPORAL_TASK_QUEUE,
                workflows=[ConversationExecutionWorkflow],
                activities=[ConversationDispatchActivity(application).dispatch],
            )
            worker_task = asyncio.create_task(worker.run(), name="conversation-execution-worker")
            application.state.temporal_client = temporal
            application.state.temporal_worker = worker
            application.state.temporal_worker_task = worker_task
            scheduler_runtime = getattr(application.state, "scheduler_runtime", None)
            if scheduler_runtime is not None:
                # The scheduler's own Worker on its own queue; it exists only while Scheduler__Enabled is on (WC216-R028).
                scheduler_worker = build_scheduler_worker(temporal, scheduler_runtime)
                application.state.scheduler_worker = scheduler_worker
                application.state.scheduler_worker_task = asyncio.create_task(scheduler_worker.run(), name="scheduler-worker")
            return
        except (OSError, RPCError, RuntimeError, ValueError):
            if attempt == startup_attempts:
                logger.error(
                    "Temporal startup retries exhausted; Professional Runtime remains fail-safe unavailable",
                    exc_info=True,
                )
                return
            logger.warning(
                "Temporal startup unavailable; retrying",
                extra={"attempt": attempt, "max_attempts": startup_attempts},
            )
            try:
                await asyncio.wait_for(stop.wait(), timeout=startup_interval)
            except TimeoutError:
                pass


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Own production auth, CE, Temporal, and conversation worker composition."""
    application.state.temporal_client = None
    application.state.temporal_worker = None
    application.state.temporal_worker_task = None
    application.state.scheduler_runtime = None
    application.state.scheduler_worker = None
    application.state.scheduler_worker_task = None
    application.state.schedule_proposals = None
    application.state.scheduler_run_contexts = RunContextRegistry()
    application.state.owner_notification_declarer = None
    application.state.bp_service_jwt_secret = os.getenv("BP_SERVICE_JWT_SECRET")
    application.state.conversation_constitutional_gateway = None
    application.state.emergency_stop_jwt_validator = None
    application.state.employment_air_gateway = None
    gateway: GrpcConversationConstitutionalGateway | None = None
    keycloak_client: httpx.AsyncClient | None = None
    air_client: httpx.AsyncClient | None = None
    employment_air_gateway: EmploymentAirGateway | None = None
    ce_address = os.getenv("CONSTITUTIONAL_ENGINE_ADDRESS")
    if ce_address:
        gateway = GrpcConversationConstitutionalGateway(ce_address)
        application.state.conversation_constitutional_gateway = gateway
        application.state.voice_stop_authority = ConstitutionalVoiceStopAuthority(gateway)
    air_base_url = os.getenv("AIR_TRANSCRIPTION_BASE_URL")
    air_secret = os.getenv("PR_SERVICE_JWT_SECRET")
    if air_base_url and air_secret:
        air_client = httpx.AsyncClient(timeout=15.0)
        application.state.air_transcription_client = HttpAirTranscriptionClient(air_base_url, air_secret, air_client)
    employment_air_base_url = os.getenv("AIR_EMPLOYMENT_BASE_URL")
    workload_credentials = os.getenv("WAOOAW_WORKLOAD_CREDENTIALS")
    credential_holder = getattr(application.state, "workload_credentials", None)
    if employment_air_base_url and workload_credentials:
        employment_air_gateway = EmploymentAirGateway.from_credentials(
            employment_air_base_url,
            Path(workload_credentials),
        )
        application.state.employment_air_gateway = employment_air_gateway
    elif employment_air_base_url and credential_holder is not None:
        # WC222-R001: with Key Vault credentials (no folder) the gateway signs from the holder's current snapshot at every call.
        try:
            employment_air_gateway = EmploymentAirGateway.from_holder(employment_air_base_url, credential_holder)
            application.state.employment_air_gateway = employment_air_gateway
        except Exception:
            logger.error("Employment AI Runtime gateway not built from the credential holder", exc_info=True)
    application.state.trial_induction_client = None
    trial_induction_client: AdapterTrialInductionClient | None = None
    dma_adapter_base_url = os.getenv("DMA_ADAPTER_BASE_URL")
    pr_workload_uri = os.getenv("PR_WORKLOAD_URI") or (
        workload_uri_from_credentials(Path(workload_credentials)) if workload_credentials else None
    )
    if dma_adapter_base_url and air_secret and pr_workload_uri:
        trial_induction_client = AdapterTrialInductionClient(
            dma_adapter_base_url,
            air_secret,
            pr_workload_uri,
            httpx.AsyncClient(timeout=30.0),
        )
        application.state.trial_induction_client = trial_induction_client
    # WC-225: the employed turn's adapter execution gateway; None (the delivered behaviour) unless EMPLOYED_ADAPTER_GATEWAY_ENABLED is "true".
    application.state.adapter_gateway = build_adapter_gateway(os.environ, bearer=air_secret, workload_uri=pr_workload_uri)
    application.state.real_work_gateway = None
    application.state.real_work_spend_client = None
    real_work_gateway: BusinessPlatformRealWorkGateway | None = None
    spend_client: WbeSpendClient | None = None
    bp_base_url = os.getenv("BP_REAL_WORK_BASE_URL")
    if bp_base_url and workload_credentials:
        real_work_gateway = BusinessPlatformRealWorkGateway.from_credentials(bp_base_url, Path(workload_credentials))
        application.state.real_work_gateway = real_work_gateway
    wbe_spend_base_url = os.getenv("WBE_SPEND_BASE_URL")
    if wbe_spend_base_url and workload_credentials:
        spend_client = WbeSpendClient.from_credentials(wbe_spend_base_url, Path(workload_credentials))
        application.state.real_work_spend_client = spend_client
    # WC-219 (W2): the Founder's runtime switches overlay the environment for the five live keys. A failed poll keeps the environment value.
    # With a credentials folder the client is fixed at start; with Key Vault credentials (no folder) it reads the holder's current snapshot at
    # every poll, so a rotated credential is used without a restart (WC-220 D2).
    switches_client: PlatformSwitchesClient | None = None
    if bp_base_url and workload_credentials:
        switches_client = PlatformSwitchesClient.from_credentials(bp_base_url, Path(workload_credentials))
    elif bp_base_url and credential_holder is not None and credential_holder.refreshable:
        switches_client = PlatformSwitchesClient.from_holder(bp_base_url, credential_holder)
        # The first read needs a verified snapshot; without this it would wait for the next poll.
        with suppress(TimeoutError):
            await asyncio.wait_for(asyncio.to_thread(credential_holder.refresh_once), timeout=5.0)
    switches = RuntimeSwitches(switches_client)
    application.state.runtime_switches = switches
    with suppress(TimeoutError):
        await asyncio.wait_for(switches.refresh(), timeout=5.0)
    live_environment = switches.overlay(os.environ)
    # WC-220 6A: the trial planner hook. Built only when Business Platform, the workload credentials and the agent's data are all present; it does
    # nothing until the Founder switches ai_native_trial_ui and trial_planner_enabled are exactly "true". Its spend and observation have their own
    # switches (trial_spend_enabled, trial_observation_enabled) and fail closed without their data or their handler.
    application.state.trial_planner_hook = build_trial_planner_hook(
        loop=asyncio.get_running_loop(),
        environ=os.environ,
        switches=switches,
        bp_base_url=bp_base_url,
        billing_base_url=wbe_spend_base_url,
        credentials=Path(workload_credentials) if workload_credentials else None,
        data_directory=Path(os.getenv("TRIAL_PLANNER_DATA_DIR") or Path(__file__).resolve().parent / "agent-data" / "declared"),  # noqa: ASYNC240 - one-time path resolution at start-up
        environment=os.getenv("WAOOAW_ENVIRONMENT", ""),
        observation_handler=getattr(application.state, "observation_tool_handler", None),
        llm_handler=getattr(application.state, "llm_tool_handler", None),
        air_gateway=getattr(application.state, "employment_air_gateway", None),
        holder=credential_holder if not workload_credentials else None,
        proposal_gateway=real_work_gateway,
        adapter_gateway=application.state.adapter_gateway,
    )
    # The handler the hook assembled for trial reads (None without a configured fetch worker); exposed so the same chain is the one that is tested.
    application.state.observation_tool_handler = getattr(application.state.trial_planner_hook, "observation_handler", None)
    # llm_tool_handler stays unset on purpose: AI Runtime accepts a generation only under a Business Platform-issued mandate. With TRIAL_MODEL_PASS_ENABLED
    # exactly "true" (and the planner on) the hook builds its own handler over the employment gateway and asks Business Platform for a one-turn trial pass
    # bound to the planner's reservation; with the switch off, or no pass, the planner chooses with its code scorer. Nothing waits on a model (R016).
    application.state.media_tool_handlers = build_media_tool_handlers(
        os.environ, switches, air_base_url=air_base_url, service_secret=air_secret
    )
    # WC216-R043: with Scheduler__Enabled on, a missing schedule setting raises here and the runtime does not start.
    scheduler_runtime = None
    if scheduler_enabled(live_environment):
        credential_root = Path(workload_credentials) if workload_credentials else None
        if credential_root is not None and bp_base_url:
            application.state.owner_notification_declarer = build_owner_notification_declarer(bp_base_url, credential_root)
        try:
            scheduler_runtime = compose_scheduler(
                live_environment,
                credentials=credential_root,
                business_platform_url=bp_base_url,
                store=build_booking_store(os.getenv(DATABASE_URL_ENVIRONMENT)),
                temporal_client=lambda: application.state.temporal_client,
                timeline_sink=real_work_gateway,
                # Without the engine there is no durable stop fence: the barrier is absent and every dispatch refuses to run.
                barrier=ScheduledStopBarrier(gateway, application.state.scheduler_run_contexts) if gateway is not None else None,
                notifier=getattr(application.state, "owner_notification_declarer", None),
                run_contexts=application.state.scheduler_run_contexts,
                proactive_build=proactive_builder(
                    directory=Path(
                        os.getenv("TRIAL_PLANNER_DATA_DIR") or Path(__file__).resolve().parent / "agent-data" / "declared"  # noqa: ASYNC240 - one-time path resolution at start-up
                    ),
                    credentials=credential_root,
                    business_platform_url=bp_base_url,
                    barrier=ScheduledStopBarrier(gateway, application.state.scheduler_run_contexts)
                    if gateway is not None
                    else None,
                    temporal_client=lambda: application.state.temporal_client,
                    environment=live_environment,
                )
                if credential_root is not None and bp_base_url
                else None,
            )
        except (ScheduleSettingsError, RuntimeError):
            # An environment that is on keeps today's rule (start-up stops). A switch turned on at runtime never stops the service.
            if scheduler_enabled(os.environ):
                raise
            logger.error("scheduler switched on at runtime but its settings are incomplete; it stays off", exc_info=True)
    application.state.scheduler_runtime = scheduler_runtime
    application.state.schedule_proposals = scheduler_runtime.proposals if scheduler_runtime is not None else None
    jwks_url = os.getenv("KEYCLOAK_JWKS_URL")
    if jwks_url:
        issuer = os.getenv("KEYCLOAK_ISSUER") or jwks_url.removesuffix("/protocol/openid-connect/certs")
        audience = os.getenv("KEYCLOAK_AUDIENCE", "waooaw-platform")
        keycloak_client = httpx.AsyncClient(timeout=2.0)
        application.state.emergency_stop_jwt_validator = KeycloakJWTValidator(
            jwks_url,
            issuer,
            audience,
            keycloak_client,
        )
    temporal_stop = asyncio.Event()
    credential_task: asyncio.Task[None] | None = None
    if credential_holder is not None and credential_holder.refreshable:
        credential_task = asyncio.create_task(credential_holder.run(temporal_stop), name="workload-credential-refresh")
    switches_task = asyncio.create_task(switches.run(temporal_stop), name="runtime-switches-poll")
    temporal_recovery_task = asyncio.create_task(
        recover_temporal_worker(application, temporal_stop),
        name="temporal-worker-recovery",
    )
    await asyncio.sleep(0)

    yield

    temporal_stop.set()
    await temporal_recovery_task
    await switches_task
    application.state.runtime_switches = None
    application.state.media_tool_handlers = {}
    if switches_client is not None:
        await switches_client.close()
    if credential_task is not None:
        await credential_task
    worker = getattr(application.state, "temporal_worker", None)
    worker_task = getattr(application.state, "temporal_worker_task", None)
    if worker is not None:
        await worker.shutdown()
    if worker_task is not None:
        with suppress(asyncio.CancelledError):
            await worker_task
    scheduler_worker = getattr(application.state, "scheduler_worker", None)
    scheduler_worker_task = getattr(application.state, "scheduler_worker_task", None)
    if scheduler_worker is not None:
        await scheduler_worker.shutdown()
    if scheduler_worker_task is not None:
        with suppress(asyncio.CancelledError):
            await scheduler_worker_task
    application.state.scheduler_runtime = None
    application.state.scheduler_worker = None
    application.state.scheduler_worker_task = None
    application.state.schedule_proposals = None
    application.state.scheduler_run_contexts = None
    application.state.owner_notification_declarer = None
    application.state.temporal_client = None
    application.state.temporal_worker = None
    application.state.temporal_worker_task = None
    application.state.conversation_constitutional_gateway = None
    application.state.emergency_stop_jwt_validator = None
    application.state.employment_air_gateway = None
    application.state.bp_service_jwt_secret = None
    application.state.voice_stop_authority = UnavailableStopAuthority()
    application.state.air_transcription_client = UnavailableAirClient()
    if gateway is not None:
        await gateway.close()
    if keycloak_client is not None:
        await keycloak_client.aclose()
    if air_client is not None:
        await air_client.aclose()
    if employment_air_gateway is not None:
        await employment_air_gateway.close()
    application.state.trial_induction_client = None
    application.state.trial_planner_hook = None
    if trial_induction_client is not None:
        await trial_induction_client.close()
    application.state.real_work_spend_client = None
    if real_work_gateway is not None:
        await real_work_gateway.close()
    if spend_client is not None:
        await spend_client.close()


app = FastAPI(
    title="WAOOAW Professional Runtime",
    description="PAAS execution engine (C-025). All professional work runs here.",
    version="1.3.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def require_conversation_execution_authorization(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    if request.method == "POST" and (request.url.path.endswith("/executions") or request.url.path.endswith("/batch-executions")):
        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Bearer ") or not authorization[7:].strip():
            try:
                correlation_id = uuid.UUID(request.headers.get("X-Correlation-Id", ""))
            except ValueError:
                correlation_id = uuid.uuid4()
            return problem_response(
                401,
                ExecutionProblemCode.NOT_ACCESSIBLE,
                "Execution is not accessible",
                correlation_id,
            )
    return await call_next(request)


app.include_router(sessions_router)
app.include_router(emergency_stop_router)
app.include_router(conversation_execution_router)
app.include_router(relationship_workspace_router)
app.include_router(standing_event_turns_router)
app.include_router(service_link_router)
app.include_router(voice_orchestration_router)
app.include_router(schedule_router)
configure_relationship_workspace(app)
configure_employment_protocol(app)
app.state.voice_stop_authority = UnavailableStopAuthority()
app.state.air_transcription_client = UnavailableAirClient()
app.state.voice_orchestration_store = {}


def _execution_problem_response(name: str) -> dict[str, object]:
    return {"$ref": f"#/components/responses/{name}"}


def canonical_openapi() -> dict[str, Any]:
    """Expose the canonical internal F3 contract rather than framework-derived shapes."""
    if app.openapi_schema is None:
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        schema["servers"] = [
            {"url": "http://localhost:5003", "description": "Local development"},
            {
                "url": "https://rt.waooaw.com",
                "description": "Production (Azure Container Apps — WebSocket endpoint)",
            },
        ]
        schema["tags"] = [
            {"name": "Emergency Stop", "description": "Real-time Emergency Stop WebSocket and REST fallback"},
            {"name": "PAAS Sessions", "description": "Pre-Authorized Action Space session lifecycle"},
            {"name": "Internal", "description": "Internal endpoints called by Business Platform only (not customer-facing)"},
            {
                "name": "Conversation Execution",
                "description": "Internal BP-only professional execution and typed event stream for WC-034 F3",
            },
            {"name": "Health", "description": "Service health"},
        ]
        schema["security"] = [{"BearerAuth": []}]
        components = schema.setdefault("components", {})
        security_schemes = components.setdefault("securitySchemes", {})
        security_schemes["BearerAuth"] = {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
        security_schemes["ServiceBearerAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": (
                "BP service assertion with PR audience plus signed tenant_id, relationship_id, and\n"
                "delegated actor context. PR derives context only from these claims; request bodies,\n"
                "paths, and headers cannot override tenant or relationship authorization.\n"
            ),
        }
        security_schemes["DelegatedContextAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "ADR-046 signed delegated context",
            "description": "Single-use BP workload envelope bound to the mutual-TLS peer, audience, operation, "
            "canonical body digest, actor, tenant, relationship and original execution context.",
        }
        security_schemes["WorkloadMutualTLS"] = {
            "type": "mutualTLS",
            "description": "Environment-scoped BP workload certificate; exact registered SPIFFE identity required.",
        }
        components.setdefault("parameters", {}).update(
            {
                "ConversationId": {
                    "name": "conversationId",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string", "format": "uuid"},
                },
                "ProfessionalExecutionId": {
                    "name": "executionId",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string", "format": "uuid"},
                },
                "IdempotencyKey": {
                    "name": "Idempotency-Key",
                    "in": "header",
                    "required": True,
                    "schema": {"type": "string", "format": "uuid"},
                },
                "CorrelationId": {
                    "name": "X-Correlation-Id",
                    "in": "header",
                    "required": True,
                    "schema": {"type": "string", "format": "uuid"},
                },
                "InternalLastEventId": {
                    "name": "Last-Event-ID",
                    "in": "header",
                    "required": False,
                    "schema": {"type": "string", "minLength": 1, "maxLength": 256},
                },
            }
        )
        problem_responses = {
            "ExecutionInvalidRequest": "Internal execution request or schema version is invalid",
            "ExecutionUnauthorized": "Mutual-TLS BP workload identity or bound delegated context is missing, "
            "invalid, expired or replayed",
            "ExecutionNotFound": "Conversation or execution is absent or inaccessible to the asserted context",
            "ExecutionConflict": "Idempotency identity, schema, sequence, or execution state conflicts",
            "ExecutionCursorExpired": "Event cursor expired; BP must reconcile from its canonical persisted state",
            "ExecutionStopped": "Emergency Stop is active; cancellation or reconnect cannot release it",
            "ExecutionUnavailable": "Runtime or Constitutional Engine is unavailable; no model dispatch occurs",
        }
        components.setdefault("responses", {}).update(
            {
                name: {
                    "description": description,
                    "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/ExecutionProblemDetail"}}},
                }
                for name, description in problem_responses.items()
            }
        )
        schemas = components.setdefault("schemas", {})
        schemas.update(
            {
                "ConversationExecutionSchemaVersion": {"type": "string", "const": "1.0"},
                "ConversationExecutionTextV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["schemaVersion", "contentType", "text", "language"],
                    "properties": {
                        "schemaVersion": {"$ref": "#/components/schemas/ConversationExecutionSchemaVersion"},
                        "contentType": {"type": "string", "const": "TEXT"},
                        "text": {"type": "string", "minLength": 1, "maxLength": 32000},
                        "language": {"type": "string", "minLength": 2, "maxLength": 35},
                    },
                },
                "StartConversationExecutionRequestV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "schemaVersion",
                        "messageId",
                        "decisionSpaceVersion",
                        "locale",
                        "operationalMandate",
                        "content",
                    ],
                    "properties": {
                        "schemaVersion": {"$ref": "#/components/schemas/ConversationExecutionSchemaVersion"},
                        "messageId": {
                            "type": "string",
                            "format": "uuid",
                            "description": "BP canonical customer message ID",
                        },
                        "decisionSpaceVersion": {"type": "integer", "minimum": 1},
                        "locale": {"type": "string", "minLength": 2, "maxLength": 35},
                        "operationalMandate": {"$ref": "#/components/schemas/OperationalMandateV1"},
                        "content": {"$ref": "#/components/schemas/ConversationExecutionTextV1"},
                        "activeGoalContextId": {"type": "string", "format": "uuid"},
                        "inductionContext": {
                            "type": "object",
                            "additionalProperties": False,
                            "description": "WC-197 R009. How many questions the customer has really answered, and an optional sentence the platform wrote to say before the same question is asked again.",
                            "required": ["answeredTurns"],
                            "properties": {
                                "answeredTurns": {"type": "integer", "minimum": 0, "maximum": 10000},
                                "replyNote": {"type": "string", "minLength": 1, "maxLength": 400},
                                "pointedPieceId": {
                                    "type": "string",
                                    "minLength": 1,
                                    "maxLength": 64,
                                    "pattern": "^[A-Za-z0-9_.-]+$",
                                },
                                "pieceStates": {"$ref": "#/components/schemas/PieceStatesV1"},
                                "activeTab": {"type": "string", "enum": ["INDUCT", "GOALS", "OPERATIONS"]},
                                "goalState": {"$ref": "#/components/schemas/GoalStateV1"},
                                "packages": {
                                    "type": "array",
                                    "maxItems": 12,
                                    "items": {"$ref": "#/components/schemas/PackageUnitsV1"},
                                },
                                "profileSignals": {
                                    "type": "array",
                                    "maxItems": 40,
                                    "items": {"$ref": "#/components/schemas/ProfileSignalV1"},
                                },
                                "observedInputs": {
                                    "type": "array",
                                    "maxItems": 20,
                                    "items": {"$ref": "#/components/schemas/ObservedInputV1"},
                                },
                                "previewEdit": {"$ref": "#/components/schemas/PreviewEditV1"},
                                "inductionApproved": {"type": "boolean"},
                                "asOf": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
                                "businessName": {"type": "string", "minLength": 1, "maxLength": 160},
                                "businessType": {"type": "string", "minLength": 1, "maxLength": 100},
                            },
                        },
                        "reasoningReservation": {
                            "type": "object",
                            "additionalProperties": False,
                            "description": "WC-225. The turn reasoning allowance reserved at dispatch; absent means the professional loop is off for the turn.",
                            "required": ["id", "paise", "expiresAt"],
                            "properties": {
                                "id": {"type": "string", "format": "uuid"},
                                "paise": {"type": "integer", "minimum": 1},
                                "expiresAt": {"type": "string", "format": "date-time"},
                                "executionRef": {"type": "string", "format": "uuid"},
                                "mode": {
                                    "type": "string",
                                    "enum": ["ACTIVE_BOUNDED", "CONTINUITY_BOUNDED"],
                                    "description": "ADR-074 Amendment 1. CONTINUITY_BOUNDED when the allowance was reserved from the continuity component; absent means ACTIVE_BOUNDED.",
                                },
                            },
                        },
                    },
                },
                "ProfessionalExecutionEventType": {
                    "type": "string",
                    "enum": [
                        "execution.accepted",
                        "processing.started",
                        "response.delta",
                        "response.system",
                        "card.proposed",
                        "output.declared",
                        "evidence.pending",
                        "evidence.recorded",
                        "execution.completed",
                        "execution.failed",
                        "execution.cancelled",
                        "execution.stopped",
                        "reconciliation.required",
                        "heartbeat",
                    ],
                },
                "ProfessionalExecutionEventV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "schemaVersion",
                        "eventId",
                        "eventType",
                        "conversationId",
                        "executionId",
                        "messageId",
                        "sequence",
                        "occurredAt",
                        "data",
                    ],
                    "properties": {
                        "schemaVersion": {"$ref": "#/components/schemas/ConversationExecutionSchemaVersion"},
                        "eventId": {"type": "string", "minLength": 1, "maxLength": 256},
                        "eventType": {"$ref": "#/components/schemas/ProfessionalExecutionEventType"},
                        "conversationId": {"type": "string", "format": "uuid"},
                        "executionId": {"type": "string", "format": "uuid"},
                        "messageId": {"type": "string", "format": "uuid"},
                        "sequence": {"type": "integer", "format": "int64", "minimum": 1},
                        "occurredAt": {"type": "string", "format": "date-time"},
                        "data": {
                            "oneOf": [
                                {"$ref": "#/components/schemas/ProfessionalDeltaV1"},
                                {"$ref": "#/components/schemas/ProfessionalSystemResponseV1"},
                                {"$ref": "#/components/schemas/ProfessionalCardProposalV1"},
                                {"$ref": "#/components/schemas/ProfessionalOutputDeclaredV1"},
                                {"$ref": "#/components/schemas/ProfessionalEvidenceEventV1"},
                                {"$ref": "#/components/schemas/ProfessionalTerminalEventV1"},
                                {"$ref": "#/components/schemas/ProfessionalReconciliationEventV1"},
                                {"$ref": "#/components/schemas/ProfessionalHeartbeatV1"},
                            ]
                        },
                    },
                },
                "HealthResponse": {
                    "type": "object",
                    "required": ["status"],
                    "properties": {
                        "status": {"type": "string", "enum": ["healthy", "degraded", "unhealthy"]},
                        "temporalConnected": {"type": "boolean"},
                        "constitutionalEngineReachable": {"type": "boolean"},
                        "activePAASSessions": {"type": "integer"},
                    },
                },
                "PieceStatesV1": {
                    "type": "object",
                    "maxProperties": 64,
                    "description": "WC-220. Piece id to the state of that piece, as the agent last returned it. A plain state word is also accepted",
                    "propertyNames": {"pattern": "^[A-Za-z0-9_.-]{1,64}$"},
                    "additionalProperties": {
                        "oneOf": [
                            {"type": "string", "minLength": 1, "maxLength": 16},
                            {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["state"],
                                "properties": {
                                    "state": {"type": "string", "minLength": 1, "maxLength": 16},
                                    "value": {"type": ["string", "null"], "minLength": 1, "maxLength": 600},
                                    "basis": {"type": ["string", "null"], "enum": ["STATED", "INFERRED", "OBSERVED", None]},
                                    "evidenceRef": {"type": ["string", "null"], "minLength": 1, "maxLength": 64},
                                    "sourceKey": {"type": ["string", "null"], "minLength": 1, "maxLength": 64},
                                    "pending": {
                                        "type": ["object", "null"],
                                        "additionalProperties": False,
                                        "properties": {
                                            "value": {"type": ["string", "null"], "minLength": 1, "maxLength": 600},
                                            "evidenceRef": {"type": ["string", "null"], "minLength": 1, "maxLength": 64},
                                            "basis": {
                                                "type": ["string", "null"],
                                                "enum": ["STATED", "INFERRED", "OBSERVED", None],
                                            },
                                        },
                                    },
                                    "asked": {"type": "boolean"},
                                },
                            },
                        ]
                    },
                },
                "ProfessionalOutputDeclaredV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "WC-220. An output declaration and its plain fallback blocks, signalled before the execution completes",
                    "required": ["declaration", "fallback"],
                    "properties": {
                        "declaration": {"type": "object", "additionalProperties": True},
                        "fallback": {
                            "type": "array",
                            "minItems": 1,
                            "maxItems": 8,
                            "items": {"type": "object", "additionalProperties": True},
                        },
                        "pieceStates": {"$ref": "#/components/schemas/PieceStatesV1"},
                        "goalState": {"$ref": "#/components/schemas/GoalStateV1"},
                        "offerConnection": {
                            "type": "string",
                            "enum": ["google"],
                            "description": "WC-220 amendment A4. The owner's words asked to connect Google: the client may show the connection card. Offered only; nothing is connected by it",
                        },
                    },
                },
                "GoalStateV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "WC-220 story 4. The agent's goal state (the customer's goals with their quotes, the lessons from their edits, the calibration log), returned with the first output of a goal turn and handed back on the next; bounded, and its closed inner shape stays with the agent",
                    "properties": {
                        "schemaVersion": {"type": "string", "maxLength": 8},
                        "goals": {"type": "object", "maxProperties": 8, "additionalProperties": {"type": "object"}},
                        "baselines": {"type": "object", "maxProperties": 8, "additionalProperties": {"type": "object"}},
                        "awaiting": {"type": "string", "enum": ["NONE", "CONFIRMATION", "CHANGE", "PROFILE_AGREEMENT"]},
                        "profile": {"type": "string", "enum": ["NOT_OFFERED", "OFFERED", "RUN"]},
                        "reframed": {"type": "array", "maxItems": 8, "items": {"type": "string", "maxLength": 64}},
                        "saidOnce": {"type": "array", "maxItems": 24, "items": {"type": "string", "maxLength": 96}},
                        "learned": {"type": "array", "maxItems": 12, "items": {"type": "object"}},
                        "calibrationLog": {"type": "array", "maxItems": 100, "items": {"type": "object"}},
                        "corrections": {
                            "type": "array",
                            "maxItems": 12,
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["correctionId", "goalId", "assumptionId", "text", "evidenceRef"],
                                "properties": {
                                    "correctionId": {"type": "string", "minLength": 1, "maxLength": 32},
                                    "goalId": {"type": "string", "minLength": 1, "maxLength": 32},
                                    "assumptionId": {"type": "string", "minLength": 1, "maxLength": 32},
                                    "pieceId": {"type": ["string", "null"], "minLength": 1, "maxLength": 32},
                                    "text": {"type": "string", "minLength": 1, "maxLength": 200},
                                    "evidenceRef": {"type": "string", "minLength": 1, "maxLength": 64},
                                },
                            },
                        },
                        "previewDrafts": {
                            "type": "object",
                            "maxProperties": 3,
                            "additionalProperties": {"type": "string", "maxLength": 600},
                        },
                    },
                },
                "PackageUnitsV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "WC-220 story 4. A published package as counted units only (no price): its code, its name and its components",
                    "required": ["packageCode", "name", "components"],
                    "properties": {
                        "packageCode": {"type": "string", "pattern": "^[A-Za-z0-9_-]{1,32}$"},
                        "name": {"type": "string", "minLength": 1, "maxLength": 40},
                        "components": {
                            "type": "array",
                            "maxItems": 24,
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["componentId", "quantity", "cadence"],
                                "properties": {
                                    "componentId": {"type": "string", "pattern": "^[A-Z][A-Z0-9_]{2,63}$"},
                                    "quantity": {"type": "integer", "minimum": 0, "maximum": 100000},
                                    "cadence": {"type": "string", "minLength": 1, "maxLength": 32},
                                },
                            },
                        },
                    },
                },
                "ProfileSignalV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "WC-220 story 4. One reading of a profile signal: a rating on the 0 to 5 scale and its evidence",
                    "required": ["signalId", "rating"],
                    "properties": {
                        "signalId": {"type": "string", "pattern": "^[a-z][a-z0-9_]{0,31}$"},
                        "rating": {"type": "integer", "minimum": 0, "maximum": 5},
                        "evidence": {"type": ["string", "null"], "minLength": 1, "maxLength": 240},
                        "source": {"type": ["string", "null"], "minLength": 1, "maxLength": 80},
                        "asOf": {"type": ["string", "null"], "minLength": 1, "maxLength": 32},
                        "evidenceRef": {"type": ["string", "null"], "minLength": 1, "maxLength": 64},
                    },
                },
                "ObservedInputV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "WC-220 story 4. A funnel input read from public pages, with its evidence reference and the source that decides how it may be kept",
                    "required": ["inputId", "low", "evidenceRef"],
                    "properties": {
                        "inputId": {"type": "string", "pattern": "^[a-z][a-z0-9_]{1,40}$"},
                        "low": {"type": "number", "minimum": 0},
                        "high": {"type": "number", "minimum": 0},
                        "evidenceRef": {"type": "string", "minLength": 1, "maxLength": 64},
                        "asOf": {"type": ["string", "null"], "minLength": 1, "maxLength": 32},
                        "sourceId": {"type": ["string", "null"], "minLength": 1, "maxLength": 40},
                    },
                },
                "PreviewEditV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "WC-220 story 4. The owner's edit of one preview draft",
                    "required": ["itemId", "editedText"],
                    "properties": {
                        "itemId": {"type": "string", "pattern": "^[a-z][a-z0-9_]{0,31}$"},
                        "editedText": {"type": "string", "minLength": 1, "maxLength": 600},
                    },
                },
                "ProfessionalSystemResponseV1": {
                    "type": "object",
                    "additionalProperties": False,
                    "description": "Explicit non-professional limitation; never evidence of completed professional work",
                    "required": ["text", "code"],
                    "properties": {
                        "text": {"type": "string", "minLength": 1, "maxLength": 8000},
                        "code": {
                            "type": "string",
                            "enum": [
                                "MODEL_UNAVAILABLE",
                                "OPERATION_UNSUPPORTED",
                                "MATERIAL_UNCERTAINTY",
                                "SEMANTIC_PATH_UNREPRESENTABLE",
                                "POLICY_REJECTED",
                                "INTERNAL_FAILURE",
                            ],
                        },
                    },
                },
            }
        )

        for name in ("ReconcileConversationExecutionRequestV1", "ConversationExecutionReconciliationV1"):
            schemas[name].pop("title", None)
            for value in schemas[name]["properties"].values():
                value.pop("title", None)
        recovery_schema = schemas["ConversationExecutionReconciliationV1"]
        for name in ("originalRequestDigest", "resultDigest"):
            recovery_schema["properties"][name] = {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}
        recovery_schema["oneOf"] = [
            {
                "properties": {
                    "state": {"const": "UNKNOWN"},
                    "events": {"maxItems": 0},
                    "nextAction": {"const": "OPERATOR_RECONCILIATION_REQUIRED"},
                },
                "not": {"anyOf": [{"required": ["resultDigest"]}, {"required": ["originalRequestDigest"]}]},
            },
            {
                "required": ["originalRequestDigest", "resultDigest"],
                "properties": {
                    "state": {"enum": ["COMPLETED", "FAILED", "CANCELLED"]},
                    "nextAction": {"const": "RECONCILE_CANONICAL_PROJECTION"},
                },
            },
        ]

        start = schema["paths"]["/api/v1/internal/conversations/{conversationId}/executions"]["post"]
        start["x-internal"] = True
        start["security"] = [{"WorkloadMutualTLS": [], "DelegatedContextAuth": []}]
        start["tags"] = ["Conversation Execution"]
        start["parameters"] = [
            {"$ref": "#/components/parameters/ConversationId"},
            {"$ref": "#/components/parameters/IdempotencyKey"},
            {"$ref": "#/components/parameters/CorrelationId"},
        ]
        start["requestBody"] = {
            "required": True,
            "content": {"application/json": {"schema": {"$ref": "#/components/schemas/StartConversationExecutionRequestV1"}}},
        }
        start["responses"] = {
            "202": {
                "description": "Durable professional execution accepted",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ProfessionalExecutionV1"}}},
            },
            "200": {
                "description": "Prior identical execution outcome replayed",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ProfessionalExecutionV1"}}},
            },
            "400": _execution_problem_response("ExecutionInvalidRequest"),
            "401": _execution_problem_response("ExecutionUnauthorized"),
            "404": _execution_problem_response("ExecutionNotFound"),
            "409": _execution_problem_response("ExecutionConflict"),
            "423": _execution_problem_response("ExecutionStopped"),
            "503": _execution_problem_response("ExecutionUnavailable"),
        }

        batch = schema["paths"]["/api/v1/internal/conversations/{conversationId}/batch-executions"]["post"]
        batch["x-internal"] = True
        batch["security"] = [{"WorkloadMutualTLS": [], "DelegatedContextAuth": []}]
        batch["tags"] = ["Conversation Execution"]
        batch["parameters"] = [
            {"$ref": "#/components/parameters/ConversationId"},
            {"$ref": "#/components/parameters/IdempotencyKey"},
            {"$ref": "#/components/parameters/CorrelationId"},
        ]
        schemas["StartBatchConversationExecutionRequestV1"] = schemas["StartBatchExecutionRequestV1"]
        batch["requestBody"] = {
            "required": True,
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/StartBatchConversationExecutionRequestV1"}}
            },
        }
        batch["responses"] = {
            "202": {
                "description": "Durable batch execution accepted",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/BatchExecutionReceiptV1"}}},
            },
            "200": {
                "description": "Exact durable batch execution replayed",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/BatchExecutionReceiptV1"}}},
            },
            "400": _execution_problem_response("ExecutionInvalidRequest"),
            "401": _execution_problem_response("ExecutionUnauthorized"),
            "404": _execution_problem_response("ExecutionNotFound"),
            "409": _execution_problem_response("ExecutionConflict"),
            "423": _execution_problem_response("ExecutionStopped"),
            "503": _execution_problem_response("ExecutionUnavailable"),
        }

        stream = schema["paths"]["/api/v1/internal/conversations/{conversationId}/executions/{executionId}/stream"]["get"]
        stream["x-internal"] = True
        stream["security"] = [{"WorkloadMutualTLS": [], "DelegatedContextAuth": []}]
        stream["tags"] = ["Conversation Execution"]
        stream["parameters"] = [
            {"$ref": "#/components/parameters/ConversationId"},
            {"$ref": "#/components/parameters/ProfessionalExecutionId"},
            {"$ref": "#/components/parameters/InternalLastEventId"},
            {"$ref": "#/components/parameters/CorrelationId"},
        ]
        stream["responses"] = {
            "200": {
                "description": "Versioned internal professional execution event stream",
                "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
                "content": {"text/event-stream": {"schema": {"$ref": "#/components/schemas/ProfessionalExecutionEventV1"}}},
            },
            "400": _execution_problem_response("ExecutionInvalidRequest"),
            "401": _execution_problem_response("ExecutionUnauthorized"),
            "404": _execution_problem_response("ExecutionNotFound"),
            "410": _execution_problem_response("ExecutionCursorExpired"),
            "423": _execution_problem_response("ExecutionStopped"),
            "503": _execution_problem_response("ExecutionUnavailable"),
        }

        cancel = schema["paths"]["/api/v1/internal/conversations/{conversationId}/executions/{executionId}"]["delete"]
        cancel["x-internal"] = True
        cancel["security"] = [{"WorkloadMutualTLS": [], "DelegatedContextAuth": []}]
        cancel["tags"] = ["Conversation Execution"]
        cancel["parameters"] = [
            {"$ref": "#/components/parameters/ConversationId"},
            {"$ref": "#/components/parameters/ProfessionalExecutionId"},
            {"$ref": "#/components/parameters/IdempotencyKey"},
            {"$ref": "#/components/parameters/CorrelationId"},
        ]
        cancel["responses"] = {
            "202": {
                "description": "Cancellation accepted",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ProfessionalExecutionV1"}}},
            },
            "200": {
                "description": "Existing terminal outcome replayed",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ProfessionalExecutionV1"}}},
            },
            "400": _execution_problem_response("ExecutionInvalidRequest"),
            "401": _execution_problem_response("ExecutionUnauthorized"),
            "404": _execution_problem_response("ExecutionNotFound"),
            "409": _execution_problem_response("ExecutionConflict"),
            "423": _execution_problem_response("ExecutionStopped"),
            "503": _execution_problem_response("ExecutionUnavailable"),
        }
        reconcile = schema["paths"]["/api/v1/internal/conversations/{conversationId}/executions/{executionId}/reconcile"]["post"]
        reconcile["x-internal"] = True
        reconcile["security"] = [{"WorkloadMutualTLS": [], "DelegatedContextAuth": []}]
        reconcile["tags"] = ["Conversation Execution"]
        reconcile["parameters"] = [
            {"$ref": "#/components/parameters/ConversationId"},
            {"$ref": "#/components/parameters/ProfessionalExecutionId"},
            {"$ref": "#/components/parameters/IdempotencyKey"},
            {"$ref": "#/components/parameters/CorrelationId"},
        ]
        reconcile["responses"] = {
            "200": {
                "description": "Bound terminal result or explicit unknown outcome",
                "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
                "content": {
                    "application/json": {
                        "schema": {
                            "$ref": "#/components/schemas/ConversationExecutionReconciliationV1",
                        }
                    }
                },
            },
            "400": _execution_problem_response("ExecutionInvalidRequest"),
            "401": _execution_problem_response("ExecutionUnauthorized"),
            "404": _execution_problem_response("ExecutionNotFound"),
            "409": _execution_problem_response("ExecutionConflict"),
            "423": _execution_problem_response("ExecutionStopped"),
            "503": _execution_problem_response("ExecutionUnavailable"),
        }
        schema["paths"]["/health"]["get"]["security"] = []
        app.openapi_schema = schema
    return app.openapi_schema


app_override: Any = app
app_override.openapi = canonical_openapi


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, _error: RequestValidationError) -> JSONResponse:
    """Return the F3 RFC 9457 shape without echoing rejected request content."""
    raw_correlation_id = request.headers.get("X-Correlation-Id", "")
    try:
        correlation_id = str(uuid.UUID(raw_correlation_id))
    except ValueError:
        correlation_id = str(uuid.uuid4())
    if request.url.path.startswith("/api/v1/internal/relationships/") and "/voice-orchestrations" in request.url.path:
        return JSONResponse(
            status_code=400,
            media_type="application/problem+json",
            content={
                "type": "https://waooaw.com/problems/voice-orchestration-invalid-request",
                "title": "Voice orchestration request is invalid",
                "status": 400,
                "code": "invalid_media",
                "correlationId": correlation_id,
            },
        )
    if request.url.path.startswith(("/api/v1/internal/conversations/", "/api/v1/internal/relationships/")):
        return JSONResponse(
            status_code=400,
            media_type="application/problem+json",
            content={
                "type": "https://waooaw.com/problems/execution-request-invalid",
                "title": "Execution request is invalid",
                "status": 400,
                "code": "EXECUTION_REQUEST_INVALID",
                "correlationId": correlation_id,
            },
        )
    return JSONResponse(
        status_code=400,
        media_type="application/problem+json",
        content={
            "type": "https://waooaw.com/problems/request-invalid",
            "title": "Request validation failed",
            "status": 400,
            "detail": "The request does not satisfy the operation contract.",
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
    if error.status_code == 400:
        return await validation_error(request, RequestValidationError([]))
    return JSONResponse(
        status_code=error.status_code,
        media_type="application/problem+json",
        content={
            "type": f"https://waooaw.com/problems/http-{error.status_code}",
            "title": "The requested runtime operation could not be completed",
            "status": error.status_code,
            "detail": str(error.detail),
        },
        headers=error.headers,
    )


@app.get(
    "/health",
    operation_id="getPRHealth",
    response_model=HealthResponse,
    response_description="Service is healthy",
    responses={503: {"model": HealthResponse, "description": "Service dependencies are unavailable"}},
    tags=["Health"],
)
async def health(request: Request, response: Response) -> HealthResponse | JSONResponse:
    """Report canonical runtime health without treating degraded dependencies as healthy."""
    temporal = getattr(request.app.state, "temporal_client", None)
    worker_task = getattr(request.app.state, "temporal_worker_task", None)
    temporal_connected = False
    if temporal is not None and worker_task is not None and not worker_task.done():
        try:
            temporal_connected = await asyncio.wait_for(
                temporal.service_client.check_health(),
                timeout=float(os.getenv("TEMPORAL_HEALTH_TIMEOUT_SECONDS", "2")),
            )
        except (OSError, RPCError, RuntimeError, TimeoutError):
            temporal_connected = False
    gateway = getattr(request.app.state, "conversation_constitutional_gateway", None)
    try:
        ce_reachable = gateway is not None and await gateway.is_ready()
    except Exception:
        ce_reachable = False
    bp_auth_configured = getattr(request.app.state, "relationship_workload_auth", None) is not None
    health_status: Literal["healthy", "degraded", "unhealthy"]
    if not temporal_connected:
        health_status = "unhealthy"
    elif not ce_reachable or not bp_auth_configured:
        health_status = "degraded"
    else:
        health_status = "healthy"
    if health_status != "healthy":
        response.status_code = 503
    health_response = HealthResponse(
        status=health_status,
        temporalConnected=temporal_connected,
        constitutionalEngineReachable=ce_reachable,
        activePAASSessions=max(0, int(getattr(request.app.state, "active_paas_sessions", 0))),
    )
    credentials = getattr(request.app.state, "workload_credentials", None)
    if credentials is None:
        return health_response
    detail = health_response.model_dump(mode="json", by_alias=True)
    detail["workloadCredential"] = credentials.status()
    return JSONResponse(detail, status_code=response.status_code or 200)
