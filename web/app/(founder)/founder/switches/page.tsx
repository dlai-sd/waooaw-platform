// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { FounderSwitches } from '@/components/founder/FounderSwitches';

export const dynamic = 'force-dynamic';

export default function FounderSwitchesPage() {
  return (
    <section aria-labelledby="founder-switches-title" className="portal-page providers-admin staff-access-page">
      <header className="portal-heading">
        <p className="eyebrow">Founder</p>
        <h1 id="founder-switches-title">Feature switches</h1>
        <p>
          See every feature switch, what it needs before it can be turned on, and turn it on or off here. Only you, the
          Founder, can change them, every change needs a multi-factor sign-in, and every change is recorded.
        </p>
      </header>
      <FounderSwitches />
    </section>
  );
}
