'use client';

// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R006, WC201-R009
// Implements: architecture/reference/ux/customer-portal-layout-amendment.md L4
// Constitutional basis: C-023 (Evidence First), C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059

import { useEffect, useState } from 'react';
import { getMessages, type Messages } from '@/lib/i18n';
import { resolveLocale } from '@/lib/preferences';

/** done: the person has confirmed it. waiting: given, but not yet confirmed by the person. todo: not given. */
export type CompletenessState = 'done' | 'waiting' | 'todo';
export type CompletenessItem = { required: boolean; state: CompletenessState };

export interface CompletenessCounts {
  done: number;
  waiting: number;
  todo: number;
  total: number;
  requiredDone: number;
  requiredTotal: number;
  optionalDone: number;
  optionalTotal: number;
}

export type CompletenessMessages = Pick<
  Messages,
  | 'completenessHeadline'
  | 'completenessLabel'
  | 'completenessOptional'
  | 'completenessRequired'
  | 'completenessRequiredDone'
  | 'completenessWaiting'
>;

// Only an item the person has confirmed counts as done. A draft or an unconfirmed line is waiting, never done.
export function countCompleteness(items: readonly CompletenessItem[]): CompletenessCounts {
  const counts: CompletenessCounts = {
    done: 0,
    waiting: 0,
    todo: 0,
    total: items.length,
    requiredDone: 0,
    requiredTotal: 0,
    optionalDone: 0,
    optionalTotal: 0,
  };
  for (const item of items) {
    if (item.required) counts.requiredTotal += 1;
    else counts.optionalTotal += 1;
    if (item.state === 'done') {
      counts.done += 1;
      if (item.required) counts.requiredDone += 1;
      else counts.optionalDone += 1;
    } else if (item.state === 'waiting') counts.waiting += 1;
    else counts.todo += 1;
  }
  return counts;
}

export function fillTemplate(template: string, values: Record<string, number | string>): string {
  return template.replace(/\{(\w+)\}/g, (match, name: string) => (name in values ? String(values[name]) : match));
}

function useLocalMessages(): CompletenessMessages {
  const [messages, setMessages] = useState<CompletenessMessages>(() => getMessages('en'));
  useEffect(() => {
    setMessages(getMessages(resolveLocale(document.documentElement.lang)));
  }, []);
  return messages;
}

// The ring, the count line and the band. Done uses the accent, a draft waiting for the person uses pending orange, and
// to do is neutral. Never evidence green and never red. Words and numbers always appear, so colour is never alone.
export function CompletenessSummary({
  counts,
  messages,
  size = 64,
}: {
  counts: CompletenessCounts;
  messages?: CompletenessMessages;
  size?: number;
}) {
  const local = useLocalMessages();
  const text = messages ?? local;
  if (counts.total === 0) return null;
  const percent = Math.round((counts.done / counts.total) * 100);
  const left = counts.total - counts.done;
  const requiredComplete = counts.requiredTotal > 0 && counts.requiredDone === counts.requiredTotal;
  const speak = (template: string, values: Record<string, number | string>) => fillTemplate(template, values);
  return (
    <section aria-label={text.completenessLabel} className="completeness">
      <div
        aria-label={`${counts.done}/${counts.total}`}
        className="completeness-ring"
        role="img"
        style={{ height: size, width: size }}
      >
        <svg aria-hidden="true" viewBox="0 0 36 36">
          <circle className="track" cx="18" cy="18" pathLength="100" r="15" />
          <circle
            className="bar"
            cx="18"
            cy="18"
            pathLength="100"
            r="15"
            strokeDasharray="100"
            strokeDashoffset={100 - percent}
          />
        </svg>
        <span className="center">
          {counts.done}/{counts.total}
        </span>
      </div>
      <div className="completeness-text">
        <p className="completeness-headline">
          {speak(text.completenessHeadline, { done: counts.done, total: counts.total, left })}
        </p>
        <p className="completeness-split">
          <strong>
            {speak(text.completenessRequired, { done: counts.requiredDone, total: counts.requiredTotal })}
          </strong>
          {' · '}
          {speak(text.completenessOptional, { done: counts.optionalDone, total: counts.optionalTotal })}
          {counts.waiting > 0 ? ` · ${speak(text.completenessWaiting, { count: counts.waiting })}` : ''}
        </p>
        <div aria-hidden="true" className="completeness-band">
          {counts.done > 0 ? <i data-kind="done" style={{ flexGrow: counts.done }} /> : null}
          {counts.waiting > 0 ? <i data-kind="waiting" style={{ flexGrow: counts.waiting }} /> : null}
          {counts.todo > 0 ? <i data-kind="todo" style={{ flexGrow: counts.todo }} /> : null}
        </div>
        {requiredComplete ? <p className="completeness-note">{text.completenessRequiredDone}</p> : null}
      </div>
    </section>
  );
}
