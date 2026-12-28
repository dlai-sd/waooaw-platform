'use client';

// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (the owner sees every correction of a figure they were shown, with its reason)
// Constitutional basis: C-023, C-042, C-059, C-063

import { useEffect, useState } from 'react';
import type { CorrectionsMessages } from '@/lib/corrections-i18n';

export type CorrectionItem = {
  metric: string;
  unit: string;
  was: number;
  now: number;
  reason: string;
  told: boolean;
};

type Props = { copy: CorrectionsMessages; relationshipId: string };

export function CorrectionsPanel({ copy, relationshipId }: Props) {
  const [items, setItems] = useState<CorrectionItem[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    (async () => {
      try {
        const response = await fetch(`/api/relationships/${encodeURIComponent(relationshipId)}/learning-corrections`, {
          cache: 'no-store',
        });
        if (!response.ok) throw new Error('unavailable');
        const body = (await response.json()) as { items?: CorrectionItem[] };
        if (live) setItems(body.items ?? []);
      } catch {
        if (live) setFailed(true);
      }
    })();
    return () => {
      live = false;
    };
  }, [relationshipId]);

  return (
    <section aria-labelledby="corrections-title">
      <h1 id="corrections-title">{copy.title}</h1>
      <p>{copy.intro}</p>
      {failed ? (
        <p role="alert">{copy.unavailable}</p>
      ) : items === null ? (
        <p>{copy.loading}</p>
      ) : items.length === 0 ? (
        <p>{copy.empty}</p>
      ) : (
        <ul>
          {items.map((item, index) => (
            <li key={`${item.metric}-${index}`}>
              <h2>{item.metric.replace(/_/g, ' ')}</h2>
              <dl>
                <dt>{copy.was}</dt>
                <dd>
                  {item.was} {item.unit}
                </dd>
                <dt>{copy.now}</dt>
                <dd>
                  {item.now} {item.unit}
                </dd>
                <dt>{copy.reason}</dt>
                <dd>{item.reason}</dd>
              </dl>
              <p>{item.told ? copy.told : copy.notTold}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
