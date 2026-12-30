'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S04 (M02-A05-01..04, R01-01..04, AR-02-01, AR-02-02, P02-A02-01..04, P02-A03-01..04, J03-03, J04-03, ADD-39, ADD-40); §5A
// Constitutional basis: C-001, C-023, C-026, C-059, C-063

import type { ReactNode } from 'react';
import { ExperienceDeclarationRenderer } from '@/components/experience/ExperienceDeclarationRenderer';
import { StatusChip } from '@/components/experience/StatusChip';
import type { ExperienceCopy } from '@/lib/experience/copy';
import type { InductionCopy } from '@/lib/experience/induction/copy';
import { pointedLineage, readFact, type PieceRead } from '@/lib/experience/induction/continuity';
import { carriedOf, type ContinuityPieceKind, type TrialHireContinuity } from '@/lib/native-conversation/continuity';
import { fillCopy } from '@/lib/native-conversation/copy';
import { formatDay } from '@/lib/native-conversation/trial';
import type { StoryData } from '@/lib/native-conversation/trial-outputs';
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
  timeline,
  onRefresh,
  renderNative,
  pointed,
}: {
  copy: InductionCopy;
  xpCopy: ExperienceCopy;
  locale: string;
  // Null while the read is under way.
  continuity: TrialHireContinuity | null;
  // Null until the trial's own outputs have been read.
  pieces: PieceRead[] | null;
  // The trial's own story, read from the trial relationship: undefined while reading, null when it could not be read.
  timeline?: StoryData | null;
  onRefresh?: () => void;
  renderNative?: (declaration: OutputDeclaration) => ReactNode;
  // The subject the customer is pointing at now; kept only when it belongs to a carried piece (M02-A05-04).
  pointed?: { outputId: string; label: string } | null;
}) {
  if (!continuity)
    return (
      <output aria-live="polite" className="xi-continuity">
        {copy.pieceChecking}
      </output>
    );
  if (!continuity.available)
    return (
      <output className="xi-continuity" data-testid="xi-continuity-unavailable">
        <StatusChip copy={xpCopy} state="UNKNOWN_INTERIM" /> {copy.continuityUnavailable}
      </output>
    );
  if (!continuity.trialHire) return <output className="xi-continuity">{copy.continuityNone}</output>;

  const facts = carriedOf(continuity, 'FACT').map(readFact);
  const previews = carriedOf(continuity, 'PREVIEW').length;
  const lessons = carriedOf(continuity, 'LESSON').length;
  const reads =
    pieces ??
    continuity.pieces.map(
      (piece): PieceRead => ({ piece, availability: 'UNKNOWN_INTERIM', declaration: null, newer: false })
    );
  const lineage = pointedLineage(pointed ?? null, reads);
  const provenance = { STATED: copy.factYouTold, INFERRED: copy.factWorkedOut, OTHER: copy.factFromTrial };
  return (
    <section aria-labelledby="xi-continuity-title" className="xi-continuity">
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
      {lineage ? (
        <p data-lineage={lineage.state}>
          {fillCopy(
            { AVAILABLE: copy.pointedAvailable, NEWER: copy.pointedNewer, UNAVAILABLE: copy.pointedUnavailable }[
              lineage.state
            ],
            { label: lineage.label, kind: kindWord(copy, lineage.kind) }
          )}
        </p>
      ) : null}
      {reads.map((read) => (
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
              <ExperienceDeclarationRenderer
                copy={xpCopy}
                declarations={[read.declaration]}
                renderNative={renderNative}
              />
            </>
          ) : (
            <output>
              <StatusChip copy={xpCopy} state={read.availability} /> {copy.pieceUnavailable}{' '}
              {onRefresh ? (
                <button onClick={onRefresh} type="button">
                  {copy.pieceRefresh}
                </button>
              ) : null}{' '}
              {copy.pieceRefreshAsk}
            </output>
          )}
        </section>
      ))}
      <section
        aria-label={copy.timelineTitle}
        className="xi-timeline"
        data-availability={timeline ? 'AVAILABLE' : 'UNKNOWN_INTERIM'}
      >
        <h4>{copy.timelineTitle}</h4>
        {timeline === undefined ? (
          <output aria-live="polite">{copy.pieceChecking}</output>
        ) : timeline ? (
          <ul>
            {timeline.lines.map((line, index) => (
              <li key={`${index}-${line.text}`}>{line.text}</li>
            ))}
          </ul>
        ) : (
          <output>
            <StatusChip copy={xpCopy} state="UNKNOWN_INTERIM" /> {copy.timelineUnavailable}
          </output>
        )}
      </section>
      <p>{copy.continuityOnlyCarried}</p>
    </section>
  );
}
