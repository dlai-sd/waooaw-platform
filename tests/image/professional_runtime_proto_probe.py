# WC-183: runs INSIDE a built Professional Runtime image: the proto path form grpc accepts (see scripts/verify_images_reach_the_engine.sh).
import sys, grpc
sys.path.insert(0, "/app")
for label, mk in (("absolute", lambda: grpc.protos_and_services("/app/proto/constitutional_service.proto")),
                  ("bare-name", lambda: (sys.path.insert(0, "/app/proto"), grpc.protos_and_services("constitutional_service.proto"))[1])):
    try:
        pb, svc = mk(); print("PR", label, "OK", hasattr(pb, "VALIDATION_DECISION_ALLOW"))
    except BaseException as e:
        print("PR", label, "FAIL", type(e).__name__, str(e)[:120])
