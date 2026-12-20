'use client';

// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { StepUpCommand } from '@/components/admin/StepUpCommand';
import { EditSurface } from '@/components/system/EditSurface';
import {
  type FounderSwitch,
  type SwitchChange,
  type SwitchList,
  type SwitchNeed,
  type SwitchProblem,
  appliesLaterText,
  appliesLiveText,
  asSwitchChange,
  groupSwitches,
  groupTitle,
  isOffValue,
  newRequestId,
  openSoftNeeds,
  parseSwitchList,
  problemFrom,
  unmetHardNeeds,
  valueLabel,
} from '@/lib/founder-switches';
import { stepUpResumingText, useResumeAfterStepUp } from '@/lib/step-up-resume';
import { type FormEvent, useCallback, useEffect, useId, useRef, useState } from 'react';

type Remote = { status: 'loading' } | { status: 'loaded'; data: SwitchList } | { status: 'failed' };
type Draft = { item: FounderSwitch; method: 'PUT' | 'DELETE'; value: string; requestId: string };

const SWITCHES_PER_PAGE = 12;

const base = '/api/platform/switches';
const pendingKey = 'switches.change';

async function call(method: 'GET' | 'PUT' | 'DELETE', path: string, body?: unknown) {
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

function needState(need: SwitchNeed): string {
  if (need.met === true) return 'in place';
  return need.met === false ? 'not in place yet' : 'not checked';
}

function Needs({ needs }: { needs: SwitchNeed[] }) {
  if (needs.length === 0) return <p className="workbench-hint">Needs nothing else.</p>;
  return (
    <ul aria-label="What this switch needs" className="workbench-plain-list">
      {needs.map((need) => (
        <li key={`${need.hard ? 'hard' : 'soft'}-${need.text}`}>
          <strong>{need.hard ? 'Must be in place' : 'Good to settle first'}:</strong> {need.text} ({needState(need)})
        </li>
      ))}
    </ul>
  );
}

function draftTitle(draft: Draft): string {
  const { item } = draft;
  if (draft.method === 'DELETE') return `Use the settings value for ${item.title}`;
  if (item.kind === 'bool') return `Turn ${draft.value === 'true' ? 'on' : 'off'} ${item.title}`;
  return `Change ${item.title} to ${valueLabel(draft.value)}`;
}

function ProblemText({ problem }: { problem: SwitchProblem }) {
  return (
    <>
      <p className="workbench-message workbench-message-error" role="alert">
        {problem.message}
      </p>
      {problem.unmet.length > 0 ? <Needs needs={problem.unmet} /> : null}
    </>
  );
}

function SwitchChips({ item }: { item: FounderSwitch }) {
  const on = item.kind === 'bool' ? item.effectiveValue === 'true' : !isOffValue(item.effectiveValue);
  return (
    <span className="providers-chips">
      <span className="status-label providers-chip" data-tone={on ? 'ok' : 'muted'}>
        {valueLabel(item.effectiveValue)}
      </span>
      <span className="status-label providers-chip" data-tone="muted">
        {item.source === 'runtime' ? 'Changed by you' : 'Default'}
      </span>
      {item.locked ? (
        <span className="status-label providers-chip" data-tone="muted">
          Locked
        </span>
      ) : null}
    </span>
  );
}

function SwitchDetail({
  item,
  choice,
  onChoice,
  onTurn,
}: {
  item: FounderSwitch;
  choice: string;
  onChoice: (value: string) => void;
  onTurn: (method: 'PUT' | 'DELETE', value: string) => void;
}) {
  const selectId = useId();
  const blocking = unmetHardNeeds(item);
  const changes = (value: string) => value !== item.effectiveValue;
  const turningOn = (value: string) => !isOffValue(value) && changes(value);
  const blocked = (value: string) => turningOn(value) && blocking.length > 0;
  const next = item.effectiveValue === 'true' ? 'false' : 'true';
  return (
    <div className="workbench-stack" data-switch={item.key}>
      <h3>{item.title}</h3>
      <p className="workbench-hint">
        <code>{item.key}</code>
      </p>
      <p>
        Now: <strong>{valueLabel(item.effectiveValue)}</strong>.{' '}
        <strong>{item.appliesLive ? appliesLiveText : appliesLaterText}</strong>.
      </p>
      <p className="workbench-hint">
        {item.source === 'runtime'
          ? `Set by you${item.changedBy ? ` (${item.changedBy})` : ''}${item.changedAt ? ` on ${item.changedAt}` : ''}. The settings value is ${valueLabel(item.baseValue)}.`
          : 'Comes from the environment settings; it has not been changed here.'}
      </p>
      <Needs needs={item.needs} />
      {item.recommended ? (
        <p className="workbench-hint">
          Recommended: <strong>{valueLabel(item.recommended)}</strong>. This is advice only; it is never applied for
          you.
        </p>
      ) : null}
      {item.locked ? (
        <p className="workbench-hint">
          <strong>Locked.</strong> {item.lockedReason ?? 'This switch cannot be changed here.'}
        </p>
      ) : (
        <div className="workbench-actions">
          {item.kind === 'bool' ? (
            <button
              aria-label={`Turn ${next === 'true' ? 'on' : 'off'} ${item.title}`}
              className="primary-command"
              disabled={blocked(next)}
              onClick={() => onTurn('PUT', next)}
              type="button"
            >
              {next === 'true' ? 'Turn on' : 'Turn off'}
            </button>
          ) : (
            <>
              <label htmlFor={selectId}>{`Choice for ${item.title}`}</label>
              <select id={selectId} onChange={(event) => onChoice(event.target.value)} value={choice}>
                {item.options.map((option) => (
                  <option key={option} value={option}>
                    {valueLabel(option)}
                    {option === item.recommended ? ' (recommended)' : ''}
                  </option>
                ))}
              </select>
              <button
                aria-label={`Change ${item.title}`}
                className="primary-command"
                disabled={!changes(choice) || blocked(choice)}
                onClick={() => onTurn('PUT', choice)}
                type="button"
              >
                Change
              </button>
            </>
          )}
          {item.source === 'runtime' ? (
            <button
              aria-label={`Use the settings value for ${item.title}`}
              className="secondary-link"
              onClick={() => onTurn('DELETE', item.baseValue)}
              type="button"
            >
              Use the settings value
            </button>
          ) : null}
          {blocking.length > 0 ? (
            <span className="workbench-hint">It cannot be turned on until the required conditions are in place.</span>
          ) : null}
        </div>
      )}
    </div>
  );
}

export function FounderSwitches({ initialSelected }: { initialSelected?: string } = {}) {
  const [state, setState] = useState<Remote>({ status: 'loading' });
  const [message, setMessage] = useState<string | null>(null);
  const [problem, setProblem] = useState<SwitchProblem | null>(null);
  const [stepUp, setStepUp] = useState<SwitchChange | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [reason, setReason] = useState('');
  const [acknowledged, setAcknowledged] = useState(false);
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [query, setQuery] = useState('');
  const [groupFilter, setGroupFilter] = useState('');
  const [page, setPage] = useState(1);
  const [selectedKey, setSelectedKey] = useState<string | null>(initialSelected ?? null);
  const detail = useRef<HTMLElement>(null);
  const placed = useRef(false);

  const load = useCallback(async (): Promise<SwitchList | null> => {
    const result = await call('GET', '');
    const list = result.ok ? parseSwitchList(result.data) : null;
    setState(list ? { status: 'loaded', data: list } : { status: 'failed' });
    return list;
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  // A link that names a switch opens on the page of the grid that holds it.
  useEffect(() => {
    if (placed.current || state.status !== 'loaded' || !initialSelected) return;
    placed.current = true;
    const ordered = groupSwitches(state.data.switches).flatMap((group) => group.items);
    const index = ordered.findIndex((item) => item.key === initialSelected);
    if (index >= 0) setPage(Math.floor(index / SWITCHES_PER_PAGE) + 1);
  }, [state, initialSelected]);

  function closeDraft() {
    setDraft(null);
    setReason('');
    setAcknowledged(false);
  }

  const submit = useCallback(
    async (change: SwitchChange) => {
      setMessage(null);
      setProblem(null);
      setStepUp(null);
      const result =
        change.method === 'PUT'
          ? await call('PUT', `/${change.key}`, {
              value: change.value,
              reason: change.reason,
              requestId: change.requestId,
              acknowledgeNeeds: change.acknowledgeNeeds,
            })
          : await call('DELETE', `/${change.key}`, { reason: change.reason, requestId: change.requestId });
      if (result.ok) {
        setDraft(null);
        setReason('');
        setAcknowledged(false);
        const fresh = await load();
        const item = fresh?.switches.find((entry) => entry.key === change.key);
        const when = item?.appliesLive ? appliesLiveText : appliesLaterText;
        setMessage(
          `${change.title}: ${item ? valueLabel(item.effectiveValue) : 'saved'}. ${item ? when : 'Saved'}. The change is recorded.`
        );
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
    const change = asSwitchChange(payload);
    if (change) await submit(change);
  });

  function openDraft(item: FounderSwitch, method: 'PUT' | 'DELETE', value: string) {
    setMessage(null);
    setProblem(null);
    setStepUp(null);
    setReason('');
    setAcknowledged(false);
    setDraft({ item, method, value, requestId: newRequestId() });
  }

  async function confirm(event: FormEvent) {
    event.preventDefault();
    const trimmed = reason.trim();
    if (!draft || !trimmed) return;
    const turningOn = draft.method === 'PUT' && !isOffValue(draft.value);
    await submit({
      method: draft.method,
      key: draft.item.key,
      title: draft.item.title,
      value: draft.value,
      reason: trimmed,
      requestId: draft.requestId,
      acknowledgeNeeds: turningOn && acknowledged,
    });
  }

  const softOpen = draft && draft.method === 'PUT' && !isOffValue(draft.value) ? openSoftNeeds(draft.item) : [];

  const switches = state.status === 'loaded' ? state.data.switches : [];
  const groups = groupSwitches(switches);
  const needle = query.trim().toLowerCase();
  const matching = groups
    .filter((group) => groupFilter === '' || group.title === groupFilter)
    .flatMap((group) => group.items)
    .filter(
      (item) => needle === '' || item.title.toLowerCase().includes(needle) || item.key.toLowerCase().includes(needle)
    );
  const pageCount = Math.max(1, Math.ceil(matching.length / SWITCHES_PER_PAGE));
  const currentPage = Math.min(page, pageCount);
  const visible = matching.slice((currentPage - 1) * SWITCHES_PER_PAGE, currentPage * SWITCHES_PER_PAGE);
  const selected = switches.find((item) => item.key === selectedKey) ?? null;

  // On a phone the detail sits under the grid, so choosing a card brings it into view.
  function choose(key: string) {
    setSelectedKey(key);
    if (window.matchMedia?.('(max-width: 899px)')?.matches) detail.current?.scrollIntoView?.({ block: 'nearest' });
  }

  return (
    <section aria-labelledby="founder-switches-list-title" className="workbench-stack">
      <h2 id="founder-switches-list-title">Every switch</h2>
      {state.status === 'loaded' ? (
        <p className="workbench-hint">
          Environment: <strong>{state.data.environment || 'unknown'}</strong>. Turning a switch off is always allowed.
          Turning one on needs its required conditions to be in place first. No password, key or token is ever shown
          here.
        </p>
      ) : null}
      {resuming || message ? (
        <output aria-live="polite" className="workbench-message">
          {resuming ? stepUpResumingText : message}
        </output>
      ) : null}
      {problem && !draft ? <ProblemText problem={problem} /> : null}
      {stepUp ? <StepUpCommand payload={stepUp} pendingKey={pendingKey} /> : null}

      {state.status === 'loading' ? <output aria-busy="true">Loading…</output> : null}
      {state.status === 'failed' ? (
        <div className="workbench-actions">
          <p className="workbench-message" role="alert">
            The switches could not be loaded.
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
      {state.status === 'loaded' && state.data.switches.length === 0 ? (
        <p className="workbench-hint">No switches are available in this environment.</p>
      ) : null}
      {state.status === 'loaded' && switches.length > 0 ? (
        <>
          {/* biome-ignore lint/a11y/useSemanticElements: the search element has no typing in this React release */}
          <form className="founder-toolbar" onSubmit={(event) => event.preventDefault()} role="search">
            <label>
              Search switches
              <input
                aria-label="Search switches"
                onChange={(event) => {
                  setQuery(event.target.value);
                  setPage(1);
                }}
                type="search"
                value={query}
              />
            </label>
            <label>
              Group
              <select
                aria-label="Group"
                className="select-control"
                onChange={(event) => {
                  setGroupFilter(event.target.value);
                  setPage(1);
                }}
                value={groupFilter}
              >
                <option value="">All groups</option>
                {groups.map((group) => (
                  <option key={group.title} value={group.title}>
                    {group.title}
                  </option>
                ))}
              </select>
            </label>
            <output aria-live="polite" className="founder-count">
              {matching.length} of {switches.length} switches
            </output>
          </form>
          <div className="providers-layout founder-switch-layout">
            <div className="founder-switch-master">
              {visible.length === 0 ? (
                <p className="workbench-hint">No switch matches that search.</p>
              ) : (
                <ul aria-label="Switches" className="founder-card-grid">
                  {visible.map((item) => (
                    <li key={item.key}>
                      <button
                        aria-current={item.key === selectedKey ? 'true' : undefined}
                        className="providers-item founder-switch-card"
                        onClick={() => choose(item.key)}
                        type="button"
                      >
                        <span className="providers-item-name">
                          <strong>{item.title}</strong>
                          <span className="founder-key">{item.key}</span>
                        </span>
                        <SwitchChips item={item} />
                        <span className="founder-switch-group">{groupTitle(item.group)}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              {pageCount > 1 ? (
                <nav aria-label="Switch pages" className="founder-pager">
                  <button
                    className="secondary-link"
                    disabled={currentPage <= 1}
                    onClick={() => setPage(currentPage - 1)}
                    type="button"
                  >
                    Previous page
                  </button>
                  <output aria-live="polite">
                    Page {currentPage} of {pageCount}
                  </output>
                  <button
                    className="secondary-link"
                    disabled={currentPage >= pageCount}
                    onClick={() => setPage(currentPage + 1)}
                    type="button"
                  >
                    Next page
                  </button>
                </nav>
              ) : null}
            </div>
            <aside aria-label="Selected switch" className="founder-switch-detail" ref={detail}>
              {selected ? (
                <SwitchDetail
                  choice={choices[selected.key] ?? selected.effectiveValue}
                  item={selected}
                  key={selected.key}
                  onChoice={(value) => setChoices((current) => ({ ...current, [selected.key]: value }))}
                  onTurn={(method, value) => openDraft(selected, method, value)}
                />
              ) : (
                <p className="workbench-hint">
                  {selectedKey
                    ? `There is no switch called ${selectedKey} in this environment.`
                    : 'Choose a switch to see what it needs and to turn it on or off.'}
                </p>
              )}
            </aside>
          </div>
        </>
      ) : null}

      {draft ? (
        <EditSurface onClose={closeDraft} title={draftTitle(draft)}>
          <form className="workbench-stack" onSubmit={(event) => void confirm(event)}>
            {draft.method === 'PUT' && !isOffValue(draft.value) ? <Needs needs={draft.item.needs} /> : null}
            <p className="workbench-hint">
              {draft.item.appliesLive ? appliesLiveText : appliesLaterText}. This change needs a multi-factor sign-in.
            </p>
            {softOpen.length > 0 ? (
              <label className="portal-check">
                <input
                  checked={acknowledged}
                  onChange={(event) => setAcknowledged(event.target.checked)}
                  type="checkbox"
                />{' '}
                I know the conditions marked “good to settle first” are still open, and I accept that.
              </label>
            ) : null}
            <label htmlFor="founder-switch-reason">Why are you making this change?</label>
            <textarea
              id="founder-switch-reason"
              onChange={(event) => setReason(event.target.value)}
              required
              rows={3}
              value={reason}
            />
            {problem ? <ProblemText problem={problem} /> : null}
            <div className="workbench-actions">
              <button
                className="primary-command"
                disabled={!reason.trim() || (softOpen.length > 0 && !acknowledged)}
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
