// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-023, C-051, C-059, C-063
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import type { ProviderSummary } from '@/lib/provider-admin-client';
import { savePendingStepUp } from '@/lib/step-up-resume';
import { ModelsTab, modelsStepUpKey } from './ModelsTab';

jest.mock('@/components/admin/StepUpCommand', () => ({
  StepUpCommand: ({ payload }: { payload?: unknown }) => (
    <button data-payload={JSON.stringify(payload ?? {})} type="button">
      Confirm with multi-factor sign-in
    </button>
  ),
}));

const providers = [
  { id: 'p-llm', providerName: 'google', displayName: 'Google Gemini', category: 'PLATFORM_LLM' },
  { id: 'p-api', providerName: 'meta', displayName: 'Meta', category: 'AGENT_API' },
] as unknown as ProviderSummary[];

const model = {
  modelId: 'm1',
  providerId: 'p-llm',
  providerName: 'google',
  providerDisplayName: 'Google Gemini',
  displayName: 'Gemini Flash',
  version: '2.0',
  endpointUrl: null,
  costTier: 'FREE',
  enabled: true,
  trialDefault: true,
  guidance: 'Good for first questions',
  updatedAt: '2026-12-05T10:00:00Z',
};

function respond(status: number, body: unknown) {
  return Promise.resolve({ ok: status < 400, status, json: async () => body } as Response);
}

