// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002 to R012, R017
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R007, R008
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R007, R013 to R018
// Constitutional basis: C-001, C-002, C-042, C-063
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { PanelSlotsProvider, usePanelSlots } from '@/components/conversation/PanelSlots';
import { frameFixture, installOperationFetch, item, respond } from '@/components/operation/operation-test-data';
import { CustomerWorkbench } from './CustomerWorkbench';

const node = (overrides: Parameters<typeof item>[0]) =>
  item({ kind: 'PLAN_NODE', isSuggestion: false, state: 'PROPOSED', ...overrides });

function readyFrame(locked = true) {
  const frame = frameFixture();
  frame.layers = frame.layers.map((layer) => ({ ...layer, on: true }));
  if (locked) {
    frame.modes = frame.modes.map((entry) =>
      entry.mode.modeId === 'INDUCT'
        ? { ...entry, readiness: { ...entry.readiness, state: 'READY' as const, next: null } }
        : entry
    );
    frame.platforms = frame.platforms.map((platform) => ({ ...platform, presence: 'PRESENT' }));
  }
  return frame;
}

const monthNode = node({
  itemId: 'm',
  levelId: 'LEVEL_ONE',
  title: 'Smile into the new year',
  body: 'Outcome: 40 new patients booked\nWinter is here. Festive plans are coming.',
  startDate: '2026-12-01',
  isApproved: true,
  approvedVersionNo: 2,
  versionNo: 2,
});
const weekNode = node({
  itemId: 'w1',
  levelId: 'LEVEL_TWO',
  parentId: 'm',
  title: 'Check-ups first',
  body: 'Goal: Reach 500 parents\nA calm start. Book now.',
  startDate: '2026-12-01',
});
const eventSuggested = item({
  itemId: 'e1',
  title: 'Christmas',
  startDate: '2026-12-25',
  endDate: '2026-12-25',
  state: 'SUGGESTED',
  payload: { sources: ['a', 'b'] },
});
const post = item({
  itemId: 'p1',
  kind: 'CONTENT',
  title: 'Sensitive teeth',
  body: 'Sip warm water.',
  startDate: '2026-12-02',
});

function routes(frame = readyFrame(), first: Parameters<typeof installOperationFetch>[0] = []) {
  return installOperationFetch([
    ...first,
    ['GET frame', frame],
    ['GET plan-tree', { levels: frame.planLevels, nodes: [monthNode, weekNode] }],
    [
      'GET calendar',
      {
        from: '2026-12-01',
        to: '2026-12-31',
        entries: [eventSuggested],
        layers: frame.layers,
        limits: [],
        evidenceState: 'OK',
      },
    ],
    ['GET items?kind=CONTENT', [post]],
    ['GET items?kind=PROFILE_LABEL', []],
    ['GET items?kind=DIGEST', []],
    ['POST items/e1/accept', { ...eventSuggested, state: 'ACCEPTED' }],
    ['GET items?kind=EVENT', [eventSuggested]],
  ]);
}

// Shows what the page publishes to the conversation dock, as the dock would.
function DockView() {
  const slots = usePanelSlots();
  if (!slots) return null;
  return (
    <aside aria-label="Dock">
      <h2>{slots.stageTitle}</h2>
      {slots.tools}
      {slots.aboveComposer}
    </aside>
  );
}

function renderWorkbench(frame = readyFrame(), focusItemId?: string) {
  return render(
    <PanelSlotsProvider>
      <CustomerWorkbench focusItemId={focusItemId} initialFrame={frame} relationshipId="rel-1" today="2026-12-03" />
      <DockView />
    </PanelSlotsProvider>
  );
}

