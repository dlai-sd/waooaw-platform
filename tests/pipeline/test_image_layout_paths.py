"""WC-183: service code must not depend on the repository layout, which does not exist in the deployed image.

The billing engine's Constitutional Engine adapter built ``Path(__file__).parents[2]`` before reading the proto that sat
beside it. At ``/app/ce_validator.py`` there is no such parent, so every Founder authorization on Demo crashed before it
reached the engine, and no test noticed because tests run deep inside the repository. These checks keep the whole class
out: a service module may reach only files below its own directory, and a file a loader reads must be copied by the
service's Dockerfile.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src"
REACHES_UP = re.compile(r"parents\[\s*[1-9]\d*\s*\]|\.parent\.parent")

# Each entry is a known reach out of the service directory and the reason it cannot fail the service.
ALLOWED = {
    "billing-engine/ce_validator.py": "guarded: computed only when the proto beside the module is absent (a source checkout)",
    "billing-engine/procurement/founder_action.py": (
        "WC-183 finding F7: /security/FOUNDER-ACTIONS.md is not in the image, so the Founder-action entry cannot be written there; "
        "the generator is unreachable until WC-186 gives the Founder an action inbox"
    ),
    "ai-runtime/pse/router.py": "the import is inside try/except ImportError and the Dockerfile copies the one trust-layer module it needs",
    "digital-marketing-agent/digital_marketing/employment.py": (
        "resolves to /app, where the Dockerfile copies the contracts (checked by "
        "test_the_digital_marketing_image_copies_the_contracts_its_module_reads)"
    ),
    "digital-marketing-agent/digital_marketing/skill_manifest.py": (
        "resolves to /app, where the Dockerfile copies the contracts beside digital_marketing (WC-212)"
    ),
    "digital-marketing-agent/digital_marketing/tool_loop.py": (
        "resolves to /app, where the Dockerfile copies the contracts beside digital_marketing (WC-212)"
    ),
}


def _service_sources():
    for path in sorted(SOURCE.rglob("*.py")):
        relative = path.relative_to(SOURCE).as_posix()
        if "/tests/" in f"/{relative}" or "/clients/generated/" in relative or "/obj/" in relative or "/bin/" in relative:
            continue
        yield relative, path


def test_no_service_module_reaches_above_its_own_directory_unless_recorded() -> None:
    offenders = {}
    for relative, path in _service_sources():
        text = path.read_text(encoding="utf-8")
        if "__file__" in text and REACHES_UP.search(text) and relative not in ALLOWED:
            offenders[relative] = [line.strip() for line in text.splitlines() if REACHES_UP.search(line)][:2]

    assert not offenders, (
        "These modules build a path from the repository layout, which the image does not have (WC-183). "
        f"Read files below the module's own directory instead, or record a reason in ALLOWED: {offenders}"
    )


def test_every_recorded_exception_still_exists() -> None:
    missing = [relative for relative in ALLOWED if not (SOURCE / relative).is_file()]
    assert not missing, f"Remove stale entries from ALLOWED: {missing}"


ENGINE_PROTO = SOURCE / "constitutional-engine" / "Protos" / "constitutional_service.proto"
# Every name Billing's adapter reads from the generated module or sets on the request (ce_validator.py).
BILLING_PROTO_NAMES = (
    "DCM_CATEGORY_DETERMINISTIC_REQUIRED",
    "DCM_CATEGORY_CONSISTENT_SUFFICIENT",
    "APPROVAL_TYPE_PRE_AUTHORIZED",
    "VALIDATION_DECISION_ALLOW",
    "dcm_category",
    "decision_space_version",
    "action_parameters",
)


def test_the_billing_image_carries_the_proto_its_loader_reads_beside_the_module() -> None:
    dockerfile = (SOURCE / "billing-engine" / "Dockerfile").read_text(encoding="utf-8")
    assert re.search(
        r"COPY .*src/constitutional-engine/Protos/constitutional_service\.proto \./proto/constitutional_service\.proto",
        dockerfile,
    ), "Billing must carry the proto of the engine it calls, not the architecture reference copy (which lacks the DCM types)"
    loader = (SOURCE / "billing-engine" / "ce_validator.py").read_text(encoding="utf-8")
    assert 'Path(__file__).parent / "proto" / "constitutional_service.proto"' in loader


def test_the_proto_billing_carries_declares_every_name_its_adapter_uses() -> None:
    # The architecture reference proto had no DcmCategory, so the adapter would have failed one line after the loader.
    text = ENGINE_PROTO.read_text(encoding="utf-8")
    missing = [name for name in BILLING_PROTO_NAMES if name not in text]
    assert not missing, f"The engine's proto lacks names Billing's adapter uses: {missing}"
    adapter = (SOURCE / "billing-engine" / "ce_validator.py").read_text(encoding="utf-8")
    used = set(re.findall(r"protobuf\.([A-Z_]+[A-Z])\b", adapter))
    assert used <= set(BILLING_PROTO_NAMES) | {"ValidateActionRequest"}, (
        f"Add to BILLING_PROTO_NAMES: {used - set(BILLING_PROTO_NAMES)}"
    )


def test_every_service_copy_of_the_engine_proto_is_the_engines_own() -> None:
    copies = [
        SOURCE / "business-platform" / "Protos" / "constitutional_service.proto",
        SOURCE / "ai-runtime" / "proto" / "constitutional_service.proto",
        SOURCE / "professional-runtime" / "proto" / "constitutional_service.proto",
    ]
    drifted = [path.relative_to(SOURCE).as_posix() for path in copies if path.read_bytes() != ENGINE_PROTO.read_bytes()]
    assert not drifted, f"These copies differ from the engine's proto and would speak a different contract: {drifted}"


def test_the_professional_runtime_image_copies_the_directory_that_holds_its_proto() -> None:
    dockerfile = (SOURCE / "professional-runtime" / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY --chown=waooaw:waooaw src/professional-runtime/ ." in dockerfile


def test_the_digital_marketing_image_copies_the_contracts_its_module_reads() -> None:
    dockerfile = (SOURCE / "digital-marketing-agent" / "Dockerfile").read_text(encoding="utf-8")
    assert "digital-marketing-agent/contracts/ /app/contracts/" in dockerfile
    assert "digital-marketing-agent/digital_marketing/ /app/digital_marketing/" in dockerfile


def test_no_service_passes_an_absolute_path_to_grpc_protos() -> None:
    # grpc resolves the proto name against sys.path; an absolute path raises TypeError (seen live on Demo, WC-183).
    offenders = {}
    for relative, path in _service_sources():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if re.search(r"grpc\.(protos_and_services|protos|services)\(\s*str\(", line):
                offenders[f"{relative}:{number}"] = line.strip()

    assert not offenders, f"Put the proto's directory on sys.path and pass the bare file name: {offenders}"


def test_the_real_image_check_exists_and_covers_billing_and_the_runtime() -> None:
    # WC-183: three faults passed every unit test and showed only after a Demo deployment. This script runs the built
    # images' own Python and grpc tools; it needs Docker and the images, so it is run by hand and before a deployment.
    script = (ROOT / "scripts" / "verify_images_reach_the_engine.sh").read_text(encoding="utf-8")
    assert "tests/image/ce_adapter_e2e.py" in script and "tests/image/professional_runtime_proto_probe.py" in script
    assert (ROOT / "tests" / "image" / "ce_adapter_e2e.py").is_file()
    assert "x-tenant-id" in (ROOT / "tests" / "image" / "ce_adapter_e2e.py").read_text(encoding="utf-8")
