// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R005
// Implements: work-contracts/WC-137-platform-access-and-environment-feature-settings.md WC137-R003, WC137-R004
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { signIn } from 'next-auth/react';
import { savePendingStepUp } from '@/lib/step-up-resume';
import { AccessApprovals } from './AccessApprovals';

jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));

const request = {
  requestId: 'r1',
  email: 'asha@example.com',
  role: 'pricing_admin',
  justification: 'I maintain the price list.',
  status: 'PENDING',
  requestedAt: '',
};
const grants = [
  { grantId: 'g1', email: 'yk@example.com', role: 'founder', source: 'CONFIG', revocable: false },
  { grantId: 'g2', email: 'asha@example.com', role: 'pricing_admin', source: 'APPROVAL', revocable: true },
];

type Answer = { status: number; body: unknown };

// Reads answer from the listing; every POST answers with `onPost`.
function serve(onPost: Answer | null, pending: unknown[] = [request], listingStatus = 200) {
  const mock = jest.fn(async (url: string, init?: RequestInit) => {
    const answer: Answer =
      init?.method === 'POST'
        ? (onPost ?? { status: 200, body: {} })
        : { status: listingStatus, body: url.includes('grants') ? { grants } : { requests: pending } };
    return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
  });
  global.fetch = mock as unknown as typeof fetch;
  return mock;
}

function posted(mock: ReturnType<typeof serve>) {
  return mock.mock.calls.find(([, init]) => init?.method === 'POST');
}

