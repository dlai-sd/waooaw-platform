// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R010
// Constitutional basis: C-023, C-049, C-059

import Link from 'next/link';
import type { PricingVersion } from '@/lib/pricing-admin-client';
import { publishChecklist } from './publish-checklist';

type Props = { version: PricingVersion; authorizedThreadIds: readonly string[]; onSale: boolean | null };

// The steps from a draft to a package customers can hire, each shown done or missing with the screen that does it.
export function PublishChecklist({ version, authorizedThreadIds, onSale }: Props) {
  const steps = publishChecklist(version, new Set(authorizedThreadIds), onSale);
  const next = steps.find((step) => !step.done);
  return (
    <section aria-label="Publish checklist" className="workbench-section">
      <h3>Before customers can hire this</h3>
      <ul className="workbench-plain-list">
        {steps.map((step) => (
          <li key={step.id}>
            <strong>{step.done ? 'Done' : 'Missing'}</strong>: {step.label}. {step.detail}
            {step.done ? null : (
              <>
                {' '}
                <Link className="secondary-link" href={step.href}>
                  {step.linkLabel}
                </Link>
              </>
            )}
          </li>
        ))}
      </ul>
      {next ? null : <p className="workbench-hint">Nothing is missing. Customers can hire this package.</p>}
    </section>
  );
}
