import { act, fireEvent, render, screen } from '@testing-library/react';
import { OpenAgentLink } from './OpenAgentLink';

describe('OpenAgentLink', () => {
  it('shows Opening… on the first click and ignores a second click while the page is coming', () => {
    render(<OpenAgentLink href="/relationships/r-1" label="Open conversation" />);
    const link = screen.getByRole('link', { name: /Open conversation/ });
    expect(link).not.toHaveAttribute('aria-busy', 'true');

    expect(fireEvent.click(link)).toBe(true);
    expect(screen.getByRole('link', { name: /Opening/ })).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByRole('link', { name: /Opening/ })).toHaveAttribute('aria-disabled', 'true');

    expect(fireEvent.click(screen.getByRole('link', { name: /Opening/ }))).toBe(false);
  });

  it('lets the customer try again if the page never arrives', () => {
    jest.useFakeTimers();
    render(<OpenAgentLink href="/relationships/r-1" label="Open conversation" />);
    fireEvent.click(screen.getByRole('link', { name: /Open conversation/ }));
    expect(screen.getByRole('link', { name: /Opening/ })).toBeInTheDocument();

    act(() => {
      jest.advanceTimersByTime(10_000);
    });

    expect(screen.getByRole('link', { name: /Open conversation/ })).not.toHaveAttribute('aria-busy', 'true');
    jest.useRealTimers();
  });
});
