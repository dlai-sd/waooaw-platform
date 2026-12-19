// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R063, WC220-R064)
// Constitutional basis: C-001, C-049, C-059, C-101

import type { CardInsights, CardStage, CardTrial } from '@/components/native-conversation/AgentTrialCard';
import { type OutputDeclaration, readPuzzle } from '@/lib/puzzle/declaration';
import { type NativeCopy, fillCopy } from './copy';
import { findCarrying, readProfile } from './panels';
import { type SourceStatus, sourceLine } from './sources';
import type { TrialStatus } from './trial';

// The line in the strip under the sphere: the source being read now, when the server says one is; otherwise nothing, and the card
// keeps its own line.
export function cardLiveLineOf(
  sources: readonly SourceStatus[] | undefined,
  copy: NativeCopy,
  locale: string
): string | undefined {
  const reading = sources?.find((source) => source.state === 'READING');
  return reading ? sourceLine(copy, reading, locale) : undefined;
}

// The card has four places for the stages of the agent's work, as the frozen wireframe draws them.
const STAGE_PLACES = 4;
const DAY_MS = 86_400_000;

// What the Business Platform said about the trial, put on the card. The days left and the end date are billing's; the length of
// the trial is the span between the two dates billing gave, and the day we are on is that length less the days left (R031).
export function cardTrialOf(status: TrialStatus | null): CardTrial | undefined {
  if (!status || status.status !== 'ACTIVE' || !status.billingReadable || status.daysLeft === null) return undefined;
  const started = Date.parse(status.startedAt);
  const ends = Date.parse(status.endsAt);
  const span = Number.isFinite(started) && Number.isFinite(ends) ? Math.round((ends - started) / DAY_MS) : 0;
  const trial: CardTrial = { daysLeft: status.daysLeft, endsOn: status.endsOn || undefined };
  if (span > 0) {
    trial.days = span;
    trial.day = Math.min(span, Math.max(1, span - status.daysLeft + 1));
    trial.startedOn = status.startedAt;
  }
  return trial;
}

// The stages come from the agent's own declarations and nothing is made up: the profile's dimensions when it has been drawn,
// else the puzzle's categories, each saying honestly how far it is.
export function cardStagesOf(outputs: readonly OutputDeclaration[], copy: NativeCopy): CardStage[] {
  const profile = readProfile(findCarrying(outputs, 'dimensions', 'PROFILE'));
  if (profile?.dimensions.length) {
    return profile.dimensions.slice(0, STAGE_PLACES).map((dimension) => ({
      name: dimension.name,
      detail: dimension.tool || undefined,
      ...(dimension.rated
        ? {
            metric: {
              value: dimension.word,
              note: dimension.outside > 0 ? fillCopy(copy.profileOutside, { n: dimension.outside }) : undefined,
            },
          }
        : { status: copy.hintNotStarted }),
    }));
  }
  const puzzle = readPuzzleOf(outputs);
  if (!puzzle) return [];
  return puzzle.categories.slice(0, STAGE_PLACES).map((category) => {
    const pieces = puzzle.pieces.filter((piece) => piece.categoryId === category.categoryId);
    const done = pieces.filter((piece) => piece.state === 'CONFIRMED').length;
    return {
      name: category.label,
      status: done > 0 ? fillCopy(copy.progressLabel, { done, total: pieces.length }) : copy.hintNotStarted,
    };
  });
}

function readPuzzleOf(outputs: readonly OutputDeclaration[]) {
  const declaration = outputs.find((output) => output.componentKind === 'PUZZLE');
  return declaration ? readPuzzle(declaration) : null;
}

// What I noticed, the one thing to check together and how well I know the business, all read from the puzzle the agent declared.
export function cardInsightsOf(outputs: readonly OutputDeclaration[]): CardInsights {
  const puzzle = readPuzzleOf(outputs);
  if (!puzzle) return {};
  const line = (piece: { label: string; value: string }) =>
    piece.value ? `${piece.label}: ${piece.value}` : piece.label;
  const found = puzzle.recent.found
    .map((id) => puzzle.pieces.find((piece) => piece.pieceId === id))
    .find((piece) => piece?.value);
  const seen = found ?? puzzle.pieces.find((piece) => piece.state === 'SEEN' && piece.value);
  const toCheck = puzzle.pieces.find((piece) => piece.state === 'CHECK' || piece.state === 'ASKING');
  const { neededDone, neededOf } = puzzle.progress;
  return {
    noticed: seen ? { text: line(seen), source: seen.sourceLine || seen.basis || undefined } : undefined,
    question: toCheck ? { text: line(toCheck), why: toCheck.basis || undefined } : undefined,
    knowing: neededOf > 0 ? { done: neededDone, of: neededOf } : undefined,
  };
}
