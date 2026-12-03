// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002, R003, R004, R008, R009
// Constitutional basis: C-001, C-002, C-042, C-063
import { frameFixture, item } from '@/components/operation/operation-test-data';
import { buildModel, groupOfLabel, pageById, type ModelInputs } from './model';

const readyFrame = () => {
  const frame = frameFixture();
  frame.modes = frame.modes.map((entry) =>
    entry.mode.modeId === 'INDUCT'
      ? { ...entry, readiness: { ...entry.readiness, state: 'READY' as const, next: null } }
      : entry
  );
  frame.platforms = frame.platforms.map((platform) => ({ ...platform, presence: 'PRESENT' }));
  frame.layers = frame.layers.map((layer) => ({ ...layer, on: true }));
  return frame;
};

const node = (overrides: Parameters<typeof item>[0]) =>
  item({ kind: 'PLAN_NODE', isSuggestion: false, state: 'PROPOSED', ...overrides });

function inputs(overrides: Partial<ModelInputs> = {}): ModelInputs {
  return {
    frame: readyFrame(),
    nodes: [
      node({
        itemId: 'm',
        levelId: 'LEVEL_ONE',
        title: 'Smile into the new year',
        body: 'Outcome: 40 new patients booked\nWinter is here. Festive plans are coming.',
        startDate: '2026-12-01',
        isApproved: true,
        approvedVersionNo: 2,
        versionNo: 2,
      }),
      node({
        itemId: 'w1',
        levelId: 'LEVEL_TWO',
        parentId: 'm',
        title: 'Check-ups first',
        body: 'Goal: Reach 500 parents\nA calm start. Book now.',
        startDate: '2026-12-01',
        isApproved: true,
        approvedVersionNo: 1,
      }),
      node({
        itemId: 'w2',
        levelId: 'LEVEL_TWO',
        parentId: 'm',
        title: 'Camp week',
        body: 'Goal: 20 bookings\nAnnounce the camp. Show the team.',
        startDate: '2026-12-07',
      }),
    ],
    events: [
      item({
        itemId: 'e1',
        title: 'Christmas',
        startDate: '2026-12-25',
        endDate: '2026-12-25',
        state: 'ACCEPTED',
        payload: { sources: ['a', 'b'] },
      }),
      item({
        itemId: 'e2',
        title: 'Pune music festival',
        startDate: '2026-12-11',
        endDate: '2026-12-13',
        state: 'SUGGESTED',
      }),
    ],
    posts: [
      item({
        itemId: 'p1',
        kind: 'CONTENT',
        title: 'Sensitive teeth',
        body: 'Sip warm water.',
        startDate: '2026-12-02',
        isApproved: true,
        approvedVersionNo: 1,
      }),
      item({
        itemId: 'p2',
        kind: 'CONTENT',
        title: 'Camp reminder',
        body: 'Five days to go.',
        startDate: '2026-12-09',
      }),
    ],
    labels: [
      item({
        itemId: 'l1',
        kind: 'PROFILE_LABEL',
        title: 'Family dental clinic',
        state: 'CONFIRMED',
        payload: { group: 'Business' },
      }),
      item({
        itemId: 'l2',
        kind: 'PROFILE_LABEL',
        title: 'Families within 6 km',
        state: 'INFERRED',
        payload: { group: 'Audience' },
      }),
    ],
    digests: [],
    year: 2026,
    month: 12,
    today: '2026-12-03',
    ...overrides,
  };
}

