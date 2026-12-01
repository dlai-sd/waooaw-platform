// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R013
// Constitutional basis: C-023, C-049, C-059, C-063

import Link from 'next/link';
import { alertKindText, alertTarget, formatWhen, type FounderAlert } from '@/lib/api/founder';

type Props = { alerts: FounderAlert[] | null };

// One line per money event, raised once by the Business Platform, each with the screen where the Founder acts on it.
export function FounderAlerts({ alerts }: Props) {
  if (alerts === null) {
    return (
      <output className="workbench-hint">
        Money alerts could not be read just now. Nothing is lost: they appear here on the next visit.
      </output>
    );
  }
  const open = alerts.filter((alert) => !alert.acknowledged && alert.kind !== 'PRICING_AWAITING_AUTHORIZATION');
  return (
    <section aria-label="Money alerts" className="workbench-section">
      <h2>Money alerts</h2>
      {open.length === 0 ? (
        <p className="workbench-hint">
          Nothing needs you: no failed payment, no renewal in grace, no refund request and no open discrepancy.
        </p>
      ) : (
        <ul className="portal-list">
          {open.map((alert) => (
            <li className="portal-list-item operations-alert" key={alert.code}>
              <div>
                <p>
                  <strong>{alertKindText[alert.kind]}</strong>
                  {alert.newlyRaised ? <span className="status-label"> New</span> : null}
                </p>
                <p>{alert.summary}</p>
                <small className="operations-quiet">
                  {formatWhen(alert.occurredAt)}. Raised once, {formatWhen(alert.raisedAt)}.
                </small>
              </div>
              <Link className="primary-command" href={alertTarget(alert)}>
                Open
              </Link>
            </li>
          ))}
        </ul>
      )}
      <p className="workbench-hint">Acknowledge an alert from Operations, Urgent alerts. It is never raised twice.</p>
    </section>
  );
}
