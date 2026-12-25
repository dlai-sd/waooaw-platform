# D-034: the lost guard-probe run (first failure, preserved)

- Run: the 31-probe boundary run on the revised guard v4 (the first revision after the one miss), cap set to the ledger plus INR 2.08.
- What happened: the program kept the probe answers in memory and wrote them only when all had been answered. At the cap a probe call (ceiling 40 paise) was refused with `ScopeCapExceeded` and the program ended before it wrote anything.
- Spend recorded by the ledger: 52,491.8 to 52,663.52 paise = **INR 1.72**. No label survived.
- Cause: the same lapse as D-026 (the lost run), in the probe path; the cap had been set too tight for the job and the probe path had no incremental save.
- Correction: each probe is appended to `<output>.partial.jsonl` as it is answered; caps for a job are now set from its forecast plus a margin. The re-run (guard v4 revision, 31 of 31) and the guard v5 probes (33 of 33) saved as they went.
