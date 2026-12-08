/** @jest-environment node */

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R006, WC205-R009, WC205-R010
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059

import type { WbPage } from './types';
import { checkpointApprovals, checkpointPage, goalsFromSheet, lifecycleStates } from './experience';

const page = (id: string, kind: WbPage['kind'], state: WbPage['state']): WbPage => ({
  id,
  kind,
  title: id,
  file: `${id}.md`,
  text: '',
  state,
  version: 1,
  lockedVersion: state === 'locked' ? 1 : 0,
  readOnly: false,
  itemIds: [],
});

describe('goalsFromSheet', () => {
  it('reads the goals the platform wrote and stops at the first blank line', () => {
    const sheet = [
      'Included in my plan',
      '- Customer profiling: goal confirmed',
      '- Content strategy and calendar: waiting for your confirmation',
      '- Visual and video content: goal not set yet',
      '',
      'Not included',
      '- Nothing you turned off.',
    ].join('\n');

    expect(goalsFromSheet(sheet)).toEqual([
      { label: 'Customer profiling', state: 'confirmed', text: 'goal confirmed' },
      { label: 'Content strategy and calendar', state: 'waiting', text: 'waiting for your confirmation' },
      { label: 'Visual and video content', state: 'none', text: 'goal not set yet' },
    ]);
  });

  it('has no goals when the sheet has no plan section', () => {
    expect(goalsFromSheet('')).toEqual([]);
  });
});

describe('checkpointApprovals: only a real approval is lit', () => {
  it('has no approval for a stage the platform keeps no record of', () => {
    expect(checkpointApprovals([], 0)).toEqual(['soon', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon']);
  });

  it('approves a checkpoint when its page is locked and waits when the page waits for the customer', () => {
    const pages = [
      page('events', 'events', 'locked'),
      page('theme-month', 'themeMonth', 'draft'),
      page('w1', 'themeWeek', 'locked'),
      page('w2', 'themeWeek', 'draft'),
      page('p1', 'post', 'locked'),
    ];

    const result = checkpointApprovals(pages, 2);

    expect(result[0]).toBe('approved');
    expect(result[1]).toBe('waiting');
    expect(result[2]).toBe('waiting');
    expect(result[5]).toBe('approved');
    expect(result[7]).toBe('waiting');
  });

  it('never lights the stages that have no record, even when everything else is approved', () => {
    const pages = [
      page('events', 'events', 'locked'),
      page('theme-month', 'themeMonth', 'locked'),
      page('w1', 'themeWeek', 'locked'),
      page('p1', 'post', 'locked'),
    ];

    const result = checkpointApprovals(pages, 0);

    expect([result[3], result[4], result[6], result[7]]).toEqual(['soon', 'soon', 'soon', 'soon']);
  });
});

describe('checkpointPage', () => {
  it('opens the first page still waiting, else the first page, and nothing for a stage without a page', () => {
    const pages = [page('w1', 'themeWeek', 'locked'), page('w2', 'themeWeek', 'draft')];

    expect(checkpointPage(pages, 2)?.id).toBe('w2');
    expect(checkpointPage([page('w1', 'themeWeek', 'locked')], 2)?.id).toBe('w1');
    expect(checkpointPage(pages, 3)).toBeUndefined();
    expect(checkpointPage([], 0)).toBeUndefined();
  });
});

describe('lifecycleStates', () => {
  const base = { named: false, profileDone: false, connectedAccounts: null, goals: [], pages: [] as WbPage[] };

  it('puts me at the first stage that is not done and keeps the rest to come', () => {
    expect(lifecycleStates(base)).toEqual(['current', 'todo', 'todo', 'todo', 'todo', 'todo', 'todo']);
  });

  it('marks stages done only from real state', () => {
    const states = lifecycleStates({
      named: true,
      profileDone: true,
      connectedAccounts: 1,
      goals: [{ label: 'a', state: 'confirmed', text: 'goal confirmed' }],
      pages: [page('w1', 'themeWeek', 'locked')],
    });

    expect(states).toEqual(['done', 'done', 'done', 'done', 'done', 'current', 'todo']);
  });

  it('does not count a goal that waits for the customer as done', () => {
    const states = lifecycleStates({
      ...base,
      named: true,
      profileDone: true,
      connectedAccounts: 2,
      goals: [{ label: 'a', state: 'waiting', text: 'waiting' }],
    });

    expect(states[3]).toBe('current');
  });
});
