'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R008, WC205-R011
// Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R004, WC199-R005, WC199-R006, WC199-R008, WC199-R013, WC199-R014, WC199-R015
// Constitutional basis: C-026, C-059, C-063

import { Facebook, Instagram, Linkedin, Youtube } from 'lucide-react';
import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { PricingMessage, type PricingNotice } from '@/components/admin/pricing/usePricingCommand';
import { connectionCall } from '@/lib/provider-connections-call';
import {
  formatWhen,
  problemText,
  statusLabel,
  type ConnectionStart,
  type ProviderConnection,
  type SocialPlatform,
  type SocialPost,
  type SocialTestResult,
  type YouTubePublicResult,
} from '@/lib/provider-connections-client';
import { postConversationNotice } from '@/lib/conversation/notices';
import { fill, useExperienceCopy } from '@/lib/workbench/experience-copy';
import type { ExperienceCopy } from '@/lib/workbench/experience-copy.en';
import { isSafeAuthorizationUrl, navigateTo } from './navigate';

const icons = { facebook: Facebook, instagram: Instagram, youtube: Youtube, linkedin: Linkedin } as const;
const tones = { CONNECTED: 'ok', EXPIRING: 'bad', NEEDS_REPAIR: 'bad', REVOKED: 'muted' } as const;

const copy: Record<string, { idle: string; connected: string; noun: [string, string] }> = {
  facebook: {
    idle: 'Connect your Facebook Page so your agent can publish posts you approve and see how they perform.',
    connected: 'WAOOAW publishes only the posts you approve, and reads how your Page posts perform.',
    noun: ['post', 'posts'],
  },
  instagram: {
    idle: 'Instagram is read through your Facebook Page. Connect the Page first.',
    connected: 'WAOOAW reads your Instagram posts through your connected Facebook Page.',
    noun: ['post', 'posts'],
  },
  youtube: {
    idle: 'Connect your channel so WAOOAW can see how your videos perform.',
    connected:
      'WAOOAW can read your channel and video numbers. For now it only views; posting would be a separate permission you approve later.',
    noun: ['video', 'videos'],
  },
  linkedin: {
    idle: 'Connect LinkedIn so your agent can share posts you approve.',
    connected:
      'WAOOAW shares only the posts you approve. LinkedIn does not give post numbers without its own partner approval.',
    noun: ['post', 'posts'],
  },
};

function numbers(post: SocialPost): string {
  const parts: string[] = [];
  const add = (label: string, value: number | null) => {
    if (value !== null) parts.push(`${label} ${value.toLocaleString('en-IN')}`);
  };
  add('Views', post.views);
  add('Likes', post.likes);
  add('Comments', post.comments);
  add('Shares', post.shares);
  return parts.length > 0 ? parts.join(' - ') : 'The platform shares no numbers for this one';
}

