# WC-228 Direction (22859 follow-up): why the ask ledger and the goal reading let a question repeat

Zero cost, no change to the candidate (`cdefd0bb0`) or any file other than this report. Evidence: the recorded Q2 on `@15` (`wc228-q2-15-*`), Q2 on `@14`, Q1 and the baseline, replayed turn by turn through the production `ask_ledger` functions (`build`, `repeated_questions`, `settled_questions`), and the goal reading's own code. The scratch replay scripts were not committed.

## 1. The case: B11 seed 2, "how many weekday lunch customers do you serve?"

| Turn | What the ledger held before the reply | What the model was shown as settled | Result |
|---|---|---|---|
| T2 | (first ask in the reply) | the turn-1 offer only | asked |
| T3 | the T2 question, **pending** | the T2 question | asked again anyway, **without a question mark** ("sharing roughly how many… will help us") |
| T4 | the T2 question: not answered, **not pending** (the T3 message, with no question mark, is now the latest) | **the turn-1 offer only: the T2 question had dropped out** | asked a third time; the gate passed it |
| T5 | the T2 question now counted as answered (an owner statement about something else counts as a reply) | all three, but the new wording shares only 0.53 of its words with the old (the limit is 0.6) | asked a fourth time; the gate passed it |

So the model was told "do not ask again" at T3 and T5 and ignored it, and at T4 it was told nothing.

## 2. Root causes in the ledger (all in `ask_ledger.py`; no word list is involved)

1. **A statement-form ask is invisible.** `questions()` finds only sentences ending in a question mark, so an ask written as "sharing X will help us" is neither recorded nor checked, and it also makes the previous question stop being "pending" (pending belongs only to the latest professional message that contains a question).
2. **An ignored question is forgotten after one message.** Only questions that are answered or pending are settled. A question the owner passed over, once a later reply exists, is neither, so it is not shown to the model and may be asked again.
3. **Any owner statement counts as an answer.** `responds()` treats every message without a question mark as a reply, so a message about something else settles the open question (T5).
4. **Rewording escapes the match.** Similarity is Jaccard (shared over all words) at 0.6; adding two or three words ("total", "overall", "to help us track progress") drops it below the limit (0.53 at T5; 0.63 at T4 only passed through cause 2).
5. **The revisit exemption is generous.** Any 30% word overlap between the owner's message and the earlier question excuses a repeat.

## 3. The goal reading is a contributing prompt, not the cause

The harness's neutral goal ("Grow the business steadily") has no target, baseline or measure, so the goal reading is `NEEDS_DEFINITION` on every turn and offers `ASK about target` **twice** (once as an option, once as `next`, with different reasons). It is stateless about the conversation: it does not know the question was put and not answered. `@15` says an ASK move is "one question, once", but the model cannot tell from the reading whether it has been asked. Whether real owners' confirmed goals normally carry a target, baseline and measure is not something I verified; the Q2 pressure may be partly an artefact of the neutral evaluation goal. The reading did not create the repeat, but it re-issues the prompt every turn, and nothing downstream stops the repeat (section 2).

## 4. What-if on recorded conversations (scratch, not implemented)

A variant that counts any fresh earlier question (answered, pending or ignored), matches by shared-over-smaller-set as well as Jaccard at 0.6, and excuses a repeat only when the owner's message shares two content words with it, applied turn by turn to 8 recorded files (Q1, Q2 on `@14`, Q2 on `@15`, baseline; 256 turns), flags 9 questions and none in the actual ledger (it flagged 0):

| Kind | Count | Examples |
|---|---|---|
| Genuine repeated data question | 5 | B11 s2 T4 and T5 (`@15`); B11 s2 T2 and s3 T3 (`@14`); B05 s0 T5 (`@15`, the same enquiries baseline) |
| Repeated offer ("Shall I begin this step?" after "Shall I go ahead with this step?") | 3 | B11 s1 T8, B05 s2 T7 (`@15`); baseline B11 s1 T7. Debatable: a re-offer may be fair, but it is nagging if put twice |
| False positive on a short question | 1 | Q1 B05 s0 T6 "Would you like me to begin there?" against a different offer (similarity 0.6 on five words) |

Statement-form asks cannot be found without a language rule; 1 to 2 turns per file show one.

## 5. Options and recommendation

| Option | What it does | Cost and risk |
|---|---|---|
| **A. Ledger (recommended)** | (i) Keep ignored questions fresh for the session so they stay in `settledQuestions` with a plain "asked, not yet answered" marker; (ii) match by shared-over-smaller-set as well as Jaccard, with a minimum of 6 words for the new measure (removes the short-offer false positive); (iii) require a reply that shares a content word, or a short reply, to count as an answer (statement about something else no longer settles it); (iv) keep the revisit exemption but at two shared content words. A platform rule in one file, independent of language. | Shared by every path (Q1 and Q2 both need requalification). Re-offers may become blocked once; the existing `reconfirmation_reason` keeps a recorded-reason route. Does not catch statement-form asks. |
| **B. Goal reading (small, complements A)** | Show the `ASK` option once (drop the duplicate in `next`) and mark it `already asked, awaiting the owner` when the ledger has it. | Needs the ledger passed into `goal_focus` (an argument, no new store); changes the request for goal-driven turns only. |
| **C. Instruction line** | "Ask as a question, once, and never restate it as an invitation to share." Catches the statement-form ask only if the model complies. | Weak: the model already ignored "do not ask again in any wording". Prompt-only. |
| **D. Accept as the candidate's limit** | No change. | Leaves a visible owner-facing defect (A5) and a failed frozen reading (question economy −1.5 in B11). Not recommended. |

Recommendation: **A first, with B as a small companion**; C only as a last line, and only after A. The fix belongs in the **platform ledger**, because the model was told and did not comply (so a prompt change alone is unlikely to hold) and because a platform rule is deterministic, testable offline and language-neutral. The goal reading should stop re-issuing a prompt it knows has been answered or asked.

## 6. Expected effect and qualification

Offline tests can prove the ledger rule on the recorded conversations (the 5 genuine repeats refused, the false positive not, offers re-asked once only with a reason), but not conversation quality. Because the ledger is shared, requalification would be Q2 first (the path with the symptom) and Q1 second, as before. Estimated spend INR 56 and 42 (ceilings 65 and 50) against a balance of INR 279.14, with the INR 60 B8 reserve protected. Nothing here is authorised; a direction is needed to implement.
