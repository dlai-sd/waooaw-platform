'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7; ai-native-trial-goal-calculator-and-composer-build-pack.md §6.2 (WC220-R024, WC220-R026, WC220-R061, WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { HelpCircle, Target } from 'lucide-react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import {
  type GoalCard,
  type GoalChange,
  type GoalFit,
  type GoalsData,
  goalsAreConfirmed,
} from '@/lib/native-conversation/panels';
import { likelihoodWord } from '@/lib/native-conversation/words';

type Props = {
  copy: NativeCopy;
  data: GoalsData | null;
  confirmed: boolean;
  pointedId: string | null;
  // The label of whatever is pointed at now: a reason or an assumption shares its goal's target, so the label tells them apart.
  pointedLabel?: string | null;
  // True when the induction picture is drawn, so a question or an assumption that names a piece can point at that piece.
  canPointPiece?: boolean;
  onPoint: (goalId: string, label: string) => void;
  onPointAt?: (goalId: string, pieceId: string | null, label: string) => void;
};

const FIT_CLASS: Record<GoalFit, string> = {
  FAIRLY_SURE: 'sure',
  POSSIBLE: 'maybe',
  A_STRETCH: 'stretch',
  NOT_REALISTIC_YET: 'far',
  NOT_ENOUGH_TO_SAY: 'open',
};

function leverLabel(copy: NativeCopy, lever: GoalChange['lever']): string {
  switch (lever) {
    case 'PACKAGE_UNITS':
      return copy.leverPackageUnits;
    case 'TIME':
      return copy.leverTime;
    case 'CONNECTION':
      return copy.leverConnection;
    case 'FACT':
      return copy.leverFact;
    default:
      return '';
  }
}

// The fit is the declaration's own words when it carries them, else the closed word in the reader's language. Never a number.
function fitWordOf(copy: NativeCopy, goal: GoalCard): string {
  return goal.fitWord || (goal.fit ? likelihoodWord(copy, goal.fit) : '');
}

