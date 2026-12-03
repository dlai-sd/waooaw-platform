// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R010, R011, R012, R014
// Constitutional basis: C-001, C-002, C-042, C-063
import {
  frameFixture,
  installOperationFetch as install,
  item,
  respond,
} from '@/components/operation/operation-test-data';
import { lockAllPassing, lockPage, runCheck, savePage, canSave, type ActionContext } from './actions';
import { buildModel, pageById as findPage } from './model';
import type { WorkbenchModel } from './types';

// A page the test relies on; it fails loudly when the model does not have it.
const pageById = (model: WorkbenchModel, id: string) => {
  const found = findPage(model, id);
  if (!found) throw new Error(`Test page ${id} is missing`);
  return found;
};

// The recorded calls, read after the action has run.
const installOperationFetch = (routes: Parameters<typeof install>[0]) => {
  const list = install(routes);
  return () => list;
};

const node = (overrides: Parameters<typeof item>[0]) =>
  item({ kind: 'PLAN_NODE', isSuggestion: false, state: 'PROPOSED', ...overrides });

function context(
  overrides: { posts?: ReturnType<typeof item>[]; labels?: ReturnType<typeof item>[] } = {}
): ActionContext {
  const frame = frameFixture();
  frame.layers = frame.layers.map((layer) => ({ ...layer, on: true }));
  frame.platforms = frame.platforms.map((platform) => ({ ...platform, presence: 'UNANSWERED' }));
  const items = [
    node({
      itemId: 'm',
      levelId: 'LEVEL_ONE',
      title: 'Smile',
      body: 'Outcome: 40 patients\nWinter is here. Plans are coming.',
      startDate: '2026-12-01',
      versionNo: 3,
      approvedVersionNo: 0,
    }),
    node({
      itemId: 'w1',
      levelId: 'LEVEL_TWO',
      parentId: 'm',
      title: 'Week one',
      body: 'Goal: Reach 500\nStart calmly. Book now.',
      startDate: '2026-12-01',
      versionNo: 1,
    }),
    item({ itemId: 'e1', title: 'Christmas', startDate: '2026-12-25', endDate: '2026-12-25', state: 'SUGGESTED' }),
    item({ itemId: 'e2', title: 'Old fair', startDate: '2026-12-02', endDate: '2026-12-02', state: 'ACCEPTED' }),
    ...(overrides.posts ?? [
      item({
        itemId: 'p1',
        kind: 'CONTENT',
        title: 'Tip',
        body: 'Brush gently.',
        startDate: '2026-12-02',
        versionNo: 1,
      }),
    ]),
    ...(overrides.labels ?? [
      item({
        itemId: 'l1',
        kind: 'PROFILE_LABEL',
        title: 'Family clinic',
        state: 'INFERRED',
        payload: { group: 'Business' },
      }),
    ]),
  ];
  const data = {
    nodes: items.filter((entry) => entry.kind === 'PLAN_NODE'),
    events: items.filter((entry) => entry.kind === 'EVENT'),
    posts: items.filter((entry) => entry.kind === 'CONTENT'),
    labels: items.filter((entry) => entry.kind === 'PROFILE_LABEL'),
    digests: [],
  };
  const model = buildModel({ frame, ...data, year: 2026, month: 12, today: '2026-12-03' });
  return { relationshipId: 'rel-1', year: 2026, month: 12, frame, model, items };
}

