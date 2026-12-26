// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6)
// Constitutional basis: C-059

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ownerMemoryMessages } from '@/lib/owner-memory-i18n';
import { OwnerMemoryPanel, type OwnerMemoryItem } from './OwnerMemoryPanel';

const copy = ownerMemoryMessages('en');
const relationshipId = '11111111-1111-4111-8111-111111111111';
const base = `/api/relationships/${relationshipId}/owner-memory`;

const active: OwnerMemoryItem = {
  key: 'owner.constraint.abc123def4',
  classification: 'CONSTRAINT',
  text: 'never discount the signature thali',
  source: 'conversation:m1',
  recordedAt: '2026-12-01T10:00:00Z',
  state: 'ACTIVE',
  earlier: [],
};

const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body }) as Response;

function install(initial: OwnerMemoryItem[], after: OwnerMemoryItem[], refuse?: string) {
  let posted = false;
  const calls: { url: string; body?: string }[] = [];
  global.fetch = jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    calls.push({ url, body: init?.body as string | undefined });
    if (init?.method === 'POST') {
      posted = true;
      return refuse ? reply(400, { code: refuse }) : reply(200, { ok: true });
    }
    return reply(200, { items: posted ? after : initial });
  }) as jest.Mock;
  return calls;
}

describe('OwnerMemoryPanel', () => {
  it('says so plainly when nothing is remembered', async () => {
    install([], []);
    render(<OwnerMemoryPanel copy={copy} relationshipId={relationshipId} />);
    expect(await screen.findByText(copy.empty)).toBeInTheDocument();
  });

  it('corrects an item through the relationship route and shows the earlier wording as kept', async () => {
    const calls = install(
      [active],
      [
        {
          ...active,
          text: 'avoid weekday discounts',
          earlier: [{ text: active.text, source: 's', recordedAt: active.recordedAt }],
        },
      ]
    );
    render(<OwnerMemoryPanel copy={copy} relationshipId={relationshipId} />);
    fireEvent.click(await screen.findByRole('button', { name: copy.correct }));
    fireEvent.change(screen.getByLabelText(copy.correctionLabel), { target: { value: 'avoid weekday discounts' } });
    fireEvent.click(screen.getByRole('button', { name: copy.save }));

    expect(await screen.findByText('avoid weekday discounts')).toBeInTheDocument();
    expect(screen.getByText(copy.earlierHeading)).toBeInTheDocument();
    const post = calls.find((call) => call.url === `${base}/corrections`);
    expect(JSON.parse(post?.body ?? '{}')).toEqual({ key: active.key, text: 'avoid weekday discounts' });
  });

  it('forgets an item and offers no further edit on it', async () => {
    const calls = install([active], [{ ...active, state: 'RETRACTED' }]);
    render(<OwnerMemoryPanel copy={copy} relationshipId={relationshipId} />);
    fireEvent.click(await screen.findByRole('button', { name: copy.forget }));

    expect(await screen.findByText(copy.forgotten)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: copy.correct })).toBeNull();
    expect(calls.some((call) => call.url === `${base}/retractions`)).toBe(true);
  });

  it('explains a refused correction in plain words and changes nothing', async () => {
    install([active], [active], 'owner_memory_text_invalid');
    render(<OwnerMemoryPanel copy={copy} relationshipId={relationshipId} />);
    fireEvent.click(await screen.findByRole('button', { name: copy.correct }));
    fireEvent.click(screen.getByRole('button', { name: copy.save }));

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(copy.refused));
  });

  it('says it is unavailable when the list cannot be read', async () => {
    global.fetch = jest.fn(async () => reply(404, {})) as jest.Mock;
    render(<OwnerMemoryPanel copy={copy} relationshipId={relationshipId} />);
    expect(await screen.findByText(copy.unavailable)).toBeInTheDocument();
  });
});
