// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import FounderSwitchesPage from '@/app/(founder)/founder/switches/page';
import { FounderSwitches } from '@/components/founder/FounderSwitches';
import { founderMenu } from '@/lib/navigation-model';
import { savePendingStepUp } from '@/lib/step-up-resume';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { signIn } from 'next-auth/react';

jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));

const sw = (overrides: Record<string, unknown>) => ({
  key: 'dma_publication_enabled',
  title: 'Publishing to Instagram',
  group: 'Publishing',
  kind: 'bool',
  options: null,
  recommended: null,
  effectiveValue: 'false',
  baseValue: 'false',
  runtimeValue: null,
  source: 'settings',
  locked: false,
  lockedReason: null,
  appliesLive: true,
  needs: [],
  changedBy: null,
  changedAt: null,
  ...overrides,
});

const softNeed = { text: 'Counsel has reviewed the wording', hard: false, met: false };
const hardNeed = { text: 'A connected Gemini image key', hard: true, met: false };

const catalogue = [
  sw({
    key: 'sandbox_allow_email',
    title: 'Email test list',
    group: 'Safety',
    locked: true,
    lockedReason: 'Only a separate Founder act lifts the sandbox.',
  }),
  sw({
    key: 'dma_boost_wallet_model',
    title: 'Boost wallet model',
    group: 'Ads and money',
    kind: 'enum',
    options: ['UNDECIDED', 'PREPAID_BOOST_WALLET', 'OWNER_DIRECT_TO_META'],
    recommended: 'PREPAID_BOOST_WALLET',
    effectiveValue: 'UNDECIDED',
    baseValue: 'UNDECIDED',
    appliesLive: false,
  }),
  sw({ key: 'dma_publication_enabled', needs: [softNeed] }),
  sw({
    key: 'dma_media_images_enabled',
    title: 'Pictures from words',
    group: 'Pictures',
    appliesLive: false,
    needs: [hardNeed],
  }),
  sw({
    key: 'dma_skill_x_enabled',
    title: 'A skill',
    group: 'Skills',
    effectiveValue: 'true',
    baseValue: 'false',
    source: 'runtime',
    runtimeValue: 'true',
    changedBy: 'founder@example.com',
    changedAt: '2026-12-11T08:00:00Z',
  }),
  sw({
    key: 'dma_email_executor_enabled',
    title: 'Email sending',
    group: 'Messaging and email',
    needs: [{ text: 'Sender domain checked', hard: true, met: null }],
  }),
  sw({ key: 'unlisted_thing', title: 'Unlisted', group: 'Experiments' }),
];

type Answer = { status: number; body: unknown };

function serve(options: { list?: Answer; write?: Answer } = {}) {
  const list = options.list ?? { status: 200, body: { environment: 'demo', switches: catalogue } };
  const mock = jest.fn(async (_url: string, init?: RequestInit) => {
    const answer =
      init?.method === 'PUT' || init?.method === 'DELETE' ? (options.write ?? { status: 200, body: {} }) : list;
    return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
  });
  global.fetch = mock as unknown as typeof fetch;
  return mock;
}

function written(mock: ReturnType<typeof serve>) {
  return mock.mock.calls.find(([, init]) => init?.method === 'PUT' || init?.method === 'DELETE');
}

// The grid shows a card for each switch; choosing one opens it in the detail panel beside the grid.
async function openRow(key: string) {
  await screen.findByText('Every switch');
  const card = (await screen.findByText(key, { selector: '.founder-key' })).closest('button') as HTMLElement;
  fireEvent.click(card);
  return within(document.querySelector(`[data-switch="${key}"]`) as HTMLElement);
}