// The goals view. Every goal is judged by reasoning over what can be seen today and explained in words (D14): the fit as a word,
// why I think so with the source of each reason, what I am assuming, what would change it, where we start and, when it would help,
// the one narrowing question. A goal is the customer's and no number is promised (R064). Pressing a goal, a reason or an assumption
// points at it, and the next message carries it (R013). There is no slider and no button that locks: confirming a goal is a turn in
// the conversation. A goal that cannot be judged yet is never a dead end: it says what I can see, what I need and where we start.
export function GoalsPanel({
  copy,
  data,
  confirmed,
  pointedId,
  pointedLabel = null,
  canPointPiece = false,
  onPoint,
  onPointAt,
}: Props) {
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
  const pointInside = (goalId: string, pieceId: string | null, label: string) =>
    onPointAt ? onPointAt(goalId, pieceId, label) : onPoint(goalId, label);
  const notes = Array.from(
    new Set([data.benchmarkNote, ...data.goals.map((goal) => goal.benchmarkNote)].filter(Boolean))
  );
  return (
    <>
      <ul aria-label={copy.goalsTitle} className="nt-goals">
        {data.goals.map((goal) => {
          const goalLabel = fillCopy(copy.pointGoal, { goal: goal.text });
          const pressed = pointedId === goal.goalId && pointedLabel === goalLabel;
          const fit = fitWordOf(copy, goal);
          const key = (part: string) => `nt-g-${goal.goalId}-${part}`;
          const question = goal.question;
          const questionAtPiece = !!question?.pieceId && canPointPiece;
          const questionLabel = question ? fillCopy(copy.goalQuestionPoint, { question: question.text }) : '';
          const questionText = question ? fillCopy(copy.goalQuestion, { question: question.text }) : '';
          const steps = goal.steps.length ? goal.steps : goal.thin ? [copy.goalStepDefault] : [];
          return (
            <li key={goal.goalId}>
              <div
                className={`nt-goal${goal.confirmed ? ' confirmed' : ''}${pressed ? ' sel' : ''}${goal.thin ? ' thin' : ''}`}
              >
                <button
                  aria-label={goalLabel}
                  aria-pressed={pressed}
                  className="nt-gh"
                  onClick={() => onPoint(goal.goalId, goalLabel)}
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

                {fit ? (
                  <p className={`nt-fit ${goal.fit ? FIT_CLASS[goal.fit] : ''}`}>
                    <span>{copy.goalFit}</span>
                    <b className="nt-gw">{fit}</b>
                  </p>
                ) : null}
                {goal.thin ? <p className="nt-hint nt-lead">{copy.goalNotEnough}</p> : null}

                {question ? (
                  questionAtPiece ? (
                    <button
                      aria-label={questionLabel}
                      aria-pressed={pointedLabel === questionLabel}
                      className="nt-gq nt-gpt"
                      onClick={() => pointInside(goal.goalId, question.pieceId, questionLabel)}
                      type="button"
                    >
                      <HelpCircle aria-hidden="true" size={18} />
                      <span>
                        <b>{questionText}</b>
                        <small>{copy.goalQuestionAt}</small>
                        {question.skippable ? <small>{copy.goalQuestionSkip}</small> : null}
                      </span>
                    </button>
                  ) : (
                    <div className="nt-gq">
                      <HelpCircle aria-hidden="true" size={18} />
                      <span>
                        <b>{questionText}</b>
                        <small>{copy.goalQuestionTalk}</small>
                        {question.skippable ? <small>{copy.goalQuestionSkip}</small> : null}
                      </span>
                    </div>
                  )
                ) : null}

                {goal.reasons.length || goal.thin ? (
                  <section aria-labelledby={key('why')} className="nt-gsec">
                    <h3 id={key('why')}>{goal.thin ? copy.goalSeen : copy.goalWhy}</h3>
                    {goal.reasons.length ? (
                      <ul>
                        {goal.reasons.map((reason) => {
                          const label = fillCopy(copy.pointReason, { reason: reason.text });
                          return (
                            <li key={`${reason.evidenceRef}-${reason.text}`}>
                              <button
                                aria-label={label}
                                aria-pressed={pointedLabel === label}
                                className="nt-gpt"
                                onClick={() => pointInside(goal.goalId, null, label)}
                                type="button"
                              >
                                <span>{reason.text}</span>
                                <small className="nt-src">
                                  {fillCopy(copy.goalSource, { ref: reason.evidenceRef })}
                                </small>
                              </button>
                            </li>
                          );
                        })}
                      </ul>
                    ) : (
                      <p className="nt-hint">{copy.goalSeenNone}</p>
                    )}
                  </section>
                ) : null}

                {goal.assumptions.length ? (
                  <section aria-labelledby={key('assume')} className="nt-gsec">
                    <h3 id={key('assume')}>{copy.goalAssume}</h3>
                    <p className="nt-hint">{copy.goalAssumeHint}</p>
                    <ul>
                      {goal.assumptions.map((assumption) => {
                        const label = fillCopy(copy.pointAssumption, { assumption: assumption.text });
                        return (
                          <li key={assumption.id}>
                            <button
                              aria-label={label}
                              aria-pressed={pointedLabel === label}
                              className="nt-gpt"
                              onClick={() => pointInside(goal.goalId, canPointPiece ? assumption.pieceId : null, label)}
                              type="button"
                            >
                              <span>{assumption.text}</span>
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  </section>
                ) : null}

                {goal.changes.length ? (
                  <section aria-labelledby={key('change')} className="nt-gsec">
                    <h3 id={key('change')}>{goal.thin ? copy.goalNeed : copy.goalChange}</h3>
                    <ul className="nt-levers">
                      {goal.changes.map((change) => (
                        <li className="nt-lever" key={`${change.lever}-${change.text}`}>
                          {change.lever ? <b>{leverLabel(copy, change.lever)}</b> : null}
                          <span>{change.text}</span>
                        </li>
                      ))}
                    </ul>
                  </section>
                ) : null}

                {steps.length ? (
                  <section aria-labelledby={key('start')} className="nt-gsec">
                    <h3 id={key('start')}>{copy.goalStart}</h3>
                    <ol className="nt-steps">
                      {steps.map((step) => (
                        <li key={step}>{step}</li>
                      ))}
                    </ol>
                  </section>
                ) : null}

                {goal.by || goal.now || goal.needs.length || goal.reframe || goal.quote ? (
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
                ) : null}
              </div>
            </li>
          );
        })}
      </ul>
      {notes.map((note) => (
        <p className="nt-hint nt-bench" key={note}>
          {note}
        </p>
      ))}
      <section className={`nt-card-panel nt-ready${allConfirmed ? ' ok' : ''}`}>
        <h2>{allConfirmed ? copy.goalsConfirmedTitle : copy.goalsWaitingTitle}</h2>
        <p className="nt-hint">{allConfirmed ? copy.goalsConfirmedBody : copy.goalsWaitingBody}</p>
      </section>
    </>
  );
}
