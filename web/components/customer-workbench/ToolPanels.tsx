'use client';

// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R014, R015, R017
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R006
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R005
// Constitutional basis: C-001, C-042, C-048, C-063
// The top panel of the three tools that replace the plan table: Who am I (a five-step introduction), Our Business (what
// the agent still needs, and a check that it has enough) and Tune my performance (how it is doing and what waits for the
// customer). The editor below stays the same for every tool.

import { ArrowLeft, ArrowRight, Check, ChevronDown, ChevronRight, Circle, CircleHelp } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { scoreMaturity, type MaturityResult } from '@/lib/workbench/maturity';
import { CompletenessSummary, countCompleteness, type CompletenessState } from '@/components/system/Completeness';
import { EditSurface } from '@/components/system/EditSurface';
import { assessBusiness } from '@/lib/workbench/model';
import type { BusinessRow, MaturityEvidence, TuningAction, WbPage } from '@/lib/workbench/types';
import type { WorkTool } from '@/lib/workbench/tool';

// The introduction describes how every agent works on WAOOAW (induction, goals, operation, tuning), so it names no agent
// and no skill. What a given agent does is shown in its goal sheet, which is generated from its own skills.
export const INTRODUCTION_STEPS: { title: string; points: string[]; go?: { tool: WorkTool; label: string } }[] = [
  {
    title: 'Who I am',
    points: [
      'You hire me, or you start a Trial.',
      'I get to know your business. This is my induction.',
      'We agree goals, and I plan the work against them.',
      'I do the work. You approve everything before it goes out.',
      'You tune me with feedback, so my results keep improving.',
    ],
  },
  {
    title: 'Induction',
    points: [
      'I ask about your competition, your finances, your location and your prospective customers, with where they are.',
      'I ask about your offering and its pricing, your domain and what you specialise in.',
      'I ask how your business is registered, with its PAN, and about your digital presence: each social platform, its link, how often you post, your ad budget and your website.',
      'When I have enough, I check it and assess your digital marketing maturity and your business maturity.',
    ],
    go: { tool: 'business', label: 'Go to Our Business' },
  },
  {
    title: 'Goals',
    points: [
      'I propose goals from your package and the skills published for me.',
      'You see what is included, and what is not, before anything starts.',
      'I only work from goals you have approved.',
    ],
    go: { tool: 'goals', label: 'Go to Set My Goals' },
  },
  {
    title: 'Tune my performance',
    points: [
      'You see how I am doing against where we started.',
      'I suggest changes: new tags, audience adjustments, image style, what I learned about your field.',
      'You approve a change before I use it.',
    ],
    go: { tool: 'tune', label: 'Go to Tune my performance' },
  },
  {
    title: 'What I never do without your approval',
    points: [
      'I never post, spend or change an account without your approval.',
      'In a Trial I only ask questions and give advice.',
      'Emergency Stop, at the top right, stops me at once.',
    ],
  },
];

