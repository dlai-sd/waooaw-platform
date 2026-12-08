'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R007, WC205-R009, WC205-R010, WC205-R011
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R014, R015, R017
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R006
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R005
// Constitutional basis: C-001, C-042, C-048, C-063
// The top panel of the three tools that replace the plan table: Who am I (a five-step introduction), Our Business (what
// the agent still needs, and a check that it has enough) and Tune my performance (how it is doing and what waits for the
// customer). The editor below stays the same for every tool.

import { Check, Circle, CircleHelp } from 'lucide-react';
import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { scoreMaturity, type MaturityResult } from '@/lib/workbench/maturity';
import { countCompleteness, type CompletenessState } from '@/components/system/Completeness';
import { EditSurface } from '@/components/system/EditSurface';
import { askInConversation, postConversationNotice } from '@/lib/conversation/notices';
import { checkpointApprovals, checkpointPage, type GoalLine } from '@/lib/workbench/experience';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';
import { assessBusiness } from '@/lib/workbench/model';
import type { BusinessRow, MaturityEvidence, TuningAction, WbPage } from '@/lib/workbench/types';
import { Chip, ExperienceTabs, ProgressRing, StepArrows } from './ExperienceParts';
import { QuestMap } from './QuestMap';

function MaturityReport({ result, assessedAt }: { result: MaturityResult; assessedAt?: string }) {
  return (
    <section aria-label="Digital marketing assessment" className="wb-report">
      <h2 className="wb-step-title">
        {result.state === 'PUBLISHED'
          ? `Digital marketing maturity: ${result.auditScore} of 10 (level ${result.displayLevel})`
          : 'Not enough evidence yet to publish a score'}
      </h2>
      <p className="wb-hint">
        Worked out from your own answers by fixed rules, for the {result.coverage} areas that have evidence. No AI was
        used. It is saved here
        {assessedAt ? `, last run ${new Date(assessedAt).toLocaleDateString('en-IN', { dateStyle: 'medium' })}` : ''}.
        Correct any answer above and run it again.
      </p>
      <ul className="wb-business">
        {result.rows.map((row) => (
          <li data-given={row.score === null ? 'false' : 'true'} key={row.id}>
            {row.score === null ? <Circle aria-hidden="true" size={14} /> : <Check aria-hidden="true" size={14} />}
            <span>{row.label}</span>
            <small>{row.score === null ? 'No evidence yet' : `${row.score} of 10`}</small>
            {row.evidence.length ? <small className="wb-evidence">Based on: {row.evidence.join(' · ')}</small> : null}
          </li>
        ))}
      </ul>
    </section>
  );
}

function AddDetail({
  row,
  onAdd,
  initial = '',
  onDone,
}: {
  row: BusinessRow;
  onAdd: (prefix: string, value: string, fieldId?: string) => Promise<boolean>;
  initial?: string;
  onDone?: () => void;
}) {
  const [value, setValue] = useState(initial);
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    const text = value.trim();
    if (!text || busy || row.addPrefix === null) return;
    setBusy(true);
    const added = await onAdd(row.addPrefix, text, row.fieldId);
    setBusy(false);
    if (added) {
      setValue('');
      onDone?.();
    }
  }
  return (
    <form className="wb-detail-add" onSubmit={(event) => void submit(event)}>
      <input
        aria-label={`${initial ? 'Change' : 'Add'} ${row.label}`}
        maxLength={140}
        onChange={(event) => setValue(event.target.value)}
        placeholder={`Add ${row.label.toLowerCase()}`}
        value={value}
      />
      <button className="wb-btn" disabled={!value.trim() || busy} type="submit">
        {initial ? 'Save' : 'Add'}
      </button>
    </form>
  );
}

// A given row of the shared list can be corrected here; the corrected line waits for confirmation again.
function ChangeDetail({
  row,
  onAdd,
}: {
  row: BusinessRow;
  onAdd: (prefix: string, value: string, fieldId?: string) => Promise<boolean>;
}) {
  const [open, setOpen] = useState(false);
  if (!open)
    return (
      <button className="wb-link" onClick={() => setOpen(true)} type="button">
        Change
      </button>
    );
  return (
    <EditSurface closeLabel="Close" onClose={() => setOpen(false)} title={`Change ${row.label}`}>
      <AddDetail initial={row.detail} onAdd={onAdd} onDone={() => setOpen(false)} row={row} />
    </EditSurface>
  );
}

