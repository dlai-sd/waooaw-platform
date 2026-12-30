// covers M07-A02-02, M07-A04-01, M07-A04-02-b (account and this browser keep one look; a newer local choice is not lost)
// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R006, WC203-R007
// Implements: work-contracts/WC-204-demo-walk-defects-and-landing-polish.md WC204-R004
// Constitutional basis: C-026 (Tenant Isolation), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { act, fireEvent, render, screen } from '@testing-library/react';
import { getMessages } from '@/lib/i18n';
import { commitLayout, layoutNames, layoutCookieName, skinCookieName } from '@/lib/skin';
import { AppearanceSync } from './AppearanceSync';

const messages = getMessages('en');

function serve(read: { ok: boolean; appearance?: unknown } | 'fail') {
  const fetcher = jest.fn(async (_url: string, init?: RequestInit) => {
    if (init?.method === 'PUT') return { ok: true, json: async () => ({}) };
    if (read === 'fail') throw new Error('offline');
    return { ok: read.ok, json: async () => ({ appearance: read.appearance }) };
  });
  global.fetch = fetcher as never;
  return fetcher;
}

const puts = (fetcher: jest.Mock) =>
  fetcher.mock.calls
    .filter(([, init]) => init?.method === 'PUT')
    .map(([, init]) => (JSON.parse(String(init?.body)) as { appearance: string }).appearance);

function renderSync() {
  return render(
    <div className="app-shell" data-skin="pulse" data-testid="shell">
      <AppearanceSync messages={messages} />
    </div>
  );
}

async function settle() {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
  });
}

describe('AppearanceSync', () => {
  beforeEach(() => {
    localStorage.clear();
    jest.useFakeTimers();
    document.documentElement.dataset.theme = 'dark';
    for (const name of ['density', 'motion', 'palette', 'welcomed'])
      document.cookie = `waooaw-${name}=; Path=/; Max-Age=0`;
    document.cookie = `${skinCookieName}=; Path=/; Max-Age=0`;
    for (const name of layoutNames) document.cookie = `${layoutCookieName(name)}=; Path=/; Max-Age=0`;
  });
  afterEach(() => jest.useRealTimers());

  it('applies a saved look on arrival, live, and writes this browser to match, without saving it back', async () => {
    const fetcher = serve({ ok: true, appearance: 'skin=classic&dock=bottom&welcomed=1' });
    renderSync();
    await settle();

    const shell = screen.getByTestId('shell');
    expect(shell.dataset).toMatchObject({ skin: 'classic', dock: 'bottom' });
    expect(document.cookie).toContain('waooaw-skin=classic');
    expect(document.cookie).toContain('waooaw-dock=bottom');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    act(() => {
      jest.advanceTimersByTime(2000);
    });
    expect(puts(fetcher)).toEqual([]);
  });

  it('sends the choices this browser already holds to an empty account, once, and offers no welcome', async () => {
    document.cookie = `${skinCookieName}=sunrise; Path=/`;
    const fetcher = serve({ ok: true, appearance: '' });
    renderSync();
    await settle();

    expect(puts(fetcher)).toEqual(['skin=sunrise&welcomed=1']);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('offers the welcome to a person who has chosen nothing, and remembers a skip on the account', async () => {
    const fetcher = serve({ ok: true, appearance: '' });
    renderSync();
    await settle();

    expect(screen.getByRole('dialog', { name: messages.welcomeTitle })).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole('button', { name: messages.welcomeSkip })[0]);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(puts(fetcher)).toEqual(['skin=pulse&welcomed=1']);
  });

  it('saves a later change a moment after it is made, as one request however many changes', async () => {
    const fetcher = serve({ ok: true, appearance: 'skin=classic&welcomed=1' });
    renderSync();
    await settle();

    act(() => {
      commitLayout({ dock: 'bottom' });
      commitLayout({ edit: 'inline' });
    });
    expect(puts(fetcher)).toEqual([]);
    act(() => {
      jest.advanceTimersByTime(900);
    });
    expect(puts(fetcher)).toEqual(['skin=classic&dock=bottom&edit=inline&welcomed=1']);
  });

  it.each([['fail' as const], [{ ok: false }], [{ ok: true, appearance: 7 }]])(
    'stays silent and keeps the browser as it is when the account cannot be read (%j)',
    async (read) => {
      const fetcher = serve(read);
      renderSync();
      await settle();

      act(() => {
        commitLayout({ dock: 'bottom' });
        jest.advanceTimersByTime(2000);
      });
      expect(puts(fetcher)).toEqual([]);
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    }
  );

  it('treats an unknown saved value as nothing saved', async () => {
    serve({ ok: true, appearance: 'skin=neon' });
    renderSync();
    await settle();
    expect(screen.getByRole('dialog', { name: messages.welcomeTitle })).toBeInTheDocument();
  });

  it('sends a pending change when the page is hidden, before the delay has passed (WC204-R004)', async () => {
    const fetcher = serve({ ok: true, appearance: 'skin=classic&welcomed=1' });
    renderSync();
    await settle();

    act(() => {
      commitLayout({ dock: 'bottom' });
      window.dispatchEvent(new Event('pagehide'));
    });
    expect(puts(fetcher)).toEqual(['skin=classic&dock=bottom&welcomed=1']);
    const [, init] = fetcher.mock.calls.find(([, call]) => call?.method === 'PUT') ?? [];
    expect(init?.keepalive).toBe(true);
    act(() => {
      jest.advanceTimersByTime(2000);
    });
    expect(puts(fetcher)).toHaveLength(1);
  });

  it('keeps a newer choice made here over the older value on the account after a quick reload (WC204-R004)', async () => {
    localStorage.setItem('waooaw:look-pending', '1');
    document.cookie = `${layoutCookieName('dock')}=bottom; Path=/`;
    const fetcher = serve({ ok: true, appearance: 'skin=classic&welcomed=1' });
    renderSync();
    await settle();

    expect(screen.getByTestId('shell').dataset.skin).toBe('pulse');
    expect(puts(fetcher)).toEqual(['skin=pulse&dock=bottom&welcomed=1']);
    expect(localStorage.getItem('waooaw:look-pending')).toBeNull();
  });

  it('forgets the pending mark once the account has the change', async () => {
    serve({ ok: true, appearance: 'skin=classic&welcomed=1' });
    renderSync();
    await settle();
    act(() => {
      commitLayout({ dock: 'bottom' });
    });
    expect(localStorage.getItem('waooaw:look-pending')).toBe('1');
    await act(async () => {
      jest.advanceTimersByTime(900);
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(localStorage.getItem('waooaw:look-pending')).toBeNull();
  });
});
