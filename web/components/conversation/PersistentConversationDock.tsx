'use client';

// Implements: work-contracts/WC-099-demo-customer-journey-and-application-shell-remediation.md §5.5 Guide Workspace And Configuration
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R003
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { ArrowRight, MessageSquare, PanelRightClose, PanelRightOpen } from 'lucide-react';
import { usePathname } from 'next/navigation';
import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type MouseEvent as ReactMouseEvent,
  type PointerEvent as ReactPointerEvent,
} from 'react';
import type { PortalInteractionSurfaceV1 } from '@/lib/api/generated/models/PortalInteractionSurfaceV1';
import { conversationStateEvent, toggleConversationEvent } from '@/lib/conversation-events';
import '../../app/(application)/conversation-dock.css';
import { ConversationExperience } from './ConversationExperience';
import { usePanelSlots } from './PanelSlots';
import { PortalGuideExperience } from './PortalGuideExperience';

const MIN_WIDTH = 320;
const DEFAULT_WIDTH_PERCENT = 40;
const WIDTH_STORAGE_KEY = 'waooaw:conversation-width-px';
// The customer's own open or close choice, kept for this browser session only.
const CHOICE_KEY = 'waooaw:conversation-choice';
const DESKTOP_QUERY = '(min-width: 900px)';
const NATIVE_PAGE = /^\/relationships\/[^/]+\/native(?:\/|$)/;

function maxPanelWidth() {
  return Math.max(560, Math.floor(window.innerWidth * 0.45));
}

function clampWidth(width: number) {
  return Math.min(maxPanelWidth(), Math.max(MIN_WIDTH, width));
}

function percentWidth(percent: number) {
  return clampWidth((window.innerWidth * percent) / 100);
}

function storedWidth() {
  const stored = Number(localStorage.getItem(WIDTH_STORAGE_KEY));
  return Number.isFinite(stored) && stored >= MIN_WIDTH && stored <= maxPanelWidth() ? stored : undefined;
}

// Best effort: the per-customer preference is a convenience, so a failed or skipped save is silent.
function sendWidthPercent(percent: number) {
  try {
    fetch('/api/identity/workspace-layout', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversationWidthPercent: Math.min(75, Math.max(35, Math.round(percent))) }),
    }).catch(() => undefined);
  } catch {
    // Ignored on purpose.
  }
}

export function routeContext(pathname: string): {
  surface: PortalInteractionSurfaceV1;
  label: string;
  action: string;
  relationshipId?: string;
} {
  const relationship = pathname.match(/^\/relationships\/([^/]+)/);
  if (relationship)
    return {
      surface: 'RELATIONSHIP',
      label: 'Professional conversation',
      action: 'Open conversation',
      relationshipId: decodeURIComponent(relationship[1]),
    };
  if (pathname.startsWith('/marketplace'))
    return { surface: 'MARKETPLACE', label: 'Marketplace', action: 'Ask about professionals' };
  if (pathname.startsWith('/professionals/mine'))
    return { surface: 'MY_AGENTS', label: 'My Agents', action: 'Discuss my agents' };
  if (pathname.startsWith('/alerts')) return { surface: 'ALERTS', label: 'Alerts', action: 'Review alerts' };
  if (pathname.startsWith('/settings')) return { surface: 'SETTINGS', label: 'Settings', action: 'Ask about settings' };
  if (pathname.startsWith('/profile'))
    return {
      surface: pathname.includes('billing') ? 'BILLING' : 'PROFILE',
      label: 'Account',
      action: 'Ask about my account',
    };
  return { surface: 'MY_AGENTS', label: 'Customer portal', action: 'Ask WAOOAW Guide' };
}

