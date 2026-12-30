// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R003
// Constitutional basis: C-059 (Implementation Traceability)

// The top-bar button asks the dock to open or close; the dock tells every listener what state it is in.
export const toggleConversationEvent = 'waooaw:toggle-conversation';
export const conversationStateEvent = 'waooaw:conversation-state';

// WC220 (AI native conversation). The dock owns the conversation; the native page only listens and points.
// - `output.declared` arrives on the same execution stream as every other event and is re-published here for the page.
// - Pointing a piece attaches {outputId, targetId} to the next turn (R013); sending consumes it.
// - Activity tells the page when a message went out and when the professional finished, so it can show the thinking brain.
export const outputDeclaredEvent = 'waooaw:output-declared';
export const pointTargetEvent = 'waooaw:conversation-point';
export const conversationActivityEvent = 'waooaw:conversation-activity';

// `label` and `state` describe the pointed tile for the composer chip (`state` is the piece model's word: WAIT, ASK, SEEN, CHECK,
// TOLD, CONFIRMED or OPTIONAL); both are display facts and the server resolves the target by `targetId` alone.
export type OutputPoint = { outputId: string; targetId: string; label: string; state?: string };
export type PointRelease = 'cleared' | 'sent';
export type PointChange = { target: OutputPoint | null; reason?: PointRelease; pinned?: boolean };
export type ConversationActivity = 'sent' | 'done';

let pointed: OutputPoint | null = null;
// A pin keeps the pointed subject across new messages for this page session only; it is never stored and never sent.
let pinned = false;

// The tab the customer is looking at on the native page; the dock sends it with each turn (R060). Null off the native page.
export type NativeTab = 'INDUCT' | 'GOALS' | 'OPERATIONS';
let activeTab: NativeTab | null = null;
export const currentActiveTab = (): NativeTab | null => activeTab;
export function setActiveTab(tab: NativeTab | null): void {
  activeTab = tab;
}

// The native page asks the dock to send one turn in the customer's name through the same send path as typing (R034): the
// customer's explicit words, never a hidden call. The dock decides whether it can send now.
export const turnRequestEvent = 'waooaw:conversation-turn-request';
export type TurnRequest = { text: string; pointTarget?: OutputPoint };
export function requestConversationTurn(request: TurnRequest): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<TurnRequest>(turnRequestEvent, { detail: request }));
}

export function currentPointTarget(): OutputPoint | null {
  return pointed;
}

export const isPointPinned = (): boolean => pinned;

export function setPointTarget(target: OutputPoint | null, reason?: PointRelease): void {
  if (target === null && reason === 'sent' && pinned) return;
  if (!target || target.outputId !== pointed?.outputId || target.targetId !== pointed?.targetId) pinned = false;
  pointed = target;
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<PointChange>(pointTargetEvent, { detail: { target, reason, pinned } }));
}

export function setPointPinned(value: boolean): void {
  if (!pointed) return;
  pinned = value;
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<PointChange>(pointTargetEvent, { detail: { target: pointed, pinned } }));
}

export function publishOutputDeclared(payload: unknown): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<unknown>(outputDeclaredEvent, { detail: payload }));
}

export function publishConversationActivity(activity: ConversationActivity): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<ConversationActivity>(conversationActivityEvent, { detail: activity }));
}

function subscribe<T>(name: string, listener: (detail: T) => void): () => void {
  const handler = (event: Event) => listener((event as CustomEvent<T>).detail);
  window.addEventListener(name, handler);
  return () => window.removeEventListener(name, handler);
}

export const subscribeOutputDeclared = (listener: (payload: unknown) => void) =>
  subscribe(outputDeclaredEvent, listener);
export const subscribePointTarget = (listener: (change: PointChange) => void) => subscribe(pointTargetEvent, listener);
export const subscribeConversationActivity = (listener: (activity: ConversationActivity) => void) =>
  subscribe(conversationActivityEvent, listener);
export const subscribeTurnRequest = (listener: (request: TurnRequest) => void) => subscribe(turnRequestEvent, listener);

// The conversation can offer to connect our own Google page when the owner asks about it (WC220-R067); the page then shows the
// invitation in full. The owner still chooses on the page: nothing is connected by this event.
export const connectionOfferEvent = 'waooaw:connection-offer';
export type ConnectionOffer = { provider: 'GOOGLE' };
export function requestConnectionOffer(provider: ConnectionOffer['provider'] = 'GOOGLE'): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<ConnectionOffer>(connectionOfferEvent, { detail: { provider } }));
}
export const subscribeConnectionOffer = (listener: (offer: ConnectionOffer) => void) =>
  subscribe(connectionOfferEvent, listener);

// The owner's own words, announced once the dock has sent them, so the native page can notice a plain request ("Can I connect my
// Google page?") and show the invitation straight away. The page only reads it; nothing is sent or connected by this event.
export const ownerMessageEvent = 'waooaw:owner-message';
export function publishOwnerMessage(text: string): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent<string>(ownerMessageEvent, { detail: text }));
}
export const subscribeOwnerMessage = (listener: (text: string) => void) => subscribe(ownerMessageEvent, listener);
