// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-023, C-059, C-063
import { fireEvent, render, screen } from '@testing-library/react';
import { ProvidersWorkspace } from './ProvidersWorkspace';

jest.mock('./ModelsTab', () => ({ ModelsTab: () => <p>The models list</p> }));

describe('ProvidersWorkspace sections', () => {
  it('opens the Models section from its own tab and returns to the providers', () => {
    render(<ProvidersWorkspace initialProviders={[]} />);
    expect(screen.getByRole('tab', { name: 'Providers' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText(/No providers are registered yet/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: 'Models' }));

    expect(screen.getByText('The models list')).toBeInTheDocument();
    expect(screen.queryByText(/No providers are registered yet/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'Providers' }));
    expect(screen.getByText(/No providers are registered yet/)).toBeInTheDocument();
  });
});
