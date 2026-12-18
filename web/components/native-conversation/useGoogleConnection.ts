'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { useCallback, useEffect, useRef, useState } from 'react';
import { requestConnectionOffer, subscribeConnectionOffer, subscribeOwnerMessage } from '@/lib/conversation-events';
import { asksToConnectGoogle } from '@/lib/native-conversation/connection-offer';
import {
  type GoogleProblem,
  type GoogleState,
  loadGoogleState,
  rememberDismissed,
  startGoogleConnect,
  wasDismissed,
} from '@/lib/native-conversation/google-connection';

export type GoogleConnection = {
  state: GoogleState;
  // "Not now" was chosen in this session: the invitation is then a quiet link and never a card again.
  dismissed: boolean;
  // The owner asked in the conversation, so the invitation is shown in full on whichever tab is open.
  asked: boolean;
  starting: boolean;
  problem: GoogleProblem | null;
  connect: () => void;
  dismiss: () => void;
  // The server said the owner is asking to connect (`offerConnection`): shown once for each turn, never after "Not now", never when
  // already connected. It only shows the card; nothing is connected until the owner presses the button.
  offerOnce: (turnKey: string) => void;
};

// The state of our Google connection, read from the delivered connections list, read again whenever the owner comes back to the page
// (the connect flow leaves for Google's own screen). Reading never blocks anything: unknown is treated as not connected.
export function useGoogleConnection(enabled = true): GoogleConnection {
  const [state, setState] = useState<GoogleState>({ link: 'unknown', offered: true });
  const [dismissed, setDismissed] = useState(false);
  const [asked, setAsked] = useState(false);
  const [starting, setStarting] = useState(false);
  const [problem, setProblem] = useState<GoogleProblem | null>(null);
  const latest = useRef({ link: state.link, dismissed, enabled });
  latest.current = { link: state.link, dismissed, enabled };
  const offeredTurns = useRef(new Set<string>());
  useEffect(() => {
    if (!enabled) return undefined;
    let live = true;
    setDismissed(wasDismissed());
    const read = () => {
      void loadGoogleState().then((next) => {
        // A read that could not be made says nothing: what was known stays.
        if (live) setState((current) => (next.link === 'unknown' ? { ...current, offered: next.offered } : next));
      });
    };
    const again = () => {
      if (document.visibilityState === 'visible') read();
    };
    read();
    document.addEventListener('visibilitychange', again);
    window.addEventListener('focus', read);
    const unsubscribe = subscribeConnectionOffer(() => setAsked(true));
    // The owner's plain request in their own words brings the card back; it connects nothing.
    const unsubscribeMessage = subscribeOwnerMessage((text) => {
      if (latest.current.link !== 'connected' && asksToConnectGoogle(text)) requestConnectionOffer('GOOGLE');
    });
    return () => {
      live = false;
      document.removeEventListener('visibilitychange', again);
      window.removeEventListener('focus', read);
      unsubscribe();
      unsubscribeMessage();
    };
  }, [enabled]);

  const offerOnce = useCallback((turnKey: string) => {
    const { link, dismissed: skipped, enabled: on } = latest.current;
    if (!on || link === 'connected' || skipped || offeredTurns.current.has(turnKey)) return;
    offeredTurns.current.add(turnKey);
    requestConnectionOffer('GOOGLE');
  }, []);

  const connect = useCallback(() => {
    setStarting(true);
    setProblem(null);
    void startGoogleConnect().then((result) => {
      if (result.ok) return;
      setProblem(result.problem);
      setStarting(false);
    });
  }, []);

  const dismiss = useCallback(() => {
    rememberDismissed();
    setDismissed(true);
    setAsked(false);
  }, []);

  return { state, dismissed, asked, starting, problem, connect, dismiss, offerOnce };
}
