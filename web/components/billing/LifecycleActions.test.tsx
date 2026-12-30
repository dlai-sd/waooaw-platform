// covers J09-04, J09-08, CSA-A03-02, CSA-A03-04, CSA-A03-05, P06-03
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R006
// Constitutional basis: C-023, C-038, C-049, C-059, C-090

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { LifecycleActions } from './LifecycleActions';
import { rules, starter } from './billing-test-data';

const refresh = jest.fn();
jest.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }));

const relationshipId = '11111111-1111-4111-8111-111111111111';
const originalFetch = global.fetch;

function reply(body: unknown, status = 200) {
  return { ok: status < 400, status, json: async () => body } as Response;
}

function json(body: unknown, status = 200) {
  return Promise.resolve(reply(body, status));
}

const terminateConsequence = {
  commandKind: 'TERMINATE_RELATIONSHIP',
  status: 'PENDING',
  effectiveAt: '2027-01-31T00:00:00Z',
  refundFeePaise: 0,
  exportAvailableUntil: '2027-05-01T00:00:00Z',
  rules,
};

function renderActions(overrides: Partial<React.ComponentProps<typeof LifecycleActions>> = {}) {
  return render(
    <LifecycleActions
      agentName="Marketing agent"
      ending={false}
      paused={false}
      plan={starter}
      relationshipId={relationshipId}
      {...overrides}
    />
  );
}

