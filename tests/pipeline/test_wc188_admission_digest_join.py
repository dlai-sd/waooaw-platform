# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R011
# The adapter's expected admission digests and the platform's recorded ones are one value each.
from pathlib import Path

from scripts import dma_admission_digest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json"
MODULE = ROOT / "infrastructure/terraform/phase2/modules/workload"


def test_the_deployment_digest_is_the_platforms_canonical_digest() -> None:
    expected = FIXTURE.with_suffix(".canonical-digest").read_text().strip()

    assert dma_admission_digest.digest(FIXTURE) == expected


def test_the_deployment_workflow_uses_the_canonical_digest_script() -> None:
    workflow = (ROOT / ".github/workflows/environment-deployment.yaml").read_text()

    assert "python3 scripts/dma_admission_digest.py" in workflow
    assert "sha256sum src/digital-marketing-agent/tests/fixtures" not in workflow


def test_the_platform_and_the_adapter_receive_the_same_image_digest() -> None:
    identity = (MODULE / "workload-identity.tf").read_text()
    main = (MODULE / "main.tf").read_text()
    image = 'split("@", var.image_digests["agent-runtime-adapter-digital-marketing"])[1]'

    assert f"AgentPackages__ArtifactDigests__DIGITAL_MARKETING_LOCAL_SERVICE = {image}" in identity
    assert f"DMA_ARTIFACT_DIGEST          = {image}" in main


def test_the_canonical_form_refuses_values_the_platform_could_write_differently() -> None:
    import pytest

    with pytest.raises(ValueError):
        dma_admission_digest.canonicalize({"price": 1.5})
