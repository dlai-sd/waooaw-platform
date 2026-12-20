// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches screen, package G)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-01, F-08, F-09
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { FounderSwitches } from '@/components/founder/FounderSwitches';
import { FounderPage } from '@/components/founder/page-template';

export const dynamic = 'force-dynamic';

const switchKey = /^[A-Za-z0-9_.-]{1,80}$/;

type Props = { searchParams?: Promise<{ switch?: string | string[] }> };

// ?switch=<key> opens the page with that switch chosen, so another page can link straight to the switch it names.
export default async function FounderSwitchesPage({ searchParams }: Props) {
  const query = (await searchParams) ?? {};
  const requested = Array.isArray(query.switch) ? query.switch[0] : query.switch;
  return (
    <FounderPage
      intro="See every feature switch, what it needs before it can be turned on, and turn it on or off here. Only you, the Founder, can change them, every change needs a multi-factor sign-in, and every change is recorded."
      title="Feature switches"
    >
      <FounderSwitches initialSelected={requested && switchKey.test(requested) ? requested : undefined} />
    </FounderPage>
  );
}
