# Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 3 (closure plan D1/D2: publication prepared, never applied)
# Constitutional basis: C-001, C-059, C-101
"""Writes the PREPARED publication SQL for L4 layer files, in the form of the WC-227 package: one INSERT per layer, the text exactly the file's text, the digest
computed in SQL, `ON CONFLICT DO NOTHING`, no BEGIN or COMMIT, not in the init chain. Usage (in the Docker runner):
scripts/dpy.sh script scripts/prepare_layer_publication.py --out FILE --name professional_reasoner --version 13 --version 14"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYERS = ROOT / "src/professional-runtime/intelligence/prompt-layers"
HEADER = """-- wc177-apply: update
-- Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 3 (the WC-228 Demo publication package, prepared on Founder direction 22845)
-- Constitutional basis: C-001, C-059, C-101
-- PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN. Copying it into infrastructure/postgres/init publishes {what} on the next deployment, which needs a separate
-- Founder decision; so this file waits here. Publication is reversible by retiring the layer (an engagement that already pinned it keeps being served it) or by a
-- pin change; earlier versions stay published and nothing is re-pinned by this file. A published text is never edited (the registry trigger refuses it); a
-- change is a new version in a new file. A layer already stored under the same name and version is left as it is. Idempotent. The text is the text of the file
-- named below (a test compares the two) and its digest is computed here from that text. The update job wraps this file in one transaction, so it carries no
-- BEGIN or COMMIT. Candidate: not domain reviewed, so no claim of independent validation is made for it (F6).
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;
"""
BLOCK = """
-- {name}@{version} from src/professional-runtime/intelligence/prompt-layers/{file}
INSERT INTO business.prompt_layers (layer, name, version, text, text_digest, status, owner, published_at)
SELECT 'L4', '{name}', {version}, body.text, 'sha256:' || encode(sha256(convert_to(body.text, 'UTF8')), 'hex'), 'PUBLISHED',
    'platform-it-expert', now()
FROM (SELECT $layer_text${text}$layer_text$::text AS text) AS body
ON CONFLICT (name, version) DO NOTHING;
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--version", type=int, action="append", required=True)
    args = parser.parse_args()
    parts = [HEADER.format(what=", ".join(f"{args.name}@{v} (L4)" for v in args.version))]
    for version in args.version:
        file = f"{args.name}.l4.v{version}.md"
        text = (LAYERS / file).read_text(encoding="utf-8")
        if "$layer_text$" in text:
            raise SystemExit(f"{file} contains the dollar-quote tag")
        parts.append(BLOCK.format(name=args.name, version=version, file=file, text=text))
    parts.append("\nRESET ROLE;\n")
    args.out.write_text("".join(parts), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
