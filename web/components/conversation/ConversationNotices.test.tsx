// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R011
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q3
// Constitutional basis: C-001, C-049, C-059

import { act, fireEvent, render, screen } from '@testing-library/react';
import { postConversationNotice, setCelebrations } from '@/lib/conversation/notices';
import { CelebrationSwitch, ConversationNotices } from './ConversationNotices';

function mockMotion(reduce: boolean) {
  window.matchMedia = jest.fn().mockImplementation((query: string) => ({
    matches: reduce && query.includes('reduce'),
    media: query,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  })) as never;
}

describe('ConversationNotices', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.lang = 'en';
    document.documentElement.removeAttribute('data-motion-choice');
    mockMotion(false);
  });

  it('posts a note even when the customer is not typing, with a button to move on', () => {
    const run = jest.fn();
    render(<ConversationNotices />);

    act(() =>
      postConversationNotice({
        kind: 'saved',
        text: 'Saved: Primary location.',
        action: { label: 'Take me to Offering', run },
      })
    );

    expect(screen.getByRole('article', { name: 'Note from your professional' })).toHaveTextContent(
      'Saved: Primary location.'
    );
    fireEvent.click(screen.getByRole('button', { name: 'Take me to Offering' }));
    expect(run).toHaveBeenCalled();
  });

  it('plays a small animation for a real event, hidden from assistive technology', () => {
    render(<ConversationNotices />);

    act(() => postConversationNotice({ kind: 'section', text: 'Basics is complete.' }));

    const burst = document.querySelector('.notice-burst') as HTMLElement;
    expect(burst).toHaveAttribute('aria-hidden', 'true');
    expect(burst.querySelectorAll('span').length).toBeGreaterThan(0);
  });

  it('plays no animation when celebrations are switched off, but still says it in words', () => {
    render(
      <>
        <CelebrationSwitch />
        <ConversationNotices />
      </>
    );

    fireEvent.click(screen.getByRole('checkbox', { name: 'Celebrations' }));
    act(() => postConversationNotice({ kind: 'all', text: 'All required items are done.' }));

    expect(screen.getByText('All required items are done.')).toBeInTheDocument();
    expect(document.querySelectorAll('.notice-burst span')).toHaveLength(0);
    act(() => setCelebrations(true));
  });

  it('plays no animation under reduced motion, from the system or from the saved choice', () => {
    mockMotion(true);
    const { unmount } = render(<ConversationNotices />);
    act(() => postConversationNotice({ kind: 'connect', text: 'YouTube is connected.' }));
    expect(document.querySelectorAll('.notice-burst span')).toHaveLength(0);
    unmount();

    mockMotion(false);
    document.documentElement.dataset.motionChoice = 'reduce';
    render(<ConversationNotices />);
    act(() => postConversationNotice({ kind: 'connect', text: 'Facebook is connected.' }));
    expect(document.querySelectorAll('.notice-burst span')).toHaveLength(0);
  });

  it('removes the animation after two seconds at most', () => {
    jest.useFakeTimers();
    render(<ConversationNotices />);
    act(() => postConversationNotice({ kind: 'stage', text: 'Stamped.' }));
    expect(document.querySelectorAll('.notice-burst span').length).toBeGreaterThan(0);

    act(() => jest.advanceTimersByTime(2000));

    expect(document.querySelectorAll('.notice-burst span')).toHaveLength(0);
    jest.useRealTimers();
  });
});
