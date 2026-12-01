// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R010
// Constitutional basis: C-023, C-059, C-063, C-088

import Link from 'next/link';
import { formatWhen, pricingWaitingTarget, type FounderAlert } from '@/lib/api/founder';

type Props = { alerts: FounderAlert[] | null; now?: Date };

export type WaitingItem = { code: string; kind: string; summary: string; href: string; since: string | null };

const kindOfPath: Array<[string, string]> = [
  ['/admin/pricing/rates', 'Rate'],
  ['/admin/pricing/packages/', 'Package'],
  ['/admin/pricing/coupons', 'Coupon'],
];

// Submitted pricing versions waiting for the Founder, the longest wait first; a link that is not a pricing page is dropped.
export function waitingItems(alerts: FounderAlert[]): WaitingItem[] {
  const items: WaitingItem[] = [];
  for (const alert of alerts) {
    if (alert.kind !== 'PRICING_AWAITING_AUTHORIZATION') continue;
    const href = pricingWaitingTarget(alert.actionPath);
    if (!href) continue;
    const kind = kindOfPath.find(([prefix]) => href.startsWith(prefix))?.[1] ?? 'Pricing';
    items.push({ code: alert.code, kind, summary: alert.summary, href, since: alert.occurredAt });
  }
  const at = (item: WaitingItem) => (item.since ? new Date(item.since).getTime() : Number.POSITIVE_INFINITY);
  return items.sort((a, b) => at(a) - at(b));
}

export function waitingAge(since: string | null, now: Date): string {
  const started = since ? new Date(since).getTime() : Number.NaN;
  if (Number.isNaN(started)) return 'Waiting time not recorded';
  const minutes = Math.max(0, Math.floor((now.getTime() - started) / 60_000));
  if (minutes < 1) return 'Waiting less than a minute';
  const unit = (count: number, name: string) => `Waiting ${count} ${name}${count === 1 ? '' : 's'}`;
  if (minutes < 60) return unit(minutes, 'minute');
  if (minutes < 60 * 24) return unit(Math.floor(minutes / 60), 'hour');
  return unit(Math.floor(minutes / (60 * 24)), 'day');
}

// The Founder's inbox on the Pricing overview: each link opens that version with the Authorize dialog already open.
export function WaitingForYou({ alerts, now = new Date() }: Props) {
  if (alerts === null) {
    return (
      <output className="workbench-hint">
        What is waiting for you could not be read just now. Nothing is lost: it appears here on the next visit.
      </output>
    );
  }
  const items = waitingItems(alerts);
  return (
    <section aria-label="Waiting for you" className="workbench-section">
      <h2>Waiting for you{items.length > 0 ? ` (${items.length})` : ''}</h2>
      {items.length === 0 ? (
        <p className="workbench-hint">Nothing is waiting for your authorization.</p>
      ) : (
        <ul className="portal-list">
          {items.map((item) => (
            <li className="portal-list-item operations-alert" key={item.code}>
              <div>
                <p>
                  <strong>{item.kind}</strong>
                </p>
                <p>{item.summary}</p>
                <small className="operations-quiet">
                  {waitingAge(item.since, now)}. Submitted {formatWhen(item.since)}.
                </small>
              </div>
              <Link className="primary-command" href={item.href}>
                Review and authorize
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
