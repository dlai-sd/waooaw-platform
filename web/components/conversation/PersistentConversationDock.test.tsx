import { conversationStateEvent, toggleConversationEvent } from '@/lib/conversation-events';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import type { ReactNode } from 'react';
import { type PanelSlots, PanelSlotsProvider, useRegisterPanelSlots } from './PanelSlots';
import { ConversationContextAction, PersistentConversationDock, routeContext } from './PersistentConversationDock';

const mockUsePathname = jest.fn();
jest.mock('next/navigation', () => ({ usePathname: () => mockUsePathname() }));
jest.mock('./ConversationExperience', () => ({
  ConversationExperience: ({
    relationshipId,
    variant,
    heading,
    aboveComposer,
  }: {
    relationshipId: string;
    variant?: string;
    heading?: string;
    aboveComposer?: ReactNode;
  }) => (
    <div>
      Professional {relationshipId}
      {variant ? <span data-testid="experience-variant">{`${variant}:${heading}`}</span> : null}
      {aboveComposer}
    </div>
  ),
}));
jest.mock('./PortalGuideExperience', () => ({
  PortalGuideExperience: ({ currentSurface }: { currentSurface: string }) => <div>Guide {currentSurface}</div>,
}));

function Publisher({ slots }: { slots: PanelSlots | null }) {
  useRegisterPanelSlots(slots);
  return null;
}

function workbenchSlots(relationshipId = 'relationship-one'): PanelSlots {
  return {
    relationshipId,
    stageTitle: 'Plan the next steps',
    rail: <button type="button">Stage one</button>,
    tools: <button type="button">Tool one</button>,
    aboveComposer: <p>Sections slot</p>,
  };
}

