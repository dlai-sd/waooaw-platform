// Implements: work-contracts/WC-232-native-ai-customer-experience.md (runtime activation switches)
// Constitutional basis: C-059

import { render, screen } from '@testing-library/react';
import { noFlags } from '@/lib/experience/flags';
import { ExperienceFlagsProvider, useExperienceFlags } from './ExperienceFlagsProvider';

function Probe() {
  const flags = useExperienceFlags();
  return <p data-testid="probe">{String(flags.intentFirst)}</p>;
}

describe('ExperienceFlagsProvider', () => {
  it('defaults every flag to false without a provider', () => {
    render(<Probe />);
    expect(screen.getByTestId('probe')).toHaveTextContent('false');
  });

  it('passes the flags through and consumers re-render when they change', () => {
    const { rerender } = render(
      <ExperienceFlagsProvider flags={{ ...noFlags, intentFirst: true }}>
        <Probe />
      </ExperienceFlagsProvider>
    );
    expect(screen.getByTestId('probe')).toHaveTextContent('true');
    rerender(
      <ExperienceFlagsProvider flags={noFlags}>
        <Probe />
      </ExperienceFlagsProvider>
    );
    expect(screen.getByTestId('probe')).toHaveTextContent('false');
  });
});
