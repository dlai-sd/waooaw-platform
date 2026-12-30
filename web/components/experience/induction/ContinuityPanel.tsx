'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (M02-A05-01..04, R01-01..04, AR-02-01, AR-02-02, P02-A02-01..04, P02-A03-01..04, J03-03, J04-03, ADD-39, ADD-40); §5A
// Constitutional basis: C-001, C-023, C-026, C-059, C-063

import type { ReactNode } from 'react';
import { ExperienceDeclarationRenderer } from '@/components/experience/ExperienceDeclarationRenderer';
import { StatusChip } from '@/components/experience/StatusChip';
import type { ExperienceCopy } from '@/lib/experience/copy';
import type { InductionCopy } from '@/lib/experience/induction/copy';
import { readFact, type PieceRead } from '@/lib/experience/induction/continuity';
import { carriedOf, type ContinuityPieceKind, type TrialHireContinuity } from '@/lib/native-conversation/continuity';
import { fillCopy } from '@/lib/native-conversation/copy';
import { formatDay } from '@/lib/native-conversation/trial';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import './induction.css';

const kindWord = (copy: InductionCopy, kind: ContinuityPieceKind): string =>
  ({
    PUZZLE: copy.pieceKindPuzzle,
    PROFILE: copy.pieceKindProfile,
    GOALS: copy.pieceKindGoals,
    PLAN: copy.pieceKindPlan,
  })[kind];

// What the hire carries from free profiling, read from the Business Platform's own link and carry-over records. Facts, previews and
// lessons are shown as kept (with where they came from); the trial's puzzle, profile and goals are references, so they are read
// from the trial's own outputs while this participant belongs to that relationship, and are otherwise shown as unavailable and
// not done, with a way to check again. Nothing is copied, merged or restored here.
export function ContinuityPanel({
  copy,
  xpCopy,
  locale,
  continuity,
  pieces,
  onRefresh,
  renderNative,
}: {
  copy: InductionCopy;
  xpCopy: ExperienceCopy;
  locale: string;
  // Null while the read is under way.
  continuity: TrialHireContinuity | null;
  // Null until the trial's own outputs have been read.
  pieces: PieceRead[] | null;
  onRefresh?: () => void;
  renderNative?: (declaration: OutputDeclaration) => ReactNode;
}) {
  if (!continuity)
    return (
      <p aria-live="polite" className="xi-continuity" role="status">
        {copy.pieceChecking}
      </p>
    );
  if (!continuity.available)
    return (
      <p className="xi-continuity" data-testid="xi-continuity-unavailable" role="status">
        <StatusChip copy={xpCopy} state="UNKNOWN_INTERIM" /> {copy.continuityUnavailable}
      </p>
    );
  if (!continuity.trialHire)
    return (
      <p className="xi-continuity" role="status">
        {copy.continuityNone}
      </p>
    );

  const facts = carriedOf(continuity, 'FACT').map(readFact);
  const previews = carriedOf(continuity, 'PREVIEW').length;
  const lessons = carriedOf(continuity, 'LESSON').length;
  const provenance = { STATED: copy.factYouTold, INFERRED: copy.factWorkedOut, OTHER: copy.factFromTrial };
  return (
    <section aria-labelledby="xi-continuity-title" className="xi-continuity" role="region">
      <h3 id="xi-continuity-title">{copy.continuityTitle}</h3>
      {continuity.link?.linkedAt ? (
        <p>{fillCopy(copy.continuityLinkedOn, { date: formatDay(continuity.link.linkedAt, locale) })}</p>
      ) : null}
      <h4>{copy.continuityFacts}</h4>
      {facts.length ? (
        <>
          <ul>
            {facts.map((fact, index) => (
              <li key={`${fact.name}-${index}`}>
                {fact.name} · {provenance[fact.provenance]}
              </li>
            ))}
          </ul>
          <p>{copy.continuityNotAskedAgain}</p>
        </>
      ) : (
        <p>{copy.continuityFactsNone}</p>
      )}
      {previews ? (
        <p>
          {copy.continuityPreviews}: {fillCopy(copy.continuityCount, { n: previews })}
        </p>
      ) : null}
      {lessons ? (
        <p>
          {copy.continuityLessons}: {fillCopy(copy.continuityCount, { n: lessons })}
        </p>
      ) : null}
      {(pieces ?? continuity.pieces.map((piece): PieceRead => ({ piece, availability: 'UNKNOWN_INTERIM', declaration: null, newer: false }))).map(
        (read) => (
          <section
            aria-label={fillCopy(copy.pieceReferenced, { kind: kindWord(copy, read.piece.kind) })}
            className="xi-piece"
            data-availability={read.availability}
            key={read.piece.outputId}
          >
            <h4>{fillCopy(copy.pieceReferenced, { kind: kindWord(copy, read.piece.kind) })}</h4>
            {read.availability === 'AVAILABLE' && read.declaration ? (
              <>
                {read.newer ? <p>{copy.pieceNewer}</p> : null}
                <ExperienceDeclarationRenderer copy={xpCopy} declarations={[read.declaration]} renderNative={renderNative} />
              </>
            ) : (
              <p role="status">
                <StatusChip copy={xpCopy} state={read.availability} /> {copy.pieceUnavailable}{' '}
                {onRefresh ? <button onClick={onRefresh} type="button">{copy.pieceRefresh}</button> : null}{' '}
                {copy.pieceRefreshAsk}
              </p>
            )}
          </section>
        )
      )}
      <p>{copy.continuityOnlyCarried}</p>
    </section>
  );
}