// A row the customer has given and confirmed is done. A line they gave that still waits for their approval is waiting, so it
// is never counted done. A row not given is to do.
function businessState(row: BusinessRow): CompletenessState {
  if (!row.given) return 'todo';
  return row.fieldId && !row.confirmed ? 'waiting' : 'done';
}

// WC205-R007: the grouping is presentation only. A row the platform adds later lands in Basics, so none is ever hidden.
const TAB_OF: Record<string, string> = {
  outcomes: 'basics',
  accountmode: 'basics',
  identity: 'basics',
  domain: 'basics',
  location: 'basics',
  aspiration: 'basics',
  customers: 'market',
  competition: 'market',
  offering: 'market',
  brand: 'market',
  language: 'market',
  legal: 'money',
  financials: 'money',
  adbudget: 'money',
  website: 'online',
  frequency: 'online',
  measurement: 'online',
  assets: 'online',
};
const tabOfRow = (row: BusinessRow): string =>
  row.id.startsWith('platform:') ? 'online' : (TAB_OF[row.id] ?? 'basics');
const TAB_IDS = ['basics', 'market', 'money', 'online', 'accounts', 'review'] as const;

export function BusinessPanel({
  rows,
  onAdd,
  onAnswerPlatform,
  evidence,
  saved,
  onSaveMaturity,
  accounts,
  connectedAccounts,
}: {
  rows: BusinessRow[];
  evidence: MaturityEvidence;
  onAdd: (prefix: string, value: string, fieldId?: string) => Promise<boolean>;
  onAnswerPlatform?: (platformId: string, answer: 'PRESENT' | 'NOT_PRESENT') => Promise<boolean>;
  /** The rating run earlier, kept by the platform, shown again until a new one is run. */
  saved?: (MaturityResult & { assessedAt?: string }) | null;
  onSaveMaturity?: (result: MaturityResult) => Promise<void>;
  /** The Connect accounts journey, shown in its own tab. */
  accounts?: ReactNode;
  connectedAccounts?: number | null;
}) {
  const copy = useExperienceCopy();
  const [result, setResult] = useState<ReturnType<typeof assessBusiness> | null>(null);
  const [assessment, setAssessment] = useState<MaturityResult | null>(null);
  const [tab, setTab] = useState<string>('basics');
  const [explained, setExplained] = useState<string | null>(null);
  const [focusRow, setFocusRow] = useState<string | null>(null);
  const states = rows.map((row) => ({ required: row.required, state: businessState(row) }));
  const counts = countCompleteness(states);
  const percent = rows.length === 0 ? 0 : (counts.done / rows.length) * 100;
  const tabTitle = (id: string): string =>
    ({
      basics: copy.tabBasics,
      market: copy.tabMarket,
      money: copy.tabMoney,
      online: copy.tabOnline,
      accounts: copy.tabAccounts,
      review: copy.tabReview,
    })[id] ?? id;

  useEffect(() => {
    if (!focusRow) return;
    document.querySelector<HTMLElement>(`[data-row="${CSS.escape(focusRow)}"] input`)?.focus();
    setFocusRow(null);
  }, [focusRow]);

  const tabInfo = TAB_IDS.map((id) => {
    if (id === 'accounts')
      return { id, label: tabTitle(id), tone: (connectedAccounts ?? 0) > 0 ? ('ok' as const) : ('none' as const) };
    if (id === 'review')
      return {
        id,
        label: tabTitle(id),
        tone: counts.requiredDone === counts.requiredTotal ? ('ok' as const) : ('none' as const),
      };
    const own = rows.filter((row) => tabOfRow(row) === id);
    const done = own.filter((row) => businessState(row) === 'done').length;
    return {
      id,
      label: tabTitle(id),
      count: `${done}/${own.length}`,
      tone:
        own.length > 0 && done === own.length
          ? ('ok' as const)
          : own.some((row) => row.given)
            ? ('part' as const)
            : ('none' as const),
    };
  });

  function goTo(row: BusinessRow) {
    setTab(tabOfRow(row));
    setFocusRow(row.id);
  }

  // WC205-R011: say, in the conversation, what really happened, and offer the next question.
  async function add(prefix: string, value: string, fieldId?: string): Promise<boolean> {
    const row = rows.find((candidate) => (fieldId ? candidate.fieldId === fieldId : candidate.addPrefix === prefix));
    const stored = await onAdd(prefix, value, fieldId);
    if (!stored || !row) return stored;
    const others = rows.filter((candidate) => candidate.id !== row.id);
    const next =
      others.find((candidate) => !candidate.given && candidate.required) ??
      others.find((candidate) => !candidate.given);
    const requiredLeft = others.filter((candidate) => candidate.required && !candidate.given).length;
    const sectionDone = others
      .filter((candidate) => tabOfRow(candidate) === tabOfRow(row))
      .every((candidate) => candidate.given);
    const fresh = !row.given;
    const kind = fresh && row.required && requiredLeft === 0 ? 'all' : fresh && sectionDone ? 'section' : 'saved';
    const text =
      kind === 'all'
        ? copy.celebrateAll
        : kind === 'section'
          ? fill(copy.celebrateSection, { title: tabTitle(tabOfRow(row)) })
          : `${fill(copy.celebrateSaved, { title: row.label })}${next ? ` ${fill(copy.celebrateNext, { title: next.label.toLowerCase() })}` : ''}`;
    postConversationNotice({
      kind,
      text,
      action: next ? { label: fill(copy.moveOn, { title: next.label }), run: () => goTo(next) } : undefined,
    });
    return stored;
  }

  const firstOpen = rows.find((row) => !row.given && row.required) ?? rows.find((row) => !row.given);
  const index = TAB_IDS.indexOf(tab as (typeof TAB_IDS)[number]);
  const visible = rows.filter((row) => tabOfRow(row) === tab);

  return (
    <section aria-label="Our Business" className="wb-plan wb-tool-panel wx wx-business">
      <div className="wx-tile wx-head">
        <ProgressRing label={`${Math.round(percent)}%`} percent={percent} />
        <div className="wx-head-text">
          <h2>{copy.bizTitle}</h2>
          <p>{copy.bizLead}</p>
          <div className="wx-row-chips">
            <span className="wx-tag" data-required="true">
              {fill(copy.bizRequired, { n: counts.requiredDone, total: counts.requiredTotal })}
            </span>
            <span className="wx-tag">
              {fill(copy.bizOptional, { n: counts.optionalDone, total: counts.optionalTotal })}
            </span>
          </div>
        </div>
        <div className="wx-head-actions">
          <button
            className="wx-button wx-primary"
            onClick={() => (firstOpen ? goTo(firstOpen) : setTab('review'))}
            type="button"
          >
            {copy.bizContinue}
          </button>
          <button
            className="wx-button"
            onClick={() =>
              askInConversation(
                'Please fill in what you can about my business from what I have told you. Show it to me before anything is saved.'
              )
            }
            type="button"
          >
            {copy.bizFill}
          </button>
          <button
            className="wx-button"
            onClick={() => {
              setResult(assessBusiness(rows));
              setTab('review');
            }}
            type="button"
          >
            Check I have enough
          </button>
        </div>
      </div>
      <ExperienceTabs current={tab} label={copy.tabsLabel} onPick={(id) => setTab(id)} tabs={tabInfo} />
      <div className="wx-panel" role="tabpanel">
        {tab === 'accounts' ? (
          (accounts ?? null)
        ) : tab === 'review' ? (
          <div className="wx-tile wx-card">
            <h3>{copy.reviewTitle}</h3>
            {counts.requiredDone === counts.requiredTotal ? (
              <p>{copy.reviewReady}</p>
            ) : (
              <>
                <p>{fill(copy.reviewMissing, { n: counts.requiredDone, total: counts.requiredTotal })}</p>
                <ul className="wx-missing">
                  {rows
                    .filter((row) => row.required && businessState(row) !== 'done')
                    .map((row) => (
                      <li key={row.id}>
                        <span>{row.label}</span>
                        <button className="wx-button wx-small" onClick={() => goTo(row)} type="button">
                          {fill(copy.reviewGo, { tab: tabTitle(tabOfRow(row)) })}
                        </button>
                      </li>
                    ))}
                </ul>
              </>
            )}
            {result ? (
              <output className="wb-notice">
                {result.enough ? (
                  <>
                    I have enough to assess your digital marketing maturity. Press “Run my digital marketing
                    assessment”.
                  </>
                ) : (
                  <>Not enough yet. Still needed: {result.missing.join(', ')}.</>
                )}
              </output>
            ) : null}
            <div className="wb-assess">
              <button
                className="wb-btn wb-btn-strong"
                disabled={!result?.enough}
                onClick={() => {
                  const scored = scoreMaturity(evidence.lines, evidence.platforms);
                  setAssessment(scored);
                  void onSaveMaturity?.(scored);
                }}
                type="button"
              >
                Run my digital marketing assessment
              </button>
              <button aria-disabled="true" className="wb-btn" onClick={(event) => event.preventDefault()} type="button">
                Business maturity assessment · Coming soon
              </button>
            </div>
            {assessment ? (
              <MaturityReport result={assessment} />
            ) : saved ? (
              <MaturityReport assessedAt={saved.assessedAt} result={saved} />
            ) : null}
          </div>
        ) : (
          <ul aria-label="What I know" className="wb-business wx-fields" id="wb-business-list">
            {visible.map((row) => (
              <li data-given={row.given ? 'true' : 'false'} data-row={row.id} key={row.id}>
                {row.given ? <Check aria-hidden="true" size={14} /> : <Circle aria-hidden="true" size={14} />}
                <span>
                  {row.label}
                  {row.why ? (
                    <button
                      aria-expanded={explained === row.id}
                      aria-label={`Why do you ask about ${row.label}?`}
                      className="wb-why-btn"
                      onClick={() => setExplained((current) => (current === row.id ? null : row.id))}
                      type="button"
                    >
                      <CircleHelp aria-hidden="true" size={14} />
                    </button>
                  ) : null}
                </span>
                <small>
                  {row.given
                    ? `${row.detail || 'Given'}${row.fieldId && !row.confirmed ? ' · waits for your approval' : ''}`
                    : row.required
                      ? 'Needed'
                      : 'Helpful'}
                </small>
                {row.given && row.fieldId ? <ChangeDetail onAdd={add} row={row} /> : null}
                {explained === row.id && row.why ? (
                  <p className="wb-why">
                    {row.why} <em>For example: {row.example}</em>
                  </p>
                ) : null}
                {!row.given && row.addPrefix !== null ? <AddDetail onAdd={add} row={row} /> : null}
                {!row.given && row.platformId && onAnswerPlatform ? (
                  <fieldset
                    className="wb-detail-add wb-platform-answer"
                    aria-label={`Is your business on ${row.label}?`}
                  >
                    <button
                      className="wb-btn"
                      onClick={() => void onAnswerPlatform(row.platformId as string, 'PRESENT')}
                      type="button"
                    >
                      We are on it
                    </button>
                    <button
                      className="wb-btn"
                      onClick={() => void onAnswerPlatform(row.platformId as string, 'NOT_PRESENT')}
                      type="button"
                    >
                      Not on it
                    </button>
                  </fieldset>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
      <StepArrows index={index} labels={TAB_IDS.map(tabTitle)} onGo={(next) => setTab(TAB_IDS[next])} />
    </section>
  );
}

export function TunePanel({
  pages,
  tuning,
  onOpenPage,
  onDecide,
}: {
  pages: WbPage[];
  tuning: TuningAction[];
  onOpenPage: (pageId: string) => void;
  onDecide: (id: string, accept: boolean) => void;
}) {
  const copy = useExperienceCopy();
  const result = pages.find((page) => page.kind === 'result');
  // A profile page with no lines yet has nothing to approve, so it is not "waiting".
  const waiting = pages.filter(
    (page) =>
      page.state === 'draft' &&
      !page.readOnly &&
      page.kind !== 'sheet' &&
      (page.kind !== 'profile' || (page.rows ?? 0) > 0)
  );
  const approvals = checkpointApprovals(pages, tuning.length);
  const targets = approvals.map((_, index) => checkpointPage(pages, index));
  return (
    <section aria-label="Tune my performance" className="wb-plan wb-tool-panel wb-tune wx wx-tune">
      <div className="wx-grid wx-g3">
        <div className="wx-tile wx-card">
          <h2 className="wb-step-title">{copy.scoreDoing}</h2>
          {result ? (
            <pre className="wb-measures">{result.text}</pre>
          ) : (
            <p className="wb-hint">{copy.scoreDoingEmpty}</p>
          )}
          {result ? (
            <button className="wb-link" onClick={() => onOpenPage(result.id)} type="button">
              {copy.tuneOpen}
            </button>
          ) : null}
        </div>
        <div className="wx-tile wx-card">
          <h2 className="wb-step-title">{copy.scoreSuggest}</h2>
          {tuning.length === 0 ? (
            <p className="wb-hint">{copy.scoreSuggestEmpty}</p>
          ) : (
            <ul className="wb-points">
              {tuning.slice(0, 6).map((action) => (
                <li key={action.id}>
                  <strong>{action.title}</strong>
                  {action.changes.map((change) => (
                    <small className="wb-change" key={change}>
                      {change}
                    </small>
                  ))}
                  <span className="wb-actions">
                    <button className="wb-btn" onClick={() => onDecide(action.id, true)} type="button">
                      Approve {action.title}
                    </button>
                    <button className="wb-btn" onClick={() => onDecide(action.id, false)} type="button">
                      Decline
                    </button>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="wx-tile wx-card">
          <h2 className="wb-step-title">{copy.scoreWaiting}</h2>
          {waiting.length === 0 ? (
            <p className="wb-hint">{copy.scoreWaitingEmpty}</p>
          ) : (
            <ul className="wb-points">
              {waiting.slice(0, 8).map((page) => (
                <li key={page.id}>
                  <button className="wb-link" onClick={() => onOpenPage(page.id)} type="button">
                    {page.title}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
      <QuestMap
        approvals={approvals}
        canOpen={targets.map((target) => target !== undefined)}
        onOpen={(index) => {
          const target = targets[index];
          if (target) onOpenPage(target.id);
        }}
      />
    </section>
  );
}

const GOAL_TABS = ['goals', 'calendar', 'advanced'] as const;

/** Set My Goals: a card for each skill, the week-by-week calendar (the plan table), and the goal sheet behind "Advanced view". */
export function GoalsPanel({
  goals,
  calendar,
  onAdvanced,
}: {
  goals: GoalLine[];
  calendar: ReactNode;
  onAdvanced: () => void;
}) {
  const copy = useExperienceCopy();
  const [tab, setTab] = useState<(typeof GOAL_TABS)[number]>('goals');
  const confirmed = goals.filter((goal) => goal.state === 'confirmed').length;
  const labels = [copy.goalsTabGoals, copy.goalsTabCalendar, copy.goalsTabAdvanced];
  const tabs = GOAL_TABS.map((id, index) => ({
    id,
    label: labels[index],
    tone:
      id === 'goals' && goals.length > 0
        ? confirmed === goals.length
          ? ('ok' as const)
          : confirmed > 0
            ? ('part' as const)
            : ('none' as const)
        : undefined,
  }));
  function pick(id: string) {
    const next = id as (typeof GOAL_TABS)[number];
    setTab(next);
    if (next === 'advanced') onAdvanced();
  }
  return (
    <section aria-label="Set My Goals" className="wx wx-goals">
      <div className="wx-tile wx-head">
        <ProgressRing
          label={fill(copy.goalsApproved, { n: confirmed, total: goals.length })}
          percent={goals.length ? (confirmed / goals.length) * 100 : 0}
        />
        <div className="wx-head-text">
          <h2>{copy.goalsIncluded}</h2>
          <p>{copy.goalsCardsLead}</p>
        </div>
        <div className="wx-head-actions">
          <button
            className="wx-button"
            onClick={() =>
              askInConversation(
                'Please propose a goal for each of my skills. I will review them and approve the ones I like.'
              )
            }
            type="button"
          >
            {copy.goalsAsk}
          </button>
        </div>
      </div>
      <ExperienceTabs current={tab} label={copy.slideGoals} onPick={pick} tabs={tabs} />
      <div className="wx-panel" role="tabpanel">
        {tab === 'goals' ? (
          <ul className="wx-skills">
            {goals.map((goal) => (
              <li data-state={goal.state} key={goal.label}>
                <div>
                  <b>{goal.label}</b>
                  <span>
                    {goal.state === 'confirmed' ? fill(copy.goalsMine, { goal: goal.text }) : copy.goalsWaiting}
                  </span>
                </div>
                {goal.state === 'confirmed' ? (
                  <Chip icon={<Check aria-hidden="true" size={14} />} tone="ok">
                    {copy.goalsApprovedTag}
                  </Chip>
                ) : (
                  <span className="wx-tag">{copy.goalsNotSet}</span>
                )}
              </li>
            ))}
          </ul>
        ) : null}
        {tab === 'calendar' ? calendar : null}
        {tab === 'advanced' ? <p className="wx-note">{copy.goalsAdvancedNote}</p> : null}
      </div>
    </section>
  );
}
