// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §9
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

import FounderQualityThresholdsPage from '@/app/(founder)/founder/quality-thresholds/page';
import { FounderQualityThresholds } from '@/components/founder/FounderQualityThresholds';
import { founderMenu } from '@/lib/navigation-model';
import { pageMeta } from '@/lib/page-registry';
import { savePendingStepUp } from '@/lib/step-up-resume';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { signIn } from 'next-auth/react';

jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));

const row = (overrides: Record<string, unknown>) => ({
  key: 'scenario_pass_share',
  label: 'Share of scenarios that must pass',
  unit: 'percent',
  language: '*',
  value: 90,
  source: 'initial',
  min: 80,
  max: 100,
  step: 1,
  initial: 90,
  basis: 'WC-220 evaluation starting target',
  provisional: true,
  accepted: false,
  perLanguage: false,
  direction: 'HIGHER_IS_STRICTER',
  lastChange: null,
  ...overrides,
});

const list = {
  setVersion: 3,
  chainHead: 'a'.repeat(64),
  catalogueDigest: 'b'.repeat(64),
  types: [
    {
      professionalTypeId: '*',
      values: [
        row({}),
        row({
          key: 'turn_cost_paise_mean',
          label: 'Average cost of a turn',
          unit: 'paise',
          value: 40,
          initial: 40,
          min: 20,
          max: 100,
          direction: 'LOWER_IS_STRICTER',
          perLanguage: true,
        }),
        row({
          key: 'turn_cost_paise_mean',
          label: 'Average cost of a turn',
          unit: 'paise',
          language: 'mr',
          value: 55,
          source: 'override',
          initial: 40,
          min: 20,
          max: 100,
          direction: 'LOWER_IS_STRICTER',
          perLanguage: true,
          lastChange: {
            action: 'SET',
            oldValue: 40,
            newValue: 55,
            reason: 'Marathi uses more tokens',
            changedBy: 'founder-1',
            changedAt: '2026-12-22T09:00:00Z',
            setVersion: 3,
          },
        }),
      ],
    },
    { professionalTypeId: 'alpha_professional', values: [row({ accepted: true, provisional: false, value: 95 })] },
  ],
  floors: [
    {
      key: 'critical_failures',
      label: 'Critical failures in any run of any scenario',
      value: '0',
      lockedReason: 'Constitutional shell floor',
    },
  ],
};

type Answer = { status: number; body: unknown };

function serve(options: { list?: Answer; write?: Answer; exportAnswer?: Answer } = {}) {
  const listed = options.list ?? { status: 200, body: list };
  const mock = jest.fn(async (url: string, init?: RequestInit) => {
    const answer = url.endsWith('/snapshots')
      ? (options.exportAnswer ?? {
          status: 200,
          body: { digest: 'c'.repeat(64), chainHead: 'a'.repeat(64), setVersion: 3 },
        })
      : init?.method === 'PUT' || init?.method === 'DELETE' || init?.method === 'POST'
        ? (options.write ?? { status: 200, body: {} })
        : listed;
    return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
  });
  global.fetch = mock as unknown as typeof fetch;
  return mock;
}

const written = (mock: ReturnType<typeof serve>) =>
  mock.mock.calls.find(([, init]) => init?.method === 'PUT' || init?.method === 'DELETE' || init?.method === 'POST');

