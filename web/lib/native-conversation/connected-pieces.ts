// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101
'use client';

import type { PuzzlePiece } from '@/lib/puzzle/declaration';
import type { SourceStatus } from './sources';

// A piece whose declaration says `connectsVia: "google"` lights up when that source is connected, and snaps in with the celebration
// the first time this happens in a session. Piece ids and labels come only from the declaration; this code names no piece.

const celebratedKey = 'waooaw:native:connected-piece-celebrated';
const connectingKey = 'waooaw:native:connecting';

// A source answers to the way a piece names it: the same id, or the id followed by a detail ("google:page").
function answersTo(source: SourceStatus, via: string): boolean {
  const id = source.sourceId.toLowerCase();
  return id === via || (id.startsWith(via) && /^[:._-]/.test(id.slice(via.length)));
}

export const sourceIsConnected = (sources: readonly SourceStatus[] | undefined, via: string): boolean =>
  (sources ?? []).some((source) => source.state === 'CONNECTED' && answersTo(source, via));

// The server names the source in some state: so "not connected yet" is something it said and not something it left out.
export const sourceIsPresent = (sources: readonly SourceStatus[] | undefined, via: string): boolean =>
  (sources ?? []).some((source) => answersTo(source, via));

// `linkConnected` is the delivered connection list saying our Google page is connected; it lights the piece as soon as it is read,
// before the next outputs answer carries the source.
export function connectedPieceIds(
  pieces: readonly PuzzlePiece[],
  sources: readonly SourceStatus[] | undefined,
  linkConnected: boolean
): string[] {
  return pieces
    .filter(
      (piece) =>
        piece.connectsVia &&
        (sourceIsConnected(sources, piece.connectsVia) || (piece.connectsVia === 'google' && linkConnected))
    )
    .map((piece) => piece.pieceId);
}

// True when this page has seen a connectable piece that is plainly not connected yet: the delivered list says none, or the server named
// the source in another state. That is the before of a "turned connected".
export function connectablePieceNotConnected(
  pieces: readonly PuzzlePiece[],
  sources: readonly SourceStatus[] | undefined,
  link: string
): boolean {
  const connectable = pieces.filter((piece) => piece.connectsVia);
  if (!connectable.length || connectedPieceIds(pieces, sources, link === 'connected').length) return false;
  return (
    link === 'none' ||
    link === 'repair' ||
    connectable.some((piece) => sourceIsPresent(sources, piece.connectsVia as string))
  );
}

export function wasCelebrated(): boolean {
  try {
    return window.sessionStorage.getItem(celebratedKey) === '1';
  } catch {
    return false;
  }
}

export function rememberCelebrated(): void {
  try {
    window.sessionStorage.setItem(celebratedKey, '1');
    window.sessionStorage.removeItem(connectingKey);
  } catch {
    // Without storage the page keeps the fact for as long as it is open.
  }
}

// The owner went to Google's own screen to connect; coming back, the page is new, and this tells it the connection was just made.
export function rememberConnecting(): void {
  try {
    window.sessionStorage.setItem(connectingKey, '1');
  } catch {
    // Without storage the celebration is only seen when the page stays open while connecting.
  }
}

export function wasConnecting(): boolean {
  try {
    return window.sessionStorage.getItem(connectingKey) === '1';
  } catch {
    return false;
  }
}

// The celebration plays once in a session, for a state that turned connected: seen not connected on this page first, or the owner left
// to connect and has come back. A page that opens already connected (a connection made long ago) shows the status line and no show.
export function celebrationDue(input: {
  connectedNow: boolean;
  sawNotConnected: boolean;
  connecting: boolean;
  celebrated: boolean;
}): boolean {
  return input.connectedNow && !input.celebrated && (input.sawNotConnected || input.connecting);
}
