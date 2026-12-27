'use client';

// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6: list, correct and forget what the owner said)
// Constitutional basis: C-023, C-042, C-059, C-063

import { useCallback, useEffect, useState } from 'react';
import type { OwnerMemoryMessages } from '@/lib/owner-memory-i18n';

export type OwnerMemoryItem = {
  key: string;
  classification: string;
  text: string;
  source: string;
  recordedAt: string;
  state: 'ACTIVE' | 'RETRACTED';
  earlier: { text: string; source: string; recordedAt: string }[];
  restated?: boolean;
};

type Props = { copy: OwnerMemoryMessages; relationshipId: string };

const json = { 'Content-Type': 'application/json' };

export function OwnerMemoryPanel({ copy, relationshipId }: Props) {
  const base = `/api/relationships/${encodeURIComponent(relationshipId)}/owner-memory`;
  const [items, setItems] = useState<OwnerMemoryItem[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [draft, setDraft] = useState('');
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const response = await fetch(base, { cache: 'no-store' });
      if (!response.ok) throw new Error('unavailable');
      setItems(((await response.json()) as { items: OwnerMemoryItem[] }).items);
      setFailed(false);
    } catch {
      setFailed(true);
    }
  }, [base]);

  useEffect(() => {
    void load();
  }, [load]);

  async function send(path: 'corrections' | 'retractions', body: object) {
    setMessage(null);
    const response = await fetch(`${base}/${path}`, { method: 'POST', headers: json, body: JSON.stringify(body) });
    if (response.ok) {
      setEditing(null);
      await load();
      return;
    }
    const code = ((await response.json().catch(() => ({}))) as { code?: string }).code;
    setMessage(
      code === 'owner_memory_text_invalid' || code === 'owner_memory_key_invalid'
        ? copy.refused
        : code === 'owner_memory_retracted'
          ? copy.retractedRefused
          : copy.failed
    );
  }

  return (
    <section aria-labelledby="owner-memory-title">
      <h1 id="owner-memory-title">{copy.title}</h1>
      <p>{copy.intro}</p>
      {message ? <p role="alert">{message}</p> : null}
      {failed ? <p role="alert">{copy.unavailable}</p> : null}
      {items === null && !failed ? <p>{copy.loading}</p> : null}
      {items?.length === 0 ? <p>{copy.empty}</p> : null}
      <ul>
        {items?.map((item) => (
          <li key={item.key}>
            <p>
              <strong>{copy.kinds[item.classification] ?? copy.kinds.STATEMENT}</strong>
            </p>
            <p>{item.text}</p>
            <p>
              {copy.saidOn} {new Date(item.recordedAt).toLocaleDateString()}
              {item.earlier.length > 0 && !item.restated ? ` · ${copy.correctedNote}` : ''}
              {item.restated ? ` · ${copy.restatedNote}` : ''}
            </p>
            {item.state === 'RETRACTED' ? (
              <p>{copy.forgotten}</p>
            ) : editing === item.key ? (
              <form
                onSubmit={(event) => {
                  event.preventDefault();
                  void send('corrections', { key: item.key, text: draft });
                }}
              >
                <label>
                  {copy.correctionLabel}
                  <input maxLength={200} onChange={(event) => setDraft(event.target.value)} value={draft} />
                </label>
                <button type="submit">{copy.save}</button>
                <button onClick={() => setEditing(null)} type="button">
                  {copy.cancel}
                </button>
              </form>
            ) : (
              <>
                <button
                  onClick={() => {
                    setEditing(item.key);
                    setDraft(item.text);
                  }}
                  type="button"
                >
                  {copy.correct}
                </button>
                <button onClick={() => void send('retractions', { key: item.key })} type="button">
                  {copy.forget}
                </button>
              </>
            )}
            {item.earlier.length > 0 ? (
              <details>
                <summary>{copy.earlierHeading}</summary>
                <ul>
                  {item.earlier.map((earlier) => (
                    <li key={earlier.recordedAt}>{earlier.text}</li>
                  ))}
                </ul>
              </details>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  );
}
