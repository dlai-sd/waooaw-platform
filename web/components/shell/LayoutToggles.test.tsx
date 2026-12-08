// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R003, WC202-R009
// Constitutional basis: C-001 (Human Override), C-059 (Implementation Traceability)

import { act, fireEvent, render, screen } from '@testing-library/react';
import { conversationStateEvent, toggleConversationEvent } from '@/lib/conversation-events';
import { getMessages } from '@/lib/i18n';
import { LayoutChoiceProvider } from './LayoutChoice';
import { LayoutToggles } from './LayoutToggles';

let pathname = '/marketplace';
jest.mock('next/navigation', () => ({ usePathname: () => pathname }));

const messages = getMessages('en');

function renderToggles(layout: Parameters<typeof LayoutChoiceProvider>[0]['initial'] = {}) {
  return render(
    <div className="app-shell" data-skin="pulse">
      <LayoutChoiceProvider initial={layout}>
        <LayoutToggles messages={messages} />
      </LayoutChoiceProvider>
    </div>
  );
}

describe('LayoutToggles', () => {
  beforeEach(() => {
    pathname = '/marketplace';
    localStorage.clear();
    document.cookie = 'waooaw-dock=; Path=/; Max-Age=0';
  });

  it('shows the conversation state and asks the dock to open or close', () => {
    localStorage.setItem('waooaw:conversation-open', 'true');
    const asked = jest.fn();
    window.addEventListener(toggleConversationEvent, asked);
    renderToggles();
    const toggle = screen.getByRole('button', { name: messages.conversation });
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(toggle);
    expect(asked).toHaveBeenCalledTimes(1);
    act(() => {
      window.dispatchEvent(new CustomEvent(conversationStateEvent, { detail: false }));
    });
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    window.removeEventListener(toggleConversationEvent, asked);
  });

  it('moves the dock between right and bottom, and every part of the screen hears it', () => {
    const { container } = renderToggles();
    const move = screen.getByRole('button', { name: `${messages.dockLabel}: ${messages.dockRight}` });
    fireEvent.click(move);
    expect((container.querySelector('.app-shell') as HTMLElement).dataset.dock).toBe('bottom');
    expect(screen.getByRole('button', { name: `${messages.dockLabel}: ${messages.dockBottom}` })).toBeInTheDocument();
    expect(document.cookie).toContain('waooaw-dock=bottom');
    fireEvent.click(screen.getByRole('button', { name: `${messages.dockLabel}: ${messages.dockBottom}` }));
    expect((container.querySelector('.app-shell') as HTMLElement).dataset.dock).toBe('right');
  });

  it('leaves the workbench of a professional on its own right-hand rail', () => {
    pathname = '/relationships/abc';
    renderToggles();
    expect(screen.getByRole('button', { name: `${messages.dockLabel}: ${messages.dockRight}` })).toBeDisabled();
  });

  it('is absent when the person chose to hear from the guide only', () => {
    renderToggles({ voice: 'guide' });
    expect(screen.queryByRole('button', { name: messages.conversation })).not.toBeInTheDocument();
  });
});