describe('the workbench model', () => {
  it('turns the platform items into text pages with the state the platform holds', () => {
    const model = buildModel(inputs());
    expect(pageById(model, 'theme-month')).toMatchObject({ state: 'locked', file: 'theme-month.md', lockedVersion: 2 });
    expect(pageById(model, 'theme-week-2')).toMatchObject({ state: 'draft' });
    expect(pageById(model, 'events')?.text).toContain('25 Dec | Festivals | Christmas | 2 sources');
    expect(pageById(model, 'post:p2')).toMatchObject({ state: 'draft', file: 'post-9-dec.md' });
    expect(pageById(model, 'profile:audience')).toMatchObject({ state: 'draft', rows: 1 });
    expect(pageById(model, 'profile:business')).toMatchObject({ state: 'locked' });
    expect(pageById(model, 'profile:maturity')).toMatchObject({ state: 'report', readOnly: true });
    expect(pageById(model, 'goals')?.text).toBe(
      'Month outcome: 40 new patients booked\nMonth activity: \nWeek 1: Reach 500 parents\nWeek 2: 20 bookings'
    );
  });

  it('counts every status from the same pages', () => {
    const model = buildModel(inputs());
    expect(model.counts).toEqual({
      events: '1 to accept',
      themes: '2 of 3 approved',
      posts: '1 of 2 approved',
      performance: 'none yet',
    });
    expect(model.sections[2].find((section) => section.key === 'themes')?.summary).toBe('2/3');
  });

  it('opens on stage 2 with the agent next draft once the profile is locked, and on stage 1 before', () => {
    const ready = buildModel(inputs());
    expect(ready.profileLocked).toBe(true);
    expect(ready.stage).toBe(2);
    expect(ready.nextPageId).toBe('events');
    const waiting = buildModel(inputs({ frame: frameFixture() }));
    expect(waiting.profileLocked).toBe(false);
    expect(waiting.stage).toBe(1);
    expect(waiting.nextPageId).toBe('profile:platforms');
  });

  it('writes the opening as Goal, Plan and Now with the outcome as the goal', () => {
    const brief = buildModel(inputs()).briefs[2];
    expect(brief.goal).toBe('40 new patients booked');
    expect(brief.plan).toContain('Events to approve');
    expect(brief.now).toMatch(/^Next: Events\./);
    expect(brief.actionPageId).toBe('events');
    expect(buildModel(inputs({ frame: frameFixture() })).briefs[1].now).toMatch(/I post nothing/);
  });

  it('places events, posts and week status in the Monday to Sunday rows', () => {
    const model = buildModel(inputs());
    const first = model.weeks[0];
    expect(first.from).toBe('2026-11-30');
    expect(first.themeTitle).toBe('Check-ups first');
    expect(first.statusText).toBe('Approved');
    const second = model.weeks[1];
    expect(second.themeTitle).toBe('Camp week');
    expect(second.statusText).toBe('Theme to approve');
    expect(second.days.find((day) => day.date === '2026-12-09')?.posts[0].page.id).toBe('post:p2');
    expect(
      model.weeks
        .flatMap((week) => week.days)
        .find((day) => day.date === '2026-12-12')
        ?.events.map((event) => event.title)
    ).toEqual(['Pune music festival']);
  });

  it('shows a waiting row, not an invented plan, when the agent has not proposed a theme yet', () => {
    const model = buildModel(inputs({ nodes: [], posts: [] }));
    expect(pageById(model, 'theme-month')).toBeNull();
    expect(pageById(model, 'goals')).toBeNull();
    expect(model.weeks[0].statusText).toBe('Waiting for theme');
    expect(model.counts.themes).toBe('none yet');
  });

  it('files an unknown label group under Business and reads the latest result as a read-only page', () => {
    expect(groupOfLabel(item({ payload: { group: 'Something else' } }))).toBe('business');
    expect(groupOfLabel(item({ payload: { group: 'Brand voice' } }))).toBe('brand');
    const model = buildModel(
      inputs({
        digests: [
          item({
            itemId: 'd1',
            kind: 'DIGEST',
            title: 'December',
            payload: { rows: [{ skillId: 'POSTING', baseline: '1', current: '3', source: 'Instagram' }] },
          }),
        ],
      })
    );
    expect(pageById(model, 'result')).toMatchObject({ state: 'report', readOnly: true });
    expect(model.counts.performance).toBe('1 of 1 measured');
  });
});