describe('PersistentConversationDock', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    global.fetch = jest.fn().mockResolvedValue({ ok: true } as Response);
    mockUsePathname.mockReturnValue('/marketplace');
    Object.defineProperty(window, 'PointerEvent', { configurable: true, value: MouseEvent });
    Object.defineProperty(window, 'innerWidth', { configurable: true, value: 1000 });
    window.matchMedia = jest.fn().mockReturnValue({ matches: false });
  });

  afterEach(() => jest.useRealTimers());

  it('opens the persistent Guide scope without a competing launcher and restores focus on Escape', async () => {
    render(<PersistentConversationDock />);

    const launcher = screen.getByRole('button', { name: /Ask about professionals/ });
    expect(screen.getByText('Guide MARKETPLACE')).toBeInTheDocument();
    fireEvent.click(launcher);
    expect(screen.queryByRole('button', { name: /Ask about professionals/ })).not.toBeInTheDocument();
    expect(screen.getByRole('complementary', { name: 'WAOOAW Guide' })).toHaveAttribute('data-open', 'true');
    fireEvent.keyDown(window, { key: 'Escape' });
    const restoredLauncher = screen.getByRole('button', { name: /Ask about professionals/ });
    await waitFor(() => expect(restoredLauncher).toHaveFocus());
    expect(localStorage.getItem('waooaw:conversation-open')).toBe('false');
  });

  it('uses only the route-selected relationship conversation', () => {
    mockUsePathname.mockReturnValue('/relationships/relationship-one');
    render(<PersistentConversationDock />);

    expect(screen.getByText('Professional relationship-one')).toBeInTheDocument();
    expect(screen.queryByText(/Guide /)).not.toBeInTheDocument();
    expect(screen.getByRole('complementary', { name: 'Professional conversation' })).toBeInTheDocument();
  });

  it('opens from the contextual top-bar command', async () => {
    render(
      <>
        <ConversationContextAction />
        <PersistentConversationDock />
      </>
    );

    const contextualAction = screen.getAllByRole('button', { name: /Ask about professionals/ })[0];
    fireEvent.click(contextualAction);
    expect(screen.getByRole('complementary', { name: 'WAOOAW Guide' })).toHaveAttribute('data-open', 'true');
    fireEvent.keyDown(window, { key: 'Escape' });
    await waitFor(() => expect(contextualAction).toHaveFocus());
  });

  it('resizes the desktop Guide with bounded keyboard controls', () => {
    render(<PersistentConversationDock />);
    fireEvent.click(screen.getByRole('button', { name: /Ask about professionals/ }));
    const separator = screen.getByRole('separator', { name: 'Resize Guide' });

    expect(separator).toHaveAttribute('aria-valuenow', '400');
    fireEvent.keyDown(separator, { key: 'End' });
    expect(separator).toHaveAttribute('aria-valuenow', '560');
    fireEvent.keyDown(separator, { key: 'ArrowLeft' });
    expect(separator).toHaveAttribute('aria-valuenow', '560');
    fireEvent.keyDown(separator, { key: 'Home' });
    expect(separator).toHaveAttribute('aria-valuenow', '320');
    expect(localStorage.getItem('waooaw:conversation-width')).toBeNull();
  });

  it('resizes the desktop Guide by pointer movement', () => {
    render(<PersistentConversationDock />);
    fireEvent.click(screen.getByRole('button', { name: /Ask about professionals/ }));
    const separator = screen.getByRole('separator', { name: 'Resize Guide' });
    Object.assign(separator, { setPointerCapture: jest.fn(), hasPointerCapture: () => true });

    fireEvent.pointerDown(separator, { clientX: 700, pointerId: 1 });
    fireEvent.pointerMove(separator, { clientX: 620, pointerId: 1 });

    expect(separator).toHaveAttribute('aria-valuenow', '480');
    expect(localStorage.getItem('waooaw:conversation-width')).toBeNull();
  });

  it('covers portal route labels and mouse resizing in both directions', () => {
    expect(routeContext('/alerts')).toMatchObject({ surface: 'ALERTS', action: 'Review alerts' });
    expect(routeContext('/settings')).toMatchObject({ surface: 'SETTINGS', action: 'Ask about settings' });
    expect(routeContext('/profile')).toMatchObject({ surface: 'PROFILE', action: 'Ask about my account' });
    expect(routeContext('/profile/billing')).toMatchObject({ surface: 'BILLING', action: 'Ask about my account' });
    expect(routeContext('/unknown')).toMatchObject({ surface: 'MY_AGENTS', action: 'Ask WAOOAW Guide' });

    document.documentElement.dir = 'rtl';
    render(<PersistentConversationDock />);
    fireEvent.click(screen.getByRole('button', { name: /Ask about professionals/ }));
    const separator = screen.getByRole('separator', { name: 'Resize Guide' });

    fireEvent.mouseDown(separator, { clientX: 700 });
    fireEvent.mouseMove(window, { clientX: 620 });
    expect(separator).toHaveAttribute('aria-valuenow', '320');
    fireEvent.mouseUp(window);
    fireEvent.mouseMove(window, { clientX: 500 });
    expect(separator).toHaveAttribute('aria-valuenow', '320');

    fireEvent.keyDown(separator, { key: 'ArrowRight' });
    expect(separator).toHaveAttribute('aria-valuenow', '336');
    fireEvent.keyDown(separator, { key: 'PageDown' });
    expect(separator).toHaveAttribute('aria-valuenow', '336');
    document.documentElement.dir = '';
  });

  it('contains focus in the compact Guide sheet', () => {
    window.matchMedia = jest.fn().mockReturnValue({ matches: true });
    render(<PersistentConversationDock />);
    fireEvent.click(screen.getByRole('button', { name: /Ask about professionals/ }));
    const close = screen.getByRole('button', { name: 'Close conversation' });
    const separator = screen.getByRole('separator', { name: 'Resize Guide' });
    separator.style.display = 'none';

    close.focus();
    fireEvent.keyDown(window, { key: 'Tab', shiftKey: true });
    expect(close).toHaveFocus();
    fireEvent.keyDown(window, { key: 'Tab' });
    expect(close).toHaveFocus();
  });

  it('adds the stage rail and workbench slots only when the page publishes for this relationship', () => {
    mockUsePathname.mockReturnValue('/relationships/relationship-one');
    const { rerender } = render(
      <PanelSlotsProvider>
        <Publisher slots={workbenchSlots()} />
        <PersistentConversationDock />
      </PanelSlotsProvider>
    );
    const dock = screen.getByRole('complementary', { name: 'Professional conversation' });

    expect(dock).toHaveAttribute('data-variant', 'workbench');
    const stages = within(screen.getByRole('navigation', { name: 'Stages' }));
    expect(stages.getByRole('button', { name: 'Stage one' })).toBeVisible();
    expect(screen.getByTestId('experience-variant')).toHaveTextContent('workbench:Plan the next steps');
    expect(screen.getByRole('button', { name: 'Tool one' })).toBeVisible();
    expect(screen.getByText('Sections slot')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Close conversation' })).toHaveClass('wb-rail-fold');

    rerender(
      <PanelSlotsProvider>
        <Publisher slots={workbenchSlots('another-relationship')} />
        <PersistentConversationDock />
      </PanelSlotsProvider>
    );
    expect(dock).not.toHaveAttribute('data-variant');
    expect(screen.queryByRole('navigation', { name: 'Stages' })).not.toBeInTheDocument();
    expect(screen.queryByTestId('experience-variant')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Close conversation' })).not.toHaveClass('wb-rail-fold');
  });

  it('keeps the plain Guide on routes that are not a relationship', () => {
    render(
      <PanelSlotsProvider>
        <Publisher slots={workbenchSlots()} />
        <PersistentConversationDock />
      </PanelSlotsProvider>
    );

    expect(screen.getByRole('complementary', { name: 'WAOOAW Guide' })).not.toHaveAttribute('data-variant');
    expect(screen.queryByRole('navigation', { name: 'Stages' })).not.toBeInTheDocument();
  });

  describe('panel width', () => {
    const openSeparator = () => {
      // The dock may already be open from an earlier test; open it only when the launcher is showing.
      const launcher = screen.queryByRole('button', { name: /Ask about professionals/ });
      if (launcher) fireEvent.click(launcher);
      return screen.getByRole('separator', { name: 'Resize Guide' });
    };
    const lastSavedPercent = () => {
      const [url, init] = jest.mocked(global.fetch).mock.calls.at(-1) ?? [];
      expect(url).toBe('/api/identity/workspace-layout');
      expect(init).toEqual(expect.objectContaining({ method: 'PUT' }));
      return JSON.parse(String(init?.body)).conversationWidthPercent;
    };

    it('stores a keyboard resize as pixels at once and as a debounced percent preference', () => {
      jest.useFakeTimers();
      render(<PersistentConversationDock />);
      const separator = openSeparator();

      fireEvent.keyDown(separator, { key: 'End' });
      expect(localStorage.getItem('waooaw:conversation-width-px')).toBe('560');
      expect(global.fetch).not.toHaveBeenCalled();
      act(() => jest.advanceTimersByTime(400));
      expect(global.fetch).toHaveBeenCalledTimes(1);
      expect(lastSavedPercent()).toBe(56);
    });

    it('clamps the saved percent into the range the account accepts', () => {
      jest.useFakeTimers();
      render(<PersistentConversationDock />);
      const separator = openSeparator();

      fireEvent.keyDown(separator, { key: 'Home' });
      expect(localStorage.getItem('waooaw:conversation-width-px')).toBe('320');
      act(() => jest.advanceTimersByTime(400));
      expect(lastSavedPercent()).toBe(35);
    });

    it('stays silent when saving the preference fails', () => {
      jest.useFakeTimers();
      global.fetch = jest.fn().mockRejectedValue(new Error('offline'));
      render(<PersistentConversationDock />);
      const separator = openSeparator();

      fireEvent.keyDown(separator, { key: 'End' });
      expect(() => act(() => jest.advanceTimersByTime(400))).not.toThrow();
      expect(separator).toHaveAttribute('aria-valuenow', '560');
    });

    it('stores a pointer resize when the drag is released', () => {
      render(<PersistentConversationDock />);
      const separator = openSeparator();
      Object.assign(separator, { setPointerCapture: jest.fn(), hasPointerCapture: () => true });

      fireEvent.pointerDown(separator, { clientX: 700, pointerId: 1 });
      fireEvent.pointerMove(separator, { clientX: 620, pointerId: 1 });
      expect(localStorage.getItem('waooaw:conversation-width-px')).toBeNull();
      fireEvent.pointerUp(separator, { pointerId: 1 });

      expect(localStorage.getItem('waooaw:conversation-width-px')).toBe('480');
    });

    it('resets to the default percent and clears the saved width on double click', () => {
      jest.useFakeTimers();
      render(<PersistentConversationDock />);
      const separator = openSeparator();
      fireEvent.keyDown(separator, { key: 'End' });
      expect(separator).toHaveAttribute('aria-valuenow', '560');

      fireEvent.doubleClick(separator);

      expect(separator).toHaveAttribute('aria-valuenow', '400');
      expect(localStorage.getItem('waooaw:conversation-width-px')).toBeNull();
      act(() => jest.advanceTimersByTime(400));
      expect(lastSavedPercent()).toBe(40);
    });

    it('restores a saved pixel width inside the bounds and ignores one outside', () => {
      localStorage.setItem('waooaw:conversation-width-px', '480');
      const { unmount } = render(<PersistentConversationDock />);
      expect(openSeparator()).toHaveAttribute('aria-valuenow', '480');
      unmount();

      localStorage.setItem('waooaw:conversation-width-px', '5000');
      render(<PersistentConversationDock />);
      expect(openSeparator()).toHaveAttribute('aria-valuenow', '400');
    });

    it('lets the panel grow to 45% of a wide window', () => {
      Object.defineProperty(window, 'innerWidth', { configurable: true, value: 2000 });
      render(<PersistentConversationDock />);
      const separator = openSeparator();

      expect(separator).toHaveAttribute('aria-valuemax', '900');
      fireEvent.keyDown(separator, { key: 'End' });
      expect(separator).toHaveAttribute('aria-valuenow', '900');
    });
  });
});

