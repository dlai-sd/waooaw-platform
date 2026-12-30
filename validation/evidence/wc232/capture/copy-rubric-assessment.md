# Copy rubric assessment (WC-232 closure batch C)

Founder standard applied by the author: DiMaP (Digital Marketing Professional) is brief, appreciative, enthusiastic and credible; consultative; speaks of "our business" after hire; says why induction exists; everyday language; crisp; composer supports asking, directing and collaborating; no unsupported promises. Specimens (induction prototype, M02/M03 specs, composer quality standard) are references, not rigid text. Automated assertions: `web/lib/experience/copy-rubric.test.ts`.

| Criterion | Result | Quoted text |
|---|---|---|
| Appreciative (thanks) | PASS | "Thank you for hiring me" |
| Enthusiastic | PASS | "I am excited to begin." |
| Team ownership, "our business" | PASS | "From today I work as part of our business, and I am glad it is ours." Region: "A welcome to our business" |
| Clear purpose of induction | PASS | "We start our profile together, from the very first piece." (variants: continue where we stopped; already done, go to goals and plan) |
| Brief | FAIL then fixed | `welcomeNextUnknown` was two sentences (4 in total with the line). Now "We carry on from where we were, and nothing you confirmed will be asked again." Every variant is at most 3 sentences of at most 22 words. |
| Everyday language, crisp | PASS | Plain first-person sentences; no jargon |
| No unsupported promise | PASS | No guarantee/ensure/assured in welcome, free-profiling entry or composer (asserted). Fit copy: "not a promise of results" |
| Free-profiling welcome, no employment wording (J01-02) | PASS | "I will learn about our business, piece by piece, and show you what I find." / "Free profiling needs no payment and no card." |
| Composer supports ask, direct, collaborate (D12-05) | FAIL then fixed | Was "Direct DiMaP, ask a question or share what you need…" (collaboration implicit). Now "Ask DiMaP a question, give a direction, or work something out together…" |
| Composer professional, status never overstated | PASS | No emoji/slang/exclamation; "Received. DiMaP has your message; work has not started and nothing is complete yet." |

Rows: D06-01, D06-03, D06-04, J01-02, D12-05 all PASS, set to COVERED_BY_TEST in `design-process-evidence.csv`. This is the author's application of the rubric; it remains subject to Founder merge review.
