'use client';

// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R003
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M2, M3
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)

import { MessageSquare, PanelBottom, PanelRight } from 'lucide-react';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { conversationStateEvent, toggleConversationEvent } from '@/lib/conversation-events';
import type { Messages } from '@/lib/i18n';
import { commitLayout } from '@/lib/skin';
import { useLayoutChoice } from './LayoutChoice';

export type LayoutToggleMessages = Pick<Messages, 'conversation' | 'dockBottom' | 'dockLabel' | 'dockRight'>;

// Two buttons in the top bar, in the way of an editor's layout toggles: show or hide the conversation, and move it
// between the right and the bottom. They change nothing a person cannot also change in My look and feel.
export function LayoutToggles({ messages }: { messages: LayoutToggleMessages }) {
  const { dock, voice } = useLayoutChoice();
  const pathname = usePathname() ?? '';
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(localStorage.getItem('waooaw:conversation-open') === 'true');
    function sync(event: Event) {
      setOpen(Boolean((event as CustomEvent<boolean>).detail));
    }
    window.addEventListener(conversationStateEvent, sync);
    return () => window.removeEventListener(conversationStateEvent, sync);
  }, []);

  if (voice === 'guide') return null;
  // The workbench of a professional keeps its own right-hand rail, so the move button waits there.
  const moveLocked = /^\/relationships\/[^/]+/.test(pathname);
  const where = dock === 'bottom' ? messages.dockBottom : messages.dockRight;
  return (
    <div className="layout-tools">
      <button
        aria-label={messages.conversation}
        aria-pressed={open}
        className="icon-command"
        onClick={() => window.dispatchEvent(new CustomEvent(toggleConversationEvent))}
        title={messages.conversation}
        type="button"
      >
        <MessageSquare aria-hidden="true" size={19} />
      </button>
      <button
        aria-label={`${messages.dockLabel}: ${where}`}
        className="icon-command layout-move"
        disabled={moveLocked}
        onClick={() => commitLayout({ dock: dock === 'bottom' ? 'right' : 'bottom' })}
        title={`${messages.dockLabel}: ${where}`}
        type="button"
      >
        {dock === 'bottom' ? <PanelBottom aria-hidden="true" size={19} /> : <PanelRight aria-hidden="true" size={19} />}
      </button>
    </div>
  );
}
