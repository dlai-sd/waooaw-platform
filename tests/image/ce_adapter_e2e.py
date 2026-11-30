# WC-183: runs INSIDE a built Billing image (see scripts/verify_images_reach_the_engine.sh). A stand-in engine speaks the image's own
# proto over real gRPC and refuses a call that carries no tenant, so the real loader, the real grpc tools and the real request
# are exercised, not stubs.
import asyncio, os, sys, traceback
sys.path.insert(0, "/app")
import grpc
from ce_validator import ConstitutionalEngineValidator
from config import Settings

async def main():
    # a real gRPC engine stand-in that uses the image's own proto and refuses a call with no tenant
    sys.path.insert(0, "/app/proto")
    pb, svc = grpc.protos_and_services("constitutional_service.proto")
    seen = {}
    class Engine(svc.ConstitutionalServiceServicer):
        async def ValidateAction(self, request, context):
            tenant = dict(context.invocation_metadata()).get("x-tenant-id")
            if not tenant:
                await context.abort(grpc.StatusCode.UNAUTHENTICATED, "x-tenant-id required")
            seen.update(tenant=tenant, action=request.action_type, dcm=int(request.dcm_category), approval=int(request.approval_type))
            return pb.ValidateActionResponse(decision=pb.VALIDATION_DECISION_ALLOW, constitutional_basis="C-003; C-041", reason="ok")
    server = grpc.aio.server(); svc.add_ConstitutionalServiceServicer_to_server(Engine(), server)
    port = server.add_insecure_port("127.0.0.1:0"); await server.start()
    os.environ["CONSTITUTIONAL_ENGINE_ADDRESS"] = f"127.0.0.1:{port}"
    # a FRESH validator on the image's real loader path (no stub injected)
    sys.modules.pop("config", None)
    validator = ConstitutionalEngineValidator(Settings())
    try:
        await validator.validate_action("pricing.version.authorize.write")
        print("E2E RESULT ALLOW", seen)
    except BaseException as e:
        print("E2E RESULT", type(e).__name__, str(e)[:200]); c = e.__cause__
        print("E2E CAUSE", type(c).__name__ if c else None, str(c)[:200] if c else "")
    await server.stop(None)
asyncio.run(main())