describe('Check', () => {
  it('uses the grammar of the page kind and never calls the network', () => {
    global.fetch = jest.fn();
    const ctx = context();
    expect(runCheck(pageById(ctx.model, 'theme-month'), 'no title here', ctx).errors.join(' ')).toMatch(/Title/);
    expect(runCheck(pageById(ctx.model, 'events'), '1 Dec | Festivals | A | mine', ctx).errors).toEqual([]);
    expect(runCheck(pageById(ctx.model, 'profile:platforms'), 'Facebook | present', ctx).errors.length).toBeGreaterThan(
      0
    );
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('lets only theme, post, events and goals pages be saved as drafts', () => {
    const ctx = context();
    expect(canSave(pageById(ctx.model, 'theme-month'))).toBe(true);
    expect(canSave(pageById(ctx.model, 'profile:business'))).toBe(false);
  });
});

describe('Approve & lock', () => {
  it('writes the edited text against the exact version, then approves the version it just wrote', () => {
    const ctx = context();
    const calls = installOperationFetch([
      ['PATCH items/m', () => ({ ...ctx.items[0], title: 'Smile more', versionNo: 4 })],
      [
        'POST items/m/approve',
        (call: { body: Record<string, unknown> | null }) => ({
          ...ctx.items[0],
          versionNo: 4,
          isApproved: true,
          body: String(call.body?.version),
        }),
      ],
    ]);
    const page = pageById(ctx.model, 'theme-month');
    return lockPage(page, 'Title: Smile more\nOutcome: 40 patients\nWinter is here. Plans are coming.', ctx).then(
      (result) => {
        expect(result.ok).toBe(true);
        const sent = calls();
        expect(sent.map((call) => `${call.method} ${call.path}`)).toEqual(['PATCH items/m', 'POST items/m/approve']);
        expect(sent[0].body).toMatchObject({ title: 'Smile more', expectedVersion: 3 });
        expect(sent[1].body).toMatchObject({ version: 4 });
      }
    );
  });

  it('refuses a page that fails Check before any call is made', async () => {
    const ctx = context();
    const calls = installOperationFetch([]);
    const result = await lockPage(pageById(ctx.model, 'theme-month'), 'Title: Smile\nToo short.', ctx);
    expect(result).toEqual({ ok: false, message: expect.stringMatching(/two to five sentences|Outcome/) });
    expect(calls()).toHaveLength(0);
  });

  it('reports the platform reason when it refuses, and changes nothing else', async () => {
    const ctx = context();
    installOperationFetch([
      ['POST items/p1/approve', () => respond(403, { code: 'OPERATION_FORBIDDEN', detail: 'Not yours.' })],
    ]);
    const result = await lockPage(pageById(ctx.model, 'post:p1'), 'Title: Tip\nBrush gently.', ctx);
    expect(result).toEqual({ ok: false, message: 'Not yours.' });
  });

  it('says in plain words that the page changed after it was opened, and approves nothing', async () => {
    const ctx = context();
    installOperationFetch([
      [
        'POST items/p1/approve',
        () => respond(409, { code: 'OPERATION_CONFLICT', detail: 'That is not the version you are looking at.' }),
      ],
    ]);
    const result = await lockPage(pageById(ctx.model, 'post:p1'), 'Title: Tip\nBrush gently.', ctx);
    expect(result).toEqual({
      ok: false,
      message: 'This changed after you opened it. Review the new version and approve again.',
      conflict: true,
    });
  });

  it('events: hides removed lines, adds the customer own, then accepts what is still a suggestion', async () => {
    const ctx = context();
    const calls = installOperationFetch([
      ['POST items/e2/hide', () => ctx.items[3]],
      ['POST items/e1/accept', () => ctx.items[2]],
      ['GET items?kind=EVENT', () => [{ ...ctx.items[2] }]],
      ['POST items', () => item({ itemId: 'new', title: 'Free camp', state: 'CUSTOMER_ADDED' })],
    ]);
    const text = ['25 Dec | Festivals | Christmas | 1 source', '14 Dec | Festivals | Free camp | mine'].join('\n');
    const result = await lockPage(pageById(ctx.model, 'events'), text, ctx);
    expect(result.ok).toBe(true);
    const sent = calls().map((call) => `${call.method} ${call.path}`);
    expect(sent).toEqual(['POST items/e2/hide', 'POST items', 'GET items?kind=EVENT', 'POST items/e1/accept']);
    expect(calls()[1].body).toMatchObject({
      kind: 'EVENT',
      title: 'Free camp',
      startDate: '2026-12-14',
      route: 'TOOL',
    });
  });

  it('profile: confirms each line and passes a corrected line as the corrected title', async () => {
    const ctx = context();
    const calls = installOperationFetch([['POST labels/l1/confirm', () => ctx.items[5]]]);
    const result = await lockPage(
      pageById(ctx.model, 'profile:business'),
      'Family dental clinic in Pune | confirmed',
      ctx
    );
    expect(result.ok).toBe(true);
    expect(calls()[0].body).toMatchObject({ correctedTitle: 'Family dental clinic in Pune' });
  });

  it('goals: writes the lines back into the month and week pages and approves them', async () => {
    const ctx = context();
    const calls = installOperationFetch([
      ['PATCH items/m', () => ({ ...ctx.items[0], versionNo: 4 })],
      ['PATCH items/w1', () => ({ ...ctx.items[1], versionNo: 2 })],
      ['POST items/m/approve', () => ({ ...ctx.items[0], isApproved: true })],
      ['POST items/w1/approve', () => ({ ...ctx.items[1], isApproved: true })],
    ]);
    const text = 'Month outcome: 50 patients\nMonth activity: daily\nWeek 1: Reach 600';
    const result = await lockPage(pageById(ctx.model, 'goals'), text, ctx);
    expect(result.ok).toBe(true);
    expect(calls().map((call) => `${call.method} ${call.path}`)).toEqual([
      'PATCH items/m',
      'PATCH items/w1',
      'POST items/m/approve',
      'POST items/w1/approve',
    ]);
    expect(String(calls()[0].body?.body)).toContain('Outcome: 50 patients');
    expect(String(calls()[1].body?.body)).toContain('Goal: Reach 600');
  });

  it('saves a draft without approving it', async () => {
    const ctx = context();
    const calls = installOperationFetch([['PATCH items/p1', () => ctx.items[4]]]);
    const result = await savePage(pageById(ctx.model, 'post:p1'), 'Title: Tip\nBrush gently twice a day.', ctx);
    expect(result.ok).toBe(true);
    expect(calls().map((call) => call.path)).toEqual(['items/p1']);
  });
});

describe('Check and approve all my suggestions', () => {
  it('locks passing pages in order and stops at the first page that fails, opening it with its errors', async () => {
    const ctx = context();
    installOperationFetch([
      ['POST items/e2/hide', () => ctx.items[3]],
      ['GET items?kind=EVENT', () => []],
    ]);
    const pages = ctx.model.pages.filter((page) => ['events', 'themeMonth', 'themeWeek'].includes(page.kind));
    const texts = { 'theme-month': 'Title: Smile\nToo short.' };
    const batch = await lockAllPassing(pages, texts, ctx);
    expect(batch.locked).toEqual(['events']);
    expect(batch.stoppedAt?.page.id).toBe('theme-month');
    expect(batch.stoppedAt?.check.errors.length).toBeGreaterThan(0);
  });
});