function PostList({ posts, noun }: { posts: SocialPost[]; noun: [string, string] }) {
  return (
    <div>
      <h3>
        Latest {posts.length} {posts.length === 1 ? noun[0] : noun[1]}
      </h3>
      {posts.length === 0 ? <p className="workbench-hint">Nothing has been posted here yet.</p> : null}
      <ol aria-label={`Latest ${noun[1]}`} className="connections-list">
        {posts.map((post) => (
          <li key={post.postId}>
            <strong>{post.title}</strong>
            <p className="workbench-hint">
              {post.publishedAt ? formatWhen(post.publishedAt) : 'Date not available'}
              {post.excerpt ? ` - ${post.excerpt}` : ''}
            </p>
            <p>{numbers(post)}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}

function PublicYouTubeLookup() {
  const inputId = useId();
  const [channel, setChannel] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<PricingNotice | null>(null);
  const [result, setResult] = useState<YouTubePublicResult | null>(null);

  async function look() {
    setBusy(true);
    setNotice(null);
    const read = await connectionCall<YouTubePublicResult>('POST', '/youtube/public', { channel });
    if (read.ok) setResult(read.data);
    else {
      setResult(null);
      setNotice({ kind: 'error', text: problemText(read.problem) });
    }
    setBusy(false);
  }

  return (
    <div>
      <label htmlFor={inputId}>See any channel&apos;s public numbers</label>
      <p className="workbench-hint">
        Paste a channel link or @handle. No sign-in needed, and nothing is kept or posted.
      </p>
      <div className="workbench-actions">
        <input
          id={inputId}
          onChange={(event) => setChannel(event.target.value)}
          placeholder="https://www.youtube.com/@yourchannel"
          type="text"
          value={channel}
        />
        <button
          className="secondary-link"
          disabled={busy || channel.trim().length === 0}
          onClick={() => void look()}
          type="button"
        >
          {busy ? 'Looking...' : 'See public numbers'}
        </button>
      </div>
      <PricingMessage message={notice} />
      {result ? (
        <div>
          <p className="workbench-hint">
            {result.channelName}. {result.notice}
          </p>
          <PostList noun={['video', 'videos']} posts={result.posts} />
        </div>
      ) : null}
    </div>
  );
}

type CardProps = {
  platform: SocialPlatform;
  connection: ProviderConnection | undefined;
  onChanged: () => Promise<void>;
  /** WC205-R008: the journey version says what the professional can see and never does, and shows the brand colour. */
  journey?: boolean;
};

// A switch, not a key map: a "linkedin: 'xxxxxxxxxxxxxx'" entry reads as a client id to the secret scanner.
function seeKeyFor(platform: string): keyof ExperienceCopy {
  switch (platform) {
    case 'instagram':
      return 'accSeeInstagram';
    case 'youtube':
      return 'accSeeYoutube';
    case 'linkedin':
      return 'accSeeLinkedin';
    default:
      return 'accSeeFacebook';
  }
}

function PlatformCard({ platform, connection, onChanged, journey = false }: CardProps) {
  const experience = useExperienceCopy();
  const titleId = useId();
  const Icon = icons[platform.platform as keyof typeof icons] ?? Facebook;
  const words = copy[platform.platform] ?? copy.facebook;
  const shared = platform.platform === 'instagram';
  const [busy, setBusy] = useState<'connect' | 'test' | 'disconnect' | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [notice, setNotice] = useState<PricingNotice | null>(null);
  const [result, setResult] = useState<SocialTestResult | null>(null);

  const canRead = platform.capabilities.includes('readposts');
  const usable = connection?.status === 'CONNECTED' || connection?.status === 'EXPIRING';
  const needsReconnect = connection?.status === 'NEEDS_REPAIR' || connection?.status === 'EXPIRING';
  const available = platform.offered && platform.configured;

  async function connect() {
    setBusy('connect');
    setNotice(null);
    const started = await connectionCall<ConnectionStart>('POST', `/${platform.connectRoute}/start`, {});
    if (started.ok && isSafeAuthorizationUrl(started.data?.authorizationUrl)) {
      navigateTo(started.data.authorizationUrl);
      return;
    }
    setNotice({
      kind: 'error',
      text: started.ok
        ? `${platform.displayName} could not be opened. Nothing was connected. Try again shortly.`
        : problemText(started.problem),
    });
    setBusy(null);
  }

  async function test() {
    if (!connection) return;
    setBusy('test');
    setNotice(null);
    const read = await connectionCall<SocialTestResult>('POST', `/${platform.platform}/${connection.id}/test`, {});
    if (read.ok) {
      setResult(read.data);
      setNotice({
        kind: 'success',
        text: `Connection works. WAOOAW read the latest ${words.noun[1]} of ${read.data.accountName}.`,
      });
    } else {
      setResult(null);
      setNotice({ kind: 'error', text: problemText(read.problem) });
    }
    await onChanged();
    setBusy(null);
  }

  async function disconnect() {
    if (!connection) return;
    setBusy('disconnect');
    setNotice(null);
    const path =
      platform.connectRoute === 'meta' ? `/${connection.id}/revoke` : `/${platform.platform}/${connection.id}/revoke`;
    const removed = await connectionCall<unknown>('POST', path, {});
    if (removed.ok) {
      setResult(null);
      setConfirming(false);
      setNotice({ kind: 'success', text: `${platform.displayName} disconnected. WAOOAW deleted its stored access.` });
      await onChanged();
    } else {
      setNotice({ kind: 'error', text: problemText(removed.problem) });
    }
    setBusy(null);
  }

  return (
    <li>
      <section
        aria-labelledby={titleId}
        className="workbench-section connections-card"
        data-platform={platform.platform}
        data-state={connection ? 'connected' : available ? 'ready' : 'soon'}
      >
        <header className="connections-card-heading">
          <div>
            <h3 id={titleId}>
              <Icon aria-hidden="true" size={20} /> {platform.displayName}
            </h3>
            <p className="workbench-hint">{connection ? connection.accountName : words.idle}</p>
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
              {needsReconnect
                ? connection.status === 'EXPIRING'
                  ? `This ${platform.displayName} access ends soon. Reconnect before it does so nothing is interrupted.`
                  : `${platform.displayName} no longer accepts this connection. Reconnect to continue.`
                : words.connected}
            </p>
            <dl className="connections-facts">
              <div>
                <dt>Connected on</dt>
                <dd>{formatWhen(connection.connectedAt)}</dd>
              </div>
              {canRead ? (
                <div>
                  <dt>Last checked</dt>
                  <dd>{formatWhen(connection.lastVerifiedAt)}</dd>
                </div>
              ) : null}
            </dl>
          </>
        ) : null}
        {!connection && !available ? (
          <p className="workbench-hint">
            {platform.offered
              ? 'Coming soon. WAOOAW is finishing the setup for this one.'
              : `${experience.accSoon}. ${experience.accSoonNote}`}
          </p>
        ) : null}
        {journey && (connection || available) ? (
          <ul aria-label={experience.accSee} className="connections-sees">
            <li data-kind="see">
              <b>{experience.accSee}:</b> {experience[seeKeyFor(platform.platform)]}
            </li>
            <li data-kind="never">
              <b>{experience.accNever}:</b>{' '}
              {platform.platform === 'youtube' ? experience.accNeverYoutube : experience.accNeverPost}
            </li>
          </ul>
        ) : null}
        <PricingMessage message={notice} />
        <div className="workbench-actions">
          {!connection && available ? (
            <button className="primary-command" disabled={busy !== null} onClick={() => void connect()} type="button">
              {busy === 'connect'
                ? 'Opening...'
                : shared
                  ? 'Connect through Facebook'
                  : `Connect ${platform.displayName}`}
            </button>
          ) : null}
          {connection && needsReconnect && available ? (
            <button className="primary-command" disabled={busy !== null} onClick={() => void connect()} type="button">
              {busy === 'connect' ? 'Opening...' : `Reconnect ${platform.displayName}`}
            </button>
          ) : null}
          {connection && usable && canRead ? (
            <button
              className={needsReconnect ? 'secondary-link' : 'primary-command'}
              disabled={busy !== null}
              onClick={() => void test()}
              type="button"
            >
              {busy === 'test' ? 'Checking...' : 'Test connection'}
            </button>
          ) : null}
          {connection && !shared && !confirming ? (
            <button className="secondary-link" onClick={() => setConfirming(true)} type="button">
              Disconnect
              <span className="visually-hidden"> {platform.displayName}</span>
            </button>
          ) : null}
          {connection && !shared && confirming ? (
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
        {result ? <PostList noun={words.noun} posts={result.posts} /> : null}
        {platform.platform === 'youtube' ? <PublicYouTubeLookup /> : null}
      </section>
    </li>
  );
}

/** One card per platform, from the platform list the service declares; a new platform adds a card with no screen change. */
export function SocialAccountsSection({
  staff = false,
  skip = [],
  journey = false,
}: {
  staff?: boolean;
  skip?: string[];
  journey?: boolean;
}) {
  const headingId = useId();
  const experience = useExperienceCopy();
  const known = useRef<Set<string> | null>(null);
  const [platforms, setPlatforms] = useState<SocialPlatform[] | null>(null);
  const [connections, setConnections] = useState<ProviderConnection[]>([]);
  const [failed, setFailed] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [list, live] = await Promise.all([
        connectionCall<SocialPlatform[]>('GET', '/platforms'),
        connectionCall<ProviderConnection[]>('GET', ''),
      ]);
      if (!list.ok || !live.ok || !Array.isArray(list.data)) {
        // Not signed in as a customer yet is a normal first state, so the section simply stays out of the way.
        setFailed(true);
        return;
      }
      setFailed(false);
      setPlatforms(list.data);
      const current = Array.isArray(live.data) ? live.data : [];
      setConnections(current);
      // WC205-R011: a connection that was not there before is a real event, so the professional says so in the conversation.
      const usable = current.filter((item) => item.status === 'CONNECTED');
      if (known.current !== null)
        for (const item of usable) {
          if (!known.current.has(item.id)) {
            const platform = list.data.find((entry) => entry.connectRoute === item.provider);
            postConversationNotice({
              kind: 'connect',
              text: fill(experience.celebrateConnected, { title: platform?.displayName ?? item.provider }),
            });
          }
        }
      known.current = new Set(usable.map((item) => item.id));
    } catch {
      setFailed(true);
    }
  }, [experience.celebrateConnected]);

  useEffect(() => {
    if (!staff) void refresh();
  }, [refresh, staff]);

  if (staff || failed || platforms === null) return null;
  return (
    <section aria-labelledby={headingId} className="workbench-section" data-journey={journey ? 'true' : 'false'}>
      {journey ? (
        <>
          <h2 id={headingId}>{experience.accTitle}</h2>
          <ol className="connections-journey">
            {(
              [
                [experience.accStep1, experience.accStep1Body],
                [experience.accStep2, experience.accStep2Body],
                [experience.accStep3, experience.accStep3Body],
              ] as const
            ).map(([title, body], index) => (
              <li key={title}>
                <span aria-hidden="true">{index + 1}</span>
                <div>
                  <b>{title}</b>
                  <small>{body}</small>
                </div>
              </li>
            ))}
          </ol>
          <p className="workbench-hint">{experience.accTrust}</p>
        </>
      ) : (
        <>
          <h2 id={headingId}>Connect your social accounts</h2>
          <p className="workbench-hint">
            Connect once, in your own words and clicks. WAOOAW keeps the access in a private store, checks it daily, and
            never shows it to your agent. Disconnect any time.
          </p>
        </>
      )}
      <ul aria-label="Social accounts" className="connections-list">
        {platforms
          .filter((platform) => !skip.includes(platform.platform))
          .map((platform) => (
            <PlatformCard
              connection={connections.find(
                (item) => item.provider === platform.connectRoute && item.status !== 'REVOKED'
              )}
              journey={journey}
              key={platform.platform}
              onChanged={refresh}
              platform={platform}
            />
          ))}
      </ul>
    </section>
  );
}
