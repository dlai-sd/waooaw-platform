'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R011
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q3
// Constitutional basis: C-001, C-049, C-059
// The notices of this visit, shown at the end of the conversation, the small animation that goes with them, and the switch
// that turns the animation off. The animation lasts at most two seconds, plays no sound, and lives inside the conversation
// panel, which sits below the top bar, so it can never cover Emergency Stop.

import { useEffect, useState, useSyncExternalStore } from 'react';
import {
  celebrationsOn,
  NOTICE_GLYPHS,
  prefersReducedMotion,
  setCelebrations,
  subscribeCelebrations,
  subscribeNotices,
  type ConversationNotice,
} from '@/lib/conversation/notices';
import { useExperienceCopy } from '@/lib/workbench/experience-copy';

type Burst = { id: string; items: { glyph: string; left: number; drift: number; turn: number }[] };

export function CelebrationSwitch() {
  const copy = useExperienceCopy();
  const on = useSyncExternalStore(subscribeCelebrations, celebrationsOn, () => true);
  return (
    <label className="celebration-switch">
      <input checked={on} onChange={(event) => setCelebrations(event.target.checked)} type="checkbox" />
      {copy.celebrations}
    </label>
  );
}

export function ConversationNotices() {
  const [notices, setNotices] = useState<ConversationNotice[]>([]);
  const [bursts, setBursts] = useState<Burst[]>([]);

  useEffect(
    () =>
      subscribeNotices((notice) => {
        setNotices((current) => [...current, notice].slice(-6));
        if (!celebrationsOn() || prefersReducedMotion()) return;
        const glyphs = NOTICE_GLYPHS[notice.kind];
        const items = Array.from({ length: 8 }, (_, index) => ({
          glyph: glyphs[index % glyphs.length],
          left: 15 + ((index * 37) % 70),
          drift: ((index * 53) % 120) - 60,
          turn: ((index * 29) % 50) - 25,
        }));
        setBursts((current) => [...current, { id: notice.id, items }]);
        window.setTimeout(() => setBursts((current) => current.filter((burst) => burst.id !== notice.id)), 2000);
      }),
    []
  );

  return (
    <>
      {notices.map((notice) => (
        <article
          aria-label="Note from your professional"
          className="conversation-message message-notice"
          data-kind={notice.kind}
          key={notice.id}
        >
          <span aria-hidden="true" className="notice-glyph">
            {NOTICE_GLYPHS[notice.kind][0]}
          </span>
          <div>
            <p>{notice.text}</p>
            {notice.action ? (
              <button className="retry-command" onClick={notice.action.run} type="button">
                {notice.action.label}
              </button>
            ) : null}
          </div>
        </article>
      ))}
      <div aria-hidden="true" className="notice-burst">
        {bursts.flatMap((burst) =>
          burst.items.map((item, index) => (
            <span
              // biome-ignore lint/suspicious/noArrayIndexKey: a fixed short list of decorative glyphs
              key={`${burst.id}-${index}`}
              style={
                {
                  '--burst-left': `${item.left}%`,
                  '--burst-drift': `${item.drift}px`,
                  '--burst-turn': `${item.turn}deg`,
                } as React.CSSProperties
              }
            >
              {item.glyph}
            </span>
          ))
        )}
      </div>
    </>
  );
}
