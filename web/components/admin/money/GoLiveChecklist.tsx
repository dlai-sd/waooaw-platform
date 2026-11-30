// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R015
// Constitutional basis: C-007, C-023, C-049, C-059, C-088

import { checklistStateText, type ChecklistItem } from '@/lib/api/founder';

type Props = { items: ChecklistItem[]; cleanDays: number; demoRuns: number };

// What stands between this environment and real money. A fact the platform can prove shows Done or Missing; a decision
// is shown as yours to confirm and is never ticked for you.
export function GoLiveChecklist({ items, cleanDays, demoRuns }: Props) {
  return (
    <section aria-label="Go-live checklist" className="workbench-section">
      <h2>Going live</h2>
      <p className="workbench-hint">
        Real money is turned on by the Founder's written decision, after these. The numbers ({cleanDays} clean days,{' '}
        {demoRuns} Demo Hire runs) are yours to change.
      </p>
      <ul className="workbench-plain-list">
        {items.map((item) => (
          <li key={item.id}>
            <strong>{checklistStateText[item.state]}</strong>: {item.label}. {item.detail}
          </li>
        ))}
      </ul>
    </section>
  );
}
