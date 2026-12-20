import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { PortalGuideExperience } from './PortalGuideExperience';

let mockPathname = '/professionals/mine';
jest.mock('next/navigation', () => ({ usePathname: () => mockPathname }));

function guideReply(
  id: number,
  text: string,
  capabilities: Array<{ capabilityType: string; label: string; destination: string }> = []
) {
  const at = '2026-08-10T12:01:00Z';
  return {
    ok: true,
    json: async () => ({
      schemaVersion: '1.0',
      scope: 'PORTAL',
      outcome: 'ACCEPTED',
      authoritativeCursor: `cursor-${id}`,
      replayed: false,
      customerMessage: {
        schemaVersion: '1.0',
        messageId: `customer-${id}`,
        sequence: id * 2 - 1,
        actor: 'CUSTOMER',
        content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: `Question ${id}` }],
        capabilities: [],
        currentSurface: 'MY_AGENTS',
        clientMessageId: `client-${id}`,
        acceptedAt: at,
      },
      guideMessage: {
        schemaVersion: '1.0',
        messageId: `guide-${id}`,
        sequence: id * 2,
        actor: 'GUIDE',
        content: [{ schemaVersion: '1.0', blockType: 'TEXT', text }],
        capabilities,
        currentSurface: 'MY_AGENTS',
        acceptedAt: at,
      },
    }),
  } as Response;
}

