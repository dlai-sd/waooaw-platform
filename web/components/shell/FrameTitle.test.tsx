// Implements: work-contracts/WC-221-ai-native-trial-recovery.md S-07, A-01
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { getMessages } from '@/lib/i18n';
import { render, screen, waitFor, within } from '@testing-library/react';
import { ProtectedAppShell } from './ProtectedAppShell';

jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));
jest.mock('@/lib/sign-in-start', () => ({ startSignIn: jest.fn() }));
let mockPathname = '/founder/switches';
jest.mock('next/navigation', () => ({ usePathname: () => mockPathname }));
jest.mock('@/components/conversation/PersistentConversationDock', () => ({ PersistentConversationDock: () => null }));

const messages = getMessages('en');

function renderShell(variant: 'customer' | 'founder' = 'founder') {
  return render(
    <ProtectedAppShell messages={messages} variant={variant}>
      <section className="portal-page">
        <header className="portal-heading">
          <h1>Page heading</h1>
        </header>
        <p>Page content</p>
      </section>
    </ProtectedAppShell>
  );
}

describe('the page title in the top frame', () => {
  beforeEach(() => {
    document.title = 'WAOOAW | Hire expert AI professionals';
    mockPathname = '/founder/switches';
    global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => ({}) } as Response);
  });

  it('puts the registered title and its one line after the logo, and marks the shell so the in-page heading hides', () => {
    renderShell();

    const frame = within(document.querySelector('.app-topbar') as HTMLElement);
    expect(frame.getByRole('heading', { level: 1, name: 'Feature switches' })).toBeInTheDocument();
    expect(frame.getByText('Turn features on or off. Every change is recorded.')).toBeInTheDocument();
    expect(document.querySelector('.app-shell')).toHaveClass('has-frame-title');
    expect(document.querySelector('.app-topbar-start .app-frame-title')).not.toBeNull();
  });

  it('sets the tab title from the registry, and sets it again when the framework writes its own', async () => {
    renderShell();

    await waitFor(() => expect(document.title).toBe('Feature switches | WAOOAW'));
    document.title = 'Something the framework wrote';
    await waitFor(() => expect(document.title).toBe('Feature switches | WAOOAW'));
  });

  it('follows the route', async () => {
    mockPathname = '/billing';
    renderShell('customer');

    await waitFor(() => expect(document.title).toBe('Billing | WAOOAW'));
    expect(screen.getByRole('heading', { level: 1, name: 'Billing' })).toBeInTheDocument();
  });

  it('leaves a page the registry does not know exactly as it is, with its own heading and tab title', () => {
    mockPathname = '/not-in-the-registry';
    renderShell();

    expect(document.title).toBe('WAOOAW | Hire expert AI professionals');
    expect(document.querySelector('.app-shell')).not.toHaveClass('has-frame-title');
    expect(document.querySelector('.app-frame-title')).toBeNull();
    expect(screen.getByRole('heading', { level: 1, name: 'Page heading' })).toBeInTheDocument();
  });
});
