// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001
// Constitutional basis: C-059 (Implementation Traceability)

import { act, render, screen } from '@testing-library/react';
import { LayoutChoiceProvider, useLayoutChoice } from './LayoutChoice';

function Show() {
  const layout = useLayoutChoice();
  return <p>{`${layout.dock}/${layout.edit}/${layout.voice}/${layout.sections}`}</p>;
}

describe('LayoutChoiceProvider', () => {
  it('gives the defaults without a provider and fills gaps in what the server read', () => {
    const { unmount } = render(<Show />);
    expect(screen.getByText('right/panel/both/tabs')).toBeInTheDocument();
    unmount();
    render(
      <LayoutChoiceProvider initial={{ dock: 'bottom' }}>
        <Show />
      </LayoutChoiceProvider>
    );
    expect(screen.getByText('bottom/panel/both/tabs')).toBeInTheDocument();
  });

  it('follows a live change, and ignores an event that carries no layout', () => {
    render(
      <LayoutChoiceProvider>
        <Show />
      </LayoutChoiceProvider>
    );
    act(() => {
      window.dispatchEvent(new CustomEvent('waooaw:appearance', { detail: { skin: 'classic' } }));
    });
    expect(screen.getByText('right/panel/both/tabs')).toBeInTheDocument();
    act(() => {
      window.dispatchEvent(
        new CustomEvent('waooaw:appearance', { detail: { layout: { voice: 'agent', edit: 'modal' } } })
      );
    });
    expect(screen.getByText('right/modal/agent/tabs')).toBeInTheDocument();
  });
});
