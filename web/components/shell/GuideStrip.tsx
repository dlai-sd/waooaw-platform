'use client';

// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R006
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M4
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { Sparkles } from 'lucide-react';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { guideCardFor, type GuideCardKey } from '@/lib/guide-cards';
import type { Messages } from '@/lib/i18n';
import { useLayoutChoice } from './LayoutChoice';

export type GuideMessages = Pick<Messages, 'guideHide' | 'guideLabel' | 'guideShow' | GuideCardKey>;

const hiddenKey = (card: GuideCardKey) => `waooaw:guide-hidden:${card}`;

// A short written card for the screen. It never blocks the page, can be hidden and brought back, and is absent when the
// person chose to hear from the agent only.
export function GuideStrip({ messages }: { messages: GuideMessages }) {
  const pathname = usePathname() ?? '';
  const { voice } = useLayoutChoice();
  const card = guideCardFor(pathname);
  const [hidden, setHidden] = useState<boolean | null>(null);

  useEffect(() => {
    setHidden(card ? localStorage.getItem(hiddenKey(card)) === 'true' : null);
  }, [card]);

  if (!card || voice === 'agent' || hidden === null) return null;

  function choose(value: boolean) {
    if (!card) return;
    if (value) localStorage.setItem(hiddenKey(card), 'true');
    else localStorage.removeItem(hiddenKey(card));
    setHidden(value);
  }

  if (hidden) {
    return (
      <button className="guide-restore" onClick={() => choose(false)} type="button">
        {messages.guideShow}
      </button>
    );
  }
  return (
    <aside aria-label={messages.guideLabel} className="guide-strip">
      <Sparkles aria-hidden="true" className="guide-strip-mark" size={20} />
      <div className="guide-strip-text">
        <small>{messages.guideLabel}</small>
        <p>{messages[card]}</p>
      </div>
      <div className="guide-strip-actions">
        <button onClick={() => choose(true)} type="button">
          {messages.guideHide}
        </button>
      </div>
    </aside>
  );
}
