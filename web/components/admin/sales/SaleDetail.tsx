// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011
// Constitutional basis: C-023, C-049, C-059, C-063

import {
  agentStateText,
  customerLine,
  formatPaise,
  formatWhen,
  paymentStateText,
  renewalStateText,
  type HireDetail,
} from '@/lib/api/founder';

type Props = { detail: HireDetail };

const eventText: Record<string, string> = {
  PERIOD_STARTED: 'A paid period started',
  PAYMENT: 'Payment',
  RENEWAL: 'Renewal',
  ADJUSTMENT: 'Refund or credit',
  COMMAND: 'Customer or Founder command',
  DOCUMENT: 'Tax document',
};

// One hire opened: what it is, the invoices issued for it, and everything that happened to it, newest first.
export function SaleDetail({ detail }: Props) {
  const { hire, invoices, events } = detail;
  return (
    <div className="workbench-stack">
      <section aria-label="Hire" className="workbench-section">
        <h2>{customerLine(hire.customer)}</h2>
        <dl className="portal-facts">
          <dt>Plan</dt>
          <dd>{hire.plan.displayName ?? hire.plan.packageCode ?? 'Plan not recorded'}</dd>
          <dt>Price locked at</dt>
          <dd>{formatPaise(hire.plan.pricePaise)} a period, including GST</dd>
          <dt>Paid this period</dt>
          <dd>{formatPaise(hire.feePaidPaise)}</dd>
          <dt>Hired</dt>
          <dd>{formatWhen(hire.hiredAt)}</dd>
          <dt>Payment</dt>
          <dd>{paymentStateText[hire.paymentState]}</dd>
          <dt>Renewal</dt>
          <dd>
            {renewalStateText[hire.renewalState]}, paid to {formatWhen(hire.periodEnd)}
            {hire.graceUntil ? `, grace until ${formatWhen(hire.graceUntil)}` : ''}
          </dd>
          <dt>Agent</dt>
          <dd>{agentStateText[hire.agentState]}</dd>
        </dl>
      </section>
      <section aria-label="Invoices" className="workbench-section">
        <h2>Invoices and credit notes</h2>
        {invoices.length === 0 ? (
          <p className="workbench-hint">No tax document was issued for this hire.</p>
        ) : (
          <table aria-label="Invoices">
            <thead>
              <tr>
                <th scope="col">Number</th>
                <th scope="col">Kind</th>
                <th scope="col">Issued</th>
                <th scope="col">Billed to</th>
                <th scope="col">Total</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((invoice) => (
                <tr key={invoice.documentId}>
                  <th scope="row">{invoice.documentNumber}</th>
                  <td>{invoice.documentKind === 'CREDIT_NOTE' ? 'Credit note' : 'Tax invoice'}</td>
                  <td>{formatWhen(invoice.issuedAt)}</td>
                  <td>{invoice.billToName ?? 'Not recorded'}</td>
                  <td>{formatPaise(invoice.totalPaise)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      <section aria-label="Events" className="workbench-section">
        <h2>What happened</h2>
        {events.length === 0 ? (
          <p className="workbench-hint">Nothing is recorded yet.</p>
        ) : (
          <ul className="workbench-plain-list">
            {events.map((event, index) => (
              <li key={`${event.kind}-${event.at}-${index}`}>
                <strong>{formatWhen(event.at)}</strong>: {eventText[event.kind] ?? event.kind}
                {event.detail ? `, ${event.detail}` : ''}
                {event.amountPaise !== null ? `, ${formatPaise(event.amountPaise)}` : ''}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
