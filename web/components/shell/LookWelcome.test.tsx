// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R007, WC203-R010
// Constitutional basis: C-001 (Human Override), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { fireEvent, render, screen } from '@testing-library/react';
import { getMessages } from '@/lib/i18n';
import { LayoutChoiceProvider } from './LayoutChoice';
import { LookWelcome } from './LookWelcome';

const messages = getMessages('en');

function renderWelcome(onFinish = jest.fn()) {
  const view = render(
    <div className="app-shell" data-skin="pulse" data-testid="shell">
      <LayoutChoiceProvider>
        <LookWelcome messages={messages} onFinish={onFinish} />
      </LayoutChoiceProvider>
    </div>
  );
  return { ...view, onFinish };
}

describe('LookWelcome', () => {
  beforeEach(() => {
    document.documentElement.dataset.theme = 'dark';
    for (const name of ['skin', 'palette', 'dock', 'edit']) document.cookie = `waooaw-${name}=; Path=/; Max-Age=0`;
  });

  it('walks through skin, colour and layout, applying each choice at once', () => {
    renderWelcome();
    const shell = screen.getByTestId('shell');
    expect(screen.getByText('Step 1 of 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: messages.stepBack })).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: 'Classic' }));
    expect(shell.dataset.skin).toBe('classic');
    expect(screen.getByRole('button', { name: 'Classic' })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.click(screen.getByRole('button', { name: messages.stepNext }));
    expect(screen.getByText('Step 2 of 3')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: `${messages.accentOption} 4` }));
    expect(shell.style.getPropertyValue('--skin-accent')).toMatch(/^#[0-9a-f]{6}$/);
    expect(screen.getByRole('button', { name: `${messages.accentOption} 4` })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.click(screen.getByRole('button', { name: messages.stepNext }));
    expect(screen.getByText('Step 3 of 3')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: messages.dockBottom }));
    fireEvent.click(screen.getByRole('button', { name: messages.editModal }));
    expect(shell.dataset).toMatchObject({ dock: 'bottom', edit: 'modal' });
    expect(screen.getByRole('button', { name: messages.dockBottom })).toHaveAttribute('aria-pressed', 'true');
  });

  it('goes back, and finishes with Done on the last step', () => {
    const { onFinish } = renderWelcome();
    fireEvent.click(screen.getByRole('button', { name: messages.stepNext }));
    fireEvent.click(screen.getByRole('button', { name: messages.stepBack }));
    expect(screen.getByText('Step 1 of 3')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: messages.stepNext }));
    fireEvent.click(screen.getByRole('button', { name: messages.stepNext }));
    expect(screen.queryByRole('button', { name: messages.stepNext })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: messages.welcomeDone }));
    expect(onFinish).toHaveBeenCalledTimes(1);
  });

  it('can be skipped at any step, with the button or Escape, and changes nothing by itself', () => {
    const { onFinish } = renderWelcome();
    const shell = screen.getByTestId('shell');
    fireEvent.click(screen.getAllByRole('button', { name: messages.welcomeSkip })[0]);
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' });
    expect(onFinish).toHaveBeenCalledTimes(2);
    expect(shell.dataset.skin).toBe('pulse');
  });
});
