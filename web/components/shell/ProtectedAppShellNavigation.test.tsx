import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { ReactNode } from 'react';
import { ProtectedAppShell } from './ProtectedAppShell';
import { getMessages } from '@/lib/i18n';

jest.mock('next/navigation', () => ({ usePathname: () => '/profile' }));
jest.mock('@/components/auth/SignOutCommand', () => ({
  AccountSwitchCommand: () => null,
  SignOutCommand: () => null,
}));
jest.mock('@/components/auth/SessionValidityGuard', () => ({ SessionValidityGuard: () => null }));
jest.mock('@/components/conversation/PersistentConversationDock', () => ({ PersistentConversationDock: () => null }));
jest.mock('./ExperienceControls', () => ({ ExperienceControls: () => null }));
jest.mock('./RouteAwareEmergencyStop', () => ({ RouteAwareEmergencyStop: () => null }));
jest.mock('./AppShell', () => ({
  AppShell: ({
    children,
    sideNavigation,
    navigationOpener,
  }: { children: ReactNode; sideNavigation: ReactNode; navigationOpener?: ReactNode }) => (
    <>
      {navigationOpener}
      {sideNavigation}
      <main>{children}</main>
    </>
  ),
}));

function renderShell(navigationVisibility: 'VISIBLE' | 'HIDDEN') {
  return render(
    <ProtectedAppShell
      locale="en"
      messages={getMessages('en')}
      variant="customer"
      workspaceLayout={{
        schemaVersion: '1',
        preferenceVersion: 1,
        navigationVisibility,
        progressVisibility: 'VISIBLE',
        conversationWidthPercent: 40,
        reduceMotion: false,
        updatedAt: new Date(),
      }}
    >
      <p>Page</p>
    </ProtectedAppShell>
  );
}

describe('ProtectedAppShell navigation width state', () => {
  beforeEach(() => localStorage.clear());

  it('exposes the expanded state the page column width is keyed on', () => {
    renderShell('VISIBLE');
    const navigation = document.getElementById('customer-navigation');
    expect(navigation).toHaveAttribute('data-expanded', 'false');

    fireEvent.click(screen.getByRole('button', { name: 'Expand navigation' }));
    expect(navigation).toHaveAttribute('data-expanded', 'true');

    fireEvent.click(screen.getByRole('button', { name: 'Collapse navigation' }));
    expect(navigation).toHaveAttribute('data-expanded', 'false');
  });

  it('starts hidden even when the server default says visible, and opens when this browser last opened it', () => {
    renderShell('VISIBLE');
    expect(document.getElementById('customer-navigation')).toHaveAttribute('data-expanded', 'false');
    cleanup();
    localStorage.setItem('waooaw:navigation-expanded', 'true');
    renderShell('VISIBLE');
    expect(document.getElementById('customer-navigation')).toHaveAttribute('data-expanded', 'true');
  });

  it('shows My Agents and the Marketplace to a customer and neither to a Founder session', () => {
    const { unmount } = render(
      <ProtectedAppShell locale="en" messages={getMessages('en')} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByRole('link', { name: /my agents/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /marketplace/i })).toBeInTheDocument();
    unmount();

    render(
      <ProtectedAppShell founderSession locale="en" messages={getMessages('en')} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.queryByRole('link', { name: /my agents/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /marketplace/i })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: /alerts/i })).toBeInTheDocument();
  });
});
