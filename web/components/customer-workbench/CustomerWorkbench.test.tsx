// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002 to R012, R017
// Constitutional basis: C-001, C-002, C-042, C-063
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { PanelSlotsProvider, usePanelSlots } from '@/components/conversation/PanelSlots';
import { frameFixture, installOperationFetch, item } from '@/components/operation/operation-test-data';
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

function routes(frame = readyFrame()) {
  return installOperationFetch([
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
      <nav aria-label="Stages">{slots.rail}</nav>
      {slots.top}
      {slots.aboveComposer}
    </aside>
  );
}

function renderWorkbench(frame = readyFrame()) {
  return render(
    <PanelSlotsProvider>
      <CustomerWorkbench initialFrame={frame} relationshipId="rel-1" today="2026-12-03" />
      <DockView />
    </PanelSlotsProvider>
  );
}

describe('CustomerWorkbench', () => {
  it('shows the counts, the plan table and the agent next page already open in the editor', async () => {
    routes();
    renderWorkbench();

    expect(await screen.findByText('events.md')).toBeInTheDocument();
    const status = screen.getByRole('region', { name: 'Status' });
    expect(within(status).getByText('1 to accept')).toBeInTheDocument();
    expect(within(status).getByText('1 of 2 approved')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Check-ups first' })).toBeInTheDocument();
    expect((screen.getByRole('textbox', { name: 'Edit events.md' }) as HTMLTextAreaElement).value).toContain(
      '25 Dec | Festivals | Christmas | 2 sources'
    );
  });

  it('opens the dock chrome: the stage, the opening in Goal, Plan and Now, and the section row with counts', async () => {
    routes();
    renderWorkbench();

    const dock = await screen.findByRole('complementary', { name: 'Dock' });
    expect(within(dock).getByRole('heading', { name: 'Set my goals' })).toBeInTheDocument();
    expect(within(dock).getByText('40 new patients booked')).toBeInTheDocument();
    expect(within(dock).getByText(/Next: Events\./)).toBeInTheDocument();
    expect(within(dock).getByRole('button', { name: 'Check and approve this item →' })).toBeInTheDocument();
    for (const label of ['Events', 'Themes', 'Posts', 'Goals', 'Status'])
      expect(within(dock).getByRole('button', { name: new RegExp(`^${label}`) })).toBeInTheDocument();
  });

  it('greys later stages with the reason until the profile is approved', async () => {
    routes(readyFrame(false));
    renderWorkbench(readyFrame(false));

    const dock = await screen.findByRole('complementary', { name: 'Dock' });
    expect(within(dock).getByRole('heading', { name: 'Get to know my business' })).toBeInTheDocument();
    const goals = within(dock).getByRole('button', { name: /Set my goals/ });
    expect(goals).toHaveAttribute('aria-disabled', 'true');
    expect(goals).toHaveAccessibleName(/Opens when your business profile is approved/);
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

    expect(await screen.findByText('theme-week-1.md')).toBeInTheDocument();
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
    await screen.findByText('events.md');

    fireEvent.click(screen.getByRole('button', { name: /Week 1/ }));
    expect(screen.getByRole('button', { name: /Sensitive teeth/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Week 2/ }));
    expect(screen.queryByRole('button', { name: /Sensitive teeth/ })).not.toBeInTheDocument();
  });

  it('resizes the table against the editor by keyboard and resets on double-click', async () => {
    routes();
    const { container } = renderWorkbench();
    await screen.findByText('events.md');
    const splitter = screen.getByRole('separator', { name: 'Resize the table and the editor' });
    const main = container.querySelector('main') as HTMLElement;

    fireEvent.keyDown(splitter, { key: 'ArrowDown' });
    expect(main.style.getPropertyValue('--wb-plan-max')).not.toBe('');
    fireEvent.doubleClick(splitter);
    expect(main.style.getPropertyValue('--wb-plan-max')).toBe('');
  });
});
