'use client';

// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.6 (WC220-R034, WC220-R057)
// Constitutional basis: C-001, C-023, C-049, C-059, C-101

import { MessageSquareText } from 'lucide-react';
import { useState } from 'react';
import { requestConversationTurn } from '@/lib/conversation-events';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import {
  CONFIRM_PHRASE,
  type ConfirmOutcome,
  type HirePlan,
  confirmed,
  readConfirmOutcome,
} from '@/lib/native-conversation/trial';

type Props = {
  copy: NativeCopy;
  relationshipId: string;
  plan: HirePlan;
  // The plan is confirmed: the page reads the tab facts and the plan again.
  onConfirmed: () => void;
};

const OUTCOME_COPY = {
  CONFIRMED: 'confirmDone',
  ALREADY_CONFIRMED: 'confirmDone',
  PAYMENT_NOT_CONFIRMED_YET: 'confirmPaymentWait',
  NO_PROPOSED_GOAL: 'confirmNoGoal',
  CONFIRMATION_INVALID: 'confirmInvalid',
  PLAN_DIGEST_MISMATCH: 'confirmMismatch',
  NOT_A_TRIAL_HIRE: 'confirmUnknown',
  UNKNOWN: 'confirmUnknown',
} as const satisfies Record<ConfirmOutcome, keyof NativeCopy>;

// "Approve our 90 days": the confirmation is a turn in the conversation. Pressing this sends our words through the same path as
// typing, naming the plan by its digest, and asks the Business Platform to move the goal from proposed to confirmed. A casual "ok"
// never does that; only this exact turn does. Nothing else changes: publishing, boosting and sending stay separate turns.
export function ConfirmPlanTurn({ copy, relationshipId, plan, onConfirmed }: Props) {
  const [state, setState] = useState<{ working: boolean; message: string }>({ working: false, message: '' });
  if (plan.confirmed) return null;
  if (!plan.readyToConfirm || !plan.planDigest) {
    return plan.plainMessage ? <p className="nt-hint nt-confirm">{plan.plainMessage}</p> : null;
  }

  async function confirm() {
    setState({ working: true, message: '' });
    requestConversationTurn({ text: fillCopy(copy.confirmTurnText, { digest: plan.planDigest }) });
    try {
      const response = await fetch(`/api/relationships/${encodeURIComponent(relationshipId)}/hire-plan/confirm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ planDigest: plan.planDigest, confirmation: CONFIRM_PHRASE }),
      });
      const { outcome } = readConfirmOutcome(await response.json().catch(() => ({})));
      setState({ working: false, message: copy[OUTCOME_COPY[outcome]] });
      if (confirmed(outcome)) onConfirmed();
    } catch {
      setState({ working: false, message: copy.confirmUnknown });
    }
  }

  return (
    <div className="nt-confirm">
      <p className="nt-hint" id="nt-confirm-hint">
        {copy.confirmHint}
      </p>
      <button
        aria-describedby="nt-confirm-hint"
        className="nt-plan-pt"
        disabled={state.working}
        onClick={confirm}
        type="button"
      >
        <MessageSquareText aria-hidden="true" size={18} />
        {state.working ? copy.confirmWorking : copy.confirmPlanButton}
      </button>
      {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
      <p aria-live="polite" className="nt-hint" role="status">
        {state.message}
      </p>
    </div>
  );
}