describe('LifecycleActions', () => {
  afterEach(() => {
    global.fetch = originalFetch;
    refresh.mockClear();
  });

  it('shows the consequence first, and only after it is read can the customer confirm an end of the Hire', async () => {
    global.fetch = jest.fn().mockImplementationOnce(() => json(terminateConsequence));
    renderActions();

    fireEvent.click(screen.getByRole('button', { name: 'End this Hire' }));

    expect(await screen.findByText('No refund is made for the days left in this period.')).toBeInTheDocument();
    expect(screen.getByText(/Your agent keeps working until 31 January 2027/)).toBeInTheDocument();
    expect(screen.getByText(/export your evidence for 90 days/)).toBeInTheDocument();
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe(`/api/billing/relationships/${relationshipId}/consequence`);
    expect(JSON.parse(String((init as RequestInit).body))).toEqual({ kind: 'TERMINATE', targetPackageCode: null });
    expect(jest.mocked(global.fetch)).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Confirm: End this Hire' })).toBeDisabled();
  });

  it('sends one change under one request key however many times the confirm button is clicked, and records it', async () => {
    let release: (value: Response) => void = () => undefined;
    global.fetch = jest
      .fn()
      .mockImplementationOnce(() => json(terminateConsequence))
      .mockImplementationOnce(
        () =>
          new Promise<Response>((resolve) => {
            release = resolve;
          })
      );
    renderActions();
    fireEvent.click(screen.getByRole('button', { name: 'End this Hire' }));
    await screen.findByText('What will happen');
    fireEvent.click(screen.getByLabelText('I have read what will happen.'));

    const confirm = screen.getByRole('button', { name: 'Confirm: End this Hire' });
    fireEvent.click(confirm);
    fireEvent.click(confirm);
    fireEvent.click(confirm);
    await waitFor(() => expect(jest.mocked(global.fetch)).toHaveBeenCalledTimes(2));
    release(
      reply(
        {
          commandId: '55555555-5555-4555-8555-555555555555',
          commandKind: 'TERMINATE_RELATIONSHIP',
          status: 'PENDING',
          replayed: false,
          effectiveAt: '2027-01-31T00:00:00Z',
          creditFeePaise: null,
          refundFeePaise: 0,
          proratedFeeDifferencePaise: null,
          exportAvailableUntil: '2027-05-01T00:00:00Z',
        },
        202
      )
    );

    expect(await screen.findByText('Done. End this Hire is recorded.')).toBeInTheDocument();
    expect(screen.getByText('It takes effect on 31 January 2027.')).toBeInTheDocument();
    expect(screen.getByText('Reference 55555555-5555-4555-8555-555555555555')).toBeInTheDocument();
    const [, init] = jest.mocked(global.fetch).mock.calls[1];
    expect((init as RequestInit).headers).toMatchObject({
      'Idempotency-Key': expect.stringMatching(/^[0-9a-f-]{36}$/),
    });
    expect(JSON.parse(String((init as RequestInit).body))).toEqual({
      kind: 'TERMINATE',
      targetPackageCode: null,
      acknowledged: true,
    });
    expect(refresh).toHaveBeenCalled();
  });

  it('lets the customer walk away without changing anything', async () => {
    global.fetch = jest.fn().mockImplementationOnce(() => json(terminateConsequence));
    renderActions();
    fireEvent.click(screen.getByRole('button', { name: 'End this Hire' }));
    await screen.findByText('What will happen');

    fireEvent.click(screen.getByRole('button', { name: 'Do not change anything' }));

    expect(screen.getByRole('button', { name: 'End this Hire' })).toBeInTheDocument();
    expect(jest.mocked(global.fetch)).toHaveBeenCalledTimes(1);
  });

  it('shows the pause credit and the upgrade pro rata charge before confirming, and a downgrade for the next period', async () => {
    const growth = {
      packageCode: 'GROWTH_LIVE',
      displayName: 'Growth',
      priceInclGstPaise: 119900,
      billingPeriodDays: 30,
    };
    const lite = { packageCode: 'LITE_LIVE', displayName: 'Lite', priceInclGstPaise: 29900, billingPeriodDays: 30 };
    global.fetch = jest
      .fn()
      .mockImplementationOnce(() =>
        json({
          commandKind: 'PAUSE_RELATIONSHIP',
          status: 'COMPLETED',
          creditFeePaise: 39933,
          pauseEndsAt: '2027-01-31T00:00:00Z',
          rules,
        })
      )
      .mockImplementationOnce(() => json({ plans: [starter, growth, lite] }))
      .mockImplementationOnce(() =>
        json({
          commandKind: 'UPGRADE_PACKAGE',
          status: 'COMPLETED',
          proratedFeeDifferencePaise: 40000,
          currentPlan: starter,
          targetPlan: growth,
          rules,
        })
      )
      .mockImplementationOnce(() => json({ plans: [starter, growth, lite] }))
      .mockImplementationOnce(() =>
        json({
          commandKind: 'DOWNGRADE_PACKAGE',
          status: 'PENDING',
          effectiveAt: '2027-01-31T00:00:00Z',
          currentPlan: starter,
          targetPlan: lite,
          rules,
        })
      );
    renderActions();

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    expect(await screen.findByText(/credited to your next invoice: ₹399.33/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Do not change anything' }));

    fireEvent.click(screen.getByRole('button', { name: 'Change plan' }));
    expect(await screen.findByRole('button', { name: /Growth: ₹1,199.00 a month/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Starter:/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Growth:/ }));
    expect(
      await screen.findByText('You pay ₹400.00 now, GST included, for the days left in this period.')
    ).toBeInTheDocument();
    expect(JSON.parse(String(jest.mocked(global.fetch).mock.calls[2][1]?.body))).toEqual({
      kind: 'UPGRADE',
      targetPackageCode: 'GROWTH_LIVE',
    });
    fireEvent.click(screen.getByRole('button', { name: 'Do not change anything' }));

    fireEvent.click(screen.getByRole('button', { name: 'Change plan' }));
    fireEvent.click(await screen.findByRole('button', { name: /Lite:/ }));
    expect(await screen.findByText(/Your plan changes to Lite on 31 January 2027/)).toBeInTheDocument();
    expect(JSON.parse(String(jest.mocked(global.fetch).mock.calls[4][1]?.body))).toEqual({
      kind: 'DOWNGRADE',
      targetPackageCode: 'LITE_LIVE',
    });
  });

  it('tells a paused Hire when it comes back instead of offering a Resume that cannot act early, and offers nothing to one that is ending', () => {
    global.fetch = jest.fn();
    const { rerender } = renderActions({ paused: true, pauseEndsAt: '2027-01-20T00:00:00Z' });
    expect(screen.getByText('Comes back on 20 January 2027')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Resume' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Pause' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'End this Hire' })).toBeInTheDocument();
    expect(global.fetch).not.toHaveBeenCalled();
    rerender(
      <LifecycleActions
        agentName="Marketing agent"
        ending
        paused={false}
        plan={starter}
        relationshipId={relationshipId}
      />
    );
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
    expect(screen.queryByText(/Comes back on/)).not.toBeInTheDocument();
  });

  it('offers Pause and Change plan, and no Comes back text, to an active Hire', () => {
    renderActions();
    expect(screen.getByRole('button', { name: 'Pause' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Change plan' })).toBeInTheDocument();
    expect(screen.queryByText(/Comes back on/)).not.toBeInTheDocument();
  });

  it('says nothing was changed when billing does not answer, and offers no confirmation for a refused change', async () => {
    global.fetch = jest
      .fn()
      .mockRejectedValueOnce(new Error('offline'))
      .mockImplementationOnce(() =>
        json({
          commandKind: 'PAUSE_RELATIONSHIP',
          status: 'REJECTED',
          blockedReasonText: 'Your plan is not running right now, so this change is not available.',
          rules,
        })
      );
    renderActions();

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Billing did not answer. Nothing was changed.');

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    expect(
      await screen.findByText('Your plan is not running right now, so this change is not available.')
    ).toBeInTheDocument();
    expect(screen.queryByLabelText('I have read what will happen.')).not.toBeInTheDocument();
  });

  it('asks the customer to look again when billing changed under them, and keeps a refusal from the owner', async () => {
    global.fetch = jest
      .fn()
      .mockImplementationOnce(() =>
        json({ ...terminateConsequence, commandKind: 'PAUSE_RELATIONSHIP', status: 'COMPLETED', creditFeePaise: 100 })
      )
      .mockImplementationOnce(() =>
        json(
          {
            code: 'BILLING_CHANGED',
            detail: 'Your billing changed while you were looking at this. Please look again before confirming.',
          },
          409
        )
      )
      .mockImplementationOnce(() =>
        json({ commandKind: 'PAUSE_RELATIONSHIP', status: 'COMPLETED', creditFeePaise: 120, rules })
      );
    renderActions();
    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    await screen.findByText('What will happen');
    fireEvent.click(screen.getByLabelText('I have read what will happen.'));
    fireEvent.click(screen.getByRole('button', { name: 'Confirm: Pause my agent' }));

    await waitFor(() => expect(jest.mocked(global.fetch)).toHaveBeenCalledTimes(3));
    expect(await screen.findByText(/credited to your next invoice: ₹1.20/)).toBeInTheDocument();
    expect(screen.getByLabelText('I have read what will happen.')).not.toBeChecked();
  });

  it('shows why a confirmed change was not made when the owner blocks it', async () => {
    global.fetch = jest
      .fn()
      .mockImplementationOnce(() => json(terminateConsequence))
      .mockImplementationOnce(() =>
        json(
          {
            commandId: null,
            commandKind: 'TERMINATE_RELATIONSHIP',
            status: 'BLOCKED',
            replayed: false,
            effectiveAt: null,
            creditFeePaise: null,
            refundFeePaise: null,
            proratedFeeDifferencePaise: null,
            exportAvailableUntil: null,
            blockedReason: 'Plan changes are paused while billing rules are being set up.',
          },
          202
        )
      );
    renderActions();
    fireEvent.click(screen.getByRole('button', { name: 'End this Hire' }));
    await screen.findByText('What will happen');
    fireEvent.click(screen.getByLabelText('I have read what will happen.'));
    fireEvent.click(screen.getByRole('button', { name: 'Confirm: End this Hire' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Plan changes are paused while billing rules are being set up.'
    );
    expect(refresh).not.toHaveBeenCalled();
  });

  it('says there is no other plan, or that plans could not load, instead of an empty list', async () => {
    global.fetch = jest
      .fn()
      .mockImplementationOnce(() => json({ plans: [starter] }))
      .mockImplementationOnce(() => json({ title: 'x' }, 503));
    renderActions();
    fireEvent.click(screen.getByRole('button', { name: 'Change plan' }));
    expect(
      await screen.findByText('There is no other plan on offer for Marketing agent right now.')
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    fireEvent.click(screen.getByRole('button', { name: 'Change plan' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('The available plans could not be loaded');
  });
});