describe('founder quality thresholds screen', () => {
  const originalFetch = global.fetch;
  beforeEach(() => {
    window.sessionStorage.clear();
    jest.mocked(signIn).mockReset();
  });
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('wc225_qt_ui_01 shows each value with its range, provisional badge, last change and the locked floors', async () => {
    serve();
    render(<FounderQualityThresholds />);

    const table = await screen.findByRole('table', { name: 'Quality thresholds' });
    const share = table.querySelector('tr[data-key="scenario_pass_share"]') as HTMLElement;
    expect(within(share).getByText('Provisional')).toBeTruthy();
    expect(within(share).getByText('80 to 100 percent')).toBeTruthy();
    expect(within(share).getByText('Not changed yet')).toBeTruthy();
    const marathi = table.querySelector('tr[data-key="turn_cost_paise_mean"][data-language="mr"]') as HTMLElement;
    expect(within(marathi).getByText(/founder-1 on 2026-12-22T09:00:00Z: Marathi uses more tokens/)).toBeTruthy();
    expect(
      within(await screen.findByRole('list', { name: 'Locked values' })).getByText(/Constitutional shell floor/)
    ).toBeTruthy();
    expect(screen.getByText('3')).toBeTruthy();
  });

  it('wc225_qt_ui_02 lists every professional type in plain words and shows the chosen one', async () => {
    serve();
    render(<FounderQualityThresholds />);

    const select = await screen.findByRole('combobox', { name: 'Professional' });
    expect(
      within(select)
        .getAllByRole('option')
        .map((option) => option.textContent)
    ).toEqual(['All professionals (the default)', 'Alpha professional']);
    fireEvent.change(select, { target: { value: 'alpha_professional' } });
    const chosen = (await screen.findByText('Share of scenarios that must pass')).closest('tr') as HTMLElement;
    expect(within(chosen).getByText('Kept')).toBeTruthy();
    expect(within(chosen).queryByText('Provisional')).toBeNull();
  });

  it('wc225_qt_ui_03 refuses a value outside the range or step before anything is sent', async () => {
    const mock = serve();
    render(<FounderQualityThresholds />);

    fireEvent.click(await screen.findByRole('button', { name: 'Change Share of scenarios that must pass' }));
    fireEvent.change(screen.getByLabelText('New value'), { target: { value: '79' } });
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), { target: { value: 'Testing' } });

    expect(screen.getByText('That value is outside the allowed range or step.')).toBeTruthy();
    expect((screen.getByRole('button', { name: 'Save the change' }) as HTMLButtonElement).disabled).toBe(true);
    expect(written(mock)).toBeUndefined();
  });

  it('wc225_qt_ui_04 asks for a confirmation before a loosening and sends it with the request id', async () => {
    const mock = serve();
    render(<FounderQualityThresholds />);

    fireEvent.click(await screen.findByRole('button', { name: 'Change Share of scenarios that must pass' }));
    fireEvent.change(screen.getByLabelText('New value'), { target: { value: '85' } });
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), {
      target: { value: 'The set is small' },
    });
    const save = screen.getByRole('button', { name: 'Save the change' }) as HTMLButtonElement;
    expect(save.disabled).toBe(true);
    fireEvent.click(screen.getByLabelText(/I mean to loosen it/));
    expect(save.disabled).toBe(false);
    fireEvent.click(save);

    await waitFor(() => expect(written(mock)).toBeDefined());
    const [url, init] = written(mock) as [string, RequestInit];
    expect(url).toBe('/api/platform/quality-thresholds/*/scenario_pass_share');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body as string)).toMatchObject({
      value: 85,
      reason: 'The set is small',
      acknowledgeLoosening: true,
    });
    expect(JSON.parse(init.body as string).requestId).toMatch(/[0-9a-f-]{36}/);
    expect(await screen.findByText(/Share of scenarios that must pass: saved\. The change is recorded\./)).toBeTruthy();
  });

  it('wc225_qt_ui_05 sends a per-language change with the language in the query and a stricter value without confirmation', async () => {
    const mock = serve();
    render(<FounderQualityThresholds />);

    fireEvent.click(await screen.findByRole('button', { name: 'Change Average cost of a turn (Marathi)' }));
    fireEvent.change(screen.getByLabelText('New value'), { target: { value: '35' } });
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), { target: { value: 'Calibrated' } });
    expect(screen.queryByLabelText(/I mean to loosen it/)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Save the change' }));

    await waitFor(() => expect(written(mock)).toBeDefined());
    expect((written(mock) as [string, RequestInit])[0]).toBe(
      '/api/platform/quality-thresholds/*/turn_cost_paise_mean?language=mr'
    );
  });

  it('wc225_qt_ui_06 keeps a provisional value with one action', async () => {
    const mock = serve();
    render(<FounderQualityThresholds />);

    fireEvent.click(
      await screen.findByRole('button', { name: 'Keep this value for Share of scenarios that must pass' })
    );

    await waitFor(() => expect(written(mock)).toBeDefined());
    const [url, init] = written(mock) as [string, RequestInit];
    expect(url).toBe('/api/platform/quality-thresholds/*/scenario_pass_share/accept');
    expect(init.method).toBe('POST');
  });

  it('wc225_qt_ui_07 offers the multi-factor step-up when the change needs it and remembers the choice', async () => {
    serve({ write: { status: 403, body: { code: 'step_up_required' } } });
    render(<FounderQualityThresholds />);

    fireEvent.click(await screen.findByRole('button', { name: 'Change Share of scenarios that must pass' }));
    fireEvent.change(screen.getByLabelText('New value'), { target: { value: '95' } });
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), { target: { value: 'Tightening' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save the change' }));

    fireEvent.click(await screen.findByRole('button', { name: 'Confirm with multi-factor sign-in' }));
    expect(signIn).toHaveBeenCalled();
    const stored = JSON.parse(window.sessionStorage.getItem('waooaw.step-up.quality-thresholds.change') as string);
    expect(stored.payload).toMatchObject({
      method: 'PUT',
      key: 'scenario_pass_share',
      value: 95,
      reason: 'Tightening',
    });
  });

  it('wc225_qt_ui_08 resumes the interrupted change once after the step-up, with the same request id', async () => {
    const mock = serve();
    savePendingStepUp('quality-thresholds.change', {
      method: 'PUT',
      typeId: '*',
      key: 'scenario_pass_share',
      language: '*',
      title: 'Share of scenarios that must pass',
      value: 95,
      reason: 'Tightening',
      requestId: 'req-1',
      acknowledgeLoosening: false,
    });
    render(<FounderQualityThresholds />);

    await waitFor(() => expect(written(mock)).toBeDefined());
    expect(JSON.parse((written(mock) as [string, RequestInit])[1].body as string).requestId).toBe('req-1');
    expect(window.sessionStorage.getItem('waooaw.step-up.quality-thresholds.change')).toBeNull();
  });

  it('wc225_qt_ui_09 exports a snapshot and shows its fingerprint, chain head and a copy action', async () => {
    const mock = serve();
    const writeText = jest.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    render(<FounderQualityThresholds />);

    fireEvent.click(await screen.findByRole('button', { name: 'Export for qualification' }));

    const exported = await screen.findByLabelText('Exported snapshot');
    expect(within(exported).getByText('c'.repeat(64))).toBeTruthy();
    expect(within(exported).getByText(/value set version 3/)).toBeTruthy();
    expect(mock.mock.calls.some(([url, init]) => url.endsWith('/snapshots') && init?.method === 'POST')).toBe(true);
    fireEvent.click(within(exported).getByRole('button', { name: 'Copy the fingerprint' }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith('c'.repeat(64)));
  });

  it('wc225_qt_ui_10 says so plainly when the list cannot be loaded and can try again', async () => {
    serve({ list: { status: 500, body: {} } });
    render(<FounderQualityThresholds />);

    expect(await screen.findByText('The thresholds could not be loaded.')).toBeTruthy();
    serve();
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(await screen.findByRole('table', { name: 'Quality thresholds' })).toBeTruthy();
  });

  it('wc225_qt_ui_11 is a Founder page in the menu and the page registry, in plain words', () => {
    expect(pageMeta('/founder/quality-thresholds')?.title).toBe('Quality thresholds');
    expect(founderMenu('Founder home').map((link) => link.href)).toContain('/founder/quality-thresholds');
    render(<FounderQualityThresholdsPage />);
    expect(screen.getByRole('heading', { name: 'Quality thresholds' })).toBeTruthy();
  });
});
