# Implements: work-contracts/WC-183-demo-hire-walk-defects.md WC183-R001
"""The failure log names what really failed; a crash is never reported as a refusal."""

import logging
from uuid import uuid4

import pytest

from pricing.models import PricingUnavailable
from pricing.service import CeEvidenceRecorder


class ConstitutionalValidationError(RuntimeError):
    pass


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (IndexError(2), "IndexError"),
        (ConstitutionalValidationError("CE denied Billing action"), "denied"),
    ],
)
async def test_the_log_names_the_real_reason(raised, expected, caplog):
    async def validate(_: str) -> None:
        raise raised

    recorder = CeEvidenceRecorder(validate, new_id=uuid4)
    with caplog.at_level(logging.ERROR), pytest.raises(PricingUnavailable):
        await recorder.record(action="pricing.version.authorize.write", actor_id="f", subject_key="s")

    assert f"reason={expected}" in caplog.text
