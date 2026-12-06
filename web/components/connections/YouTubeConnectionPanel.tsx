'use client';

// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004, WC199-R005, WC199-R006, WC199-R008, WC199-R013
// Constitutional basis: C-026, C-059, C-063

import { PricingMessage, type PricingNotice } from '@/components/admin/pricing/usePricingCommand';
import { connectionCall } from '@/lib/provider-connections-call';
import {
  type ConnectionStart,
  type ProviderConnection,
  type YouTubeTestResult,
  formatWhen,
  problemText,
  statusLabel,
} from '@/lib/provider-connections-client';
import { Youtube } from 'lucide-react';
import { useCallback, useEffect, useId, useState } from 'react';
import { isSafeAuthorizationUrl, navigateTo } from './navigate';

const tones = { CONNECTED: 'ok', NEEDS_REPAIR: 'bad', REVOKED: 'muted' } as const;

function count(value: number | null): string {
  return value === null ? 'Hidden' : value.toLocaleString('en-IN');
}

export function YouTubeConnectionPanel() {
  const titleId = useId();
  const [connection, setConnection] = useState<ProviderConnection | null | undefined>(undefined);
  const [notice, setNotice] = useState<PricingNotice | null>(null);
  const [busy, setBusy] = useState<'connect' | 'test' | 'disconnect' | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [result, setResult] = useState<YouTubeTestResult | null>(null);

  const refresh = useCallback(async () => {
    const list = await connectionCall<ProviderConnection[]>('GET', '');
    if (!list.ok) {
      // Not signed in as a customer yet is a normal first state; the Facebook section already explains it.
      setConnection(null);
      return;
    }
    const live = (Array.isArray(list.data) ? list.data : []).find(
      (item) => item.provider === 'youtube' && item.status !== 'REVOKED'
    );
    setConnection(live ?? null);
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function connect() {
    setBusy('connect');
    setNotice(null);
    const started = await connectionCall<ConnectionStart>('POST', '/youtube/start', {});
    if (started.ok && isSafeAuthorizationUrl(started.data?.authorizationUrl)) {
      navigateTo(started.data.authorizationUrl);
      return;
    }
    setNotice({
      kind: 'error',
      text: started.ok
        ? 'Google could not be opened. Nothing was connected. Try again shortly.'
        : problemText(started.problem),
    });
    setBusy(null);
  }

  async function test() {
    if (!connection) return;
    setBusy('test');
    setNotice(null);
    const read = await connectionCall<YouTubeTestResult>('POST', `/youtube/${connection.id}/test`, {});
    if (read.ok) {
      setResult(read.data);
      setNotice({
        kind: 'success',
        text: `Connection works. WAOOAW read the latest videos of ${read.data.channelName}.`,
      });
    } else {
      setResult(null);
      setNotice({ kind: 'error', text: problemText(read.problem) });
    }
    await refresh();
    setBusy(null);
  }

  async function disconnect() {
    if (!connection) return;
    setBusy('disconnect');
    setNotice(null);
    const removed = await connectionCall<unknown>('POST', `/youtube/${connection.id}/revoke`, {});
    if (removed.ok) {
      setResult(null);
      setConfirming(false);
      setNotice({ kind: 'success', text: 'YouTube disconnected. WAOOAW deleted its stored access.' });
      await refresh();
    } else {
      setNotice({ kind: 'error', text: problemText(removed.problem) });
    }
    setBusy(null);
  }

  if (connection === undefined) return null;
  const needsRepair = connection?.status === 'NEEDS_REPAIR';

  return (
    <section aria-labelledby={titleId} className="workbench-section connections-card">
      <header className="connections-card-heading">
        <div>
          <h2 id={titleId}>
            <Youtube aria-hidden="true" size={20} /> YouTube
          </h2>
          <p className="workbench-hint">
            {connection ? connection.accountName : 'Connect your channel so WAOOAW can see how your videos perform.'}
          </p>
        </div>
        {connection ? (
          <span className="status-label providers-chip" data-tone={tones[connection.status]}>
            {statusLabel[connection.status]}
          </span>
        ) : null}
      </header>
      {connection ? (
        <>
          <p>
            {needsRepair
              ? 'Google no longer accepts this connection. Reconnect to let WAOOAW read your videos again.'
              : 'WAOOAW can read your channel and video numbers. It cannot post or change anything on YouTube.'}
          </p>
          <dl className="connections-facts">
            <div>
              <dt>Connected on</dt>
              <dd>{formatWhen(connection.connectedAt)}</dd>
            </div>
            <div>
              <dt>Last checked</dt>
              <dd>{formatWhen(connection.lastVerifiedAt)}</dd>
            </div>
          </dl>
        </>
      ) : null}
      <PricingMessage message={notice} />
      <div className="workbench-actions">
        {!connection || needsRepair ? (
          <button className="primary-command" disabled={busy !== null} onClick={() => void connect()} type="button">
            {busy === 'connect' ? 'Opening Google...' : needsRepair ? 'Reconnect YouTube' : 'Connect YouTube'}
          </button>
        ) : (
          <button className="primary-command" disabled={busy !== null} onClick={() => void test()} type="button">
            {busy === 'test' ? 'Checking...' : 'Test connection'}
          </button>
        )}
        {connection && !confirming ? (
          <button className="secondary-link" onClick={() => setConfirming(true)} type="button">
            Disconnect
            <span className="visually-hidden"> YouTube</span>
          </button>
        ) : null}
        {connection && confirming ? (
          <>
            <button
              className="primary-command"
              disabled={busy !== null}
              onClick={() => void disconnect()}
              type="button"
            >
              {busy === 'disconnect' ? 'Disconnecting...' : 'Confirm disconnect'}
            </button>
            <button
              className="secondary-link"
              disabled={busy !== null}
              onClick={() => setConfirming(false)}
              type="button"
            >
              Cancel
            </button>
          </>
        ) : null}
      </div>
      {result ? (
        <div>
          <h3>Latest {result.videos.length} videos</h3>
          {result.videos.length === 0 ? <p className="workbench-hint">This channel has no videos yet.</p> : null}
          <ol aria-label="Latest videos" className="connections-list">
            {result.videos.map((video) => (
              <li key={video.videoId}>
                <strong>{video.title}</strong>
                <p className="workbench-hint">
                  {video.publishedAt ? formatWhen(video.publishedAt) : 'Date not available'}
                  {video.excerpt ? ` - ${video.excerpt}` : ''}
                </p>
                <p>
                  Views {count(video.views)} - Likes {count(video.likes)} - Comments {count(video.comments)}
                </p>
              </li>
            ))}
          </ol>
        </div>
      ) : null}
    </section>
  );
}
