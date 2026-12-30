'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S12 (M05-A09, A10, P04-A03, R08-01..R08-04)
// Constitutional basis: C-023, C-042, C-059, C-063

import { useCallback, useEffect, useState } from 'react';
import { RIGHTS } from '@/lib/experience/rights';
import { learningCopy } from '@/lib/experience/learning/copy';
import {
  ledgerRouteState,
  lessonsFromExport,
  type LedgerRouteState,
  type LessonView,
} from '@/lib/experience/learning/model';

type Correction = { metric: string; unit: string; was: number; now: number; reason: string; told: boolean };

const dataRequestHref = RIGHTS.find((right) => right.id === 'DATA_REQUESTS')?.href('') ?? '/settings';

async function readCode(response: Response): Promise<string | undefined> {
  try {
    return ((await response.json()) as { code?: string }).code;
  } catch {
    return undefined;
  }
}

// Mount in the RelationshipShell outcome slot. Export and selective erasure call the existing flagged owner route through
// the same-origin proxy, so what happens is exactly what that route does. There is no consent-withdraw control and no
// whole-relationship deletion: the copy says erasure covers one lesson's text only.
export function LearningLedgerPanel({ relationshipId }: { relationshipId: string }) {
  const copy = learningCopy;
  const base = `/api/relationships/${encodeURIComponent(relationshipId)}`;
  const [state, setState] = useState<LedgerRouteState | null>(null);
  const [lessons, setLessons] = useState<LessonView[]>([]);
  const [corrections, setCorrections] = useState<Correction[] | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const response = await fetch(`${base}/learning-ledger/export`, { cache: 'no-store' });
      const next = ledgerRouteState(response.status, response.ok ? undefined : await readCode(response));
      setState(next);
      if (next.kind === 'READY') setLessons(lessonsFromExport(await response.json()));
    } catch {
      setState({ kind: 'FAILED' });
    }
  }, [base]);

  useEffect(() => {
    void load();
    let live = true;
    fetch(`${base}/learning-corrections`, { cache: 'no-store' })
      .then(async (response) =>
        response.ok ? (((await response.json()) as { items?: Correction[] }).items ?? []) : null
      )
      .then((items) => live && setCorrections(items))
      .catch(() => live && setCorrections(null));
    return () => {
      live = false;
    };
  }, [base, load]);

  const erase = async (lessonId: string) => {
    if (!window.confirm(copy.eraseConfirm)) return;
    try {
      const response = await fetch(`${base}/learning-ledger/lessons/${encodeURIComponent(lessonId)}/erasure`, {
        method: 'POST',
      });
      const result = ledgerRouteState(response.status, response.ok ? undefined : await readCode(response));
      setMessage(
        result.kind === 'READY'
          ? copy.erasedDone
          : result.kind === 'LESSON_NOT_FOUND'
            ? copy.lessonNotFound
            : result.kind === 'LESSON_NOT_ERASABLE'
              ? copy.lessonNotErasable
              : result.kind === 'NOT_AVAILABLE_HERE'
                ? copy.notAvailableHere
                : copy.failed
      );
      if (result.kind === 'READY') await load();
    } catch {
      setMessage(copy.failed);
    }
  };

  const stageText = (lesson: LessonView) =>
    lesson.stage === 'ERASED' ? copy.erased : lesson.stage === 'APPLIED' ? copy.applied : copy.recordedOnly;

  return (
    <section aria-labelledby="xp-learning-title">
      <h3 id="xp-learning-title">{copy.learningRegion}</h3>
      <p>{copy.noWholeDeletion}</p>
      {state === null ? (
        <p>{copy.loading}</p>
      ) : state.kind === 'NOT_AVAILABLE_HERE' ? (
        <div className="xp-unavailable">
          <output>{copy.notAvailableHere}</output>
          <p>
            {copy.notAvailableHereHelp} <a href={dataRequestHref}>{copy.dataRequestLink}</a>
          </p>
        </div>
      ) : state.kind === 'NOT_ACCESSIBLE' ? (
        <p role="alert">{copy.notAccessible}</p>
      ) : state.kind !== 'READY' ? (
        <p role="alert">{copy.failed}</p>
      ) : (
        <>
          <p>
            <a download href={`${base}/learning-ledger/export`}>
              {copy.exportAction}
            </a>{' '}
            {copy.exportHint}
          </p>
          <ul>
            {lessons.map((lesson) => (
              <li data-stage={lesson.stage} key={lesson.lessonId}>
                {lesson.text ? <p>{lesson.text}</p> : null}
                <p>{stageText(lesson)}</p>
                {lesson.appliedCount > 0 ? (
                  <p>
                    {copy.appliedCount}: {lesson.appliedCount}
                  </p>
                ) : null}
                <p>{copy.measuredImprovement}</p>
                {lesson.stage !== 'ERASED' ? (
                  <button onClick={() => void erase(lesson.lessonId)} type="button">
                    {copy.eraseAction}
                  </button>
                ) : null}
              </li>
            ))}
          </ul>
          {message ? <output>{message}</output> : null}
        </>
      )}
      {corrections && corrections.length > 0 ? (
        <section aria-label={copy.corrections}>
          <h4>{copy.corrections}</h4>
          <ul>
            {corrections.map((item, index) => (
              <li key={`${item.metric}:${index}`}>
                {item.metric} ({item.unit}): {item.was} → {item.now}. {item.reason}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </section>
  );
}