describe('founder switches screen', () => {
  const originalFetch = global.fetch;
  beforeEach(() => {
    window.sessionStorage.clear();
    jest.mocked(signIn).mockReset();
  });
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('wc219_fs_ui_01 offers the areas as a filter in the agreed order and names the environment', async () => {
    serve();
    render(<FounderSwitches />);

    await screen.findByText('Every switch');
    const options = within(await screen.findByRole('combobox', { name: 'Group' }))
      .getAllByRole('option')
      .map((option) => option.textContent);
    expect(options).toEqual([
      'All groups',
      'Skills',
      'Publishing',
      'Pictures',
      'Ads and money',
      'Messaging and email',
      'Safety',
      'Experiments',
    ]);
    expect(screen.getByText('demo', { selector: 'strong' })).toBeVisible();
    // One card for each switch, in the agreed group order, each with its status chips.
    const cards = within(screen.getByRole('list', { name: 'Switches' })).getAllByRole('button');
    expect(cards).toHaveLength(catalogue.length);
    expect(cards[0]).toHaveTextContent('A skill');
    expect(cards[0]).toHaveTextContent('On');
    expect(cards[0]).toHaveTextContent('Changed by you');
    expect(screen.getByText('Choose a switch to see what it needs and to turn it on or off.')).toBeVisible();
  });

  it('wc219_fs_ui_02 shows loading, then a failure with a retry that works', async () => {
    serve({ list: { status: 500, body: {} } });
    render(<FounderSwitches />);

    expect(screen.getByText('Loading…')).toBeVisible();
    expect(await screen.findByRole('alert')).toHaveTextContent('The switches could not be loaded.');

    serve();
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(await screen.findByText('dma_publication_enabled', { selector: '.founder-key' })).toBeVisible();
  });

  it('wc219_fs_ui_03 says so when there are no switches, and when the answer is not a list', async () => {
    serve({ list: { status: 200, body: { environment: 'uat', switches: [] } } });
    const { unmount } = render(<FounderSwitches />);
    expect(await screen.findByText('No switches are available in this environment.')).toBeVisible();
    unmount();

    serve({ list: { status: 200, body: { nope: true } } });
    render(<FounderSwitches />);
    expect(await screen.findByRole('alert')).toBeVisible();
  });

  it('wc219_fs_ui_25 says the switches could not be loaded when the network fails', async () => {
    global.fetch = jest.fn().mockRejectedValue(new TypeError('offline')) as unknown as typeof fetch;
    render(<FounderSwitches />);

    expect(await screen.findByRole('alert')).toHaveTextContent('The switches could not be loaded.');
  });

  it('wc219_fs_ui_04 shows a locked switch read-only with its reason and no control', async () => {
    serve();
    render(<FounderSwitches />);

    const row = await openRow('sandbox_allow_email');

    expect(row.getByText(/Only a separate Founder act lifts the sandbox/)).toBeVisible();
    expect(row.queryByRole('button')).toBeNull();
  });

  it('wc219_fs_ui_05 tells apart a switch that applies now from one that applies at the next deployment', async () => {
    serve();
    render(<FounderSwitches />);

    expect((await openRow('dma_publication_enabled')).getByText('Applies now')).toBeVisible();
    expect(
      (await openRow('dma_media_images_enabled')).getByText('Saved; applies at the next deployment')
    ).toBeVisible();
  });

  it('wc219_fs_ui_06 shows the recommended model as advice and marks it in the choice list', async () => {
    serve();
    render(<FounderSwitches />);

    const row = await openRow('dma_boost_wallet_model');

    expect(row.getByText(/never applied for you/)).toBeVisible();
    expect(row.getByRole('option', { name: 'PREPAID_BOOST_WALLET (recommended)' })).toBeVisible();
    expect(row.getByText('Undecided (nothing runs)', { selector: 'strong' })).toBeVisible();
  });

  it('wc219_fs_ui_07 separates required conditions from soft ones, and disables turn on while a required one is unmet', async () => {
    serve();
    render(<FounderSwitches />);

    const hard = await openRow('dma_media_images_enabled');
    expect(hard.getByText(/Must be in place/)).toBeVisible();
    expect(hard.getByText(/not in place yet/)).toBeVisible();
    expect(hard.getByRole('button', { name: 'Turn on Pictures from words' })).toBeDisabled();
    const soft = await openRow('dma_publication_enabled');
    expect(soft.getByText(/Good to settle first/)).toBeVisible();
    expect(soft.getByRole('button', { name: 'Turn on Publishing to Instagram' })).toBeEnabled();
  });

  it('wc219_fs_ui_08 asks for a reason and for the soft-need tick, then sends the contract body', async () => {
    const mock = serve();
    render(<FounderSwitches />);

    fireEvent.click(
      (await openRow('dma_publication_enabled')).getByRole('button', { name: 'Turn on Publishing to Instagram' })
    );
    const dialog = within(screen.getByRole('dialog'));
    const save = dialog.getByRole('button', { name: 'Save the change' });
    expect(save).toBeDisabled();
    fireEvent.change(dialog.getByLabelText('Why are you making this change?'), { target: { value: ' Pilot starts ' } });
    expect(save).toBeDisabled();
    fireEvent.click(dialog.getByRole('checkbox'));
    expect(save).toBeEnabled();
    fireEvent.click(save);

    await waitFor(() => expect(written(mock)).toBeDefined());
    const [url, init] = written(mock) as [string, RequestInit];
    expect(url).toBe('/api/platform/switches/dma_publication_enabled');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body as string)).toEqual({
      value: 'true',
      reason: 'Pilot starts',
      requestId: expect.any(String),
      acknowledgeNeeds: true,
    });
    expect(await screen.findByText(/The change is recorded/)).toBeVisible();
  });

  it('wc219_fs_ui_09 turns a switch off without any tick', async () => {
    const mock = serve();
    render(<FounderSwitches />);

    fireEvent.click((await openRow('dma_skill_x_enabled')).getByRole('button', { name: 'Turn off A skill' }));
    const dialog = within(screen.getByRole('dialog'));
    expect(dialog.queryByRole('checkbox')).toBeNull();
    fireEvent.change(dialog.getByLabelText('Why are you making this change?'), { target: { value: 'Pausing' } });
    fireEvent.click(dialog.getByRole('button', { name: 'Save the change' }));

    await waitFor(() => expect(written(mock)).toBeDefined());
    expect(JSON.parse((written(mock) as [string, RequestInit])[1].body as string)).toMatchObject({
      value: 'false',
      acknowledgeNeeds: false,
    });
  });

  it('wc219_fs_ui_10 sends a model choice and can fall back to the settings value', async () => {
    const mock = serve();
    render(<FounderSwitches />);

    const model = await openRow('dma_boost_wallet_model');
    expect(model.getByRole('button', { name: 'Change Boost wallet model' })).toBeDisabled();
    fireEvent.change(model.getByLabelText('Choice for Boost wallet model'), {
      target: { value: 'OWNER_DIRECT_TO_META' },
    });
    fireEvent.click(model.getByRole('button', { name: 'Change Boost wallet model' }));
    expect(screen.getByRole('dialog', { name: 'Change Boost wallet model to OWNER_DIRECT_TO_META' })).toBeVisible();
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), {
      target: { value: 'Owner pays Meta' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Save the change' }));
    await waitFor(() => expect(written(mock)).toBeDefined());
    expect(JSON.parse((written(mock) as [string, RequestInit])[1].body as string).value).toBe('OWNER_DIRECT_TO_META');
  });

  it('wc219_fs_ui_11 removes a runtime value so the settings value applies again', async () => {
    const mock = serve();
    render(<FounderSwitches />);

    const row = await openRow('dma_skill_x_enabled');
    expect(row.getByText(/Set by you \(founder@example.com\)/)).toBeVisible();
    fireEvent.click(row.getByRole('button', { name: 'Use the settings value for A skill' }));
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), {
      target: { value: 'Back to default' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Save the change' }));

    await waitFor(() => expect(written(mock)).toBeDefined());
    const [url, init] = written(mock) as [string, RequestInit];
    expect(url).toBe('/api/platform/switches/dma_skill_x_enabled');
    expect(init.method).toBe('DELETE');
    expect(JSON.parse(init.body as string)).toMatchObject({ reason: 'Back to default' });
  });

  it('wc219_fs_ui_12 offers the multi-factor step-up when the change needs it and remembers the choice', async () => {
    serve({ write: { status: 403, body: { code: 'step_up_required' } } });
    render(<FounderSwitches />);

    fireEvent.click((await openRow('dma_skill_x_enabled')).getByRole('button', { name: 'Turn off A skill' }));
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), { target: { value: 'Pausing' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save the change' }));

    fireEvent.click(await screen.findByRole('button', { name: 'Confirm with multi-factor sign-in' }));
    expect(signIn).toHaveBeenCalled();
    const stored = JSON.parse(window.sessionStorage.getItem('waooaw.step-up.switches.change') as string);
    expect(stored.payload).toMatchObject({
      method: 'PUT',
      key: 'dma_skill_x_enabled',
      value: 'false',
      reason: 'Pausing',
    });
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('wc219_fs_ui_13 resumes the interrupted change once after the step-up, with the same request id', async () => {
    const mock = serve();
    savePendingStepUp('switches.change', {
      method: 'PUT',
      key: 'dma_skill_x_enabled',
      title: 'A skill',
      value: 'false',
      reason: 'Pausing',
      requestId: 'req-1',
      acknowledgeNeeds: false,
    });
    render(<FounderSwitches />);

    await waitFor(() => expect(written(mock)).toBeDefined());
    expect(JSON.parse((written(mock) as [string, RequestInit])[1].body as string).requestId).toBe('req-1');
    expect(window.sessionStorage.getItem('waooaw.step-up.switches.change')).toBeNull();
  });

  it('wc219_fs_ui_14 lists the unmet required conditions when the platform refuses', async () => {
    serve({ write: { status: 409, body: { code: 'needs_not_met', needs: [hardNeed] } } });
    render(<FounderSwitches />);

    fireEvent.click(
      (await openRow('dma_publication_enabled')).getByRole('button', { name: 'Turn on Publishing to Instagram' })
    );
    const dialog = within(screen.getByRole('dialog'));
    fireEvent.click(dialog.getByRole('checkbox'));
    fireEvent.change(dialog.getByLabelText('Why are you making this change?'), { target: { value: 'Go' } });
    fireEvent.click(dialog.getByRole('button', { name: 'Save the change' }));

    expect(await dialog.findByRole('alert')).toHaveTextContent('A required condition is not met yet');
    expect(dialog.getByText(/A connected Gemini image key/)).toBeVisible();
  });

  it('wc219_fs_ui_15 explains a locked or unknown refusal in plain words and keeps the dialog open', async () => {
    serve({ write: { status: 403, body: { code: 'switch_locked' } } });
    render(<FounderSwitches />);

    fireEvent.click((await openRow('dma_skill_x_enabled')).getByRole('button', { name: 'Turn off A skill' }));
    fireEvent.change(screen.getByLabelText('Why are you making this change?'), { target: { value: 'x' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save the change' }));

    expect(await screen.findByText('This switch is locked and cannot be changed here.')).toBeVisible();
    expect(screen.getByRole('dialog')).toBeVisible();
  });

  it('wc219_fs_ui_16 closes the dialog with Escape or Cancel and sends nothing', async () => {
    const mock = serve();
    render(<FounderSwitches />);

    fireEvent.click((await openRow('dma_skill_x_enabled')).getByRole('button', { name: 'Turn off A skill' }));
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' });
    expect(screen.queryByRole('dialog')).toBeNull();
    fireEvent.click((await openRow('dma_skill_x_enabled')).getByRole('button', { name: 'Turn off A skill' }));
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(written(mock)).toBeUndefined();
  });

  it('wc219_fs_ui_17 is a Founder page and sits in the Founder menu under Platform', async () => {
    serve();
    render(await FounderSwitchesPage({}));

    expect((await openRow('dma_email_executor_enabled')).getByText(/not checked/)).toBeVisible();
    expect(screen.getByRole('heading', { level: 1, name: 'Feature switches' })).toBeVisible();
    expect(screen.getByText(/Only you, the Founder, can change them/)).toBeVisible();
    expect(founderMenu('Founder home').map((link) => link.href)).toContain('/founder/switches');
  });

  it('wc221_fs_01 opens the switch a link names, on the page of the grid that holds it', async () => {
    const many = Array.from({ length: 30 }, (_, index) =>
      sw({ key: `dma_skill_${String(index).padStart(2, '0')}_enabled`, title: `Skill ${index}`, group: 'Skills' })
    );
    serve({ list: { status: 200, body: { environment: 'demo', switches: many } } });
    render(await FounderSwitchesPage({ searchParams: Promise.resolve({ switch: 'dma_skill_27_enabled' }) }));

    await screen.findByText('Page 4 of 4');
    const detail = within(screen.getByRole('complementary', { name: 'Selected switch' }));
    expect(detail.getByRole('heading', { level: 3, name: 'Skill 27' })).toBeVisible();
  });

  it('wc221_fs_02 pages the grid eight at a time with buttons, and filters by search and group', async () => {
    const many = Array.from({ length: 30 }, (_, index) =>
      sw({
        key: `dma_item_${String(index).padStart(2, '0')}_enabled`,
        title: `Item ${index}`,
        group: index < 24 ? 'Skills' : 'Pictures',
      })
    );
    serve({ list: { status: 200, body: { environment: 'demo', switches: many } } });
    render(<FounderSwitches />);

    await screen.findByText('Page 1 of 4');
    const cards = () => within(screen.getByRole('list', { name: 'Switches' })).getAllByRole('button');
    expect(cards()).toHaveLength(8);
    expect(screen.getByRole('button', { name: 'Previous page' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }));
    expect(await screen.findByText('Page 2 of 4')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }));
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }));
    expect(cards()).toHaveLength(6);
    expect(screen.getByRole('button', { name: 'Next page' })).toBeDisabled();

    fireEvent.change(screen.getByRole('combobox', { name: 'Group' }), { target: { value: 'Pictures' } });
    expect(cards()).toHaveLength(6);
    expect(screen.getByText('6 of 30 switches')).toBeVisible();
    expect(screen.queryByRole('navigation', { name: 'Switch pages' })).toBeNull();

    fireEvent.change(screen.getByRole('combobox', { name: 'Group' }), { target: { value: '' } });
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search switches' }), { target: { value: 'item 7' } });
    expect(cards()).toHaveLength(1);
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search switches' }), { target: { value: 'nothing' } });
    expect(screen.getByText('No switch matches that search.')).toBeVisible();
  });

  it('wc221_fs_03 says so when a link names a switch this environment does not have', async () => {
    serve();
    render(<FounderSwitches initialSelected="not_a_switch" />);

    expect(await screen.findByText('There is no switch called not_a_switch in this environment.')).toBeVisible();
  });
});
