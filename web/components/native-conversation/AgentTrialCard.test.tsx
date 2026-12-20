// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R063, WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { render, screen, within } from '@testing-library/react';
import { nativeCopy } from '@/lib/native-conversation/copy';
import type { CardPackage } from '@/lib/native-conversation/packages';
import { AgentTrialCard, type CardStage } from './AgentTrialCard';

const copy = nativeCopy('en');
const fourStages: CardStage[] = [
  { name: 'First stage', detail: 'First detail' },
  { name: 'Second stage', detail: 'Second detail' },
  { name: 'Third stage', metric: { value: 'Steady', note: '2 seen from outside' } },
  { name: 'Fourth stage', status: 'Not started' },
];
const pkg = (packageCode: string, displayName: string, priceInclGstPaise: number): CardPackage => ({
  packageCode,
  displayName,
  priceInclGstPaise,
  billingPeriodDays: 30,
  components: [],
});

const card = (props: Partial<React.ComponentProps<typeof AgentTrialCard>> = {}) =>
  render(
    <AgentTrialCard copy={copy} heading="A professional" locale="en" stages={fourStages} {...props}>
      <a href="#go">Go</a>
    </AgentTrialCard>
  );

describe('the frozen trial card: stage', () => {
  it('draws four tiles with a curve to the sphere for each, and the business name on the platform', () => {
    const { container } = card({ businessName: 'Our shop' });
    expect(container.querySelectorAll('.nt-tile')).toHaveLength(4);
    expect(container.querySelectorAll('.nt-links path')).toHaveLength(4);
    expect(container.querySelector('.nt-orb-name')).toHaveTextContent('Our shop');
    expect(screen.getByText('First detail')).toBeInTheDocument();
    expect(screen.getByText('Steady')).toBeInTheDocument();
    expect(screen.getByText('Not started')).toBeInTheDocument();
  });

  it('shows a neutral label while the business is not known, and draws a curve only for a tile that exists', () => {
    const { container } = card({ businessName: ' ', stages: fourStages.slice(0, 3) });
    expect(container.querySelector('.nt-orb-name')).toHaveTextContent(copy.cardBusinessBlank);
    expect(container.querySelectorAll('.nt-links path')).toHaveLength(3);
  });

  it('writes the trial day and the dates it was given, and no figure of its own', () => {
    card({ trial: { daysLeft: 11, day: 4, days: 14, startedOn: '2026-12-14', endsOn: '2026-12-28' } });
    expect(screen.getByText(/Day 4 of 14/)).toBeInTheDocument();
    expect(screen.getByText(/December 14, 2026 → December 28, 2026 · 11 days left/)).toBeInTheDocument();
  });
});

describe('the frozen trial card: packages and the call to action', () => {
  it('lists however many packages the pricing source has, with the call to action opening them', () => {
    const { container } = card({ packages: [pkg('a', 'One', 100000), pkg('b', 'Two', 200000)], trialDays: 14 });
    expect(container.querySelectorAll('.nt-pkg')).toHaveLength(2);
    expect(within(container.querySelector('.nt-trial-row') as HTMLElement).getByText('Go')).toBeInTheDocument();
  });

  it('keeps the call to action last on My agents, where there is a phase and no packages', () => {
    const { container } = card({ phase: 1 });
    expect(container.querySelector('.nt-packages')).toBeNull();
    const row = container.querySelector('.nt-cta-row') as HTMLElement;
    expect(within(row).getByText('Go')).toBeInTheDocument();
    expect(container.querySelector('.nt-phases')?.compareDocumentPosition(row)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
  });

  it('puts the "we are here" tag on the current phase as a sibling of its title, not over it', () => {
    const { container } = card({ phase: 2 });
    const now = container.querySelector('.nt-phases li.now') as HTMLElement;
    expect(within(now).getByText(copy.cardPhase2)).toBeInTheDocument();
    const tag = now.querySelector('.nt-here') as HTMLElement;
    expect(tag.parentElement).toBe(now);
    expect(now.querySelectorAll('.nt-here')).toHaveLength(1);
  });
});

describe('the frozen trial card: what I noticed and what we check together', () => {
  it('shows neither panel on the marketplace', () => {
    const { container } = card();
    expect(container.querySelector('.nt-insights')).toBeNull();
  });

  it('says calmly that there is nothing yet when the agent declared nothing', () => {
    card({ insights: {}, phase: 1 });
    expect(screen.getByText(copy.cardNoticedEmpty)).toBeInTheDocument();
    expect(screen.getByText(copy.cardAskEmpty)).toBeInTheDocument();
  });

  it('shows what the agent declared, and how well it knows the business from the basics counted', () => {
    const { container } = card({
      phase: 1,
      insights: {
        noticed: { text: 'Reviews: 62 people reviewed us', source: 'From our public page' },
        question: { text: 'Page: @ours', why: 'I only work with accounts we confirm.' },
        knowing: { done: 3, of: 5 },
      },
    });
    expect(screen.getByText('Reviews: 62 people reviewed us')).toBeInTheDocument();
    expect(screen.getByText('Page: @ours')).toBeInTheDocument();
    expect(screen.getByText(copy.cardAskWhere)).toBeInTheDocument();
    expect(screen.getByRole('img', { name: '3 of 5 basics confirmed' })).toBeInTheDocument();
    expect((container.querySelector('.nt-know-bar i') as HTMLElement).style.width).toBe('60%');
  });
});

describe('the frozen trial card: balanced tiles and Emergency Stop (WC-221 W-01, G-21)', () => {
  it.each([1, 2, 3, 4])(
    'says how many tiles it draws (%s) so a lone tile is centred, never beside an empty corner',
    (count) => {
      const { container } = card({ stages: fourStages.slice(0, count) });
      expect(container.querySelector('.nt-tiles')).toHaveAttribute('data-count', String(count));
      expect(container.querySelectorAll('.nt-tile')).toHaveLength(count);
    }
  );

  it('shows a calm stopped badge, a paused trial and who can restart it, with no internal code', () => {
    const { container } = card({
      stopped: true,
      trial: { daysLeft: 11, day: 4, days: 14, startedOn: '2026-12-14', endsOn: '2026-12-28' },
    });
    expect(screen.getByText('Work is stopped')).toBeInTheDocument();
    expect(screen.getByText('Free trial · paused')).toBeInTheDocument();
    expect(screen.queryByText(/Day 4 of 14/)).not.toBeInTheDocument();
    expect(screen.getByText(/Nothing runs until you restart it/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Ask us to restart it' })).toHaveAttribute(
      'href',
      'mailto:customersupport@dlaisd.com'
    );
    expect(container.textContent).not.toMatch(/STOPPED|_[A-Z]+/);
  });

  it('shows no stopped line for a running trial', () => {
    card({ trial: { daysLeft: 11 } });
    expect(screen.queryByText('Work is stopped')).not.toBeInTheDocument();
    expect(screen.getByText('Free trial')).toBeInTheDocument();
  });
});
