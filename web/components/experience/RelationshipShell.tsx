'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01, S15 (M01-06, M01-07, M01-08, ADD-38, BP09)
// Constitutional basis: C-001, C-059

import { useRef, useState, type CSSProperties, type ReactNode } from 'react';
import type { ExperienceCopy } from '@/lib/experience/copy';
import { RightsDock } from './RightsDock';

export type OutcomeStatus = 'ready' | 'loading' | 'empty' | 'stale' | 'offline' | 'denied' | 'stopped' | 'error';

const statusCopy: Partial<Record<OutcomeStatus, keyof ExperienceCopy>> = {
  loading: 'loadingOutcome',
  empty: 'emptyOutcome',
  stale: 'availabilityStale',
  offline: 'availabilityUnknown',
  denied: 'deniedNotice',
  stopped: 'stoppedNotice',
  error: 'inferenceUnavailableNotice',
};

// B+C: conversation leads on mobile with the outcome as a sheet over it; from 1024px the conversation and the contextual
// outcome sit side by side. The conversation stays mounted in both, so a draft, focus and scroll are never lost by
// opening, collapsing or resizing the outcome. The rights dock is always present, whatever the status.
export function RelationshipShell({
  activeSessionIds,
  conversation,
  conversationWidthPercent = 40,
  copy,
  onRetry,
  outcome,
  relationshipId,
  status = 'ready',
  stopped = false,
  translated = true,
}: {
  activeSessionIds?: string[];
  // Omitted when the application layout already mounts the persistent conversation dock.
  conversation?: ReactNode;
  conversationWidthPercent?: number;
  copy: ExperienceCopy;
  onRetry?: () => void;
  outcome: ReactNode;
  relationshipId: string;
  status?: OutcomeStatus;
  stopped?: boolean;
  // False when the customer's language has no authored copy yet: the English fallback is then stated, never passed off as translated.
  translated?: boolean;
}) {
  const [sheetOpen, setSheetOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [width, setWidth] = useState(conversationWidthPercent);
  const [saveFailed, setSaveFailed] = useState(false);
  const sheetOpener = useRef<HTMLButtonElement>(null);

  async function saveWidth(percent: number) {
    setWidth(percent);
    try {
      const response = await fetch('/api/identity/workspace-layout', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ conversationWidthPercent: percent }),
      });
      setSaveFailed(!response.ok);
    } catch {
      setSaveFailed(true);
    }
  }

  const closeSheet = () => {
    setSheetOpen(false);
    sheetOpener.current?.focus();
  };
  const message = statusCopy[status];

  return (
    <div
      className="xp-shell"
      data-conversation={conversation ? 'slot' : 'dock'}
      data-collapsed={collapsed ? 'true' : 'false'}
      data-sheet={sheetOpen ? 'open' : 'closed'}
      data-status={status}
      style={{ '--xp-conversation': `${width}%` } as CSSProperties}
    >
      <nav aria-label="Skip links" className="xp-skip">
        {conversation ? <a href="#xp-conversation">{copy.skipToConversation}</a> : null}
        <a href="#xp-outcome">{copy.skipToOutcome}</a>
        <a href="#xp-rights">{copy.skipToRights}</a>
      </nav>
      {translated ? null : (
        <p className="xp-notice" data-testid="xp-fallback" role="status">
          {copy.localeFallbackNotice}
        </p>
      )}
      {message && status !== 'ready' ? (
        <p className="xp-notice" data-testid="xp-notice" role={status === 'loading' ? 'status' : 'alert'}>
          <span aria-hidden="true">●</span> {copy[message]}
          {onRetry && (status === 'error' || status === 'offline' || status === 'stale') ? (
            <button onClick={onRetry} type="button">
              {copy.retry}
            </button>
          ) : null}
        </p>
      ) : null}
      <div className="xp-body">
        {conversation ? (
          <section aria-label={copy.conversationRegion} className="xp-conversation" id="xp-conversation" tabIndex={-1}>
            {conversation}
          </section>
        ) : null}
        <button
          aria-controls="xp-outcome"
          aria-expanded={sheetOpen}
          className="xp-sheet-toggle"
          onClick={() => setSheetOpen(true)}
          ref={sheetOpener}
          type="button"
        >
          {copy.showOutcome}
        </button>
        <section
          aria-label={copy.outcomeRegion}
          className="xp-outcome"
          hidden={collapsed}
          id="xp-outcome"
          tabIndex={-1}
        >
          <div className="xp-outcome-bar">
            <button className="xp-sheet-back" onClick={closeSheet} type="button">
              {copy.backToConversation}
            </button>
          </div>
          {outcome}
        </section>
        {conversation ? (
          <div className="xp-desktop-tools">
            <button
              aria-controls="xp-outcome"
              aria-expanded={!collapsed}
              onClick={() => setCollapsed((current) => !current)}
              type="button"
            >
              {collapsed ? copy.expandOutcome : copy.collapseOutcome}
            </button>
            <label>
              {copy.resizeConversation}
              <input
                aria-valuetext={`${width}%`}
                max={75}
                min={35}
                onChange={(event) => void saveWidth(Number(event.target.value))}
                step={5}
                type="range"
                value={width}
              />
            </label>
            {saveFailed ? <span role="alert">{copy.availabilityStale}</span> : null}
          </div>
        ) : null}
      </div>
      <RightsDock
        activeSessionIds={activeSessionIds}
        copy={copy}
        relationshipId={relationshipId}
        stopped={stopped || status === 'stopped'}
      />
    </div>
  );
}
