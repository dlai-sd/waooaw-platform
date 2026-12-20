// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004, WC200-R008
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001, WC201-R002, WC201-R003, WC201-R004, WC201-R005, WC201-R009
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001, WC202-R002
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { getMessages } from '@/lib/i18n';
import { densityCookieName, motionCookieName, paletteCookieName, parsePalette, skinCookieName } from '@/lib/skin';
import { AppShell } from './AppShell';
import { LookAndFeelMenu, LookAndFeelPanel } from './SkinControls';

const messages = getMessages('en');
const initial = { skin: 'pulse' as const, palette: {} };

function cookieValue(name: string): string | undefined {
  return document.cookie
    .split('; ')
    .find((part) => part.startsWith(`${name}=`))
    ?.slice(name.length + 1);
}

function buttonIn(root: HTMLElement, name: string): HTMLElement {
  const match = Array.from(root.querySelectorAll('button')).find((button) => button.textContent === name);
  if (!match) throw new Error(`No button named ${name}`);
  return match;
}

function renderPanel(state: Parameters<typeof LookAndFeelPanel>[0]['initial'] = initial) {
  const view = render(
    <div className="app-shell" data-skin="pulse" data-testid="shell">
      <LookAndFeelPanel initial={state} messages={messages} />
    </div>
  );
  return {
    ...view,
    shell: screen.getByTestId('shell'),
    panel: screen.getByRole('region', { name: messages.lookAndFeel }),
  };
}

