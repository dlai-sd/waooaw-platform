# WC-233 Demo deployment assessment (read-only)

**Status:** characterisation only. WC-233 implements **no** deployment change (Founder clarification, 30 December 2026). Any
optimisation below needs its own Work Contract and explicit Founder authorisation.
**Subject:** Environment Deployment run 52418988844 (`deploy.yaml`, Demo, apply, 29 December 2026, success, 44 min 49 s).
**Method:** GitHub Actions job and step timestamps and the `Apply demo` job log, read through the API with a read-only token.
Nothing was dispatched, changed or re-run. One run is one observation; the six earlier runs below show the spread.

## 1. Where the 44 min 49 s went

| Stage (job) | Seconds | Share |
|---|---|---|
| authorize, resolve-environment | 20 | 1% |
| start-broker | 201 | 7% |
| **Apply demo** | **2227** | **83%** |
| cleanup-private | 169 | 6% |
| verify | 135 | 5% |
| publish-url | 2 | 0% |

Earlier `deploy.yaml` runs (wall clock, API): 26, 30, 30, 31 (failed), 32, 45, 45 minutes; the 29 December run is at the slow end.

## 2. The 37-minute Apply step: largest sub-steps (25 steps total 2010 s, 90% of the job)

| Seconds | Step | Nature |
|---|---|---|
| 234 | Run vendor schema migrations against private PostgreSQL | data migration |
| 215 | Activate Demo WhatsApp under the standing Founder policy | provider operation |
| 168 | Qualify exact Temporal startup through PgBouncer | qualification |
| 104 | Terraform workload plan | plan |
| 104 | Issue workload credentials and prove Business Platform uses them | credentials |
| 100 | Open bounded WC-124 schema reconciliation authority | database authority |
| 91 | Run WC-124 database provisioner | database |
| 86 / 83 | Apply / plan application activation | Container Apps |
| 84 | Retire obsolete Demo revisions after healthy activation | revisions |
| 75 | Terraform dormant workload and migration dependency apply | Terraform |
| 72 / 62 / 51 | Wait for revisions ready, runtime dependency revisions, activate runtime dependencies | readiness |
| 69 / 46 / 24 | Finalize and remove WC-124 authority, delete provisioner | database authority |
| 66 / 66 | Foundation plan; quiesce Demo consumers before database reset | plan, reset |

Terraform plans recorded in the log: foundation `1 to add` then `1 to destroy` (a temporary PostgreSQL administrator bootstrap, created
and removed within the run); workload `25 to change`, `5 to change` and later `21 to change`; one `No changes` for a plan that matched.

## 3. Evidence on the Founder's question: unnecessary reconciliation, transfer or revisions

| Observation | Evidence | Reading |
|---|---|---|
| **Every one of the seven services changed image in the same run** | The workload plan shows `image = ...@sha256:<old> -> ...@sha256:<new>` for all seven members and for the Billing, Constitutional Engine and other migration or verification jobs | Each `main` CI run republishes all seven images (WC-233 F06), so every release carries seven new digests even when a service's inputs did not change. Container Apps then receive seven new revisions and the dependent jobs update as well |
| 25 plus 5 plus 21 in-place changes across the run | `Plan: 0 to add, 25 to change`, `5 to change`, `21 to change` | Mostly image and revision updates on Container Apps and Container Apps Jobs; the same resources are planned more than once in one run (plan, activation, later activation) |
| Temporary resources created and destroyed | Foundation `1 to add` then `1 to destroy` | By design (bootstrap authority); about 2.5 minutes of Terraform each way. Not an inefficiency of the release |
| Image transfer | Container App images read `acrwaooawdemo2ed118.azurecr.io/dlai-sd/<service>@sha256:...` | Images are pulled from Azure Container Registry; the mirror step is in the engine, not in the Apply log. Whether unchanged digests are re-mirrored was **not** measured here |
| Revision retirement | `Retire obsolete Demo revisions after healthy activation` 84 s | Cleanup of the previous revisions created by the seven image changes |

**Finding:** the strongest upstream cause is the one WC-233 already addresses on the CI side. If an unchanged service kept its previously
attested digest in the manifest (S06, verified carry-forward), the Apply step would see no image change for it. WC-233 does not change
`deploy.yaml` or the engine to benefit from this, and it does not claim a deployment saving; it only makes the manifest honest about
which members changed. The deployment-side effect must be measured in a separate Work Contract.

## 4. Optimisation opportunities for a separate Work Contract (not implemented)

| Id | Opportunity | Expected effect | Risk and authority needed |
|---|---|---|---|
| DO1 | Skip image, revision and activation work for members whose digest is unchanged since the last deployed release | Removes the per-service revision, wait and retire cycle for unchanged members | Changes lifecycle behaviour; needs deployment-engine work, rollback proof, Founder authorisation |
| DO2 | Plan each resource once per run instead of foundation, workload, activation and later plans | Up to several minutes of Terraform plan time (about 104 s, 83 s, 66 s observed) | Touches Terraform sequencing; blast radius is environment state |
| DO3 | Overlap independent readiness waits (Temporal 168 s, revisions 72 s, runtime dependencies 62 s) | Wall-clock reduction without fewer checks | Ordering controls exist for safety; needs proof of independence |
| DO4 | Run the WhatsApp activation (215 s) outside the image-release critical path when no provider change is requested | About 3.5 minutes | Provider authority is a separate Founder-controlled policy |
| DO5 | Reduce vendor migration (234 s) and database provisioning (91 s + 100 s + 69 s) when the planner reports no schema change | Up to about 8 minutes | Data integrity; the engine already chooses reuse, update or full |
| DO6 | Instrument per-step timing in the run summary so every deployment is measured the same way | Makes regressions visible | Read-only addition, but it edits the protected engine, so it also needs authorisation |

Not recommended without evidence: larger runners (no spend authorised, and the time is mostly waiting on Azure and PostgreSQL), and removing
verification or qualification steps.

## 5. Protected boundary recorded by WC-233

`validation/evidence/wc233/protected-deployment-boundary.json` records the SHA-256 of `deploy.yaml`
(`34d4cabe95d7c3a47d17b8dae815471f45de2a3ec52f074f0d9e21c9904dc76d`) and digests of the deployment engine
(`environment-deployment.yaml`), the verification and lifecycle workflows, `scripts/goal006_*` and `infrastructure/`.
`scripts/ci_metrics/protected_boundary.py verify` must pass at every work package and at closure.
