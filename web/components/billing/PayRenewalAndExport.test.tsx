// covers J09-05, CSA-A04-04 (export offered, and a failed export says nothing was changed)
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R005, WC186-R008
// Constitutional basis: C-023, C-049, C-059

import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ExportPanel } from './ExportPanel';
import { PayRenewalButton } from './PayRenewalButton';
import { order } from './billing-test-data';

const refresh = jest.fn();
jest.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }));

const relationshipId = '11111111-1111-4111-8111-111111111111';
const originalFetch = global.fetch;

function reply(body: unknown, status = 200) {
  return { ok: status < 400, status, json: async () => body } as Response;
}

type Options = {
  key: string;
  order_id: string;
  amount: number;
  currency: string;
  handler: (payment: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }) => void;
  modal: { ondismiss: () => void };
};

function fakeCheckout() {
  const state: { options?: Options; failed?: () => void; opened: number } = { opened: 0 };
  window.Razorpay = jest.fn().mockImplementation((options: Options) => {
    state.options = options;
    return {
      on: (_event: string, handler: () => void) => {
        state.failed = handler;
      },
      open: () => {
        state.opened += 1;
      },
    };
  }) as never;
  return state;
}

describe('PayRenewalButton', () => {
  afterEach(() => {
    window.Razorpay = undefined;
    refresh.mockClear();
    jest.useRealTimers();
  });

  it('opens checkout on the open renewal order for exactly its amount, then waits for billing to confirm', async () => {
    const checkout = fakeCheckout();
    render(<PayRenewalButton order={order} planName="Starter" />);

    fireEvent.click(screen.getByRole('button', { name: 'Pay renewal ₹599.00' }));
    await waitFor(() => expect(checkout.opened).toBe(1));
    expect(checkout.options).toMatchObject({
      key: 'rzp_test_pub',
      order_id: 'order_abc123',
      amount: 59900,
      currency: 'INR',
    });

    jest.useFakeTimers();
    act(() =>
      checkout.options?.handler({
        razorpay_order_id: 'order_abc123',
        razorpay_payment_id: 'pay_1',
        razorpay_signature: 'sig',
      })
    );
    expect(screen.getByRole('button', { name: 'Confirming your payment...' })).toBeDisabled();
    expect(screen.getByText(/You do not need to pay again/)).toBeInTheDocument();

    act(() => {
      jest.advanceTimersByTime(4000);
    });
    expect(refresh).toHaveBeenCalledTimes(1);
    act(() => {
      jest.advanceTimersByTime(4000 * 14);
    });
    expect(screen.getByRole('alert')).toHaveTextContent(
      'We are still confirming your payment. You do not need to pay again.'
    );
  });

  it('does not accept a confirmation for another order, and a failed or dismissed payment can be retried', async () => {
    const checkout = fakeCheckout();
    render(<PayRenewalButton order={order} planName="Starter" />);
    fireEvent.click(screen.getByRole('button', { name: /Pay renewal/ }));
    await waitFor(() => expect(checkout.opened).toBe(1));

    act(() =>
      checkout.options?.handler({
        razorpay_order_id: 'order_other',
        razorpay_payment_id: 'pay_1',
        razorpay_signature: 'sig',
      })
    );
    expect(screen.getByRole('alert')).toHaveTextContent('did not match this renewal');
    expect(screen.getByRole('button', { name: /Pay renewal/ })).toBeEnabled();

    fireEvent.click(screen.getByRole('button', { name: /Pay renewal/ }));
    await waitFor(() => expect(checkout.opened).toBe(2));
    act(() => checkout.failed?.());
    expect(screen.getByRole('alert')).toHaveTextContent('you were not charged twice');
    fireEvent.click(screen.getByRole('button', { name: /Pay renewal/ }));
    await waitFor(() => expect(checkout.opened).toBe(3));
    act(() => checkout.options?.modal.ondismiss());
    expect(screen.getByRole('button', { name: /Pay renewal/ })).toBeEnabled();
  });

  it('says so when secure checkout cannot load, and when online payment is not switched on', async () => {
    const append = jest.spyOn(document.head, 'appendChild').mockImplementation((node) => {
      queueMicrotask(() => node.dispatchEvent(new Event('error')));
      return node;
    });
    const { rerender } = render(<PayRenewalButton order={order} planName="Starter" />);
    fireEvent.click(screen.getByRole('button', { name: /Pay renewal/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Secure payment could not be opened. Nothing was charged.'
    );
    append.mockRestore();

    rerender(<PayRenewalButton order={{ ...order, checkoutKey: '' }} planName="Starter" />);
    expect(screen.getByRole('status')).toHaveTextContent('Online payment is not switched on yet');
  });
});

describe('ExportPanel', () => {
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('shows nothing for a Hire that is not ending', () => {
    const { container } = render(
      <ExportPanel
        availableUntil={null}
        exportWindowDays={90}
        relationshipId={relationshipId}
        windowState="NOT_APPLICABLE"
      />
    );
    expect(container).toBeEmptyDOMElement();
  });

  it('prepares the export inside the window and offers its download', async () => {
    global.fetch = jest.fn().mockResolvedValue(
      reply({
        status: 'COMPLETED',
        downloadUrl: 'https://api.example.test/export/1',
        exportAvailableUntil: '2027-05-01T00:00:00Z',
      })
    );
    render(
      <ExportPanel
        availableUntil="2027-05-01T00:00:00Z"
        exportWindowDays={90}
        relationshipId={relationshipId}
        windowState="OPEN"
      />
    );
    expect(screen.getByText(/for 90 days after it ends, until 1 May 2027/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Export my evidence' }));

    expect(await screen.findByRole('link', { name: 'Download your evidence export' })).toHaveAttribute(
      'href',
      'https://api.example.test/export/1'
    );
    const [url, init] = jest.mocked(global.fetch).mock.calls[0];
    expect(url).toBe(`/api/billing/relationships/${relationshipId}/evidence-export`);
    expect((init as RequestInit).headers).toMatchObject({
      'Idempotency-Key': expect.stringMatching(/^[0-9a-f-]{36}$/),
    });
  });

  it('refuses once the 90 days are over, whether the page knew it or the owner says so now', async () => {
    const { unmount } = render(
      <ExportPanel
        availableUntil="2027-05-01T00:00:00Z"
        exportWindowDays={90}
        relationshipId={relationshipId}
        windowState="CLOSED"
      />
    );
    expect(screen.getByRole('status')).toHaveTextContent(
      'The 90 days to export the evidence of this Hire ended on 1 May 2027'
    );
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
    unmount();

    global.fetch = jest.fn().mockResolvedValue(reply({ code: 'EXPORT_WINDOW_CLOSED' }, 410));
    render(
      <ExportPanel
        availableUntil="2027-05-01T00:00:00Z"
        exportWindowDays={90}
        relationshipId={relationshipId}
        windowState="OPEN"
      />
    );
    fireEvent.click(screen.getByRole('button', { name: 'Export my evidence' }));
    expect(await screen.findByRole('status')).toHaveTextContent('can no longer be exported');
  });

  it('says nothing was changed when the export cannot be prepared', async () => {
    global.fetch = jest.fn().mockResolvedValue(reply({ title: 'x' }, 503));
    render(
      <ExportPanel
        availableUntil="2027-05-01T00:00:00Z"
        exportWindowDays={90}
        relationshipId={relationshipId}
        windowState="OPEN"
      />
    );
    fireEvent.click(screen.getByRole('button', { name: 'Export my evidence' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The export could not be prepared. Nothing was changed.'
    );
  });
});
