// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-05
// Constitutional basis: C-023, C-049 (Honest Limitation), C-059, C-063

import { FounderPage, FounderStat, FounderStatGrid } from '@/components/founder/page-template';
import { type FounderOverview, overviewCards } from '@/lib/founder-overview';

// Founder home: what needs a decision, with a number, one plain sentence and a link for each. It reads only figures the
// other Founder pages already read; one that could not be read says so.
export function FounderOverviewPage({ overview }: { overview: FounderOverview }) {
  return (
    <FounderPage
      intro="Each card shows a number, one line about it and where to act. Nothing here is typed by hand."
      title="Founder home"
    >
      <FounderStatGrid label="What needs you">
        {overviewCards(overview).map((card) => (
          <FounderStat
            count={card.count}
            href={card.href}
            key={card.id}
            linkLabel={card.linkLabel}
            sentence={card.sentence}
            title={card.title}
            tone={card.tone}
          />
        ))}
      </FounderStatGrid>
    </FounderPage>
  );
}
