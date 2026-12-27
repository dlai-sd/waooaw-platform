# WC-228 corrected candidate: freeze for the C7 regression run

**Frozen at commit `1b25375ee`** on Founder acceptance of the corrective engineering evidence. Nothing in the candidate, the layers, the declaration, the pins or the adapter changes until the run is reported.

| Item | Frozen value |
|---|---|
| Goal-led pair | `professional_reasoner@11` + `professional_guard@6` (base pair `@6` + `@5`; knowledge `@1`) |
| Switches | `goalFocus` ON, `skillPlanning` ON (set by the adapter for the run; the committed declaration stays off) |
| Candidate attestation | `wc228-candidate-attestation-corrected.json` (reasoner `@11` `e2cd0f71...`, runtime `e212e83d...`, contract `52a69b18...`) |
| Adapter digest | `b337852930f4ba23aa1c2f7ddfcc4a1100214a15c8032a591a542d86bdf373c7` |
| Pack | the existing C7 pack, unchanged, digest `76ec3987...` |
| Run | 5 scenarios x 2 repetitions, same model, sampling and judge as the original C7 run (the adapter's own defaults, unchanged since that run) |
| Expenditure | ceiling INR 20, inclusive of judge calls; the INR 60 B8 reserve is protected |
| Classification | **regression evidence against the original C7 results, not fresh independent C7 qualification** |
| Rules | no tuning, no retry of any scenario, no production change, no publication, no deployment |

The original candidate `ffd84be21`, its attestation and the original C7 records are preserved unchanged.
