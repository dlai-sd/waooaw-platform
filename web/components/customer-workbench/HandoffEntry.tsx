'use client';

// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007
// Constitutional basis: C-001, C-023, C-063
// Redeems the one-time link a WhatsApp reply carries, once, and opens the surface it names: the customer workbench at the
// plan item, or the legacy workbench for an older link. A link that cannot be redeemed says so and offers the plain workbench.

import { useEffect, useRef, useState } from 'react';
import { WorkbenchShell, toolForPurpose } from '@/components/workbench/WorkbenchShell';
import type { OperationFrame } from '@/lib/agent-operation';
import type { WorkbenchHandoffConsumption, WorkbenchSnapshot } from '@/lib/api/workbench-types';
import { LEGACY_TOOL_SURFACE } from '@/lib/navigation-model';
import { sendWorkbenchCommand } from '@/lib/workbench-client';
import type { WorkbenchMessages } from '@/lib/workbench-i18n';
import { HandoffSurface } from '@/components/experience/channels/HandoffSurface';
import type { HandoffCopy } from '@/lib/experience/channels/copy';
import { decisionFromRedemption, type HandoffDecision } from '@/lib/experience/channels/handoff';
import { CustomerWorkbench } from './CustomerWorkbench';

const planContext = /^plan(?::([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}))?$/i;

// "plan" opens the whole plan, "plan:<item id>" one item; anything else is a legacy link.
export function planFocus(contextRef: string | null | undefined): { itemId: string | null } | null {
  const match = planContext.exec(contextRef ?? '');
  return match ? { itemId: match[1]?.toLowerCase() ?? null } : null;
}

type Outcome =
  | { kind: 'redeeming' }
  | { kind: 'failed'; decision: HandoffDecision | null }
  | { kind: 'plan'; itemId: string | null }
  | { kind: 'legacy'; purpose: string };

type Props = {
  relationshipId: string;
  token: string;
  frame: OperationFrame;
  today: string;
  initial: WorkbenchSnapshot;
  copy: WorkbenchMessages;
  handoffCopy?: HandoffCopy;
};

export function HandoffEntry({ relationshipId, token, frame, today, initial, copy, handoffCopy }: Props) {
  const [outcome, setOutcome] = useState<Outcome>({ kind: 'redeeming' });
  const redeemed = useRef(false);

  // A handoff link is single use: it is redeemed once and never retried, then removed from the address.
  useEffect(() => {
    if (redeemed.current) return;
    redeemed.current = true;
    void (async () => {
      const result = await sendWorkbenchCommand<WorkbenchHandoffConsumption>(relationshipId, '/handoffs/consume', {
        schemaVersion: '1.0',
        destinationRef: token,
      });
      window.history.replaceState(null, '', window.location.pathname);
      if (!result.ok) {
        setOutcome({ kind: 'failed', decision: decisionFromRedemption(result) });
        return;
      }
      const focus = planFocus(result.data.contextRef);
      setOutcome(focus ? { kind: 'plan', itemId: focus.itemId } : { kind: 'legacy', purpose: result.data.purpose });
    })();
  }, [relationshipId, token]);

  if (outcome.kind === 'redeeming') return <p aria-busy="true">Opening your link…</p>;
  if (outcome.kind === 'failed' && outcome.decision && handoffCopy)
    return (
      <main className="workspace-shell">
        <HandoffSurface
          copy={handoffCopy}
          decision={outcome.decision}
          recoverHref={`/relationships/${encodeURIComponent(relationshipId)}`}
        />
      </main>
    );
  if (outcome.kind === 'failed')
    return (
      <main className="workspace-shell">
        <p role="alert">This link has expired or was already used.</p>
        <p>Send PLAN on WhatsApp to get a new link.</p>
        <a className="secondary-link" href={`/relationships/${encodeURIComponent(relationshipId)}`}>
          Open my workbench
        </a>
      </main>
    );
  if (outcome.kind === 'plan')
    return (
      <CustomerWorkbench
        focusItemId={outcome.itemId}
        initialFrame={frame}
        relationshipId={relationshipId}
        today={today}
      />
    );
  const beneficiary = initial.projection.audience === 'beneficiary';
  return (
    <WorkbenchShell
      copy={copy}
      initial={initial}
      initialSurface={LEGACY_TOOL_SURFACE[toolForPurpose(outcome.purpose, beneficiary)]}
      operationHref={`/relationships/${encodeURIComponent(relationshipId)}`}
      relationshipId={relationshipId}
    />
  );
}
