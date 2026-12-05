// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R005
// Constitutional basis: C-049, C-059
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { ModelPicker } from './ModelPicker';

const models = [
  {
    modelId: 'm1',
    displayName: 'Gemini Flash',
    version: '2.0',
    costTier: 'FREE',
    guidance: 'Good for first questions',
    trialDefault: true,
  },
  {
    modelId: 'm2',
    displayName: 'Claude Sonnet',
    version: '4',
    costTier: 'HIGH',
    guidance: 'Best for plans',
    trialDefault: false,
  },
];

describe('ModelPicker', () => {
  beforeEach(() => {
    localStorage.clear();
    global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => ({ items: models }) } as Response);
  });

  it('lists the enabled models with a plain cost level, shows the Trial default first, and keeps the choice in the browser', async () => {
    render(<ModelPicker />);
    const button = await screen.findByRole('button', { name: /Gemini Flash · Free/ });

    fireEvent.click(button);
    const list = within(screen.getByRole('list', { name: 'Models' }));
    expect(
      list.getByRole('button', { name: /Gemini Flash.*version 2\.0.*Free · starts a Trial · Good for first questions/ })
    ).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText(/Chat uses the platform's standard model for now/)).toBeInTheDocument();

    fireEvent.click(list.getByRole('button', { name: /Claude Sonnet/ }));
    expect(localStorage.getItem('waooaw:model-choice')).toBe('m2');
    expect(await screen.findByRole('button', { name: /Claude Sonnet · High cost/ })).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'Models' })).not.toBeInTheDocument();
  });

  it('accepts a plain list, closes with Escape, and shows nothing when no model is available', async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => models } as Response);
    const { container, unmount } = render(<ModelPicker />);
    fireEvent.click(await screen.findByRole('button', { name: /Gemini Flash/ }));
    expect(screen.getByRole('list', { name: 'Models' })).toBeInTheDocument();
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('list', { name: 'Models' })).not.toBeInTheDocument();
    unmount();

    global.fetch = jest.fn().mockResolvedValue({ ok: false } as Response);
    const empty = render(<ModelPicker />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    expect(empty.container).toBeEmptyDOMElement();
    expect(container).toBeDefined();
  });
});
