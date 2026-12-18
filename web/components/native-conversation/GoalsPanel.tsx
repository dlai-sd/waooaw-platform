'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { Target } from 'lucide-react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import { type GoalsData } from '@/lib/native-conversation/panels';

type Props = {
  copy: NativeCopy;
  data: GoalsData | null;
  confirmed: boolean;
  pointedId: string | null;
  onPoint: (goalId: string, label: string) => void;
};

// The goals view. Every goal, its date, its likelihood word and what it needs from us arrives in the declaration; a goal is
// the customer's and no number is promised (R064). Pressing a goal points at it, and the next message carries it (R013).
export function GoalsPanel({ copy, data, confirmed, pointedId, onPoint }: Props) {
  if (!data || !data.goals.length) {
    return (
      <section aria-labelledby="nt-goals-h" className="nt-card-panel">
        <h2 id="nt-goals-h">{copy.goalsTitle}</h2>
        <p className="nt-hint">{copy.goalsEmpty}</p>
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
  return (
    <>
      <ul aria-label={copy.goalsTitle} className="nt-goals">
        {data.goals.map((goal) => {
          const pressed = pointedId === goal.goalId;
          return (
            <li key={goal.goalId}>
              <div className={`nt-goal${goal.confirmed ? ' confirmed' : ''}${pressed ? ' sel' : ''}`}>
                <button
                  aria-label={fillCopy(copy.pointGoal, { goal: goal.text })}
                  aria-pressed={pressed}
                  className="nt-gh"
                  onClick={() => onPoint(goal.goalId, fillCopy(copy.pointGoal, { goal: goal.text }))}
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
                  {goal.likelihood ? (
                    <div>
                      <dt>{copy.goalLikely}</dt>
                      <dd>
                        <b className="nt-gw">{goal.likelihood}</b> · {copy.goalLikelyNote}
                      </dd>
                    </div>
                  ) : null}
                  {goal.needs ? (
                    <div className="wide">
                      <dt>{copy.goalNeeds}</dt>
                      <dd>{goal.needs}</dd>
                    </div>
                  ) : null}
                </dl>
              </div>
            </li>
          );
        })}
      </ul>
      <section className={`nt-card-panel nt-ready${confirmed ? ' ok' : ''}`}>
        <h2>{confirmed ? copy.goalsConfirmedTitle : copy.goalsWaitingTitle}</h2>
        <p className="nt-hint">{confirmed ? copy.goalsConfirmedBody : copy.goalsWaitingBody}</p>
      </section>
    </>
  );
}
