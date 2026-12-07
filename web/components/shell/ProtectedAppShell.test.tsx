import { fireEvent, render, screen } from '@testing-library/react';
import { ProtectedAppShell } from './ProtectedAppShell';
import { getMessages } from '@/lib/i18n';

let mockPathname = '/marketplace';
jest.mock('next/navigation', () => ({ usePathname: () => mockPathname }));
jest.mock('@/components/auth/SignOutCommand', () => ({
  AccountSwitchCommand: () => <button type="button">Switch account</button>,
  SignOutCommand: () => <button type="button">Sign out</button>,
}));
jest.mock('@/components/auth/SessionValidityGuard', () => ({ SessionValidityGuard: () => null }));
jest.mock('@/components/conversation/PersistentConversationDock', () => ({ PersistentConversationDock: () => null }));
jest.mock('./ExperienceControls', () => ({ ExperienceControls: () => null }));
jest.mock('./RouteAwareEmergencyStop', () => ({ RouteAwareEmergencyStop: () => null }));
jest.mock('./AppShell', () => ({
  AppShell: ({
    applicationControls,
    children,
  }: { applicationControls: React.ReactNode; children: React.ReactNode }) => (
    <>
      <div>{applicationControls}</div>
      <main>{children}</main>
    </>
  ),
}));

function requiredDetails(control: HTMLElement): HTMLDetailsElement {
  const details = control.closest('details');
  if (!(details instanceof HTMLDetailsElement)) throw new Error('Account control must be inside details');
  return details;
}

describe('ProtectedAppShell account menu', () => {
  beforeEach(() => {
    mockPathname = '/marketplace';
  });

  it('marks the current Account menu page like the side navigation does', () => {
    mockPathname = '/access';
    const { rerender } = render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} showAccess variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    const link = (name: string) => screen.getByRole('link', { name, hidden: true });
    expect(link('Staff access')).toHaveAttribute('aria-current', 'page');
    expect(link('Profile')).not.toHaveAttribute('aria-current');
    expect(link('Billing')).not.toHaveAttribute('aria-current');

    mockPathname = '/billing/invoices';
    rerender(
      <ProtectedAppShell locale="en" messages={getMessages('en')} showAccess variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(link('Billing')).toHaveAttribute('aria-current', 'page');
    expect(link('Staff access')).not.toHaveAttribute('aria-current');
  });

  it('closes the menu when a link is chosen and when the page changes', () => {
    const view = () => (
      <ProtectedAppShell locale="en" messages={getMessages('en')} showAccess variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    const { rerender } = render(view());
    const drawer = requiredDetails(screen.getByLabelText('Account'));

    fireEvent.click(screen.getByLabelText('Account'));
    expect(drawer).toHaveAttribute('open');
    const billing = screen.getByRole('link', { name: 'Billing', hidden: true });
    billing.addEventListener('click', (event) => event.preventDefault());
    fireEvent.click(billing);
    expect(drawer).not.toHaveAttribute('open');

    fireEvent.click(screen.getByLabelText('Account'));
    expect(drawer).toHaveAttribute('open');
    mockPathname = '/access';
    rerender(view());
    expect(drawer).not.toHaveAttribute('open');
  });

  it('offers Staff access only to a person with a staff grant', () => {
    const { unmount } = render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.queryByRole('link', { name: 'Staff access', hidden: true })).not.toBeInTheDocument();
    unmount();

    render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} showAccess variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByRole('link', { name: 'Staff access', hidden: true })).toHaveAttribute('href', '/access');
  });

  it('closes on an outside pointer interaction', () => {
    render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} variant="customer">
        <button type="button">Page action</button>
      </ProtectedAppShell>
    );
    const toggle = screen.getByLabelText('Account');
    const drawer = requiredDetails(toggle);

    fireEvent.click(toggle);
    expect(drawer).toHaveAttribute('open');
    fireEvent.pointerDown(screen.getByRole('button', { name: 'Page action' }));
    expect(drawer).not.toHaveAttribute('open');
  });

  it('closes on Escape and restores focus to the account control', () => {
    render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} variant="customer">
        <span>Content</span>
      </ProtectedAppShell>
    );
    const toggle = screen.getByLabelText('Account');
    const drawer = requiredDetails(toggle);

    fireEvent.click(toggle);
    fireEvent.keyDown(window, { key: 'Escape' });

    expect(drawer).not.toHaveAttribute('open');
    expect(toggle).toHaveFocus();
  });
});

describe('ProtectedAppShell appearance (WC200-R003)', () => {
  const appearance = { palette: {}, skin: 'pulse' as const, style: {} };

  it('offers the quick skin switch to a customer who has an appearance', () => {
    render(
      <ProtectedAppShell appearance={appearance} locale="en" messages={getMessages('en')} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByLabelText(getMessages('en').skinPicker)).toBeInTheDocument();
  });

  it('shows no skin switch without an appearance, and none on the Founder shell', () => {
    const { rerender } = render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.queryByLabelText(getMessages('en').skinPicker)).not.toBeInTheDocument();
    rerender(
      <ProtectedAppShell appearance={appearance} messages={getMessages('en')} variant="founder">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.queryByLabelText(getMessages('en').skinPicker)).not.toBeInTheDocument();
  });
});
