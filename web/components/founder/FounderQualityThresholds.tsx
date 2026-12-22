'use client';

// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.4
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R019, WC225-R020, WC225-R022, WC225-R024
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

import { StepUpCommand } from '@/components/admin/StepUpCommand';
import { EditSurface } from '@/components/system/EditSurface';
import {
  type ThresholdChange,
  type ThresholdList,
  type ThresholdProblem,
  type ThresholdRow,
  type ThresholdSnapshotReceipt,
  allLanguages,
  allowedValue,
  asThresholdChange,
  isLooser,
  languageNames,
  parseSnapshotReceipt,
  parseThresholdList,
  problemFrom,
  rangeText,
  typeLabel,
} from '@/lib/founder-quality-thresholds';
import { newRequestId } from '@/lib/founder-switches';
import { stepUpResumingText, useResumeAfterStepUp } from '@/lib/step-up-resume';
import { type FormEvent, useCallback, useEffect, useState } from 'react';

type Remote = { status: 'loading' } | { status: 'loaded'; data: ThresholdList } | { status: 'failed' };
type Draft = { typeId: string; row: ThresholdRow; requestId: string };

const base = '/api/platform/quality-thresholds';
const pendingKey = 'quality-thresholds.change';

async function call(method: 'GET' | 'PUT' | 'DELETE' | 'POST', path: string, body?: unknown) {
  try {
    const response = await fetch(`${base}${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: 'no-store',
    });
    return { ok: response.ok, status: response.status, data: await response.json().catch(() => ({})) };
  } catch {
    return { ok: false, status: 0, data: {} };
  }
}

function pathOf(change: Pick<ThresholdChange, 'typeId' | 'key' | 'language'>, suffix = ''): string {
  const query = change.language === allLanguages ? '' : `?language=${change.language}`;
  return `/${encodeURIComponent(change.typeId)}/${change.key}${suffix}${query}`;
}

function send(change: ThresholdChange) {
  if (change.method === 'EXPORT') return call('POST', '/snapshots', {});
  if (change.method === 'PUT')
    return call('PUT', pathOf(change), {
      value: change.value,
      reason: change.reason,
      requestId: change.requestId,
      acknowledgeLoosening: change.acknowledgeLoosening,
    });
  const body = { reason: change.reason, requestId: change.requestId };
  return change.method === 'DELETE'
    ? call('DELETE', pathOf(change), body)
    : call('POST', pathOf(change, '/accept'), body);
}

function describe(row: ThresholdRow): string {
  return row.language === allLanguages ? row.label : `${row.label} (${languageNames[row.language] ?? row.language})`;
}

function lastChangeText(row: ThresholdRow): string {
  const last = row.lastChange;
  if (!last) return 'Not changed yet';
  return `${last.changedBy} on ${last.changedAt}: ${last.reason}`;
}

export function FounderQualityThresholds() {
  const [state, setState] = useState<Remote>({ status: 'loading' });
  const [typeId, setTypeId] = useState('*');
  const [message, setMessage] = useState<string | null>(null);
  const [problem, setProblem] = useState<ThresholdProblem | null>(null);
  const [stepUp, setStepUp] = useState<ThresholdChange | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [value, setValue] = useState('');
  const [reason, setReason] = useState('');
  const [acknowledged, setAcknowledged] = useState(false);
  const [exported, setExported] = useState<ThresholdSnapshotReceipt | null>(null);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async (): Promise<ThresholdList | null> => {
    const result = await call('GET', '');
    const list = result.ok ? parseThresholdList(result.data) : null;
    setState(list ? { status: 'loaded', data: list } : { status: 'failed' });
    return list;
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  function closeDraft() {
    setDraft(null);
    setValue('');
    setReason('');
    setAcknowledged(false);
  }

  const submit = useCallback(
    async (change: ThresholdChange) => {
      setMessage(null);
      setProblem(null);
      setStepUp(null);
      const result = await send(change);
      if (change.method === 'EXPORT') {
        const receipt = result.ok ? parseSnapshotReceipt(result.data) : null;
        if (receipt) {
          setExported(receipt);
          return;
        }
      } else if (result.ok) {
        setDraft(null);
        setValue('');
        setReason('');
        setAcknowledged(false);
        await load();
        setMessage(`${change.title}: saved. The change is recorded.`);
        return;
      }
      const found = problemFrom(result.status, result.data);
      setProblem(found);
      if (found.kind === 'step_up') {
        setDraft(null);
        setStepUp(change);
      }
    },
    [load]
  );

  const resuming = useResumeAfterStepUp<unknown>(pendingKey, async (payload) => {
    const change = asThresholdChange(payload);
    if (change) await submit(change);
  });

  function openDraft(row: ThresholdRow) {
    setMessage(null);
    setProblem(null);
    setStepUp(null);
    setReason('');
    setAcknowledged(false);
    setValue(String(row.value));
    setDraft({ typeId, row, requestId: newRequestId() });
  }

  const candidate = Number(value);
  const valueOk = draft !== null && value.trim() !== '' && allowedValue(draft.row, candidate);
  const loosening = draft !== null && valueOk && isLooser(draft.row, candidate);

  async function confirm(event: FormEvent) {
    event.preventDefault();
    const trimmed = reason.trim();
    if (!draft || !trimmed || !valueOk) return;
    await submit({
      method: 'PUT',
      typeId: draft.typeId,
      key: draft.row.key,
      language: draft.row.language,
      title: describe(draft.row),
      value: candidate,
      reason: trimmed,
      requestId: draft.requestId,
      acknowledgeLoosening: loosening && acknowledged,
    });
  }

  async function keep(row: ThresholdRow) {
    await submit({
      method: 'ACCEPT',
      typeId,
      key: row.key,
      language: row.language,
      title: describe(row),
      value: null,
      reason: 'The Founder keeps this value after seeing the measured baseline.',
      requestId: newRequestId(),
      acknowledgeLoosening: false,
    });
  }

  async function exportSnapshot() {
    setCopied(false);
    await submit({
      method: 'EXPORT',
      typeId: '*',
      key: 'snapshot',
      language: allLanguages,
      title: 'Export for qualification',
      value: null,
      reason: 'Export for qualification',
      requestId: newRequestId(),
      acknowledgeLoosening: false,
    });
  }

  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  const data = state.status === 'loaded' ? state.data : null;
  const current = data?.types.find((entry) => entry.id === typeId) ?? data?.types[0] ?? null;

  return (
    <section aria-labelledby="founder-thresholds-title" className="workbench-stack">
      <h2 id="founder-thresholds-title">How good each professional must be</h2>
      {resuming || message ? (
        <output aria-live="polite" className="workbench-message">
          {resuming ? stepUpResumingText : message}
        </output>
      ) : null}
      {problem && !draft ? (
        <p className="workbench-message workbench-message-error" role="alert">
          {problem.message}
        </p>
      ) : null}
      {stepUp ? <StepUpCommand payload={stepUp} pendingKey={pendingKey} /> : null}
      {state.status === 'loading' ? <output aria-busy="true">Loading…</output> : null}
      {state.status === 'failed' ? (
        <div className="workbench-actions">
          <p className="workbench-message" role="alert">
            The thresholds could not be loaded.
          </p>
          <button
            className="secondary-link"
            onClick={() => {
              setState({ status: 'loading' });
              void load();
            }}
            type="button"
          >
            Retry
          </button>
        </div>
      ) : null}

      {data && current ? (
        <>
          <p className="workbench-hint">
            Values marked provisional come from our own measurements and are recalibrated from the first baseline.
            Change any of them, or keep the one you agree with. Version of this value set:{' '}
            <strong>{data.setVersion}</strong>.
          </p>
          <label>
            Professional
            <select
              aria-label="Professional"
              className="select-control"
              onChange={(event) => setTypeId(event.target.value)}
              value={current.id}
            >
              {data.types.map((entry) => (
                <option key={entry.id} value={entry.id}>
                  {typeLabel(entry.id)}
                </option>
              ))}
            </select>
          </label>
          <table aria-label="Quality thresholds" className="founder-table">
            <thead>
              <tr>
                <th scope="col">What is measured</th>
                <th scope="col">Value</th>
                <th scope="col">Allowed</th>
                <th scope="col">Last change</th>
                <th scope="col">
                  <span className="visually-hidden">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {current.rows.map((row) => (
                <tr data-key={row.key} data-language={row.language} key={`${row.key}-${row.language}`}>
                  <th scope="row">
                    {describe(row)}
                    <span className="workbench-hint"> {row.basis}</span>
                  </th>
                  <td>
                    <strong>{row.value}</strong> {row.unit}{' '}
                    {row.provisional ? (
                      <span className="status-label providers-chip" data-tone="muted">
                        Provisional
                      </span>
                    ) : null}
                    {row.accepted ? (
                      <span className="status-label providers-chip" data-tone="ok">
                        Kept
                      </span>
                    ) : null}
                  </td>
                  <td>{rangeText(row)}</td>
                  <td>{lastChangeText(row)}</td>
                  <td>
                    <button className="secondary-link" onClick={() => openDraft(row)} type="button">
                      Change {describe(row)}
                    </button>{' '}
                    {row.provisional ? (
                      <button className="secondary-link" onClick={() => void keep(row)} type="button">
                        Keep this value for {describe(row)}
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <h3>Locked values</h3>
          <ul aria-label="Locked values" className="workbench-plain-list">
            {data.floors.map((floor) => (
              <li key={floor.key}>
                <strong>{floor.label}:</strong> {floor.value}.{' '}
                <span className="workbench-hint">{floor.lockedReason}</span>
              </li>
            ))}
          </ul>

          <h3>Export for qualification</h3>
          <p className="workbench-hint">
            A qualification run uses an exported copy of these values. The export is recorded, and its fingerprint is
            written into the pull request so the values it was judged under can be checked.
          </p>
          <div className="workbench-actions">
            <button className="primary-command" onClick={() => void exportSnapshot()} type="button">
              Export for qualification
            </button>
          </div>
          {exported ? (
            <div aria-label="Exported snapshot" className="workbench-stack">
              <p>
                Fingerprint: <code>{exported.digest}</code>
              </p>
              <p>
                Chain head: <code>{exported.chainHead}</code> (value set version {exported.setVersion})
              </p>
              <button className="secondary-link" onClick={() => void copy(exported.digest)} type="button">
                Copy the fingerprint
              </button>
              {copied ? <output aria-live="polite">Copied.</output> : null}
            </div>
          ) : null}
        </>
      ) : null}

      {draft ? (
        <EditSurface onClose={closeDraft} title={`Change ${describe(draft.row)}`}>
          <form className="workbench-stack" onSubmit={(event) => void confirm(event)}>
            <p className="workbench-hint">
              Now {draft.row.value} {draft.row.unit}. Allowed: {rangeText(draft.row)}, in steps of {draft.row.step}.
              This change needs a multi-factor sign-in.
            </p>
            <label htmlFor="founder-threshold-value">New value</label>
            <input
              id="founder-threshold-value"
              inputMode="decimal"
              onChange={(event) => setValue(event.target.value)}
              required
              value={value}
            />
            {value.trim() !== '' && !valueOk ? (
              <p className="workbench-message workbench-message-error" role="alert">
                That value is outside the allowed range or step.
              </p>
            ) : null}
            {loosening ? (
              <label className="portal-check">
                <input
                  checked={acknowledged}
                  onChange={(event) => setAcknowledged(event.target.checked)}
                  type="checkbox"
                />{' '}
                This asks for less than before. I mean to loosen it.
              </label>
            ) : null}
            <label htmlFor="founder-threshold-reason">Why are you making this change?</label>
            <textarea
              id="founder-threshold-reason"
              onChange={(event) => setReason(event.target.value)}
              required
              rows={3}
              value={reason}
            />
            {problem ? (
              <p className="workbench-message workbench-message-error" role="alert">
                {problem.message}
              </p>
            ) : null}
            <div className="workbench-actions">
              <button
                className="primary-command"
                disabled={!reason.trim() || !valueOk || (loosening && !acknowledged)}
                type="submit"
              >
                Save the change
              </button>
              <button className="secondary-link" onClick={closeDraft} type="button">
                Cancel
              </button>
            </div>
          </form>
        </EditSurface>
      ) : null}
    </section>
  );
}
