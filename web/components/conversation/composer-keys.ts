// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows K-01, G-11, G-14
// Constitutional basis: C-059 (Implementation Traceability)
// One keyboard rule for every message box of the portal (the conversation and the Guide), as in the wireframe: Enter sends;
// Shift+Enter and Alt+Enter start a new line; nothing is sent while an input method editor is composing (Hindi, Marathi).

import type { KeyboardEvent } from 'react';

export interface ComposerKeyTarget {
  /** What is in the box now. */
  value: string;
  /** Replaces what is in the box. */
  setValue: (next: string) => void;
  /** Sends what is in the box; called only when there is text. */
  send: () => void;
}

/** True while an input method editor is choosing characters; its Enter confirms a word and must never send. */
export function isComposing(event: KeyboardEvent<HTMLTextAreaElement>): boolean {
  return event.nativeEvent.isComposing === true || event.keyCode === 229;
}

export function handleComposerKey(event: KeyboardEvent<HTMLTextAreaElement>, target: ComposerKeyTarget): void {
  if (event.key !== 'Enter' || isComposing(event)) return;
  if (event.altKey) {
    // A plain text box ignores Alt+Enter, so the new line is put in at the caret and the caret stays after it.
    event.preventDefault();
    const field = event.currentTarget;
    const start = field.selectionStart ?? target.value.length;
    const end = field.selectionEnd ?? start;
    target.setValue(`${target.value.slice(0, start)}\n${target.value.slice(end)}`);
    requestAnimationFrame(() => field.setSelectionRange(start + 1, start + 1));
    return;
  }
  if (event.shiftKey) return;
  event.preventDefault();
  if (target.value.trim()) target.send();
}
