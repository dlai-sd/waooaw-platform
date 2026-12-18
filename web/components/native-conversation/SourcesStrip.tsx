// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { BookOpenCheck, CircleSlash, LoaderCircle, PlugZap } from 'lucide-react';
import type { NativeCopy } from '@/lib/native-conversation/copy';
import { type SourceState, type SourceStatus, sourceLine } from '@/lib/native-conversation/sources';

type Props = {
  copy: NativeCopy;
  locale: string;
  // The sources the server declared; absent or empty draws nothing of its own.
  sources: readonly SourceStatus[];
  // Our Google page is connected, read-only: it is a source even when the server's list does not name it.
  googleConnected: boolean;
};

const ICON: Record<SourceState, typeof BookOpenCheck> = {
  READ: BookOpenCheck,
  CONNECTED: PlugZap,
  BLOCKED: CircleSlash,
  NOT_READ: CircleSlash,
  READING: LoaderCircle,
};

// One plain line for each place I read from. Shown only when there is something true to say, and read out as a plain list. It carries
// no action: the card that invites us to connect and the conversation are where we act.
export function SourcesStrip({ copy, locale, sources, googleConnected }: Props) {
  const serverSaysConnected = sources.some((source) => source.state === 'CONNECTED');
  const lines: { key: string; state: SourceState; text: string }[] = [
    ...(googleConnected && !serverSaysConnected
      ? [{ key: 'google-connected', state: 'CONNECTED' as const, text: copy.googleConnectedTitle }]
      : []),
    ...sources.map((source) => ({ key: source.sourceId, state: source.state, text: sourceLine(copy, source, locale) })),
  ];
  if (!lines.length) return null;
  return (
    <section aria-labelledby="nt-see-h" className="nt-see">
      <h2 id="nt-see-h">{copy.seeTitle}</h2>
      <ul aria-label={copy.sourcesLabel}>
        {lines.map((line) => {
          const Icon = ICON[line.state];
          return (
            <li className={`nt-src ${line.state.toLowerCase()}`} key={line.key}>
              <Icon aria-hidden="true" size={18} />
              <span>{line.text}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
