// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001, WC201-R002, WC201-R004, WC201-R005
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001, WC202-R003, WC202-R006
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { render, screen } from '@testing-library/react';
import { getMessages } from '@/lib/i18n';
import { ProtectedAppShell } from './ProtectedAppShell';

jest.mock('next/navigation', () => ({ usePathname: () => '/settings' }));
jest.mock('@/components/auth/SignOutCommand', () => ({
  AccountSwitchCommand: () => null,
  SignOutCommand: () => null,
}));
jest.mock('@/components/auth/SessionValidityGuard', () => ({ SessionValidityGuard: () => null }));
jest.mock('@/components/conversation/PersistentConversationDock', () => ({ PersistentConversationDock: () => null }));
jest.mock('./AppearanceSync', () => ({ AppearanceSync: () => null }));
jest.mock('./ExperienceControls', () => ({ ExperienceControls: () => <p>experience controls</p> }));
jest.mock('./RouteAwareEmergencyStop', () => ({ RouteAwareEmergencyStop: () => null }));
// The real shell frame is covered elsewhere. This one shows the left menu and the values the shell hands to the frame.
jest.mock('./AppShell', () => ({
  AppShell: ({
    sideNavigation,
    density,
    layout,
    layoutTools,
    motionChoice,
    reduceMotion,
    skin,
    children,
  }: {
    sideNavigation: React.ReactNode;
    layout?: { dock?: string };
    layoutTools?: React.ReactNode;
    density?: string;
    motionChoice?: boolean;
    reduceMotion?: boolean;
    skin?: string;
    children: React.ReactNode;
  }) => (
    <div
      data-density={density}
      data-dock={layout?.dock}
      data-motion-choice={String(Boolean(motionChoice))}
      data-reduce-motion={String(Boolean(reduceMotion))}
      data-skin={skin}
      data-testid="frame"
    >
      <aside>{sideNavigation}</aside>
      {layoutTools}
      <main>{children}</main>
    </div>
  ),
}));

const messages = getMessages('en');
const appearance = {
  density: 'compact' as const,
  palette: {},
  reduceMotion: true,
  skin: 'sunrise' as const,
  style: {},
};

describe('the left menu ends with My look and feel', () => {
  it.each(['customer', 'founder'] as const)('offers it to the %s shell, the same one entry for everyone', (variant) => {
    render(
      <ProtectedAppShell appearance={appearance} messages={messages} variant={variant}>
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByRole('button', { name: messages.lookAndFeel })).toBeInTheDocument();
    expect(screen.queryByText('experience controls')).not.toBeInTheDocument();
  });

  it('hands the skin, density and both motion choices to the frame for every signed-in shell', () => {
    const { rerender } = render(
      <ProtectedAppShell
        appearance={appearance}
        messages={messages}
        variant="customer"
        workspaceLayout={{ reduceMotion: true } as never}
      >
        <p>Page</p>
      </ProtectedAppShell>
    );
    const frame = screen.getByTestId('frame');
    expect(frame).toHaveAttribute('data-skin', 'sunrise');
    expect(frame).toHaveAttribute('data-density', 'compact');
    expect(frame).toHaveAttribute('data-motion-choice', 'true');
    expect(frame).toHaveAttribute('data-reduce-motion', 'true');
    rerender(
      <ProtectedAppShell appearance={appearance} messages={messages} variant="founder">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByTestId('frame')).toHaveAttribute('data-skin', 'sunrise');
  });

  it('hands the layout choices to the frame, with the guide card of the screen above the page (WC202)', () => {
    render(
      <ProtectedAppShell
        appearance={{ ...appearance, layout: { dock: 'bottom' } }}
        messages={messages}
        variant="founder"
      >
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByTestId('frame')).toHaveAttribute('data-dock', 'bottom');
    // The route is Settings, which has a card.
    expect(screen.getByRole('complementary', { name: messages.guideLabel })).toHaveTextContent(messages.guideSettings);
  });

  it('shows the conversation buttons only to a registered customer, because only that shell has the conversation', () => {
    const { rerender } = render(
      <ProtectedAppShell appearance={appearance} messages={messages} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.queryByRole('button', { name: messages.conversation })).not.toBeInTheDocument();
    rerender(
      <ProtectedAppShell appearance={appearance} identitySession={{} as never} messages={messages} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.getByRole('button', { name: messages.conversation })).toBeInTheDocument();
  });

  it('keeps the earlier theme and language controls when no appearance is given', () => {
    render(
      <ProtectedAppShell messages={messages} variant="customer">
        <p>Page</p>
      </ProtectedAppShell>
    );
    expect(screen.queryByRole('button', { name: messages.lookAndFeel })).not.toBeInTheDocument();
    expect(screen.getByText('experience controls')).toBeInTheDocument();
    expect(screen.getByTestId('frame')).not.toHaveAttribute('data-skin');
  });
});
