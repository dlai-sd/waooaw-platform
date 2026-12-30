// Implements: work-contracts/WC-232-native-ai-customer-experience.md (D1 of the experience qualification)
// Constitutional basis: C-059, C-063, C-101
// covers J02-01, M02-A02-02: the pointed tile travels with the intent-first send; release only on an accepted send.
import { TextEncoder as NodeTextEncoder } from 'node:util';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import * as events from '@/lib/conversation-events';
import { ConversationExperience } from './ConversationExperience';

// The intent-first path is on (the skill selector is retired).
jest.mock('@/lib/experience/retirement', () => ({ retirementActive: () => true }));

const relationshipId = '5f33925b-fb0c-4366-8414-7f85309639b9';
const tile = { outputId: '0007', targetId: 'p2', label: 'Where you sell' };

function install(contributionStatus: number) {
  const contributions: RequestInit[] = [];
  const json = (body: unknown, status = 200) =>
    Promise.resolve({ ok: status < 300, status, json: async () => body } as Response);
  global.fetch = jest.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith('/stream')) {
      return new Promise<Response>((_resolve, reject) =>
        init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
      );
    }
    if (url.endsWith('/skill-decisions')) return json({ skills: [] });
    if (url.endsWith('/context-version')) return json({ contextVersion: 'ctx-1' });
    if (url.includes('/contributions')) {
      contributions.push(init ?? {});
      return json(
        contributionStatus === 202 ? { operationId: 'op-1' } : { code: 'not_accessible' },
        contributionStatus
      );
    }
    return json({
      schemaVersion: '1.0',
      relationshipId,
      items: [],
      authoritativeCursor: 'c1',
      hasMore: false,
      serverTime: '2026-08-10T10:01:00Z',
    });
  }) as jest.Mock;
  return contributions;
}

async function typeAndSend(text: string) {
  const draft = await screen.findByLabelText('Message your professional');
  fireEvent.change(draft, { target: { value: text } });
  await waitFor(() => expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled());
  fireEvent.click(screen.getByRole('button', { name: 'Send' }));
  return draft;
}

beforeEach(() => {
  let n = 0;
  Object.defineProperty(global.crypto, 'randomUUID', {
    configurable: true,
    value: () => `00000000-0000-4000-8000-${String(++n).padStart(12, '0')}`,
  });
  Object.defineProperty(global.crypto, 'subtle', {
    configurable: true,
    value: { digest: async () => new ArrayBuffer(32) },
  });
  if (!global.TextEncoder) Object.defineProperty(global, 'TextEncoder', { configurable: true, value: NodeTextEncoder });
});

afterEach(() => {
  events.setPointPinned(false);
  events.setPointTarget(null, 'cleared');
  localStorage.clear();
});

describe('intent-first send with a pointed tile', () => {
  it('carries the pointed tile as the versioned subject and releases it after an accepted send', async () => {
    const contributions = install(202);
    render(<ConversationExperience relationshipId={relationshipId} />);
    act(() => events.setPointTarget(tile));

    await typeAndSend('We sell on Instagram');

    await waitFor(() => expect(contributions).toHaveLength(1));
    const body = JSON.parse(String(contributions[0].body));
    expect(body.contextHint).toEqual({ contextKey: 'INDUCTION', subjectReference: 'p2' });
    expect(body.expectedSourceVersion).toBe('0007');
    expect(body.skillId).toBeUndefined();
    await waitFor(() => expect(events.currentPointTarget()).toBeNull());
  });

  it('keeps a pinned tile after an accepted send', async () => {
    const contributions = install(202);
    render(<ConversationExperience relationshipId={relationshipId} />);
    act(() => {
      events.setPointTarget(tile);
      events.setPointPinned(true);
    });

    await typeAndSend('We sell on Instagram');

    await waitFor(() => expect(contributions).toHaveLength(1));
    await waitFor(() => expect(screen.getByLabelText('Message your professional')).toHaveValue(''));
    expect(events.currentPointTarget()).toMatchObject({ targetId: 'p2' });
  });

  it('keeps the draft and the pointed tile when the send is refused', async () => {
    const contributions = install(404);
    render(<ConversationExperience relationshipId={relationshipId} />);
    act(() => events.setPointTarget(tile));

    const draft = await typeAndSend('We sell on Instagram');

    await waitFor(() => expect(contributions).toHaveLength(1));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled());
    expect(draft).toHaveValue('We sell on Instagram');
    expect(events.currentPointTarget()).toMatchObject({ targetId: 'p2' });
  });
});
