// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R003, WC200-R004, WC200-R008
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { fireEvent, render, screen } from '@testing-library/react';
import { getMessages } from '@/lib/i18n';
import { parsePalette, paletteCookieName, skinCookieName } from '@/lib/skin';
import { AppShell } from './AppShell';
import { SkinQuickSwitch, SkinStudio } from './SkinControls';

jest.mock('next/link', () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

const messages = getMessages('en');
const initial = { skin: 'pulse' as const, palette: {} };

function cookieValue(name: string): string | undefined {
  return document.cookie
    .split('; ')
    .find((part) => part.startsWith(`${name}=`))
    ?.slice(name.length + 1);
}

function renderStudio() {
  const view = render(
    <div className="app-shell-customer" data-skin="pulse" data-testid="shell">
      <SkinQuickSwitch initial={initial} messages={messages} />
      <SkinStudio initial={initial} messages={messages} />
    </div>
  );
  return { ...view, shell: screen.getByTestId('shell') };
}

describe('skin controls', () => {
  beforeEach(() => {
    document.documentElement.dataset.theme = 'dark';
    for (const name of [skinCookieName, paletteCookieName]) document.cookie = `${name}=; Path=/; Max-Age=0`;
  });

  it('changes the skin on the fly and remembers it in a cookie', () => {
    const { shell } = renderStudio();
    const studio = screen.getByRole('region', { name: messages.appearanceTitle });
    fireEvent.click(buttonIn(studio, 'Classic'));
    expect(shell.dataset.skin).toBe('classic');
    expect(cookieValue(skinCookieName)).toBe('classic');
    expect(buttonIn(studio, 'Classic')).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(studio, 'Calm Pulse')).toHaveAttribute('aria-pressed', 'false');
  });

  it('keeps the quick switch and the studio in step', () => {
    renderStudio();
    const quick = document.querySelector('.skin-quick') as HTMLElement;
    fireEvent.click(buttonIn(quick, 'Sunrise'));
    const studio = screen.getByRole('region', { name: messages.appearanceTitle });
    expect(buttonIn(studio, 'Sunrise')).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(quick, 'Sunrise')).toHaveAttribute('aria-pressed', 'true');
  });

  it('applies a palette instantly and stores it', () => {
    const { shell } = renderStudio();
    const studio = screen.getByRole('region', { name: messages.appearanceTitle });
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 4` }));
    expect(shell.style.getPropertyValue('--skin-accent')).toMatch(/^#[0-9a-f]{6}$/);
    fireEvent.click(buttonIn(studio, messages.toneInk));
    fireEvent.click(buttonIn(studio, messages.cornersRound));
    fireEvent.click(buttonIn(studio, messages.depthRich));
    fireEvent.click(buttonIn(studio, messages.pulseOff));
    expect(shell.style.getPropertyValue('--skin-pulse')).toBe('none');
    expect(shell.style.getPropertyValue('--skin-r-l')).toBe('34px');
    expect(parsePalette(cookieValue(paletteCookieName))).toMatchObject({
      accent: '#7a5af0',
      tone: 'ink',
      corners: 'round',
      depth: 'rich',
      pulse: 'off',
    });
    expect(buttonIn(studio, messages.toneInk)).toHaveAttribute('aria-pressed', 'true');
  });

  it('accepts any custom colour and keeps it readable', () => {
    const { shell } = renderStudio();
    fireEvent.change(screen.getByLabelText(messages.customColour), { target: { value: '#F5D000' } });
    expect(parsePalette(cookieValue(paletteCookieName)).accent).toBe('#f5d000');
    expect(shell.style.getPropertyValue('--skin-on-accent')).not.toBe('');
  });

  it('resets the palette, and choosing a skin starts from that skin', () => {
    const { shell } = renderStudio();
    const studio = screen.getByRole('region', { name: messages.appearanceTitle });
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 3` }));
    fireEvent.click(buttonIn(studio, messages.paletteReset));
    expect(shell.style.getPropertyValue('--skin-accent')).toBe('');
    expect(parsePalette(cookieValue(paletteCookieName))).toEqual({});

    fireEvent.click(buttonIn(studio, messages.toneWarm));
    fireEvent.click(buttonIn(studio, 'Sunrise'));
    expect(shell.style.getPropertyValue('--skin-panel')).toBe('');
    expect(parsePalette(cookieValue(paletteCookieName))).toEqual({});
  });

  it('uses the theme on the page when it computes readable colours', () => {
    document.documentElement.dataset.theme = 'light';
    const { shell } = renderStudio();
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 3` }));
    expect(shell.style.getPropertyValue('--skin-accent')).toBe('#f58b20');
    expect(shell.style.getPropertyValue('--skin-accent-ink')).not.toBe('#f58b20');
  });

  it('closes the quick switch with Escape and with a click outside', () => {
    renderStudio();
    const quick = document.querySelector('.skin-quick') as HTMLDetailsElement;
    quick.open = true;
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(quick.open).toBe(false);
    quick.open = true;
    fireEvent.pointerDown(document.body);
    expect(quick.open).toBe(false);
    quick.open = true;
    fireEvent.pointerDown(quick);
    expect(quick.open).toBe(true);
  });

  it('labels the controls and links to Settings', () => {
    renderStudio();
    expect(document.querySelector('summary')).toHaveAttribute('aria-label', messages.skinPicker);
    expect(screen.getByRole('link', { name: messages.moreAppearance, hidden: true })).toHaveAttribute(
      'href',
      '/settings'
    );
    expect(screen.getByRole('group', { name: messages.surfaceTone })).toBeInTheDocument();
  });
});

describe('the shell carries the skin only for the signed-in customer', () => {
  const props = {
    messages,
    skin: 'sunrise' as const,
    skinStyle: { '--skin-accent': '#ad994c' } as React.CSSProperties,
  };

  function shellOf(container: HTMLElement) {
    return container.querySelector('.app-shell') as HTMLElement;
  }

  it('marks the customer shell with the skin, the palette style and reduced motion', () => {
    const { container } = render(
      <AppShell {...props} reduceMotion variant="customer">
        <p>Page</p>
      </AppShell>
    );
    const shell = shellOf(container);
    expect(shell.dataset.skin).toBe('sunrise');
    expect(shell.dataset.reduceMotion).toBe('true');
    expect(shell.style.getPropertyValue('--skin-accent')).toBe('#ad994c');
  });

  it.each(['founder', 'auth'] as const)("leaves the %s shell on today's look", (variant) => {
    const { container } = render(
      <AppShell {...props} variant={variant}>
        <p>Page</p>
      </AppShell>
    );
    const shell = shellOf(container);
    expect(shell.dataset.skin).toBeUndefined();
    expect(shell.getAttribute('style')).toBeNull();
  });

  it('applies no skin when none is given', () => {
    const { container } = render(
      <AppShell messages={messages} variant="customer">
        <p>Page</p>
      </AppShell>
    );
    expect(shellOf(container).dataset.skin).toBeUndefined();
  });
});

function buttonIn(root: HTMLElement, name: string): HTMLElement {
  const match = Array.from(root.querySelectorAll('button')).find((button) => button.textContent === name);
  if (!match) throw new Error(`No button named ${name}`);
  return match;
}