describe('PortalGuideExperience', () => {
  beforeEach(() => {
    mockPathname = '/professionals/mine';
    localStorage.clear();
    global.fetch = jest.fn().mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        schemaVersion: '1.0',
        scope: 'PORTAL',
        contextId: 'context-1',
        items: [],
        authoritativeCursor: 'cursor-0',
        hasMore: false,
        serverTime: '2026-08-10T12:00:00Z',
      }),
    } as Response);
  });

  afterEach(() => jest.restoreAllMocks());

  it('identifies bounded Guide scope and renders a durable navigation response', async () => {
    jest.mocked(global.fetch).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        schemaVersion: '1.0',
        scope: 'PORTAL',
        outcome: 'ACCEPTED',
        authoritativeCursor: 'cursor-2',
        replayed: false,
        customerMessage: {
          schemaVersion: '1.0',
          messageId: 'message-1',
          sequence: 1,
          actor: 'CUSTOMER',
          content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: 'Show billing' }],
          capabilities: [],
          currentSurface: 'MY_AGENTS',
          clientMessageId: 'client-1',
          acceptedAt: '2026-08-10T12:01:00Z',
        },
        guideMessage: {
          schemaVersion: '1.0',
          messageId: 'message-2',
          sequence: 2,
          actor: 'GUIDE',
          content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: 'I can take you to billing details.' }],
          capabilities: [{ capabilityType: 'NAVIGATE', label: 'Review billing', destination: '/profile#billing' }],
          currentSurface: 'MY_AGENTS',
          acceptedAt: '2026-08-10T12:01:01Z',
        },
      }),
    } as Response);
    render(<PortalGuideExperience currentSurface="MY_AGENTS" />);

    expect(screen.getByText(/cannot act as an employed professional/)).toBeVisible();
    await screen.findByText(/Ask where to find agents/);
    const guide = screen.getByRole('region', { name: 'WAOOAW Guide' });
    const timeline = guide.querySelector('.portal-guide-timeline');
    const composer = screen.getByLabelText('Ask the Guide').closest('form');
    expect(timeline).toBeTruthy();
    expect(composer?.parentElement).toBe(guide);
    expect(timeline?.contains(composer)).toBe(false);
    const sendButton = screen.getByRole('button', { name: 'Send' });
    expect(sendButton.closest('.portal-guide-composer')).toBeTruthy();
    expect(sendButton).toHaveTextContent('');
    expect(screen.queryByRole('button', { name: /microphone/i })).not.toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Ask the Guide'), { target: { value: 'Show billing' } });
    fireEvent.click(sendButton);

    expect(await screen.findByText('I can take you to billing details.')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Review billing' })).toHaveAttribute('href', '/profile#billing');
    await waitFor(() => expect(localStorage.getItem('waooaw:conversation:portal:draft')).toBeNull());
    const request = jest.mocked(global.fetch).mock.calls[1];
    expect(request[0]).toBe('/api/interactions/portal');
    expect(JSON.parse(String((request[1] as RequestInit).body))).toMatchObject({
      currentSurface: 'MY_AGENTS',
      expectedCursor: 'cursor-0',
    });
  });

  it('retains the typed problem code and correlation ID for Guide diagnostics', async () => {
    jest
      .mocked(global.fetch)
      .mockReset()
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
        json: async () => ({
          code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
          correlationId: 'd8f914cf-f258-46f3-a41a-e345d489862a',
          detail: 'Sensitive downstream detail must not be displayed.',
        }),
      } as Response);

    render(<PortalGuideExperience currentSurface="MARKETPLACE" />);

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('IDENTITY_DEPENDENCY_UNAVAILABLE');
    expect(alert).toHaveTextContent('d8f914cf-f258-46f3-a41a-e345d489862a');
    expect(alert).not.toHaveTextContent('Sensitive downstream detail');
  });

  it('discloses the bounded Marketplace preview while retaining the existing portal API', async () => {
    render(<PortalGuideExperience currentSurface="MARKETPLACE" />);
    expect(screen.getByText(/Public catalogue discovery and catalogue previews only/)).toBeVisible();
    expect(await screen.findByText(/Describe the outcome you need/)).toBeVisible();
    expect(jest.mocked(global.fetch).mock.calls[0]).toEqual([
      '/api/interactions/portal?limit=40',
      { cache: 'no-store' },
    ]);
    expect(screen.queryByText(/Ask where to find agents/)).not.toBeInTheDocument();
  });

  it('offers the three starting choices, and a choice asks the guide its question without touching the draft', async () => {
    jest.mocked(global.fetch).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        schemaVersion: '1.0',
        scope: 'PORTAL',
        outcome: 'ACCEPTED',
        authoritativeCursor: 'cursor-2',
        replayed: false,
        customerMessage: {
          schemaVersion: '1.0',
          messageId: 'message-1',
          sequence: 1,
          actor: 'CUSTOMER',
          content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: 'What is WAOOAW and how does it work?' }],
          capabilities: [],
          currentSurface: 'MY_AGENTS',
          clientMessageId: 'client-1',
          acceptedAt: '2026-08-10T12:01:00Z',
        },
        guideMessage: {
          schemaVersion: '1.0',
          messageId: 'message-2',
          sequence: 2,
          actor: 'GUIDE',
          content: [{ schemaVersion: '1.0', blockType: 'TEXT', text: 'WAOOAW lets you employ digital professionals.' }],
          capabilities: [],
          currentSurface: 'MY_AGENTS',
          acceptedAt: '2026-08-10T12:01:01Z',
        },
      }),
    } as Response);
    render(<PortalGuideExperience currentSurface="MY_AGENTS" />);
    await screen.findByText(/Ask where to find agents/);

    const starters = screen.getByRole('list', { name: 'Ways to start' });
    expect(Array.from(starters.querySelectorAll('button')).map((button) => button.textContent)).toEqual([
      'Interview an agent',
      'Get to know an agent',
      'Get to know WAOOAW',
    ]);
    fireEvent.change(screen.getByLabelText('Ask the Guide'), { target: { value: 'my own words' } });
    fireEvent.click(screen.getByRole('button', { name: 'Get to know WAOOAW' }));

    expect(await screen.findByText('WAOOAW lets you employ digital professionals.')).toBeVisible();
    const request = jest.mocked(global.fetch).mock.calls[1];
    expect(JSON.parse(String((request[1] as RequestInit).body)).text).toBe('What is WAOOAW and how does it work?');
    expect(screen.getByLabelText('Ask the Guide')).toHaveValue('my own words');
  });

  it('sends on Enter, starts a line on Shift+Enter and Alt+Enter, and waits out an input method editor', async () => {
    jest.mocked(global.fetch).mockResolvedValueOnce(guideReply(1, 'Here you go.'));
    render(<PortalGuideExperience currentSurface="MY_AGENTS" />);
    await screen.findByText(/Ask where to find agents/);
    const box = screen.getByLabelText('Ask the Guide');
    expect(screen.getByText('Enter to send, Shift+Enter for a new line')).toBeVisible();

    fireEvent.keyDown(box, { key: 'Enter' });
    fireEvent.change(box, { target: { value: 'Where is billing?' } });
    fireEvent.keyDown(box, { key: 'Enter', shiftKey: true });
    fireEvent.keyDown(box, { key: 'Enter', isComposing: true });
    fireEvent.keyDown(box, { key: 'Enter', keyCode: 229 });
    expect(jest.mocked(global.fetch)).toHaveBeenCalledTimes(1);
    fireEvent.keyDown(box, { key: 'Enter', altKey: true });
    expect(box).toHaveValue('Where is billing?\n');
    fireEvent.keyDown(box, { key: 'Enter' });

    expect(await screen.findByText('Here you go.')).toBeVisible();
    const request = jest.mocked(global.fetch).mock.calls[1];
    expect(JSON.parse(String((request[1] as RequestInit).body)).text).toBe('Where is billing?');
  });

  it('does not offer the page the customer is on, and does not repeat an identical reply', async () => {
    const same = 'I can take you to My Agents.';
    const link = [{ capabilityType: 'NAVIGATE', label: 'Open My Agents', destination: '/professionals/mine' }];
    const elsewhere = [{ capabilityType: 'NAVIGATE', label: 'Open billing', destination: '/profile#billing' }];
    jest
      .mocked(global.fetch)
      .mockResolvedValueOnce(guideReply(1, same, [...link, ...elsewhere]))
      .mockResolvedValueOnce(guideReply(2, same, [...link, ...elsewhere]));
    render(<PortalGuideExperience currentSurface="MY_AGENTS" />);
    await screen.findByText(/Ask where to find agents/);
    const box = screen.getByLabelText('Ask the Guide');

    fireEvent.change(box, { target: { value: 'first question' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText(same)).toBeVisible();
    fireEvent.change(box, { target: { value: 'second question' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    expect(await screen.findByText('Same as before. Tell me more about what you want to know.')).toBeVisible();
    expect(screen.getAllByText(same)).toHaveLength(1);
    expect(screen.queryByRole('link', { name: 'Open My Agents' })).toBeNull();
    expect(screen.getAllByRole('link', { name: 'Open billing' })).toHaveLength(1);
  });
});
