'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { prefersReducedMotion } from '@/lib/conversation/notices';

// Motion helpers shared by the puzzle. Every one of them does nothing visible under reduced motion, and the state change
// the motion would have shown happens at once.

export const motionAllowed = (): boolean => !prefersReducedMotion();

export function composerField(): HTMLElement | null {
  return (
    document.querySelector<HTMLElement>('#persistent-conversation .conversation-composer textarea') ??
    document.querySelector<HTMLElement>('#persistent-conversation textarea')
  );
}

// The box asks for the first note: the conversation opens and its field is lit for a moment.
export function inviteComposer(): void {
  window.dispatchEvent(new CustomEvent('waooaw:open-conversation', { detail: {} }));
  window.setTimeout(() => {
    const field = composerField();
    if (!field) return;
    field.focus();
    const frame = field.closest<HTMLElement>('.conversation-composer') ?? field;
    frame.classList.remove('nt-attn');
    void frame.offsetWidth;
    frame.classList.add('nt-attn');
    window.setTimeout(() => frame.classList.remove('nt-attn'), 2400);
  }, 0);
}

export const wait = (milliseconds: number) => new Promise<void>((resolve) => window.setTimeout(resolve, milliseconds));

type Flight = { from: HTMLElement; to: Element; number: string; label: string; text: string };

// The answer travels from the conversation as a numbered card, rolls over, and fits into the raised piece.
export function flyAnswerCard({ from, to, number, label, text }: Flight): Promise<void> {
  const start = from.getBoundingClientRect();
  const end = to.getBoundingClientRect();
  const width = 210;
  const height = 70;
  const card = document.createElement('div');
  card.className = 'nt-card';
  card.setAttribute('aria-hidden', 'true');
  const no = document.createElement('b');
  no.textContent = number;
  const body = document.createElement('span');
  const small = document.createElement('small');
  small.textContent = label;
  body.append(small, document.createTextNode(text.length > 52 ? `${text.slice(0, 50)}…` : text));
  card.append(no, body);
  card.style.width = `${width}px`;
  card.style.height = `${height}px`;
  document.body.appendChild(card);
  if (typeof card.animate !== 'function') {
    card.remove();
    return Promise.resolve();
  }
  const sx = start.left + 24;
  const sy = start.top - 10;
  const tx = end.left + end.width / 2 - width / 2;
  const ty = end.top + end.height / 2 - height / 2;
  const mx = (sx + tx) / 2;
  const my = Math.min(sy, ty) - 120;
  const at = (x: number, y: number, rotateY: number, rotateZ: number, scale: number) =>
    `perspective(700px) translate(${x}px, ${y}px) rotateY(${rotateY}deg) rotateZ(${rotateZ}deg) scale(${scale})`;
  const animation = card.animate(
    [
      { transform: at(sx, sy, 0, -10, 0.7), opacity: 0 },
      { transform: at(sx + (mx - sx) * 0.5, sy + (my - sy) * 0.6, 270, -22, 1.05), opacity: 1, offset: 0.3 },
      { transform: at(mx, my, 540, 12, 1.1), opacity: 1, offset: 0.6 },
      { transform: at(tx, ty, 720, 0, 1), opacity: 1 },
    ],
    { duration: 1100, easing: 'cubic-bezier(.35,.6,.25,1)' }
  );
  return new Promise((resolve) => {
    const finish = () => {
      card.remove();
      resolve();
    };
    animation.onfinish = finish;
    animation.oncancel = finish;
  });
}