export function WhoAmIPanel({ onTool }: { onTool: (tool: WorkTool) => void }) {
  const [step, setStep] = useState(0);
  const current = INTRODUCTION_STEPS[step];
  return (
    <section aria-label="Who am I" className="wb-plan wb-tool-panel">
      <ol aria-label="Steps" className="wb-steps">
        {INTRODUCTION_STEPS.map((entry, index) => (
          <li key={entry.title}>
            <button
              aria-current={index === step ? 'step' : undefined}
              className="wb-step"
              onClick={() => setStep(index)}
              type="button"
            >
              <span className="wb-step-no">{index + 1}</span>
              <span>{entry.title}</span>
            </button>
          </li>
        ))}
      </ol>
      <div className="wb-step-body">
        <button
          aria-label="Previous step"
          className="wb-btn wb-step-arrow"
          disabled={step === 0}
          onClick={() => setStep(step - 1)}
          type="button"
        >
          <ArrowLeft aria-hidden="true" size={18} />
        </button>
        <div>
          <h2 className="wb-step-title">
            Step {step + 1} of {INTRODUCTION_STEPS.length}: {current.title}
          </h2>
          <ul className="wb-points">
            {current.points.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
          {current.go ? (
            <button className="wb-btn" onClick={() => onTool(current.go?.tool ?? 'business')} type="button">
              {current.go.label}
            </button>
          ) : null}
        </div>
        <button
          aria-label="Next step"
          className="wb-btn wb-step-arrow"
          disabled={step === INTRODUCTION_STEPS.length - 1}
          onClick={() => setStep(step + 1)}
          type="button"
        >
          <ArrowRight aria-hidden="true" size={18} />
        </button>
      </div>
    </section>
  );
}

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

export function BusinessPanel({
  rows,
  onAdd,
  onAnswerPlatform,
  evidence,
  saved,
  onSaveMaturity,
}: {
  rows: BusinessRow[];
  evidence: MaturityEvidence;
  onAdd: (prefix: string, value: string, fieldId?: string) => Promise<boolean>;
  onAnswerPlatform?: (platformId: string, answer: 'PRESENT' | 'NOT_PRESENT') => Promise<boolean>;
  /** The rating run earlier, kept by the platform, shown again until a new one is run. */
  saved?: (MaturityResult & { assessedAt?: string }) | null;
  onSaveMaturity?: (result: MaturityResult) => Promise<void>;
}) {
  const [result, setResult] = useState<ReturnType<typeof assessBusiness> | null>(null);
  const [assessment, setAssessment] = useState<MaturityResult | null>(null);
  const [open, setOpen] = useState(true);
  const [explained, setExplained] = useState<string | null>(null);
  return (
    <section aria-label="Our Business" className="wb-plan wb-tool-panel">
      <div className="wb-panel-head">
        <button
          aria-controls="wb-business-list"
          aria-expanded={open}
          className="wb-collapse"
          onClick={() => setOpen((value) => !value)}
          type="button"
        >
          {open ? <ChevronDown aria-hidden="true" size={16} /> : <ChevronRight aria-hidden="true" size={16} />}
          Help me understand our business
        </button>
        <p className="wb-hint">Tell me in the chat, or write it into a profile page below.</p>
        <button className="wb-btn" onClick={() => setResult(assessBusiness(rows))} type="button">
          Check I have enough
        </button>
      </div>
      <CompletenessSummary
        counts={countCompleteness(rows.map((row) => ({ required: row.required, state: businessState(row) })))}
      />
      <ul aria-label="What I know" className="wb-business" hidden={!open} id="wb-business-list">
        {rows.map((row) => (
          <li data-given={row.given ? 'true' : 'false'} key={row.id}>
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
            {row.given && row.fieldId ? <ChangeDetail onAdd={onAdd} row={row} /> : null}
            {explained === row.id && row.why ? (
              <p className="wb-why">
                {row.why} <em>For example: {row.example}</em>
              </p>
            ) : null}
            {!row.given && row.addPrefix !== null ? <AddDetail onAdd={onAdd} row={row} /> : null}
            {!row.given && row.platformId && onAnswerPlatform ? (
              <fieldset className="wb-detail-add wb-platform-answer" aria-label={`Is your business on ${row.label}?`}>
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
      {result ? (
        <output className="wb-notice">
          {result.enough ? (
            <>I have enough to assess your digital marketing maturity. Press “Run my digital marketing assessment”.</>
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
  const result = pages.find((page) => page.kind === 'result');
  // A profile page with no lines yet has nothing to approve, so it is not "waiting".
  const waiting = pages.filter(
    (page) =>
      page.state === 'draft' &&
      !page.readOnly &&
      page.kind !== 'sheet' &&
      (page.kind !== 'profile' || (page.rows ?? 0) > 0)
  );
  return (
    <section aria-label="Tune my performance" className="wb-plan wb-tool-panel wb-tune">
      <div>
        <h2 className="wb-step-title">How I am doing</h2>
        {result ? (
          <pre className="wb-measures">{result.text}</pre>
        ) : (
          <p className="wb-hint">Results appear here after your first posts go out.</p>
        )}
        {result ? (
          <button className="wb-link" onClick={() => onOpenPage(result.id)} type="button">
            Open the full result
          </button>
        ) : null}
      </div>
      <div>
        <h2 className="wb-step-title">Changes I suggest</h2>
        {tuning.length === 0 ? (
          <p className="wb-hint">No changes to suggest yet. They appear after results come in.</p>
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
      <div>
        <h2 className="wb-step-title">Waiting for you</h2>
        {waiting.length === 0 ? (
          <p className="wb-hint">Nothing is waiting for your approval.</p>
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
    </section>
  );
}
