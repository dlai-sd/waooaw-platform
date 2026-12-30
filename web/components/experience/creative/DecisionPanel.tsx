'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S10 (M04-A08..A10, M04-A14, ADD-11, ADD-12, ADD-36, R06-03)
// Constitutional basis: C-023, C-059, C-063

import { useState } from 'react';
import { decide } from '@/components/workbench/RealWorkPanel';
import type { RealWorkArtifactItem, RealWorkSnapshot } from '@/lib/api/real-work-types';
import { claimLine, type CreativeCopy } from '@/lib/experience/creative/copy';
import {
  decisionStage,
  mayApprove,
  mayConfirmScope,
  scopeBindingOf,
  type ExecutionClaim,
  type PostFacts,
} from '@/lib/experience/creative/model';

type Props = {
  relationshipId: string;
  copy: CreativeCopy;
  item: RealWorkArtifactItem;
  facts: PostFacts;
  commandContext: NonNullable<RealWorkSnapshot['artifacts']>['commandContext'];
  claim: ExecutionClaim;
  stopped?: boolean;
  onDecided: () => void;
};

const stageNotice = (copy: CreativeCopy, stage: ReturnType<typeof decisionStage>): string | null =>
  stage === 'APPROVAL_EXPIRED'
    ? copy.approvalExpired
    : stage === 'SCOPE_EXPIRED'
      ? copy.scopeExpired
      : stage === 'SCOPE_STALE'
        ? copy.scopeStale
        : stage === 'SUPERSEDED'
          ? copy.superseded
          : stage === 'NOT_REVIEWABLE'
            ? copy.notReviewable
            : stage === 'READY'
              ? copy.readyNote
              : null;

// The two owner acts as two separate buttons. Nothing typed anywhere can trigger either: only these clicks send a decision.
export function DecisionPanel({ relationshipId, copy, item, facts, commandContext, claim, stopped, onDecided }: Props) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const stage = decisionStage(item);
  const { approval, scopeConfirmation } = item.decisions;
  const binding = scopeBindingOf(scopeConfirmation);
  const blocked = busy || stopped === true || commandContext === null;

  async function act(kind: 'ACCEPT_ARTIFACT_VERSION' | 'CONFIRM_SCOPE_BOUNDARY') {
    if (blocked) return;
    setBusy(true);
    const result = await decide(relationshipId, kind, item, commandContext);
    setBusy(false);
    setMessage(
      result === 'ok' ? copy.decisionRecorded : result === 'strong-sign-in' ? copy.strongSignIn : copy.decisionFailed
    );
    if (result === 'ok') onDecided();
  }

  const notice = stageNotice(copy, stage);
  return (
    <section aria-label={copy.decisionTitle} className="xp-creative-decision" data-stage={stage}>
      <h4>{copy.decisionTitle}</h4>
      <p data-testid="decision-stage">
        <strong>{copy.stages[stage]}</strong>
      </p>
      {notice ? <output>{notice}</output> : null}
      <dl>
        <dt>{copy.version}</dt>
        <dd>
          {item.artifact.version} · {copy.digest} <code>{item.artifact.digest.slice(0, 12)}</code>
        </dd>
        <dt>{copy.exactScope}</dt>
        <dd>
          {copy.scopeItem}; {copy.scopeDigest}
          {binding ? (
            <>
              <br />
              {copy.scopeChannel}: {binding.platform} · {copy.scopeAccount}: {binding.accountId} · {copy.scopeTiming}:{' '}
              {binding.windowStart} – {binding.windowEnd}
            </>
          ) : facts.channel ? (
            <>
              <br />
              {copy.scopeChannel}: {facts.channel}
            </>
          ) : null}
          {scopeConfirmation && !binding ? <p>{copy.scopeNotRecorded}</p> : null}
        </dd>
        <dt>{copy.consequences}</dt>
        <dd>
          {copy.approvalNotPublish} {copy.scopeBeforeConfirm}
        </dd>
      </dl>
      <p className="workbench-hint">{copy.expiryNotShown}</p>
      <ol className="workbench-plain-list">
        <li>
          <strong>{copy.stepApprove}</strong>{' '}
          {approval && stage !== 'APPROVAL_EXPIRED' ? (
            <>
              {copy.done} · {copy.decidedAt} <bdi>{approval.decidedAt}</bdi>
            </>
          ) : (
            copy.waiting
          )}
          <button
            className="primary-command"
            disabled={blocked || !mayApprove(stage)}
            onClick={() => void act('ACCEPT_ARTIFACT_VERSION')}
            type="button"
          >
            {copy.approveAction}
          </button>
        </li>
        <li>
          <strong>{copy.stepScope}</strong>{' '}
          {scopeConfirmation && stage !== 'SCOPE_EXPIRED' && stage !== 'SCOPE_STALE' ? (
            <>
              {copy.done} · {copy.decidedAt} <bdi>{scopeConfirmation.decidedAt}</bdi>
            </>
          ) : (
            copy.waiting
          )}
          <button
            className="primary-command"
            disabled={blocked || !mayConfirmScope(stage)}
            onClick={() => void act('CONFIRM_SCOPE_BOUNDARY')}
            type="button"
          >
            {copy.scopeAction}
          </button>
        </li>
      </ol>
      <output aria-live="polite">{message}</output>
      <ExecutionPanel claim={claim} copy={copy} />
    </section>
  );
}

// Queued or delayed work is pending, never completed; only a digest-bound receipt with evidence says it was done.
export function ExecutionPanel({ copy, claim }: { copy: CreativeCopy; claim: ExecutionClaim }) {
  const line = claimLine(copy, claim);
  return (
    <section aria-label={copy.executionTitle} data-claim={claim.kind}>
      <h4>{copy.executionTitle}</h4>
      {line ? <p>{line}</p> : null}
      {claim.kind === 'DONE' ? (
        <fieldset aria-label={copy.receiptTitle}>
          <h5>{copy.receiptTitle}</h5>
          <p>
            {copy.receiptDigest}:{' '}
            <bdi>
              <code>{claim.receipt.digest.slice(0, 12)}</code>
            </bdi>
          </p>
          <p>
            {copy.receiptAt}:{' '}
            <bdi>
              <time dateTime={claim.receipt.occurredAt}>{claim.receipt.occurredAt}</time>
            </bdi>
          </p>
          {claim.receipt.providerReference ? (
            <p>
              {copy.receiptProvider}: {claim.receipt.providerReference}
            </p>
          ) : null}
          <p>
            {copy.receiptEvidence}: {claim.receipt.evidenceRefs.join(', ')}
          </p>
        </fieldset>
      ) : null}
    </section>
  );
}