describe('AccessApprovals', () => {
  const originalFetch = global.fetch;
  beforeEach(() => window.sessionStorage.clear());
  afterEach(() => {
    global.fetch = originalFetch;
    jest.restoreAllMocks();
  });

  it('shows who is waiting and who already holds a role', async () => {
    serve(null);
    render(<AccessApprovals />);

    expect(await screen.findByText('asha@example.com', { selector: 'strong' })).toBeVisible();
    expect(screen.getByText(/yk@example.com: founder \(set in the environment\)/)).toBeVisible();
    expect(screen.getAllByRole('button', { name: 'Remove' })).toHaveLength(1);
  });

  it('says so only when the server confirms nobody is waiting', async () => {
    serve(null, []);
    render(<AccessApprovals />);
    expect(screen.getAllByText('Loading…')).toHaveLength(2);
    expect(await screen.findByText('No requests are waiting.')).toBeVisible();
  });

  it('shows a failed load as an error with Retry, never as an empty list', async () => {
    serve(null, [], 500);
    render(<AccessApprovals />);
    expect(await screen.findByText('The requests waiting for a decision could not be loaded.')).toBeVisible();
    expect(screen.getByText('The people who hold a staff role could not be loaded.')).toBeVisible();
    expect(screen.queryByText('No requests are waiting.')).toBeNull();

    serve(null);
    fireEvent.click(screen.getAllByRole('button', { name: 'Retry' })[0]);
    expect(await screen.findByText('asha@example.com', { selector: 'strong' })).toBeVisible();
    expect(screen.queryByText('The requests waiting for a decision could not be loaded.')).toBeNull();
  });

  it('shows a network failure as a load error too', async () => {
    global.fetch = jest.fn(async () => {
      throw new Error('offline');
    }) as unknown as typeof fetch;
    render(<AccessApprovals />);
    expect(await screen.findByText('The requests waiting for a decision could not be loaded.')).toBeVisible();
  });

  it('approves and reloads', async () => {
    const mock = serve(null);
    render(<AccessApprovals />);

    fireEvent.click(await screen.findByRole('button', { name: 'Approve' }));

    expect(await screen.findByText('asha@example.com: approved.')).toBeVisible();
    expect(posted(mock)?.[0]).toBe('/api/platform/access/access-requests/r1/decision');
    expect(JSON.parse(String(posted(mock)?.[1]?.body))).toEqual({ decision: 'APPROVE' });
  });

  it('rejects', async () => {
    serve(null);
    render(<AccessApprovals />);

    fireEvent.click(await screen.findByRole('button', { name: 'Reject' }));

    expect(await screen.findByText('asha@example.com: rejected.')).toBeVisible();
  });

  it('offers a multi-factor sign-in when the approval needs a fresh strong sign-in', async () => {
    serve({ status: 403, body: { code: 'PLATFORM_ACCESS_STEP_UP_REQUIRED', detail: 'Confirm with a second factor.' } });
    render(<AccessApprovals />);

    fireEvent.click(await screen.findByRole('button', { name: 'Approve' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Confirm with multi-factor sign-in' }));

    expect(screen.getByText('Confirm with a second factor.')).toBeVisible();
    expect(signIn).toHaveBeenCalledWith('keycloak', expect.objectContaining({ waooawIntent: 'LOGIN' }), {
      prompt: 'login',
      max_age: '0',
      acr_values: '2',
    });
    expect(window.sessionStorage.getItem('waooaw.step-up.access.decision')).toContain('"requestId":"r1"');
  });

  it('applies the interrupted decision once after the step-up', async () => {
    savePendingStepUp('access.decision', { requestId: 'r1', email: 'asha@example.com', decision: 'APPROVE' });
    const mock = serve(null);
    const { unmount } = render(<AccessApprovals />);

    expect(await screen.findByText('Resuming your action after sign-in…')).toBeVisible();
    expect(await screen.findByText('asha@example.com: approved.')).toBeVisible();
    expect(posted(mock)?.[0]).toBe('/api/platform/access/access-requests/r1/decision');
    expect(JSON.parse(String(posted(mock)?.[1]?.body))).toEqual({ decision: 'APPROVE' });
    unmount();

    const again = serve(null);
    render(<AccessApprovals />);
    await screen.findByText('asha@example.com', { selector: 'strong' });
    expect(posted(again)).toBeUndefined();
  });

  it('shows another refusal without offering the sign-in', async () => {
    serve({ status: 500, body: {} });
    render(<AccessApprovals />);

    fireEvent.click(await screen.findByRole('button', { name: 'Approve' }));

    expect(await screen.findByText('The decision could not be saved.')).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Confirm with multi-factor sign-in' })).toBeNull();
  });

  it('removes a grant only with a reason, asked on the shared edit surface instead of a browser prompt', async () => {
    const mock = serve(null);
    const prompt = jest.spyOn(window, 'prompt');
    render(<AccessApprovals />);

    fireEvent.click(await screen.findByRole('button', { name: 'Remove' }));
    const dialog = screen.getByRole('dialog', { name: /^Remove / });
    const submit = within(dialog).getByRole('button', { name: 'Remove access' });
    expect(submit).toBeDisabled();
    fireEvent.change(within(dialog).getByRole('textbox'), { target: { value: '   ' } });
    expect(submit).toBeDisabled();
    fireEvent.submit(within(dialog).getByRole('textbox').closest('form') as HTMLFormElement);
    expect(posted(mock)).toBeUndefined();

    fireEvent.click(within(dialog).getByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(posted(mock)).toBeUndefined();

    fireEvent.click(screen.getByRole('button', { name: 'Remove' }));
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'left the team' } });
    fireEvent.click(screen.getByRole('button', { name: 'Remove access' }));
    expect(await screen.findByText('asha@example.com: access removed.')).toBeVisible();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(posted(mock)?.[0]).toBe('/api/platform/access/grants/g2/revoke');
    expect(JSON.parse(String(posted(mock)?.[1]?.body))).toEqual({ reason: 'left the team' });
    expect(prompt).not.toHaveBeenCalled();
  });

  it('reports a refused removal, with a fallback', async () => {
    serve({ status: 409, body: { detail: 'Protected.' } });
    render(<AccessApprovals />);

    fireEvent.click(await screen.findByRole('button', { name: 'Remove' }));
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'reason' } });
    fireEvent.click(screen.getByRole('button', { name: 'Remove access' }));
    await waitFor(() => expect(screen.getByText('Protected.')).toBeVisible());

    serve({ status: 500, body: {} });
    fireEvent.click(screen.getByRole('button', { name: 'Remove' }));
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'reason' } });
    fireEvent.click(screen.getByRole('button', { name: 'Remove access' }));
    await waitFor(() => expect(screen.getByText('Not removed.')).toBeVisible());
  });
});