describe('ModelsTab', () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    global.fetch = jest.fn((url: RequestInfo | URL, init?: RequestInit) =>
      String(url).includes('/provider-list/')
        ? respond(409, { code: 'MODEL_LIST_NO_CREDENTIAL', detail: "Save this provider's key to see its live models." })
        : init?.method === 'GET' || init?.method === undefined
          ? respond(200, [model])
          : respond(201, model)
    ) as typeof fetch;
  });

  it('lists the provider’s live models, fills a reviewed one with its price and a new one without', async () => {
    const live = {
      providerName: 'google',
      models: [
        { id: 'gemini-4-hydrogen', displayName: 'Gemini 4 Hydrogen' },
        { id: 'gemini-9-new', displayName: 'Gemini 9 New' },
      ],
    };
    global.fetch = jest.fn((url: RequestInfo | URL) =>
      String(url).includes('/provider-list/p-llm') ? respond(200, live) : respond(200, [model])
    ) as typeof fetch;
    render(<ModelsTab providers={providers} />);
    await screen.findByRole('table');
    await screen.findByText(/own list, read just now/);

    const known = screen.getByLabelText('Known model') as HTMLSelectElement;
    expect(Array.from(known.options).map((option) => option.value)).toEqual(['', 'gemini-4-hydrogen', 'gemini-9-new']);

    fireEvent.change(known, { target: { value: 'gemini-4-hydrogen' } });
    expect(screen.getByLabelText('Cost level')).toHaveValue('MEDIUM');

    fireEvent.change(known, { target: { value: 'gemini-9-new' } });
    expect(screen.getByLabelText('Name')).toHaveValue('Gemini 9 New');
    expect(screen.getByLabelText('Version')).toHaveValue('gemini-9-new');
    expect(screen.getByText(/lists no price, so set the cost level yourself/)).toBeInTheDocument();
  });

  it('groups the live list by kind, so chat models are not mixed with image, voice and agent models', async () => {
    const live = {
      providerName: 'google',
      models: [
        { id: 'gemini-3.1-flash-lite', displayName: 'Gemini 3.1 Flash-Lite' },
        { id: 'gemini-3.1-flash-image', displayName: 'Nano Banana 2' },
        { id: 'gemini-2.5-flash-preview-tts', displayName: 'Gemini 2.5 Flash Preview TTS' },
        { id: 'antigravity-preview-05-2026', displayName: 'Antigravity Agent Preview' },
      ],
    };
    global.fetch = jest.fn((url: RequestInfo | URL) =>
      String(url).includes('/provider-list/p-llm') ? respond(200, live) : respond(200, [model])
    ) as typeof fetch;
    render(<ModelsTab providers={providers} />);
    await screen.findByText(/own list, read just now/);
    const optionsOf = (label: string) =>
      Array.from((screen.getByLabelText(label) as HTMLSelectElement).options).map((option) => option.value);

    expect(optionsOf('Known model')).toEqual(['', 'gemini-3.1-flash-lite']);
    expect(screen.getByRole('option', { name: 'Chat and writing (1)' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Voice and audio (1)' })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Kind of model'), { target: { value: 'AGENT' } });
    expect(optionsOf('Known model')).toEqual(['', 'antigravity-preview-05-2026']);
    fireEvent.change(screen.getByLabelText('Kind of model'), { target: { value: 'IMAGE' } });
    expect(optionsOf('Known model')).toEqual(['', 'gemini-3.1-flash-image']);
  });

  it('says why the live list is missing and shows the reviewed list instead', async () => {
    render(<ModelsTab providers={providers} />);
    await screen.findByRole('table');

    expect(
      await screen.findByText(/Save this provider's key to see its live models\. Showing the reviewed list\./)
    ).toBeInTheDocument();
    expect(screen.getByRole('option', { name: /Gemini 4 Carbon/ })).toBeInTheDocument();
  });

  it('lists the models in plain words and offers only language model providers when adding', async () => {
    render(<ModelsTab providers={providers} />);

    const table = await screen.findByRole('table');
    expect(within(table).getByText('Gemini Flash')).toBeInTheDocument();
    expect(within(table).getByText('Free')).toBeInTheDocument();
    expect(within(table).getByText(/On · starts a Trial/)).toBeInTheDocument();
    const select = screen.getByLabelText('Provider') as HTMLSelectElement;
    expect(Array.from(select.options).map((option) => option.textContent)).toEqual(['Google Gemini']);
    expect(screen.getByText(/never here/)).toBeInTheDocument();
  });

  it('adds a model with exactly the fields typed, shows the cost hint, and reloads the list', async () => {
    render(<ModelsTab providers={providers} />);
    await screen.findByRole('table');

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Claude Sonnet' } });
    fireEvent.change(screen.getByLabelText('Version'), { target: { value: '4' } });
    fireEvent.change(screen.getByLabelText('Cost level'), { target: { value: 'HIGH' } });
    expect(screen.getByText(/Best quality, highest cost/)).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText('Switched on (customers can see it)'));
    fireEvent.click(screen.getByRole('button', { name: 'Add model' }));

    await waitFor(() => expect(screen.getByText('Added Claude Sonnet.')).toBeInTheDocument());
    const post = jest.mocked(global.fetch).mock.calls.find(([, init]) => init?.method === 'POST');
    expect(post?.[0]).toBe('/api/admin/models');
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({
      providerId: 'p-llm',
      displayName: 'Claude Sonnet',
      version: '4',
      endpointUrl: '',
      costTier: 'HIGH',
      guidance: '',
      enabled: true,
      trialDefault: false,
    });
  });

  it('edits and deletes with a confirmation, and shows the server sentence when a change is refused', async () => {
    render(<ModelsTab providers={providers} />);
    await screen.findByRole('table');

    fireEvent.click(screen.getByRole('button', { name: 'Edit Gemini Flash' }));
    expect(screen.getByRole('heading', { name: 'Edit model' })).toBeInTheDocument();
    expect((screen.getByLabelText('Name') as HTMLInputElement).value).toBe('Gemini Flash');
    global.fetch = jest.fn(() =>
      respond(400, { code: 'MODEL_INVALID', detail: 'The endpoint must be an https address.' })
    ) as typeof fetch;
    fireEvent.click(screen.getByRole('button', { name: 'Save model' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('The endpoint must be an https address.');

    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    global.fetch = jest.fn((_url: RequestInfo | URL, init?: RequestInit) =>
      init?.method === 'DELETE'
        ? Promise.resolve({ ok: true, status: 204, json: async () => null } as Response)
        : respond(200, [])
    ) as typeof fetch;
    fireEvent.click(screen.getByRole('button', { name: 'Delete Gemini Flash' }));
    fireEvent.click(screen.getByRole('button', { name: 'Confirm delete Gemini Flash' }));
    await waitFor(() => expect(screen.getByText('Deleted.')).toBeInTheDocument());
    expect(await screen.findByText(/No models yet/)).toBeInTheDocument();
  });

  it('asks for a fresh sign-in when the change needs one, and says so when the list cannot be reached', async () => {
    render(<ModelsTab providers={providers} />);
    await screen.findByRole('table');
    global.fetch = jest.fn(() => respond(403, { code: 'MODEL_STEP_UP_REQUIRED' })) as typeof fetch;
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'X' } });
    fireEvent.change(screen.getByLabelText('Version'), { target: { value: '1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Add model' }));

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('needs a fresh multi-factor sign-in');
    const signIn = within(alert).getByRole('button', { name: 'Confirm with multi-factor sign-in' });
    const remembered = JSON.parse(signIn.getAttribute('data-payload') ?? '{}');
    expect(remembered).toMatchObject({ kind: 'save', editing: null, draft: { displayName: 'X', version: '1' } });
  });

  it('brings the form back after the sign-in, asks for one press, and then confirms the model was added', async () => {
    savePendingStepUp(modelsStepUpKey, {
      kind: 'save',
      editing: null,
      draft: {
        providerId: 'p-llm',
        displayName: 'Gemini 4 Hydrogen',
        version: 'gemini-4-hydrogen',
        endpointUrl: '',
        costTier: 'FREE',
        guidance: '',
        enabled: true,
        trialDefault: true,
      },
    });
    render(<ModelsTab providers={providers} />);

    expect(
      await screen.findByText('You are signed in with extra security. Press Add model to continue.')
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Name')).toHaveValue('Gemini 4 Hydrogen');
    expect(screen.getByLabelText(/Switched on/)).toBeChecked();
    expect(screen.getByLabelText(/Default for a free Trial/)).toBeChecked();

    fireEvent.click(screen.getByRole('button', { name: 'Add model' }));

    expect(await screen.findByText('Added Gemini 4 Hydrogen.')).toBeInTheDocument();
  });

  it('brings a delete back after the sign-in so it needs only the confirming press', async () => {
    savePendingStepUp(modelsStepUpKey, { kind: 'delete', modelId: 'm1', name: 'Gemini Flash' });
    render(<ModelsTab providers={providers} />);

    expect(await screen.findByRole('button', { name: 'Confirm delete Gemini Flash' })).toBeInTheDocument();
    expect(screen.getByText(/Press Confirm delete Gemini Flash to continue/)).toBeInTheDocument();
  });

  it('fills name, version, address, cost level and note from a known model, which can still be changed', async () => {
    render(<ModelsTab providers={providers} />);
    await screen.findByRole('table');

    fireEvent.change(screen.getByLabelText('Known model'), { target: { value: 'gemini-4-carbon' } });

    expect(screen.getByLabelText('Name')).toHaveValue('Gemini 4 Carbon');
    expect(screen.getByLabelText('Version')).toHaveValue('gemini-4-carbon');
    expect(screen.getByLabelText(/Endpoint address/)).toHaveValue('https://generativelanguage.googleapis.com/v1beta');
    expect(screen.getByLabelText('Cost level')).toHaveValue('HIGH');
    expect((screen.getByLabelText(/Cost guidance/) as HTMLInputElement).value).toContain('$4 in, $20 out');
    expect(screen.getByText(/Filled from the provider's published documentation/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Cost level'), { target: { value: 'MEDIUM' } });
    expect(screen.getByLabelText('Cost level')).toHaveValue('MEDIUM');
  });

  it('explains that a language model provider must exist first', async () => {
    render(<ModelsTab providers={[providers[1]]} />);

    expect(await screen.findByText(/Add a language model provider on the Providers list first/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Add model' })).toBeDisabled();
  });
});
