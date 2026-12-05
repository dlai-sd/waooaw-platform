'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R004, R005, R010, R011, R012
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R006, R018
// Constitutional basis: C-001, C-002, C-042, C-063

import {
  useRef,
  type KeyboardEvent,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
  type RefObject,
} from 'react';
import { canSave } from '@/lib/workbench/actions';
import { samplePlaceholder } from '@/lib/workbench/grammar';
import type { CheckResult, WbPage } from '@/lib/workbench/types';

type EditorProps = {
  page: WbPage | null;
  text: string;
  editing: boolean;
  busy: boolean;
  check: CheckResult | null;
  hint: string | null;
  tabs?: ReactNode;
  onApproveGoal?: (skillId: string) => void;
  onText: (text: string) => void;
  onCheck: () => void;
  onSave: () => void;
  onLock: () => void;
  onNewVersion: () => void;
};

const stateLabel = (page: WbPage, editing: boolean) =>
  page.state === 'report'
    ? 'Read only'
    : page.state === 'locked' && !editing
      ? `🔒 Locked · version ${page.lockedVersion || page.version}`
      : `Draft · version ${page.version}`;

// One page as plain text. The file name, state and actions stay pinned; only the text box scrolls.
export function PageEditor(props: EditorProps) {
  const { page, check } = props;
  if (!page)
    return (
      <section aria-label="Editor" className="wb-editor wb-editor-empty">
        {props.tabs}
        <p>Pick an item from the table or from the menu above the text box. It opens here as plain text.</p>
      </section>
    );
  const readOnly = page.readOnly || (page.state === 'locked' && !props.editing);
  const changed = props.text !== page.text;
  return (
    <section aria-label="Editor" className="wb-editor">
      {props.tabs}
      <header className="wb-editor-head">
        <strong className="wb-file">{page.file}</strong>
        <span
          className={`wb-state wb-state-${page.state === 'locked' && !props.editing ? 'ok' : page.state === 'report' ? 'soft' : 'sug'}`}
        >
          {stateLabel(page, props.editing)}
        </span>
        {page.state === 'locked' && !props.editing && page.channel === 'WHATSAPP' ? (
          <span className="wb-hint">Approved on WhatsApp</span>
        ) : null}
        {page.goalActions?.length ? (
          <div className="wb-editor-actions">
            {page.goalActions.map((goal) => (
              <button
                className="wb-btn wb-btn-strong"
                disabled={props.busy}
                key={goal.skillId}
                onClick={() => props.onApproveGoal?.(goal.skillId)}
                type="button"
              >
                Approve goal: {goal.label}
              </button>
            ))}
          </div>
        ) : null}
        {!page.readOnly ? (
          <div className="wb-editor-actions">
            {page.state === 'locked' && !props.editing ? (
              <button className="wb-btn" disabled={props.busy} onClick={props.onNewVersion} type="button">
                Edit as new version
              </button>
            ) : (
              <>
                <button className="wb-btn" disabled={props.busy} onClick={props.onCheck} type="button">
                  Check
                </button>
                {canSave(page) && changed ? (
                  <button className="wb-btn" disabled={props.busy} onClick={props.onSave} type="button">
                    Save draft
                  </button>
                ) : null}
                <button className="wb-btn wb-btn-strong" disabled={props.busy} onClick={props.onLock} type="button">
                  Approve &amp; lock
                </button>
              </>
            )}
          </div>
        ) : null}
      </header>
      {props.hint ? <p className="wb-hint">{props.hint}</p> : null}
      <textarea
        aria-label={`Edit ${page.file}`}
        className="wb-text"
        onChange={(event) => props.onText(event.target.value)}
        placeholder={samplePlaceholder(page.kind)}
        readOnly={readOnly}
        spellCheck={false}
        value={props.text}
      />
      {check ? (
        <div aria-live="polite" className="wb-check">
          {check.errors.map((message) => (
            <p className="wb-check-bad" key={message}>
              <span aria-hidden="true">✕ </span>
              {message}
            </p>
          ))}
          {check.warns.map((message) => (
            <p className="wb-check-warn" key={message}>
              <span aria-hidden="true">! </span>
              {message}
            </p>
          ))}
          {check.oks.map((message) => (
            <p className="wb-check-ok" key={message}>
              <span aria-hidden="true">✓ </span>
              {message}
            </p>
          ))}
          {check.errors.length === 0 ? (
            <p className="wb-check-next">
              {page.state === 'locked' && !props.editing
                ? 'Locked. I use this version.'
                : 'Passed. Press “Approve & lock” to freeze this version.'}
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}

// A focusable separator that resizes the plan table against the editor: drag, arrow keys, double-click to reset.
export function HeightSplitter({ container }: { container: RefObject<HTMLElement | null> }) {
  const plan = useRef<number>(0);
  const apply = (height: number | null) => {
    const element = container.current;
    if (!element) return;
    if (height === null) element.style.removeProperty('--wb-plan-max');
    else element.style.setProperty('--wb-plan-max', `${Math.max(120, Math.min(element.clientHeight - 200, height))}px`);
  };
  const currentHeight = () =>
    container.current?.querySelector<HTMLElement>('.wb-plan')?.getBoundingClientRect().height ?? 0;
  function down(event: ReactPointerEvent<HTMLDivElement>) {
    const target = event.currentTarget;
    target.setPointerCapture(event.pointerId);
    const top = container.current?.querySelector<HTMLElement>('.wb-plan')?.getBoundingClientRect().top ?? 0;
    plan.current = top;
    const move = (moved: PointerEvent) => apply(moved.clientY - top);
    const up = () => {
      target.removeEventListener('pointermove', move);
      target.removeEventListener('pointerup', up);
    };
    target.addEventListener('pointermove', move);
    target.addEventListener('pointerup', up);
  }
  function key(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
    event.preventDefault();
    apply(currentHeight() + (event.key === 'ArrowDown' ? 30 : -30));
  }
  return (
    // biome-ignore lint/a11y/useSemanticElements: a window splitter is a focusable separator by design (ARIA authoring practices); an hr cannot take focus or keys
    <div
      aria-label="Resize the table and the editor"
      aria-orientation="horizontal"
      className="wb-splitter"
      onDoubleClick={() => apply(null)}
      onKeyDown={key}
      onPointerDown={down}
      role="separator"
      tabIndex={0}
      title="Drag to resize. Double-click to reset."
    />
  );
}
