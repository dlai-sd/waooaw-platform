'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R024, WC220-R026, WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { Target } from 'lucide-react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import { type GoalsData, goalsAreConfirmed } from '@/lib/native-conversation/panels';
import { likelihoodWord } from '@/lib/native-conversation/words';

type Props = {
  copy: NativeCopy;
  data: GoalsData | null;
  confirmed: boolean;
  pointedId: string | null;
  onPoint: (goalId: string, label: string) => void;
};

// The goals view. Every goal, its date, its likelihood word, where it could land in words and what it needs from us arrives in the
// GOALS declaration; a goal is the customer's and no number is promised (R064). Pressing a goal points at it, and the next message
// carries it (R013). There is no slider and no button that locks: confirming a goal is a turn in the conversation.
export function GoalsPanel({ copy, data, confirmed, pointedId, onPoint }: Props) {
  if (!data || !data.goals.length) {
    return (
      <section aria-labelledby="nt-goals-h" className="nt-card-panel">
        <h2 id="nt-goals-h">{data?.emptyTitle || copy.goalsTitle}</h2>
        <p className="nt-hint">{data?.emptyHint || copy.goalsEmpty}</p>
        {data?.examples.length ? (
          <ul className="nt-ex">
            {data.examples.map((example) => (
              <li key={example}>“{example}”</li>
            ))}
          </ul>
        ) : null}
      </section>
    );
  }
  const allConfirmed = confirmed || goalsAreConfirmed(data);
  return (
    <>
      <ul aria-label={copy.goalsTitle} className="nt-goals">
        {data.goals.map((goal) => {
          const pressed = pointedId === goal.goalId;
          const label = fillCopy(copy.pointGoal, { goal: goal.text });
          return (
            <li key={goal.goalId}>
              <div className={`nt-goal${goal.confirmed ? ' confirmed' : ''}${pressed ? ' sel' : ''}`}>
                <button
                  aria-label={label}
                  aria-pressed={pressed}
                  className="nt-gh"
                  onClick={() => onPoint(goal.goalId, label)}
                  type="button"
                >
                  <i className="nt-ci">
                    <Target aria-hidden="true" size={22} />
                  </i>
                  <span>
                    <b>{goal.text}</b>
                    <small className={`nt-chip ${goal.confirmed ? 'ok' : 'ask'}`}>
                      {goal.confirmed ? copy.goalConfirmed : copy.goalProposed}
                    </small>
                  </span>
                </button>
                <dl>
                  {goal.by ? (
                    <div>
                      <dt>{copy.goalBy}</dt>
                      <dd>{goal.by}</dd>
                    </div>
                  ) : null}
                  {goal.now ? (
                    <div>
                      <dt>{copy.goalNow}</dt>
                      <dd>{goal.now}</dd>
                    </div>
                  ) : null}
                  {goal.thin ? (
                    <div className="wide">
                      <dt>{copy.goalLikely}</dt>
                      <dd>
                        <b className="nt-gw">{copy.goalNotEnough}</b>
                        {goal.question ? <em className="nt-q">{fillCopy(copy.goalQuestion, { question: goal.question })}</em> : null}
                      </dd>
                    </div>
                  ) : (
                    <>
                      {goal.rangeWords ? (
                        <div className="wide">
                          <dt>{copy.goalRange}</dt>
                          <dd>
                            <b className="nt-gw">{goal.rangeWords}</b> · {copy.goalRangeNote}
                          </dd>
                        </div>
                      ) : null}
                      {goal.likelihood ? (
                        <div>
                          <dt>{copy.goalLikely}</dt>
                          <dd>
                            <b className="nt-gw">{likelihoodWord(copy, goal.likelihood)}</b> · {copy.goalLikelyNote}
                          </dd>
                        </div>
                      ) : null}
                      {goal.basis ? (
                        <div>
                          <dt>{copy.goalBasis}</dt>
                          <dd>{goal.basis}</dd>
                        </div>
                      ) : null}
                    </>
                  )}
                  {goal.needs.length ? (
                    <div className="wide">
                      <dt>{copy.goalNeeds}</dt>
                      <dd>
                        {goal.needs.length === 1 ? (
                          goal.needs[0]
                        ) : (
                          <ul className="nt-plan-list">
                            {goal.needs.map((need) => (
                              <li key={need}>{need}</li>
                            ))}
                          </ul>
                        )}
                      </dd>
                    </div>
                  ) : null}
                  {goal.reframe ? (
                    <div className="wide">
                      <dt>{copy.goalReframe}</dt>
                      <dd>{goal.reframe}</dd>
                    </div>
                  ) : null}
                  {goal.quote ? (
                    <div className="wide">
                      <dt>{copy.goalQuote}</dt>
                      <dd>“{goal.quote}”</dd>
                    </div>
                  ) : null}
                </dl>
              </div>
            </li>
          );
        })}
      </ul>
      <section className={`nt-card-panel nt-ready${allConfirmed ? ' ok' : ''}`}>
        <h2>{allConfirmed ? copy.goalsConfirmedTitle : copy.goalsWaitingTitle}</h2>
        <p className="nt-hint">{allConfirmed ? copy.goalsConfirmedBody : copy.goalsWaitingBody}</p>
      </section>
    </>
  );
}
