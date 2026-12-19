'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { Plug } from 'lucide-react';
import Link from 'next/link';
import type { NativeCopy } from '@/lib/native-conversation/copy';
import { GOOGLE_MANAGE_HREF, type InvitationView } from '@/lib/native-conversation/google-connection';
import type { GoogleConnection } from './useGoogleConnection';

type Props = {
  copy: NativeCopy;
  view: InvitationView;
  connection: GoogleConnection;
};

// The invitation to connect our own Google page. It is a card in the board shell, beside the tabs and never inside the output window,
// which has no action buttons (R013); asking in the conversation reaches the same step. It is offered and never required: "Not now"
// leaves one quiet line for the rest of the session, and without a connection every screen says plainly that I only see what is public.
export function GoogleInvitation({ copy, view, connection }: Props) {
  if (view === 'none') return null;
  const { starting, problem, connect, dismiss } = connection;
  const problemLine =
    problem === 'unavailable' ? copy.googleUnavailable : problem === 'failed' ? copy.googleFailed : null;
  const connectButton = (className: string, label: string) => (
    <button className={className} disabled={starting} onClick={connect} type="button">
      {starting ? copy.googleConnecting : label}
    </button>
  );

  if (view === 'connected') {
    return (
      <section aria-label={copy.googleRegionLabel} className="nt-invite connected">
        {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
        <p className="nt-invite-line" role="status">
          <b>{copy.googleConnectedLine}</b>
          <Link className="nt-invite-link" href={GOOGLE_MANAGE_HREF}>
            {copy.googleManage}
          </Link>
        </p>
      </section>
    );
  }

  if (view === 'repair') {
    return (
      <section aria-label={copy.googleRegionLabel} className="nt-invite quiet">
        {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
        <p className="nt-invite-line" role="status">
          <span>{copy.googleNeedsRepair}</span>
          {connectButton('nt-invite-link', copy.googleQuietLink)}
        </p>
        {problemLine ? (
          // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
          <p className="nt-invite-note" role="status">
            {problemLine}
          </p>
        ) : null}
      </section>
    );
  }

  if (view === 'quiet') {
    return (
      <section aria-label={copy.googleRegionLabel} className="nt-invite quiet">
        <p className="nt-invite-line">
          <span>{copy.googleOnlyPublic}</span>
          {connectButton('nt-invite-link', copy.googleQuietLink)}
        </p>
        {problemLine ? (
          // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
          <p className="nt-invite-note" role="status">
            {problemLine}
          </p>
        ) : null}
      </section>
    );
  }

  return (
    <section aria-labelledby="nt-invite-h" className="nt-invite card">
      <h2 id="nt-invite-h">
        <Plug aria-hidden="true" size={20} />
        {copy.googleInviteTitle}
      </h2>
      <p>{copy.googleInviteSee}</p>
      <p className="nt-hint">{copy.googleInviteWhy}</p>
      <div className="nt-invite-actions">
        {connectButton('nt-invite-go', copy.googleConnect)}
        <button className="nt-invite-skip" disabled={starting} onClick={dismiss} type="button">
          {copy.googleNotNow}
        </button>
      </div>
      {problemLine ? (
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        <p className="nt-invite-note" role="status">
          {problemLine}
        </p>
      ) : null}
    </section>
  );
}
