'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S08 (M03-A02, M03-A03, M03-A04-01, P02-A04-01..03, R02-01, ADD-04, ADD-05, ADD-08)
// Constitutional basis: C-001, C-059, C-063, C-101

import { fillCopy } from '@/lib/native-conversation/copy';
import type { AcquisitionCopy } from '@/lib/experience/acquisition/copy';
import { profileSubject, type ProfileView } from '@/lib/experience/acquisition/profile';
import type { GoalsData } from '@/lib/native-conversation/panels';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import './acquisition.css';

// The authoritative profile, readable on its own: no package suggestion and no quote is needed to read it (ADD-05). Completeness
// (how much is in place), maturity (the profile's own range) and package fit (the card beside it) are three separate things
// (ADD-04). Nothing is scored here and an unrated or unclear dimension says so instead of showing a low number (ADD-08, R02-01).
export function ProfileAuthority({
  copy,
  view,
  declaration,
  pointedId,
  onPoint,
  onSubject,
  goals,
}: {
  copy: AcquisitionCopy;
  view: ProfileView;
  // The PROFILE declaration, so a chosen dimension is bound to the version that showed it.
  declaration?: OutputDeclaration;
  pointedId: string | null;
  onPoint: (targetId: string, label: string) => void;
  // The chosen dimension as a versioned subject reference (context only, never a skill).
  onSubject?: (subject: { subjectId: string; subjectVersion: string }) => void;
  // The goals declaration as read by readGoals; absent hides the goals and opportunities blocks, null says none are declared.
  goals?: GoalsData | null;
}) {
  const { maturity } = view;
  return (
    <section aria-labelledby="xa-profile-title" className="xa-profile">
      <h2 id="xa-profile-title">{copy.profileTitle}</h2>
      {view.state === 'ABSENT' ? (
        <output>{copy.profileNotThere}</output>
      ) : view.state === 'WAITING' ? (
        <output>{view.intro || copy.profileWaiting}</output>
      ) : null}
      {view.completeness ? (
        <div className="xa-block" data-measure="completeness">
          <h3>{copy.completenessLabel}</h3>
          <p>{fillCopy(copy.completenessLine, { done: view.completeness.done, total: view.completeness.total })}</p>
          <p className="xa-note">{copy.completenessNote}</p>
        </div>
      ) : null}
      {view.state === 'READY' ? (
        <div className="xa-block" data-measure="maturity">
          <h3>{copy.maturityLabel}</h3>
          {maturity.kind === 'RANGE' ? (
            <p>
              {fillCopy(copy.maturityRange, { low: maturity.low, high: maturity.high, of: maturity.of })}
              {maturity.word ? ` · ${maturity.word}` : ''}
              {maturity.confidence ? ` · ${maturity.confidence}` : ''}
            </p>
          ) : (
            <output>{copy.maturityUnknown}</output>
          )}
        </div>
      ) : null}
      {view.dimensions.length ? (
        <section aria-label={copy.dimensionsLabel} className="xa-block">
          <h3>{copy.dimensionsLabel}</h3>
          <ul>
            {view.dimensions.map((dimension) => (
              <li data-rated={dimension.rated ? 'true' : 'false'} key={dimension.dimId}>
                <button
                  aria-pressed={pointedId === dimension.dimId}
                  onClick={() => {
                    onPoint(dimension.dimId, `${dimension.name}${dimension.word ? `: ${dimension.word}` : ''}`);
                    if (declaration) onSubject?.(profileSubject(declaration, dimension.dimId));
                  }}
                  title={copy.dimensionPoint}
                  type="button"
                >
                  {dimension.name}
                </button>{' '}
                <span>
                  {dimension.rated
                    ? `${fillCopy(copy.dimensionRange, {
                        low: dimension.low,
                        high: dimension.high,
                        of: maturity.kind === 'RANGE' ? maturity.of : 5,
                      })}${dimension.word ? ` · ${dimension.word}` : ''}`
                    : copy.dimensionUncertain}
                </span>
                {dimension.evidence.length ? (
                  <ul aria-label={`${copy.dimensionEvidence}: ${dimension.name}`}>
                    {dimension.evidence.map((line) => (
                      <li key={line}>{line}</li>
                    ))}
                  </ul>
                ) : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {view.limits.length || view.question ? (
        <section aria-label={copy.limitsTitle} className="xa-block">
          <h3>{copy.limitsTitle}</h3>
          {view.limits.length ? (
            <ul>
              {view.limits.map((limit) => (
                <li key={limit}>{limit}</li>
              ))}
            </ul>
          ) : null}
          {view.question ? <p>{fillCopy(copy.limitsQuestion, { question: view.question })}</p> : null}
        </section>
      ) : null}
      {goals !== undefined ? (
        <>
          <section aria-label={copy.goalsTitle} className="xa-block">
            <h3>{copy.goalsTitle}</h3>
            {goals?.goals.length ? (
              <ul>
                {goals.goals.map((goal) => (
                  <li key={goal.goalId}>
                    {goal.text}
                    {goal.by ? ` · ${goal.by}` : ''}
                  </li>
                ))}
              </ul>
            ) : (
              <output>{copy.goalsNone}</output>
            )}
          </section>
          <section aria-label={copy.opportunitiesTitle} className="xa-block">
            <h3>{copy.opportunitiesTitle}</h3>
            {view.opportunities.leak || view.opportunities.lifts.length ? (
              <>
                {view.opportunities.leak ? <p>{view.opportunities.leak}</p> : null}
                {view.opportunities.lifts.length ? (
                  <ul aria-label={copy.opportunitiesLifts}>
                    {view.opportunities.lifts.map((lift) => (
                      <li key={lift.signalId}>
                        {lift.signal}: {lift.text}
                      </li>
                    ))}
                  </ul>
                ) : null}
              </>
            ) : (
              <output>{copy.opportunitiesNone}</output>
            )}
          </section>
        </>
      ) : null}
      <p className="xa-note">{copy.profileStandsAlone}</p>
    </section>
  );
}
