# WC-233 D5 audit: is `validation/evidence/**` consumed by product builds or runtime? (R031)

Question (Founder decision D5): no security exclusion is authorised; establish whether these specimens are consumed by a product build or a
runtime path, so any future exclusion decision is evidence-based. **No exclusion is proposed or made here.**

| Check | Result |
|---|---|
| Tracked files under `validation/evidence/` | 575 (largest groups: `wave1` 273 including 189 logs, `wc229` 95) |
| Dockerfiles of the seven release images that `COPY` anything from `validation/` | **None** (the image fingerprints in `scripts/component_fingerprint.py` read exactly the `COPY` sources) |
| Product source naming `validation/evidence/...` | Traceability headers and string references only: C# `Implements:` headers in `TrialHireContinuityController.cs` and `TrialHireContinuityService.cs`, a provenance comment in `trigger_lineage.py`, `evidenceRef` and source-title strings in two DMA contract JSON files, and two DMA test files. None opens the files at runtime |
| Consumers of the files | Professional-evaluation scripts under `scripts/professional_evaluation/`, their tests, the protected-boundary record, and web copy-rubric test data: all validation-time, not product build or runtime |
| Compiled into a release image | No file under `validation/` is in any release image's `COPY` closure |

**Conclusion.** The specimens are validation evidence, not product inputs. They are still scanned by the security gates (gitleaks, CodeQL where
source) because D5 excluded nothing. Whether to exclude any specimen from CodeQL or secret scanning is a separate Founder decision and is not
requested here; this audit only shows that excluding would not change a shipped artifact. Limit: the reference strings were identified by
search, not by tracing every dynamic path in the C# runtime.
