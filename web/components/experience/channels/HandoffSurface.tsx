// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S14 (R05-02..04, P05-A02, ADD-23, ADD-24)
// Constitutional basis: C-023, C-059, C-063

import type { HandoffCopy } from '@/lib/experience/channels/copy';
import type { HandoffDecision } from '@/lib/experience/channels/handoff';

const messageKey = {
  OPEN: 'handoffOpen',
  STALE: 'handoffStale',
  SUPERSEDED: 'handoffSuperseded',
  FOREIGN: 'handoffForeign',
  SIGNED_OUT: 'handoffSignedOut',
} as const;

// Shows where a WhatsApp handoff landed. Only OPEN and STALE render the subject (`children`, which the caller loads
// from the server's current state); every refusal shows a plain reason and an authenticated way back, and nothing about
// another relationship. It states what is not carried across.
export function HandoffSurface({
  copy,
  decision,
  recoverHref,
  showMediaNotice = false,
  children,
}: {
  copy: HandoffCopy;
  decision: HandoffDecision;
  recoverHref: string;
  showMediaNotice?: boolean;
  children?: React.ReactNode;
}) {
  const open = decision.kind === 'OPEN';
  return (
    <section aria-label={copy.handoffRegion} className="xp-handoff" data-decision={decision.kind}>
      <p role={open ? 'status' : 'alert'}>{copy[messageKey[decision.kind]]}</p>
      {open || decision.kind === 'STALE' ? <div dir="auto">{children}</div> : null}
      {open ? null : (
        <a href={recoverHref} style={{ minBlockSize: 44, display: 'inline-block', paddingBlock: 12 }}>
          {copy.handoffRecover}
        </a>
      )}
      <p>{copy.draftNotCarried}</p>
      {showMediaNotice ? <p>{copy.mediaClientControlled}</p> : null}
    </section>
  );
}
