// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R008, WC186-R014
// Constitutional basis: C-023, C-038, C-049, C-059, C-090

import { lockedPriceLines, longDate, renewalAlert, rupees, statusLine } from '@/lib/api/billing-format';
import type { BillingHire, HireBilling } from '@/lib/api/billing-types';
import { ExportPanel } from './ExportPanel';
import { LifecycleActions } from './LifecycleActions';
import { PayRenewalButton } from './PayRenewalButton';
import styles from './billing.module.css';

function notStarted(hire: BillingHire): string {
  return `Billing starts when your Hire of ${hire.agentName} is complete. It is still being set up, so there is nothing to pay or renew yet.`;
}

function allowanceText(hire: BillingHire): string | null {
  if (!hire.allowance) return null;
  return [hire.allowance.used, hire.allowance.left].filter(Boolean).join('. ') || null;
}

function Facts({ hire, billing }: { hire: BillingHire; billing: HireBilling }) {
  const plan = billing.plan;
  const allowance = allowanceText(hire);
  return (
    <dl className={styles.facts}>
      <div>
        <dt>Plan</dt>
        <dd>{plan ? plan.displayName : 'Not available'}</dd>
      </div>
      <div>
        <dt>Price</dt>
        <dd>
          {plan ? (
            <>
              <bdi>{rupees(plan.priceInclGstPaise)}</bdi> a month, GST included
            </>
          ) : (
            'Not available'
          )}
        </dd>
      </div>
      <div>
        <dt>This period</dt>
        <dd>
          {billing.periodStart ? (
            <bdi>{`${longDate(billing.periodStart)} to ${longDate(billing.periodEnd)}`}</bdi>
          ) : (
            'Not started'
          )}
        </dd>
      </div>
      <div>
        <dt>Next renewal</dt>
        <dd>{billing.nextRenewalAt ? <bdi>{longDate(billing.nextRenewalAt)}</bdi> : 'None: this Hire is ending'}</dd>
      </div>
      <div>
        <dt>Paid this period</dt>
        <dd>
          <bdi>{rupees(billing.feePaidPaise ?? 0)}</bdi>
        </dd>
      </div>
      {billing.creditAvailablePaise ? (
        <div>
          <dt>Credit for your next invoice</dt>
          <dd>
            <bdi>{rupees(billing.creditAvailablePaise)}</bdi>
          </dd>
        </div>
      ) : null}
      {allowance ? (
        <div>
          <dt>Allowance used</dt>
          <dd>{allowance}</dd>
        </div>
      ) : null}
    </dl>
  );
}

/** One hired agent's plan, price, status, renewal, allowance and the things a customer may do about them. */
export function HireBillingCard({ hire }: { hire: BillingHire }) {
  const billing = hire.billing;
  const id = `hire-${hire.relationshipId}`;
  const alert = billing ? renewalAlert(billing, hire.canManage) : null;
  const order = billing?.renewal && 'order' in billing.renewal ? billing.renewal.order : null;
  const scheduled = billing?.scheduledChange;
  const notStartedYet = billing?.state === 'NOT_STARTED';
  return (
    <article aria-labelledby={`${id}-title`} className={styles.card}>
      <header className={styles.cardHeader}>
        <h2 id={`${id}-title`}>{hire.agentName}</h2>
        <span className={styles.status}>{billing ? statusLine(billing) : 'Billing unavailable'}</span>
      </header>
      {!hire.billingAvailable || !billing ? (
        <output>
          Billing did not answer just now, so the plan and renewal are not shown. Nothing was changed. Please refresh in
          a moment.
        </output>
      ) : notStartedYet ? (
        <p>{notStarted(hire)}</p>
      ) : (
        <>
          <Facts hire={hire} billing={billing} />
          {alert ? (
            <section aria-label="Renewal" className={styles.alert} data-tone={alert.tone} role="alert">
              <h3>{alert.title}</h3>
              {alert.body ? <p>{alert.body}</p> : null}
              {alert.payable && order && billing.plan ? (
                <div className={styles.actions}>
                  <PayRenewalButton order={order} planName={billing.plan.displayName} />
                </div>
              ) : null}
            </section>
          ) : null}
          {scheduled ? (
            <p>
              On {longDate(scheduled.effectiveAt)} your plan changes to {scheduled.displayName} at{' '}
              {rupees(scheduled.priceInclGstPaise)} a month, GST included.
            </p>
          ) : null}
          <ul className={styles.notes}>
            {lockedPriceLines(billing).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          {billing.state === 'PAUSED' && billing.pauseEndsAt ? (
            <p>Your agent is paused until {longDate(billing.pauseEndsAt)}, then comes back by itself.</p>
          ) : null}
          {billing.termination ? (
            <p>
              This Hire ends on {longDate(billing.termination.endsAt)}. Until then your agent keeps working; nothing
              renews and nothing is refunded for the days left.
            </p>
          ) : null}
          {billing.exportWindow ? (
            <ExportPanel
              availableUntil={billing.exportWindow.availableUntil}
              exportWindowDays={billing.rules.exportWindowDays}
              relationshipId={hire.relationshipId}
              windowState={billing.exportWindow.state}
            />
          ) : null}
          {hire.canManage && billing.state !== 'TERMINATED' && billing.state !== 'SUSPENDED' ? (
            <LifecycleActions
              agentName={hire.agentName}
              ending={billing.state === 'TERMINATING'}
              paused={billing.state === 'PAUSED'}
              pauseEndsAt={billing.pauseEndsAt}
              plan={billing.plan}
              relationshipId={hire.relationshipId}
            />
          ) : null}
          {hire.canManage ? null : (
            <p className={styles.muted}>Only the account owner can pay, change, pause or end this plan.</p>
          )}
        </>
      )}
    </article>
  );
}