describe('CustomerWorkbench', () => {
  beforeEach(() => window.history.replaceState(null, '', '/'));

  it('shows the counts, the plan table and the agent next page already open in the editor', async () => {
    routes();
    renderWorkbench();

    expect(await screen.findByRole('textbox', { name: 'Edit events.md' })).toBeInTheDocument();
    fireEvent.click(await screen.findByRole('tab', { name: /Calendar/ }));
    const status = screen.getByRole('region', { name: 'Status' });
    expect(within(status).getByText('1 to accept')).toBeInTheDocument();
    expect(within(status).getByText('1 of 2 approved')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Check-ups first' })).toBeInTheDocument();
    expect((screen.getByRole('textbox', { name: 'Edit events.md' }) as HTMLTextAreaElement).value).toContain(
      '25 Dec | Festivals | Christmas | 2 sources'
    );
  });

  it('opens the dock chrome: the stage, the approval tools on the rail and the section row with counts', async () => {
    routes();
    renderWorkbench();

    const dock = await screen.findByRole('complementary', { name: 'Dock' });
    expect(within(dock).getByRole('heading', { name: 'Set My Goals' })).toBeInTheDocument();
    expect(within(dock).queryByText('40 new patients booked')).not.toBeInTheDocument();
    expect(within(dock).queryByText(/Next: Events\./)).not.toBeInTheDocument();
    const tools = within(within(dock).getByRole('navigation', { name: 'Tools' }));
    expect(tools.getByRole('button', { name: 'Check and approve this item' })).toBeInTheDocument();
    expect(tools.getByRole('button', { name: 'Check and approve all my suggestions' })).toBeInTheDocument();
    expect(within(dock).queryByRole('navigation', { name: 'Stages' })).not.toBeInTheDocument();
    for (const label of ['Events', 'Themes', 'Posts', 'Goals', 'Status'])
      expect(within(dock).getByRole('button', { name: new RegExp(`^${label}`) })).toBeInTheDocument();
  });

  it('falls back to Our Business with the reason when a later tool is asked for before the profile is approved', async () => {
    window.history.replaceState(null, '', '/?tool=goals');
    routes(readyFrame(false));
    renderWorkbench(readyFrame(false));

    const dock = await screen.findByRole('complementary', { name: 'Dock' });
    expect(within(dock).getByRole('heading', { name: 'Our Business' })).toBeInTheDocument();
    expect(await screen.findByRole('status')).toHaveTextContent('Opens when your business profile is approved.');
    expect(new URLSearchParams(window.location.search).get('tool')).toBe('business');
  });

  it('Who am I is five slides with one forward control and a way into the next tool', async () => {
    window.history.replaceState(null, '', '/?tool=who');
    routes();
    renderWorkbench();

    const panel = await screen.findByRole('region', { name: 'Who am I' });
    const tabs = within(panel).getAllByRole('tab');
    expect(tabs.map((tab) => tab.textContent?.replace(/\d$/, ''))).toEqual([
      'Who I am',
      'Induction',
      'Goals',
      'Tune my performance',
      'What I never do without your approval',
    ]);
    expect(within(panel).getByText('Step 1 of 5: Who I am')).toBeInTheDocument();
    expect(within(panel).getByRole('button', { name: 'Previous step' })).toBeDisabled();
    fireEvent.click(within(panel).getByRole('button', { name: 'Next step: Induction' }));
    expect(within(panel).getByText('Step 2 of 5: Induction')).toBeInTheDocument();
    fireEvent.click(within(panel).getByRole('tab', { name: /What I never do/ }));
    fireEvent.click(within(panel).getByRole('button', { name: 'Let us start with your business' }));
    expect(await screen.findByRole('region', { name: 'Our Business' })).toBeInTheDocument();
    expect(new URLSearchParams(window.location.search).get('tool')).toBe('business');
  });

  it('Our Business says what is still needed, and checks sufficiency without calling the platform', async () => {
    window.history.replaceState(null, '', '/?tool=business');
    const calls = routes();
    renderWorkbench();

    const panel = await screen.findByRole('region', { name: 'Our Business' });
    expect(within(panel).getByRole('list', { name: 'What I know' })).toBeInTheDocument();
    const before = calls.length;
    fireEvent.click(within(panel).getByRole('button', { name: 'Check I have enough' }));
    expect(await within(panel).findByRole('status')).toHaveTextContent(
      /Not enough yet\. Still needed: .*Primary location/
    );
    expect(calls.length).toBe(before);
  });

  it('runs the digital marketing assessment only after enough is known, from the customer answers, and keeps business maturity coming soon', async () => {
    window.history.replaceState(null, '', '/?tool=business');
    routes();
    renderWorkbench();
    const panel = await screen.findByRole('region', { name: 'Our Business' });
    fireEvent.click(within(panel).getByRole('tab', { name: /Review/ }));

    expect(within(panel).getByRole('button', { name: 'Run my digital marketing assessment' })).toBeDisabled();
    const coming = within(panel).getByRole('button', { name: /Business maturity assessment · Coming soon/ });
    expect(coming).toHaveAttribute('aria-disabled', 'true');
    fireEvent.click(coming);
    expect(within(panel).queryByRole('region', { name: 'Digital marketing assessment' })).not.toBeInTheDocument();
  });

  it('Tune my performance shows how the agent is doing and what waits for approval', async () => {
    window.history.replaceState(null, '', '/?tool=tune');
    routes();
    renderWorkbench();

    const panel = await screen.findByRole('region', { name: 'Tune my performance' });
    expect(within(panel).getByText(/Results appear here after your first posts go out/)).toBeInTheDocument();
    expect(within(panel).getByRole('button', { name: 'Events' })).toBeInTheDocument();
  });

  it('adds a business line through the platform, and it waits for the customer to approve it', async () => {
    window.history.replaceState(null, '', '/?tool=business');
    const calls = routes(readyFrame(), [
      [
        'POST items',
        item({ itemId: 'new-1', kind: 'PROFILE_LABEL', title: 'Primary location: Pune', state: 'INFERRED' }),
      ],
    ]);
    renderWorkbench();
    const panel = await screen.findByRole('region', { name: 'Our Business' });

    const input = within(panel).getByRole('textbox', { name: 'Add Primary location' });
    fireEvent.change(input, { target: { value: 'Pune' } });
    await act(async () => {
      fireEvent.click(within(input.closest('form') as HTMLElement).getByRole('button', { name: 'Add' }));
    });

    await waitFor(() => expect(calls.some((call) => call.method === 'POST' && call.path === 'items')).toBe(true));
    const created = calls.find((call) => call.method === 'POST' && call.path === 'items');
    expect(created?.body).toMatchObject({
      kind: 'PROFILE_LABEL',
      title: 'Primary location: Pune',
      fieldId: 'location',
    });
    expect(await screen.findByRole('status')).toHaveTextContent('waits for your approval');
  });

  it('approves a goal waiting for confirmation from the goal sheet, through the existing goal decision', async () => {
    window.history.replaceState(null, '', '/?tool=who');
    const frame = readyFrame();
    frame.goalSkills = [{ skillId: 'SKILL_ONE', state: 'PENDING_CONFIRMATION' }];
    const calls = routes(frame, [['POST goals/SKILL_ONE/decision', item({ itemId: 'g1', kind: 'GOAL' })]]);
    renderWorkbench(frame);
    const panel = await screen.findByRole('region', { name: 'Who am I' });
    fireEvent.click(within(panel).getByRole('tab', { name: /Goals/ }));
    fireEvent.click(within(panel).getByRole('button', { name: 'Set my goals' }));

    const sheet = (await screen.findByRole('textbox', { name: 'Edit goal-sheet.md' })) as HTMLTextAreaElement;
    expect(sheet.value).toContain('Skill one: waiting for your confirmation');
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Approve goal: Skill one' }));
    });

    await waitFor(() => expect(calls.some((call) => call.path === 'goals/SKILL_ONE/decision')).toBe(true));
    expect(calls.find((call) => call.path === 'goals/SKILL_ONE/decision')?.body).toMatchObject({ accept: true });
  });

  it('shows a suggested change in Tune my performance and sends the customer decision to the platform', async () => {
    window.history.replaceState(null, '', '/?tool=tune');
    const digest = item({
      itemId: 'd1',
      kind: 'DIGEST',
      title: 'Raise reach',
      state: 'PROPOSED',
      payload: { goalChanges: [{ skillId: 'SKILL_ONE', target: '600 reach' }] },
    });
    const calls = routes(readyFrame(), [
      ['GET items?kind=DIGEST', [digest]],
      ['POST digests/d1/decision', { ...digest, state: 'ACCEPTED' }],
    ]);
    renderWorkbench();
    const panel = await screen.findByRole('region', { name: 'Tune my performance' });

    expect(within(panel).getByText('Skill one: aim for 600 reach')).toBeInTheDocument();
    await act(async () => {
      fireEvent.click(within(panel).getByRole('button', { name: 'Approve Raise reach' }));
    });

    await waitFor(() =>
      expect(calls.find((call) => call.path === 'digests/d1/decision')?.body).toMatchObject({ accept: true })
    );
  });

  it('each status figure opens a list of what is behind it, and sends the customer to onboarding when the profile is not approved', async () => {
    routes();
    const { unmount } = renderWorkbench();
    await screen.findByRole('textbox', { name: 'Edit events.md' });
    fireEvent.click(await screen.findByRole('tab', { name: /Calendar/ }));
    const status = screen.getByRole('region', { name: 'Status' });

    fireEvent.click(within(status).getByRole('button', { name: /Themes/ }));
    const list = within(status).getByRole('list', { name: 'Themes list' });
    expect(within(list).getByRole('button', { name: 'Smile into the new year' })).toBeInTheDocument();
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(within(status).queryByRole('list', { name: 'Themes list' })).not.toBeInTheDocument();
    unmount();

    window.history.replaceState(null, '', '/?tool=goals');
    routes(readyFrame(false));
    renderWorkbench(readyFrame(false));
    await screen.findByRole('heading', { name: 'Our Business' });
    expect(screen.queryByRole('region', { name: 'Status' })).not.toBeInTheDocument();
  });

  it('opens files as tabs with a close button, and asks before closing a file with unsaved changes', async () => {
    routes();
    renderWorkbench();
    const box = await screen.findByRole('textbox', { name: 'Edit events.md' });
    const dock = await screen.findByRole('complementary', { name: 'Dock' });

    fireEvent.click(within(dock).getByRole('button', { name: /^Posts/ }));
    fireEvent.click(await within(dock).findByRole('button', { name: /^post-/ }));
    const tabs = within(await screen.findByRole('tablist', { name: 'Open files' }));
    expect(tabs.getAllByRole('tab').map((tab) => tab.textContent)).toEqual([
      'events.md',
      expect.stringMatching(/^post-.*\.md$/),
    ]);

    fireEvent.click(tabs.getByRole('tab', { name: 'events.md' }));
    fireEvent.change(await screen.findByRole('textbox', { name: 'Edit events.md' }), {
      target: { value: `${(box as HTMLTextAreaElement).value}\n26 Dec | Festivals | Boxing | mine` },
    });
    expect(tabs.getByRole('tab', { name: /events\.md.*unsaved/ })).toBeInTheDocument();
    fireEvent.click(tabs.getByRole('button', { name: 'Close events.md' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Close events.md and lose your changes?');
    fireEvent.click(screen.getByRole('button', { name: 'Keep editing' }));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();

    fireEvent.click(tabs.getByRole('button', { name: 'Close events.md' }));
    fireEvent.click(screen.getByRole('button', { name: 'Close and lose changes' }));
    expect(tabs.queryByRole('tab', { name: /events\.md/ })).not.toBeInTheDocument();
    expect(await screen.findByRole('textbox', { name: /Edit post-/ })).toBeInTheDocument();
  });

  it('Check explains a broken line in plain words and Approve & lock refuses without calling the platform', async () => {
    const calls = routes();
    renderWorkbench();
    const box = await screen.findByRole('textbox', { name: 'Edit events.md' });

    fireEvent.change(box, { target: { value: '30 Feb | Festivals | Bad | mine' } });
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(await screen.findByText(/different month|inside the month/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Approve & lock/ }));
    await waitFor(() => expect(screen.getAllByText(/different month|inside the month/).length).toBeGreaterThan(0));
    expect(calls.filter((call) => call.method === 'POST')).toHaveLength(0);
  });

  it('Approve & lock accepts the suggested events and says so', async () => {
    const calls = routes();
    renderWorkbench();
    await screen.findByRole('textbox', { name: 'Edit events.md' });

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /Approve & lock/ }));
    });

    await waitFor(() => expect(calls.some((call) => call.path === 'items/e1/accept')).toBe(true));
    expect(await screen.findByRole('status')).toHaveTextContent('Events approved and locked');
  });

  it('opens a page from the section row and closes the row on choosing it', async () => {
    routes();
    renderWorkbench();
    const dock = await screen.findByRole('complementary', { name: 'Dock' });

    fireEvent.click(within(dock).getByRole('button', { name: /^Themes/ }));
    fireEvent.click(await within(dock).findByRole('button', { name: /Week 1 · Check-ups first/ }));

    expect(await screen.findByRole('textbox', { name: 'Edit theme-week-1.md' })).toBeInTheDocument();
    expect(within(dock).queryByRole('region', { name: 'Section details' })).not.toBeInTheDocument();
  });

  it('closes the section row with Escape', async () => {
    routes();
    renderWorkbench();
    const dock = await screen.findByRole('complementary', { name: 'Dock' });
    fireEvent.click(within(dock).getByRole('button', { name: /^Posts/ }));
    expect(within(dock).getByRole('region', { name: 'Section details' })).toBeInTheDocument();

    fireEvent.keyDown(document, { key: 'Escape' });

    expect(within(dock).queryByRole('region', { name: 'Section details' })).not.toBeInTheDocument();
  });

  it('opens one week at a time into its Monday to Sunday strip', async () => {
    routes();
    renderWorkbench();
    await screen.findByRole('textbox', { name: 'Edit events.md' });
    fireEvent.click(await screen.findByRole('tab', { name: /Calendar/ }));

    fireEvent.click(screen.getByRole('button', { name: /Week 1/ }));
    expect(screen.getByRole('button', { name: /Sensitive teeth/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Week 2/ }));
    expect(screen.queryByRole('button', { name: /Sensitive teeth/ })).not.toBeInTheDocument();
  });

  it('resizes the table against the editor by keyboard and resets on double-click', async () => {
    routes();
    const { container } = renderWorkbench();
    await screen.findByRole('textbox', { name: 'Edit events.md' });
    const splitter = screen.getByRole('separator', { name: 'Resize the table and the editor' });
    const main = container.querySelector('main') as HTMLElement;

    fireEvent.keyDown(splitter, { key: 'ArrowDown' });
    expect(main.style.getPropertyValue('--wb-plan-max')).not.toBe('');
    fireEvent.doubleClick(splitter);
    expect(main.style.getPropertyValue('--wb-plan-max')).toBe('');
  });

  it.each([
    ['a post', 'p1', /Edit post-/],
    ['a week theme', 'w1', /Edit theme-week-1\.md/],
  ])('opens %s the link names instead of the agent next page', async (_name, itemId, box) => {
    routes();
    renderWorkbench(readyFrame(), itemId);

    expect(await screen.findByRole('textbox', { name: box })).toBeInTheDocument();
    expect(screen.queryByRole('textbox', { name: 'Edit events.md' })).not.toBeInTheDocument();
  });

  it('says so and stays on the agent next page when the item the link names is not in view', async () => {
    routes();
    renderWorkbench(readyFrame(), 'gone');

    expect(await screen.findByRole('textbox', { name: 'Edit events.md' })).toBeInTheDocument();
    expect(await screen.findByRole('status')).toHaveTextContent('That item is not in this month');
  });

  it('says in plain words that a page changed after it was opened, shows the new version and approves nothing', async () => {
    const newer = { ...post, body: 'Sip warm water, then brush gently.', versionNo: 2 };
    let current = post;
    const calls = routes(readyFrame(), [
      [
        'POST items/p1/approve',
        () => {
          current = newer;
          return respond(409, { code: 'OPERATION_CONFLICT', detail: 'Not that version.' });
        },
      ],
      ['GET items?kind=CONTENT', () => [current]],
    ]);
    renderWorkbench(readyFrame(), 'p1');
    const box = await screen.findByRole('textbox', { name: /Edit post-/ });
    expect((box as HTMLTextAreaElement).value).toContain('Sip warm water.');

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /Approve & lock/ }));
    });

    expect(
      await screen.findByText('This changed after you opened it. Review the new version and approve again.')
    ).toBeInTheDocument();
    await waitFor(() =>
      expect((screen.getByRole('textbox', { name: /Edit post-/ }) as HTMLTextAreaElement).value).toContain(
        'then brush gently.'
      )
    );
    expect(screen.getByText('Draft · version 2')).toBeInTheDocument();
    expect(screen.queryByText(/Approved and locked/)).not.toBeInTheDocument();
    expect(calls.filter((call) => call.path === 'items/p1/approve')).toHaveLength(1);
  });

  it.each([
    ['WHATSAPP', true],
    ['WEB', false],
    [undefined, false],
  ])('shows Approved on WhatsApp only for an item approved there (%s)', async (channel, shown) => {
    const approved = { ...post, isApproved: true, approvedVersionNo: 1, state: 'APPROVED', updatedChannel: channel };
    routes(readyFrame(), [['GET items?kind=CONTENT', [approved]]]);
    renderWorkbench(readyFrame(), 'p1');

    expect(await screen.findByText(/Locked · version 1/)).toBeInTheDocument();
    expect(screen.queryByText('Approved on WhatsApp') !== null).toBe(shown);
  });
});
