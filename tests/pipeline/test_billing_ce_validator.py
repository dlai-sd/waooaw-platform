"""Executable contracts for Billing's fail-closed CE adapter."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest


REPO_ROOT = Path(__file__).parents[2]


@pytest.fixture
def ce_validator(monkeypatch: pytest.MonkeyPatch) -> Any:
    values = {
        "DATABASE_URL": "sqlite+aiosqlite:///:memory:",
        "REDIS_URL": "redis://localhost:6379/0",
        "OPS_AUTH_TOKEN": "offline-test",
        "RAZORPAY_KEY_ID": "offline-test",
        "RAZORPAY_KEY_SECRET": "offline-test",
        "RAZORPAY_WEBHOOK_SECRET": "offline-test",
        "CONSTITUTIONAL_ENGINE_ADDRESS": "localhost:5002",
        "BILLING_CONTRACT_ID": "offline-contract",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    monkeypatch.syspath_prepend(str(REPO_ROOT / "src" / "billing-engine"))
    previous_modules = {
        module_name: sys.modules.get(module_name)
        for module_name in ("ce_validator", "config")
    }
    for module_name in ("ce_validator", "config"):
        sys.modules.pop(module_name, None)
    module = importlib.import_module("ce_validator")
    yield module
    for module_name in ("ce_validator", "config"):
        sys.modules.pop(module_name, None)
        previous = previous_modules[module_name]
        if previous is not None:
            sys.modules[module_name] = previous


class FakeProtobuf:
    DCM_CATEGORY_DETERMINISTIC_REQUIRED = 1
    DCM_CATEGORY_CONSISTENT_SUFFICIENT = 2
    APPROVAL_TYPE_PRE_AUTHORIZED = 4
    VALIDATION_DECISION_ALLOW = 1

    @staticmethod
    def ValidateActionRequest(**values: Any) -> SimpleNamespace:  # noqa: N802
        return SimpleNamespace(**values)


class FakeStub:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.request: Any = None

    async def ValidateAction(  # noqa: N802
        self, request: Any, *, timeout: float, metadata: Any = ()  # noqa: ASYNC109
    ) -> Any:
        self.request = request
        self.metadata = metadata
        assert timeout == 2.0
        if self.error is not None:
            raise self.error
        return self.response


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("action", "expected_category"),
    [
        ("pricing.thread_catalog.read", 2),
        ("pricing.validate.write", 1),
    ],
)
async def test_validate_action_maps_dcm_and_allows_with_basis(
    ce_validator: Any,
    action: str,
    expected_category: int,
) -> None:
    stub = FakeStub(SimpleNamespace(decision=1, constitutional_basis="C-088"))
    validator = ce_validator.ConstitutionalEngineValidator(
        ce_validator.Settings(),
        channel=object(),
        stub=stub,
        protobuf=FakeProtobuf,
    )

    await validator.validate_action(action)

    assert stub.request.action_type == action
    assert stub.request.contract_id == "offline-contract"
    assert stub.request.dcm_category == expected_category


@pytest.mark.asyncio
async def test_validate_action_rejects_allow_without_basis(ce_validator: Any) -> None:
    stub = FakeStub(SimpleNamespace(decision=1, constitutional_basis=""))
    validator = ce_validator.ConstitutionalEngineValidator(
        ce_validator.Settings(), channel=object(), stub=stub, protobuf=FakeProtobuf
    )

    with pytest.raises(ce_validator.ConstitutionalValidationError):
        await validator.validate_action("pricing.derive.read")


@pytest.mark.asyncio
async def test_validate_action_fails_closed_when_ce_is_unavailable(ce_validator: Any) -> None:
    stub = FakeStub(error=OSError("offline"))
    validator = ce_validator.ConstitutionalEngineValidator(
        ce_validator.Settings(), channel=object(), stub=stub, protobuf=FakeProtobuf
    )

    with pytest.raises(ce_validator.ConstitutionalValidationError):
        await validator.validate_action("pricing.validate.write")

@pytest.mark.asyncio
async def test_the_validator_loads_its_contract_in_the_image_layout(
    ce_validator: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    # WC-183: in the image the module is /app/ce_validator.py with the proto beside it. The loader used to build a
    # source-checkout path with Path(__file__).parents[2] first, which has no such parent there (IndexError), so
    # every Founder authorization on Demo failed before any call reached the Constitutional Engine.
    local_proto = Path("/app/proto/constitutional_service.proto")
    loaded: list[str] = []

    class Services:
        @staticmethod
        def ConstitutionalServiceStub(channel: Any) -> str:  # noqa: N802
            return "stub"

    def fake_protos_and_services(path: str) -> tuple[Any, Any]:
        # grpc's own rule: the path is relative to an entry on sys.path. An absolute path fails exactly as it did on
        # Demo: TypeError "the 'package' argument is required to perform a relative import for '.app.proto...'".
        if path.startswith("/"):
            raise TypeError(
                "the 'package' argument is required to perform a relative import for "
                f"'.{path.removeprefix('/').replace('/', '.').removesuffix('.proto')}_pb2'"
            )
        assert "/app/proto" in sys.path, "the proto's directory must be on sys.path for the bare name to resolve"
        loaded.append(path)
        return FakeProtobuf, Services

    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(ce_validator, "__file__", "/app/ce_validator.py")
    monkeypatch.setattr(Path, "is_file", lambda self: self == local_proto)
    monkeypatch.setattr(ce_validator.grpc, "protos_and_services", fake_protos_and_services)
    validator = ce_validator.ConstitutionalEngineValidator(ce_validator.Settings(), channel=object())

    protobuf, stub = validator._load_contract()

    assert (protobuf, stub) == (FakeProtobuf, "stub")
    assert loaded == ["constitutional_service.proto"]