export function PersistentConversationDock({
  conversationWidthPercent = 40,
  locale = 'en-IN',
  reduceMotion = false,
}: {
  conversationWidthPercent?: number;
  locale?: string;
  reduceMotion?: boolean;
}) {
  const pathname = usePathname();
  const context = routeContext(pathname);
  const nativePage = NATIVE_PAGE.test(pathname);
  const [open, setOpen] = useState(false);
  // True until the first client decision on whether the panel starts open; the stylesheet keeps its column reserved meanwhile.
  const [deciding, setDeciding] = useState(true);
  const [sized, setSized] = useState(false);
  const [width, setWidth] = useState(400);
  const [maxWidth, setMaxWidth] = useState(560);
  const slots = usePanelSlots();
  const workbench = Boolean(context.relationshipId && slots && slots.relationshipId === context.relationshipId);
  const dragStart = useRef<{ pointerX: number; width: number }>();
  const latestWidth = useRef(width);
  latestWidth.current = width;
  const saveTimer = useRef<ReturnType<typeof setTimeout>>();
  const pendingPercent = useRef<number>();
  const closeButton = useRef<HTMLButtonElement>(null);
  const dock = useRef<HTMLElement>(null);
  const openButton = useRef<HTMLButtonElement>(null);
  const lastOpener = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setWidth(storedWidth() ?? percentWidth(conversationWidthPercent));
    setSized(true);
  }, [conversationWidthPercent]);
  // The customer's own choice in this session wins; with none, the workspace page opens the conversation on a desktop
  // screen; otherwise the last state is kept.
  useEffect(() => {
    let choice: string | null = null;
    try {
      choice = sessionStorage.getItem(CHOICE_KEY);
    } catch {
      choice = null;
    }
    const desktop = window.matchMedia?.(DESKTOP_QUERY).matches ?? false;
    const next = choice
      ? choice === 'open'
      : nativePage && desktop
        ? true
        : localStorage.getItem('waooaw:conversation-open') === 'true';
    setOpen(next);
    if (!choice && next && nativePage) {
      localStorage.setItem('waooaw:conversation-open', 'true');
      window.dispatchEvent(new CustomEvent<boolean>(conversationStateEvent, { detail: true }));
    }
    setDeciding(false);
  }, [nativePage]);
  // On a phone the conversation is a sheet above the keyboard: its height follows what is visible, not the whole window.
  useEffect(() => {
    const viewport = window.visualViewport;
    const node = dock.current;
    if (!open || !viewport || !node) return undefined;
    const fit = () => {
      const keyboard = Math.max(0, window.innerHeight - viewport.height - viewport.offsetTop);
      node.style.setProperty('--dock-visible-height', `${Math.round(viewport.height)}px`);
      node.style.setProperty('--dock-keyboard', `${Math.round(keyboard)}px`);
    };
    fit();
    viewport.addEventListener('resize', fit);
    viewport.addEventListener('scroll', fit);
    return () => {
      viewport.removeEventListener('resize', fit);
      viewport.removeEventListener('scroll', fit);
      node.style.removeProperty('--dock-visible-height');
      node.style.removeProperty('--dock-keyboard');
    };
  }, [open]);
  useEffect(
    () => () => {
      clearTimeout(saveTimer.current);
      if (pendingPercent.current !== undefined) sendWidthPercent(pendingPercent.current);
    },
    []
  );
  useEffect(() => {
    const updateBound = () => setMaxWidth(maxPanelWidth());
    updateBound();
    window.addEventListener('resize', updateBound);
    return () => window.removeEventListener('resize', updateBound);
  }, []);
  useEffect(() => {
    if (!open) return;
    const handleSheetKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setDockOpen(false);
        requestAnimationFrame(() => {
          const opener = lastOpener.current;
          if (opener?.isConnected) opener.focus();
          else openButton.current?.focus();
        });
        return;
      }
      if (event.key !== 'Tab' || !window.matchMedia('(max-width: 899px)').matches) return;
      const commands = [
        ...(dock.current?.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), textarea:not([disabled]), [tabindex="0"]'
        ) ?? []),
      ].filter((command) => {
        const style = getComputedStyle(command);
        return style.display !== 'none' && style.visibility !== 'hidden';
      });
      if (!commands.length) return;
      const first = commands[0];
      const last = commands[commands.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        last.focus();
        event.preventDefault();
      } else if (!event.shiftKey && document.activeElement === last) {
        first.focus();
        event.preventDefault();
      }
    };
    window.addEventListener('keydown', handleSheetKey);
    return () => window.removeEventListener('keydown', handleSheetKey);
  }, [open]);
  useEffect(() => {
    const openConversation = (event: Event) => {
      lastOpener.current = (event as CustomEvent<{ opener?: HTMLElement }>).detail?.opener ?? null;
      setDockOpen(true);
    };
    const toggleConversation = () => setDockOpen(!open);
    window.addEventListener('waooaw:open-conversation', openConversation);
    window.addEventListener(toggleConversationEvent, toggleConversation);
    return () => {
      window.removeEventListener('waooaw:open-conversation', openConversation);
      window.removeEventListener(toggleConversationEvent, toggleConversation);
    };
  });
  useEffect(() => {
    function continueWindowResize(event: PointerEvent) {
      if (!dragStart.current) return;
      const direction = document.documentElement.dir === 'rtl' ? -1 : 1;
      setBoundedWidth(dragStart.current.width + (dragStart.current.pointerX - event.clientX) * direction);
    }
    function stopWindowResize() {
      const start = dragStart.current;
      dragStart.current = undefined;
      if (start && start.width !== latestWidth.current) persistWidth(latestWidth.current);
    }
    function continueMouseResize(event: MouseEvent) {
      if (!dragStart.current) return;
      const direction = document.documentElement.dir === 'rtl' ? -1 : 1;
      setBoundedWidth(dragStart.current.width + (dragStart.current.pointerX - event.clientX) * direction);
    }
    window.addEventListener('pointermove', continueWindowResize);
    window.addEventListener('pointerup', stopWindowResize);
    window.addEventListener('pointercancel', stopWindowResize);
    window.addEventListener('mousemove', continueMouseResize);
    window.addEventListener('mouseup', stopWindowResize);
    return () => {
      window.removeEventListener('pointermove', continueWindowResize);
      window.removeEventListener('pointerup', stopWindowResize);
      window.removeEventListener('pointercancel', stopWindowResize);
      window.removeEventListener('mousemove', continueMouseResize);
      window.removeEventListener('mouseup', stopWindowResize);
    };
  });

  function setDockOpen(value: boolean) {
    setOpen(value);
    localStorage.setItem('waooaw:conversation-open', String(value));
    try {
      sessionStorage.setItem(CHOICE_KEY, value ? 'open' : 'closed');
    } catch {
      // The choice is a convenience; without session storage the next page falls back to the last state.
    }
    window.dispatchEvent(new CustomEvent<boolean>(conversationStateEvent, { detail: value }));
    if (value) requestAnimationFrame(() => closeButton.current?.focus());
  }

  function closeDock() {
    setDockOpen(false);
    requestAnimationFrame(() => {
      const opener = lastOpener.current;
      if (opener?.isConnected) opener.focus();
      else openButton.current?.focus();
    });
  }

  function setBoundedWidth(nextWidth: number, persist = false) {
    const boundedWidth = clampWidth(nextWidth);
    latestWidth.current = boundedWidth;
    setWidth(boundedWidth);
    if (persist) persistWidth(boundedWidth);
  }

  function persistWidth(value: number) {
    localStorage.setItem(WIDTH_STORAGE_KEY, String(Math.round(value)));
    scheduleWidthSave((value / window.innerWidth) * 100);
  }

  function resetWidth() {
    localStorage.removeItem(WIDTH_STORAGE_KEY);
    setWidth(percentWidth(DEFAULT_WIDTH_PERCENT));
    scheduleWidthSave(DEFAULT_WIDTH_PERCENT);
  }

  // Debounced so a burst of key presses is one save; a pending save is sent, not lost, when the dock unmounts.
  function scheduleWidthSave(percent: number) {
    pendingPercent.current = percent;
    clearTimeout(saveTimer.current);
    saveTimer.current = setTimeout(() => {
      saveTimer.current = undefined;
      pendingPercent.current = undefined;
      sendWidthPercent(percent);
    }, 400);
  }

  function startResize(event: ReactPointerEvent<HTMLDivElement>) {
    dragStart.current = { pointerX: event.clientX, width };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function startMouseResize(event: ReactMouseEvent<HTMLDivElement>) {
    dragStart.current = { pointerX: event.clientX, width };
  }

  return (
    <>
      {open ? null : (
        <button
          aria-controls="persistent-conversation"
          aria-expanded="false"
          aria-label={context.action}
          className="conversation-launcher"
          data-surface={context.surface}
          onClick={(event) => {
            lastOpener.current = event.currentTarget;
            setDockOpen(true);
          }}
          ref={openButton}
          type="button"
        >
          <MessageSquare aria-hidden="true" size={19} />
          <span>
            <small>{context.label}</small>
            {context.action}
          </span>
          <PanelRightOpen aria-hidden="true" size={18} />
        </button>
      )}
      <aside
        aria-label={context.relationshipId ? 'Professional conversation' : 'WAOOAW Guide'}
        className="persistent-conversation"
        data-open={open}
        data-reduce-motion={reduceMotion}
        data-reserve={deciding && nativePage ? 'true' : undefined}
        data-variant={workbench ? 'workbench' : undefined}
        id="persistent-conversation"
        ref={dock}
        style={(sized ? { '--guide-width': `${width}px` } : undefined) as CSSProperties | undefined}
      >
        <div
          aria-label="Resize Guide"
          aria-orientation="vertical"
          aria-valuemax={maxWidth}
          aria-valuemin={MIN_WIDTH}
          aria-valuenow={width}
          className="conversation-resizer"
          onDoubleClick={resetWidth}
          onKeyDown={(event) => {
            const direction = document.documentElement.dir === 'rtl' ? -1 : 1;
            if (event.key === 'Home') setBoundedWidth(MIN_WIDTH, true);
            else if (event.key === 'End') setBoundedWidth(maxPanelWidth(), true);
            else if (event.key === 'ArrowLeft') setBoundedWidth(width + 16 * direction, true);
            else if (event.key === 'ArrowRight') setBoundedWidth(width - 16 * direction, true);
            else return;
            event.preventDefault();
          }}
          onMouseDown={startMouseResize}
          onPointerDown={startResize}
          role="separator"
          tabIndex={0}
        />
        {workbench && slots ? (
          <div className="wb-rail-column">
            <button
              aria-label="Close conversation"
              className="icon-command conversation-close wb-rail-fold"
              onClick={closeDock}
              ref={closeButton}
              type="button"
            >
              <ArrowRight aria-hidden="true" size={20} />
            </button>
            {slots.rail ? <nav aria-label="Stages">{slots.rail}</nav> : null}
            {slots.tools}
          </div>
        ) : (
          <button
            aria-label="Close conversation"
            className="icon-command conversation-close"
            onClick={closeDock}
            ref={closeButton}
            type="button"
          >
            <PanelRightClose aria-hidden="true" size={20} />
          </button>
        )}
        {context.relationshipId ? (
          workbench && slots ? (
            <ConversationExperience
              aboveComposer={slots.aboveComposer}
              heading={slots.stageTitle}
              key={context.relationshipId}
              relationshipId={context.relationshipId}
              variant="workbench"
              voiceLocale={locale}
            />
          ) : (
            <ConversationExperience
              key={context.relationshipId}
              relationshipId={context.relationshipId}
              voiceLocale={locale}
            />
          )
        ) : (
          <PortalGuideExperience currentSurface={context.surface} locale={locale} />
        )}
      </aside>
      {open ? (
        <button
          aria-label="Close conversation overlay"
          className="conversation-scrim"
          onClick={closeDock}
          type="button"
        />
      ) : null}
    </>
  );
}

export function ConversationContextAction() {
  const context = routeContext(usePathname());
  return (
    <button
      className="context-conversation-action"
      onClick={(event) =>
        window.dispatchEvent(new CustomEvent('waooaw:open-conversation', { detail: { opener: event.currentTarget } }))
      }
      type="button"
    >
      <MessageSquare aria-hidden="true" size={17} />
      <span>{context.action}</span>
    </button>
  );
}
