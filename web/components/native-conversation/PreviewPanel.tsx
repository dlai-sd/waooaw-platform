'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7; ai-native-trial-goal-calculator-and-composer-build-pack.md §6.10 (WC220-R030)
// Constitutional basis: C-001, C-059, C-101

import { CalendarDays, FileText } from 'lucide-react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import type { PreviewData } from '@/lib/native-conversation/trial-outputs';

type Props = {
  copy: NativeCopy;
  locale: string;
  data: PreviewData;
  pointedId: string | null;
  // The point target of a draft is its itemId (pv_1, pv_2, pv_3).
  onPoint: (itemId: string, label: string) => void;
};

function dayName(value: string, locale: string): string {
  const date = new Date(`${value.slice(0, 10)}T00:00:00Z`);
  if (!value || Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(locale, { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(
    date
  );
}

const checkWord = (copy: NativeCopy, value: string) =>
  /^(ok|pass|passed|fits|true)$/i.test(value) ? copy.checkOk : copy.checkLook;

// The first-week calendar and the drafts, as a preview. It is labelled as one, can be read and pointed at, and has no button that
// publishes, sends or approves: that is a turn in the conversation (R013, R030). A draft that failed its checks is never in it.
export function PreviewPanel({ copy, locale, data, pointedId, onPoint }: Props) {
  const draftById = new Map(data.drafts.map((draft) => [draft.itemId, draft]));
  return (
    <section aria-labelledby="nt-prev-h" className="nt-card-panel nt-prev">
      <h2 id="nt-prev-h">{data.title || copy.previewTitle}</h2>
      <p className="nt-hint">{data.labelText || copy.previewLead}</p>
      {data.week.length ? (
        <ol aria-label={copy.scheduleLabel} className="nt-week">
          {data.week.map((entry) => {
            const draft = draftById.get(entry.itemId);
            const label = fillCopy(copy.pointItem, { item: draft?.title || entry.themeText || entry.channelLabel });
            return (
              <li key={entry.key}>
                <b>
                  <CalendarDays aria-hidden="true" size={16} />
                  {entry.date ? dayName(entry.date, locale) : fillCopy(copy.previewDay, { n: entry.day })}
                </b>
                <span className="nt-wkc">{entry.channelLabel}</span>
                {draft ? (
                  <button
                    aria-label={`${label}. ${copy.previewBadge}`}
                    aria-pressed={pointedId === draft.itemId}
                    className="nt-wk"
                    onClick={() => onPoint(draft.itemId, label)}
                    type="button"
                  >
                    <span>{entry.themeText || draft.title}</span>
                    <em className="nt-badge">{copy.previewBadge}</em>
                  </button>
                ) : (
                  <p className="nt-wk plain">
                    <span>{entry.themeText}</span>
                    <em className="nt-badge">{copy.previewBadge}</em>
                  </p>
                )}
              </li>
            );
          })}
        </ol>
      ) : null}
      {data.drafts.length ? (
        <ul aria-label={copy.previewTitle} className="nt-items">
          {data.drafts.map((draft) => {
            const label = fillCopy(copy.pointItem, { item: draft.title || draft.channelLabel });
            return (
              <li key={draft.itemId}>
                <article className="nt-item">
                  <header>
                    {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
                    <i aria-hidden="true" className="nt-ci">
                      <FileText size={20} />
                    </i>
                    <b>{draft.title || draft.channelLabel}</b>
                    <em className="nt-badge">{copy.previewBadge}</em>
                  </header>
                  <button
                    aria-label={label}
                    aria-pressed={pointedId === draft.itemId}
                    className="nt-cap"
                    onClick={() => onPoint(draft.itemId, label)}
                    type="button"
                  >
                    {draft.text}
                  </button>
                  {draft.channelLabel ? <p className="nt-hint">{draft.channelLabel}</p> : null}
                  {draft.claimsCheck || draft.fitCheck ? (
                    <ul className="nt-checks">
                      {draft.claimsCheck ? (
                        <li>
                          {copy.previewClaims}: <b>{checkWord(copy, draft.claimsCheck)}</b>
                        </li>
                      ) : null}
                      {draft.fitCheck ? (
                        <li>
                          {copy.previewFit}: <b>{checkWord(copy, draft.fitCheck)}</b>
                        </li>
                      ) : null}
                    </ul>
                  ) : null}
                  {draft.learnedFromUs.length ? <p className="nt-hint">{draft.learnedFromUs.join(' · ')}</p> : null}
                </article>
              </li>
            );
          })}
        </ul>
      ) : null}
      {data.learned.length ? (
        <div className="nt-occ">
          <h3>{copy.learnedTitle}</h3>
          <ul>
            {data.learned.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
