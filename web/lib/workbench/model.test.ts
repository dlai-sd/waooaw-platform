// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002, R003, R004, R008, R009
// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R008, R015, R016
// Constitutional basis: C-001, C-002, C-042, C-063
import { fixtureRequirementRefs, frameFixture, item } from '@/components/operation/operation-test-data';
import { assessBusiness, buildModel, groupOfLabel, pageById, type ModelInputs } from './model';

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
    expect(model.weeks[0].statusText).toBe('Ask the agent for a theme');
    expect(model.counts.themes).toBe('none yet');
  });

  it('tells the customer to complete onboarding, not to wait, while the business profile is not approved', () => {
    const frame = readyFrame();
    frame.modes = frame.modes.map((entry) =>
      entry.mode.modeId === 'INDUCT'
        ? { ...entry, readiness: { ...entry.readiness, state: 'IN_PROGRESS' as const } }
        : entry
    );
    const model = buildModel(inputs({ frame, nodes: [], posts: [] }));
    expect(model.profileLocked).toBe(false);
    expect(model.weeks.every((week) => week.statusText === 'Complete onboarding')).toBe(true);
  });

  it('says the agent is preparing a week theme when the month theme exists but the week has none', () => {
    const model = buildModel(inputs());
    const empty = model.weeks.find((week) => !week.themeId);
    expect(empty?.statusText).toBe('Agent preparing theme');
  });

  it('writes the goal sheet from the skills the platform holds and never from typed text', () => {
    const frame = readyFrame();
    frame.goalSkills = [
      { skillId: 'SOCIAL_POSTING', state: 'CONFIRMED' },
      { skillId: 'AD_BOOST', state: 'REJECTED' },
    ];
    const sheet = pageById(buildModel(inputs({ frame })), 'goal-sheet');
    expect(sheet).toMatchObject({ kind: 'sheet', readOnly: true, file: 'goal-sheet.md' });
    expect(sheet?.text).toContain('- Social posting: goal confirmed');
    expect(sheet?.text).toContain('- Ad boost (you turned it off)');
    expect(sheet?.text).toContain('not part of your plan');
    frame.goalSkills = [];
    expect(pageById(buildModel(inputs({ frame })), 'goal-sheet')).toBeNull();
  });

  it('lists what the agent still needs about the business and checks sufficiency without a model', () => {
    const frame = readyFrame();
    frame.platforms = frame.platforms.map((platform, index) => ({
      ...platform,
      presence: index === 0 ? 'UNANSWERED' : 'PRESENT',
    }));
    const model = buildModel(inputs({ frame }));
    const byId = Object.fromEntries(model.business.map((row) => [row.id, row]));
    expect(byId.domain.given).toBe(false);
    expect(byId.location.given).toBe(false);
    expect(byId[`platform:${frame.platforms[0].platformId}`].given).toBe(false);

    const result = assessBusiness(model.business);
    expect(result.enough).toBe(false);
    expect(result.missing).toEqual(expect.arrayContaining(['Primary location', frame.platforms[0].label]));
    expect(assessBusiness(model.business.map((row) => ({ ...row, given: true })))).toEqual({
      enough: true,
      missing: [],
    });
  });

  it('reads a line by its field id, or by the requirement the agent proposed it for, and shows only its value', () => {
    const frame = readyFrame();
    const model = buildModel(
      inputs({
        frame,
        labels: [
          item({
            itemId: 'a',
            kind: 'PROFILE_LABEL',
            title: 'Primary location: Kothrud, Pune',
            payload: { fieldId: 'location' },
          }),
          item({
            itemId: 'b',
            kind: 'PROFILE_LABEL',
            title: 'Families within 5 km',
            payload: { requirementRef: fixtureRequirementRefs.customers, group: 'Business' },
          }),
          item({ itemId: 'c', kind: 'PROFILE_LABEL', title: 'A free-standing note about the clinic' }),
        ],
      })
    );
    const byId = Object.fromEntries(model.business.map((row) => [row.id, row]));
    expect(byId.location).toMatchObject({ given: true, detail: 'Kothrud, Pune', fieldId: 'location' });
    expect(byId.customers).toMatchObject({ given: true, detail: 'Families within 5 km' });
    expect(byId.domain.given).toBe(false);
  });

  it('keeps a customer-added line on its own row even when its words match another row', () => {
    const model = buildModel(
      inputs({
        labels: [
          item({
            itemId: 'c',
            kind: 'PROFILE_LABEL',
            title: 'Prospective customers: Families within 5 km of the clinic',
            payload: { fieldId: 'customers' },
          }),
        ],
      })
    );
    const byId = Object.fromEntries(model.business.map((row) => [row.id, row]));
    expect(byId.customers.given).toBe(true);
    expect(byId.domain.given).toBe(false);
  });

  it('does not count a social platform link as the business website or posting frequency', () => {
    const frame = readyFrame();
    const platform = frame.platforms[0];
    const model = buildModel(
      inputs({
        frame,
        labels: [
          item({ itemId: 'w', kind: 'PROFILE_LABEL', title: `${platform.label} link: https://example.org/a` }),
          item({ itemId: 'f', kind: 'PROFILE_LABEL', title: `${platform.label} posting frequency: 3 a week` }),
        ],
      })
    );
    const byId = Object.fromEntries(model.business.map((row) => [row.id, row]));
    expect(byId.website.given).toBe(false);
    expect(byId.frequency.given).toBe(false);
  });

  it('takes the progress count of Your business from the readiness the platform computes from the same list', () => {
    const frame = readyFrame();
    frame.modes = frame.modes.map((entry) =>
      entry.mode.modeId === 'INDUCT' ? { ...entry, readiness: { ...entry.readiness, done: 4, total: 11 } } : entry
    );
    const model = buildModel(inputs({ frame }));
    expect(model.sections[1][0]).toMatchObject({ label: 'Your business', summary: '4/11' });
  });

  it('asks for the link, posting frequency and ad budget of every platform the business is on', () => {
    const frame = readyFrame();
    const model = buildModel(inputs({ frame }));
    const platform = frame.platforms[0];
    const rows = model.business.filter((row) => row.id.startsWith(`platform:${platform.platformId}:`));
    expect(rows.map((row) => row.label)).toEqual([
      `${platform.label} link`,
      `${platform.label} posting frequency`,
      `${platform.label} ad budget`,
    ]);
    expect(rows.map((row) => row.required)).toEqual([true, false, false]);
    expect(rows.every((row) => row.addPrefix === row.label)).toBe(true);

    const withLink = buildModel(
      inputs({
        frame,
        labels: [item({ itemId: 'x', kind: 'PROFILE_LABEL', title: `${platform.label} link: https://example.org/a` })],
      })
    );
    expect(withLink.business.find((row) => row.id === `platform:${platform.platformId}:link`)?.given).toBe(true);
  });

  it('lists goals waiting for confirmation on the goal sheet and suggested changes as tuning actions', () => {
    const frame = readyFrame();
    frame.goalSkills = [
      { skillId: 'SOCIAL_POSTING', state: 'PENDING_CONFIRMATION' },
      { skillId: 'LOCAL_SEARCH', state: 'CONFIRMED' },
    ];
    const model = buildModel(
      inputs({
        frame,
        digests: [
          item({
            itemId: 'd1',
            kind: 'DIGEST',
            title: 'Raise reach',
            state: 'PROPOSED',
            payload: { goalChanges: [{ skillId: 'SOCIAL_POSTING', target: '600 reach' }] },
          }),
          item({ itemId: 'd2', kind: 'DIGEST', title: 'Old', state: 'ACCEPTED' }),
        ],
      })
    );
    expect(pageById(model, 'goal-sheet')?.goalActions).toEqual([
      { skillId: 'SOCIAL_POSTING', label: 'Social posting' },
    ]);
    expect(model.tuning).toEqual([{ id: 'd1', title: 'Raise reach', changes: ['Social posting: aim for 600 reach'] }]);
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
