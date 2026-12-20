// Implements: work-contracts/WC-221-ai-native-trial-recovery.md S-04
// Constitutional basis: C-023, C-049 (Honest Limitation), C-059, C-063

import Link from 'next/link';
import { FounderCard, FounderPage } from '@/components/founder/page-template';
import { type FounderOverview, founderAlertLines } from '@/lib/founder-overview';

type Props = { overview: Partial<FounderOverview>; founder: boolean };

// The Founder's and staff's own alerts, in plain words, each with where to act. It never shows the customer's text
// about trying or hiring an agent.
export function FounderAlertsView({ overview, founder }: Props) {
  const lines = founderAlertLines(overview);
  const sources = [overview.staffRequests, overview.operations, overview.moneyAlerts, overview.pricingWaiting];
  const known = sources.filter((source) => source !== undefined);
  const unreadable = known.some((source) => source === null);
  return (
    <FounderPage
      intro={
        founder
          ? 'What needs you now: decisions that wait for you and things the platform is stuck on.'
          : 'What the platform is stuck on now.'
      }
      title="Alerts"
    >
      <FounderCard title={lines.length > 0 ? 'Needs you now' : 'Nothing needs you now'}>
        {lines.length > 0 ? (
          <ul className="founder-alert-list">
            {lines.map((line) => (
              <li key={line.id}>
                <span>{line.text}</span>
                <Link className="secondary-link" href={line.href}>
                  {line.linkLabel}
                </Link>
              </li>
            ))}
          </ul>
        ) : unreadable ? (
          <p className="workbench-hint">
            Some alerts could not be read just now, so nothing is claimed either way. Try again shortly.
          </p>
        ) : (
          <p className="workbench-hint">No decision is waiting and no message is stuck.</p>
        )}
        <p className="workbench-hint">
          {founder ? (
            <>
              <Link className="secondary-link" href="/founder">
                Founder home
              </Link>{' '}
            </>
          ) : null}
          <Link className="secondary-link" href="/admin/operations">
            Operations
          </Link>
        </p>
      </FounderCard>
    </FounderPage>
  );
}