describe('My look and feel panel', () => {
  beforeEach(() => {
    document.documentElement.dataset.theme = 'dark';
    for (const name of [skinCookieName, paletteCookieName, densityCookieName, motionCookieName]) {
      document.cookie = `${name}=; Path=/; Max-Age=0`;
    }
  });

  it('changes the skin on the fly and remembers it in a cookie', () => {
    const { shell, panel } = renderPanel();
    fireEvent.click(buttonIn(panel, 'Classic'));
    expect(shell.dataset.skin).toBe('classic');
    expect(cookieValue(skinCookieName)).toBe('classic');
    expect(buttonIn(panel, 'Classic')).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(panel, 'Calm Pulse')).toHaveAttribute('aria-pressed', 'false');
  });

  it('offers the language here by default and leaves it out when Settings keeps its one language control', () => {
    const { unmount } = renderPanel();
    expect(screen.getByRole('combobox', { name: messages.language })).toBeInTheDocument();
    unmount();

    render(
      <div className="app-shell" data-skin="pulse">
        <LookAndFeelPanel initial={initial} messages={messages} showLanguage={false} />
      </div>
    );
    expect(screen.queryByRole('combobox', { name: messages.language })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: messages.lightTheme })).toBeInTheDocument();
  });

  it('applies a palette instantly and stores it', () => {
    const { shell, panel } = renderPanel();
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 4` }));
    expect(shell.style.getPropertyValue('--skin-accent')).toMatch(/^#[0-9a-f]{6}$/);
    fireEvent.click(buttonIn(panel, messages.toneInk));
    fireEvent.click(buttonIn(panel, messages.cornersRound));
    fireEvent.click(buttonIn(panel, messages.depthRich));
    fireEvent.click(buttonIn(panel, messages.pulseOff));
    expect(shell.style.getPropertyValue('--skin-pulse')).toBe('none');
    expect(shell.style.getPropertyValue('--skin-r-l')).toBe('34px');
    expect(parsePalette(cookieValue(paletteCookieName))).toMatchObject({
      accent: '#7a5af0',
      tone: 'ink',
      corners: 'round',
      depth: 'rich',
      pulse: 'off',
    });
    expect(buttonIn(panel, messages.toneInk)).toHaveAttribute('aria-pressed', 'true');
  });

  it('accepts any custom colour', () => {
    const { shell } = renderPanel();
    fireEvent.change(screen.getByLabelText(messages.customColour), { target: { value: '#F5D000' } });
    expect(parsePalette(cookieValue(paletteCookieName)).accent).toBe('#f5d000');
    expect(shell.style.getPropertyValue('--skin-on-accent')).not.toBe('');
  });

  it('resets the palette, and choosing a skin starts from that skin but keeps density and motion', () => {
    const { shell, panel } = renderPanel();
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 3` }));
    fireEvent.click(buttonIn(panel, messages.paletteReset));
    expect(shell.style.getPropertyValue('--skin-accent')).toBe('');
    expect(parsePalette(cookieValue(paletteCookieName))).toEqual({});

    fireEvent.click(buttonIn(panel, messages.densityCompact));
    fireEvent.click(buttonIn(panel, messages.motionReduce));
    fireEvent.click(buttonIn(panel, messages.toneWarm));
    fireEvent.click(buttonIn(panel, 'Sunrise'));
    expect(shell.style.getPropertyValue('--skin-panel')).toBe('');
    expect(parsePalette(cookieValue(paletteCookieName))).toEqual({});
    expect(shell.dataset.density).toBe('compact');
    expect(shell.dataset.motionChoice).toBe('reduce');
  });

  it('lets the person choose a density, or leave it to each screen', () => {
    const { shell, panel } = renderPanel();
    expect(buttonIn(panel, messages.densityAuto)).toHaveAttribute('aria-pressed', 'true');
    expect(shell.dataset.density).toBeUndefined();
    fireEvent.click(buttonIn(panel, messages.densityCompact));
    expect(shell.dataset.density).toBe('compact');
    expect(cookieValue(densityCookieName)).toBe('compact');
    expect(buttonIn(panel, messages.densityCompact)).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(buttonIn(panel, messages.densityComfortable));
    expect(shell.dataset.density).toBe('comfortable');
    fireEvent.click(buttonIn(panel, messages.densityAuto));
    expect(shell.dataset.density).toBeUndefined();
    expect(cookieValue(densityCookieName)).toBeUndefined();
  });

  it('lets the person reduce motion, and normal clears it', () => {
    const { shell, panel } = renderPanel();
    expect(buttonIn(panel, messages.motionNormal)).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(buttonIn(panel, messages.motionReduce));
    expect(shell.dataset.motionChoice).toBe('reduce');
    expect(cookieValue(motionCookieName)).toBe('reduce');
    fireEvent.click(buttonIn(panel, messages.motionNormal));
    expect(shell.dataset.motionChoice).toBeUndefined();
    expect(cookieValue(motionCookieName)).toBeUndefined();
  });

  it('starts from the stored density and motion', () => {
    const { panel } = renderPanel({ ...initial, density: 'compact', reduceMotion: true });
    expect(buttonIn(panel, messages.densityCompact)).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(panel, messages.motionReduce)).toHaveAttribute('aria-pressed', 'true');
  });

  it('recomputes the readable accent colours when the theme changes, with no reload', async () => {
    const { shell } = renderPanel();
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 3` }));
    expect(shell.style.getPropertyValue('--skin-accent-ink')).toBe('#f58b20');
    act(() => {
      document.documentElement.dataset.theme = 'light';
    });
    await waitFor(() => expect(shell.style.getPropertyValue('--skin-accent-ink')).not.toBe('#f58b20'));
    expect(shell.style.getPropertyValue('--skin-accent')).toBe('#f58b20');
  });

  it('hosts the language and theme controls, so they live in one place', () => {
    renderPanel();
    expect(screen.getByLabelText(messages.language)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: messages.lightTheme })).toBeInTheDocument();
    expect(screen.getByRole('group', { name: messages.surfaceTone })).toBeInTheDocument();
  });
});

describe('My look and feel menu entry', () => {
  function renderMenu() {
    return render(
      <div className="app-shell" data-skin="pulse">
        <LookAndFeelMenu initial={initial} messages={messages} />
        <button type="button">outside</button>
      </div>
    );
  }

  it('is one button that opens the one panel', () => {
    renderMenu();
    const opener = screen.getByRole('button', { name: messages.lookAndFeel });
    expect(opener).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    fireEvent.click(opener);
    expect(opener).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('dialog', { name: messages.lookAndFeel })).toBeInTheDocument();
    expect(screen.getByRole('region', { name: messages.lookAndFeel })).toBeInTheDocument();
  });

  it('closes with Escape and returns focus to its button', () => {
    renderMenu();
    const opener = screen.getByRole('button', { name: messages.lookAndFeel });
    fireEvent.click(opener);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
    fireEvent.click(opener);
    fireEvent.keyDown(window, { key: 'a' });
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('closes from its close button and from a click outside, but not from a click inside', () => {
    renderMenu();
    const opener = screen.getByRole('button', { name: messages.lookAndFeel });
    fireEvent.click(opener);
    fireEvent.click(screen.getByRole('button', { name: messages.closeLabel }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
    fireEvent.click(opener);
    fireEvent.pointerDown(screen.getByRole('dialog'));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    fireEvent.pointerDown(screen.getByRole('button', { name: 'outside' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });
});

describe('the signed-in shells carry the skin and no other shell does (L1)', () => {
  const props = {
    messages,
    skin: 'sunrise' as const,
    skinStyle: { '--skin-accent': '#ad994c' } as React.CSSProperties,
  };

  function shellOf(container: HTMLElement) {
    return container.querySelector('.app-shell') as HTMLElement;
  }

  it.each(['customer', 'founder'] as const)(
    'marks the %s shell with the skin, palette, density and motion',
    (variant) => {
      const { container } = render(
        <AppShell {...props} density="compact" motionChoice reduceMotion variant={variant}>
          <p>Page</p>
        </AppShell>
      );
      const shell = shellOf(container);
      expect(shell.dataset.skin).toBe('sunrise');
      expect(shell.dataset.density).toBe('compact');
      expect(shell.dataset.motionChoice).toBe('reduce');
      expect(shell.dataset.reduceMotion).toBe('true');
      expect(shell.style.getPropertyValue('--skin-accent')).toBe('#ad994c');
    }
  );

  it.each(['auth'] as const)("leaves the %s shell on today's look", (variant) => {
    const { container } = render(
      <AppShell {...props} density="compact" motionChoice reduceMotion variant={variant}>
        <p>Page</p>
      </AppShell>
    );
    const shell = shellOf(container);
    expect(shell.dataset.skin).toBeUndefined();
    expect(shell.dataset.density).toBeUndefined();
    expect(shell.dataset.motionChoice).toBeUndefined();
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

describe('the Layout group of My look and feel (WC202-R002)', () => {
  beforeEach(() => {
    for (const name of ['dock', 'edit', 'voice', 'sections']) document.cookie = `waooaw-${name}=; Path=/; Max-Age=0`;
  });

  it('shows the defaults as pressed and changes each choice on the shell and in a cookie', () => {
    const { shell, panel } = renderPanel();
    expect(buttonIn(panel, messages.dockRight)).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(panel, messages.editPanel)).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(panel, messages.voiceBoth)).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(panel, messages.sectionsTabs)).toHaveAttribute('aria-pressed', 'true');

    fireEvent.click(buttonIn(panel, messages.dockBottom));
    fireEvent.click(buttonIn(panel, messages.editModal));
    fireEvent.click(buttonIn(panel, messages.voiceGuide));
    fireEvent.click(buttonIn(panel, messages.sectionsSteps));

    expect(shell.dataset).toMatchObject({ dock: 'bottom', edit: 'modal', voice: 'guide', sections: 'steps' });
    expect(cookieValue('waooaw-dock')).toBe('bottom');
    expect(cookieValue('waooaw-edit')).toBe('modal');
    expect(cookieValue('waooaw-voice')).toBe('guide');
    expect(cookieValue('waooaw-sections')).toBe('steps');
    expect(buttonIn(panel, messages.dockBottom)).toHaveAttribute('aria-pressed', 'true');
    expect(buttonIn(panel, messages.dockRight)).toHaveAttribute('aria-pressed', 'false');
  });

  it('starts from the choices the server read, and keeps the skin when a layout choice changes', () => {
    const { shell, panel } = renderPanel({ skin: 'classic', palette: {}, layout: { dock: 'bottom' } });
    expect(buttonIn(panel, messages.dockBottom)).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(buttonIn(panel, messages.editInline));
    expect(shell.dataset.skin).toBe('classic');
    expect(shell.dataset.edit).toBe('inline');
    expect(shell.dataset.dock).toBe('bottom');
  });

  it('follows a change made elsewhere, such as a top-bar button', () => {
    const { panel } = renderPanel();
    act(() => {
      window.dispatchEvent(
        new CustomEvent('waooaw:appearance', {
          detail: { layout: { dock: 'bottom', edit: 'panel', voice: 'both', sections: 'tabs' } },
        })
      );
    });
    expect(buttonIn(panel, messages.dockBottom)).toHaveAttribute('aria-pressed', 'true');
  });
});

describe('the shell marks the four layout choices (WC202-R001)', () => {
  it('marks a signed-in shell with every choice, defaults included', () => {
    const { container } = render(
      <AppShell layout={{ dock: 'bottom', voice: 'agent' }} messages={messages} skin="pulse" variant="founder">
        <p>Page</p>
      </AppShell>
    );
    expect((container.querySelector('.app-shell') as HTMLElement).dataset).toMatchObject({
      dock: 'bottom',
      edit: 'panel',
      voice: 'agent',
      sections: 'tabs',
    });
  });

  it('marks no layout on a public or sign-in shell', () => {
    const { container } = render(
      <AppShell layout={{ dock: 'bottom' }} messages={messages} variant="auth">
        <p>Page</p>
      </AppShell>
    );
    expect((container.querySelector('.app-shell') as HTMLElement).dataset.dock).toBeUndefined();
  });

  it('places the layout tools in the top bar of a signed-in shell', () => {
    render(
      <AppShell layoutTools={<button type="button">Tools</button>} messages={messages} skin="pulse" variant="customer">
        <p>Page</p>
      </AppShell>
    );
    expect(screen.getByRole('button', { name: 'Tools' })).toBeInTheDocument();
  });
});