describe('the top-bar conversation button (WC202-R003)', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    global.fetch = jest.fn().mockResolvedValue({ ok: true } as Response);
    mockUsePathname.mockReturnValue('/marketplace');
    Object.defineProperty(window, 'innerWidth', { configurable: true, value: 1000 });
    window.matchMedia = jest.fn().mockReturnValue({ matches: false });
  });

  it('opens and closes the conversation, and tells every listener the state', () => {
    const states: boolean[] = [];
    const listener = (event: Event) => states.push((event as CustomEvent<boolean>).detail);
    window.addEventListener(conversationStateEvent, listener);
    render(<PersistentConversationDock />);
    const dock = document.getElementById('persistent-conversation') as HTMLElement;
    expect(dock).toHaveAttribute('data-open', 'false');
    act(() => {
      window.dispatchEvent(new CustomEvent(toggleConversationEvent));
    });
    expect(dock).toHaveAttribute('data-open', 'true');
    act(() => {
      window.dispatchEvent(new CustomEvent(toggleConversationEvent));
    });
    expect(dock).toHaveAttribute('data-open', 'false');
    expect(states).toEqual([true, false]);
    window.removeEventListener(conversationStateEvent, listener);
  });
});

describe('the workspace page opens the conversation by default (WC-221 G-12, C-06, A-08)', () => {
  const desktop = (matches: boolean) => {
    window.matchMedia = jest.fn().mockReturnValue({ matches });
  };

  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    global.fetch = jest.fn().mockResolvedValue({ ok: true } as Response);
    Object.defineProperty(window, 'innerWidth', { configurable: true, value: 1200 });
    mockUsePathname.mockReturnValue('/relationships/relationship-one/native');
  });

  it('opens by default on a desktop screen, and tells the top-bar button', () => {
    desktop(true);
    const states: boolean[] = [];
    const listener = (event: Event) => states.push((event as CustomEvent<boolean>).detail);
    window.addEventListener(conversationStateEvent, listener);
    render(<PersistentConversationDock />);

    expect(document.getElementById('persistent-conversation')).toHaveAttribute('data-open', 'true');
    expect(document.getElementById('persistent-conversation')).not.toHaveAttribute('data-reserve');
    expect(states).toEqual([true]);
    window.removeEventListener(conversationStateEvent, listener);
  });

  it('stays closed on a phone until the customer opens it', () => {
    desktop(false);
    render(<PersistentConversationDock />);

    expect(document.getElementById('persistent-conversation')).toHaveAttribute('data-open', 'false');
  });

  it("remembers the customer's own choice for the session, even on the workspace page", () => {
    desktop(true);
    const first = render(<PersistentConversationDock />);
    fireEvent.click(screen.getByRole('button', { name: 'Close conversation' }));
    expect(sessionStorage.getItem('waooaw:conversation-choice')).toBe('closed');
    first.unmount();

    render(<PersistentConversationDock />);

    expect(document.getElementById('persistent-conversation')).toHaveAttribute('data-open', 'false');
  });

  it('follows the visible height on a phone, so the composer stays above the keyboard', () => {
    desktop(false);
    const listeners: Record<string, () => void> = {};
    const viewport = {
      height: 400,
      offsetTop: 0,
      addEventListener: (name: string, listener: () => void) => {
        listeners[name] = listener;
      },
      removeEventListener: jest.fn(),
    };
    Object.defineProperty(window, 'visualViewport', { configurable: true, value: viewport });
    Object.defineProperty(window, 'innerHeight', { configurable: true, value: 700 });
    mockUsePathname.mockReturnValue('/marketplace');
    render(<PersistentConversationDock />);
    fireEvent.click(screen.getByRole('button', { name: /Ask about professionals/ }));

    const dock = document.getElementById('persistent-conversation') as HTMLElement;
    expect(dock.style.getPropertyValue('--dock-visible-height')).toBe('400px');
    expect(dock.style.getPropertyValue('--dock-keyboard')).toBe('300px');
    Object.defineProperty(window, 'visualViewport', { configurable: true, value: undefined });
  });
});
