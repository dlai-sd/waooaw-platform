// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011
// Constitutional basis: C-023, C-049, C-059, C-063

import Link from 'next/link';
import {
  agentStateText,
  customerLine,
  formatPaise,
  formatWhen,
  paymentStateText,
  renewalStateText,
  type FounderHire,
} from '@/lib/api/founder';

type Props = { hires: FounderHire[] };

// Every hire as one row: who, what plan at what price, and where the payment, the renewal and the agent stand.
export function SalesTable({ hires }: Props) {
  if (hires.length === 0) {
    return <p className="workbench-hint">No hire yet. A row appears here as soon as a customer pays for an agent.</p>;
  }
  return (
    <table aria-label="Hires">
      <thead>
        <tr>
          <th scope="col">Customer</th>
          <th scope="col">Plan</th>
          <th scope="col">Price</th>
          <th scope="col">Payment</th>
          <th scope="col">Renewal</th>
          <th scope="col">Agent</th>
          <th scope="col">Open</th>
        </tr>
      </thead>
      <tbody>
        {hires.map((hire) => (
          <tr key={hire.relationshipId}>
            <th scope="row">{customerLine(hire.customer)}</th>
            <td>{hire.plan.displayName ?? hire.plan.packageCode ?? 'Plan not recorded'}</td>
            <td>
              {formatPaise(hire.feePaidPaise)}
              {hire.plan.pricePaise !== null && hire.plan.pricePaise !== hire.feePaidPaise ? (
                <small> (list {formatPaise(hire.plan.pricePaise)})</small>
              ) : null}
            </td>
            <td>{paymentStateText[hire.paymentState]}</td>
            <td>
              {renewalStateText[hire.renewalState]}
              {hire.renewalState === 'IN_GRACE' && hire.graceUntil ? (
                <small> until {formatWhen(hire.graceUntil)}</small>
              ) : null}
              {hire.renewalState !== 'ENDED' && hire.periodEnd ? (
                <small> (paid to {formatWhen(hire.periodEnd)})</small>
              ) : null}
            </td>
            <td>{agentStateText[hire.agentState]}</td>
            <td>
              <Link
                aria-label={`Open the hire of ${customerLine(hire.customer)}`}
                className="secondary-link"
                href={`/admin/sales/${hire.relationshipId}`}
              >
                Open
              </Link>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
