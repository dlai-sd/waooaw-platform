// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-03, F-05, F-06, S-04
// Constitutional basis: C-023, C-049, C-059, C-063

import { render, screen, within } from '@testing-library/react';
import type { FounderOverview } from '@/lib/founder-overview';
import { FounderAlertsView } from './FounderAlertsView';
import { FounderOverviewPage } from './FounderOverviewPage';
import { FounderCard, FounderChip, FounderPage, FounderTable } from './page-template';

const overview: FounderOverview = {
  staffRequests: 2,
  operations: { openSignals: 461, blockedMessages: 101, unresolvedMessages: 0 },
  moneyAlerts: 0,
  pricingWaiting: 1,
  trials: { kind: 'switch-off' },
  switchesChanged: 3,
};

describe('Founder home', () => {
  it('is an overview of cards, each with a count, one sentence and a link, and no form', () => {
    render(<FounderOverviewPage overview={overview} />);

    expect(screen.getByRole('heading', { level: 1, name: 'Founder home' })).toBeInTheDocument();
    const cards = within(screen.getByRole('list', { name: 'What needs you' })).getAllByRole('listitem');
    expect(cards).toHaveLength(6);
    const staff = within(cards[0]);
    expect(staff.getByRole('heading', { level: 3, name: 'Staff access' })).toBeInTheDocument();
    expect(staff.getByText('2')).toBeInTheDocument();
    expect(staff.getByRole('link', { name: 'Decide on requests' })).toHaveAttribute('href', '/founder/access');
    expect(within(cards[1]).getByText('101')).toBeInTheDocument();
    expect(within(cards[4]).getByText('Not read')).toBeInTheDocument();
    expect(within(cards[4]).getByRole('link', { name: 'Open the switch' })).toHaveAttribute(
      'href',
      '/founder/switches?switch=trial_founder_board_enabled'
    );
    expect(screen.queryByLabelText(/Relationship ID/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});

describe('the alerts of the Founder and of staff', () => {
  it('say what needs the Founder in Founder wording, with links, and never the customer text', () => {
    render(<FounderAlertsView founder overview={overview} />);

    expect(screen.getByRole('heading', { level: 1, name: 'Alerts' })).toBeInTheDocument();
    expect(screen.getByText('2 staff access requests are waiting for your decision.')).toBeInTheDocument();
    expect(screen.getByText('1 pricing version waits for your authorization.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Decide on requests' })).toHaveAttribute('href', '/founder/access');
    expect(document.body.textContent).not.toMatch(/try or hire|No alerts yet/);
  });

  it('say "Nothing needs you now" with links when nothing is waiting', () => {
    render(
      <FounderAlertsView
        founder
        overview={{
          staffRequests: 0,
          pricingWaiting: 0,
          moneyAlerts: 0,
          operations: { openSignals: 0, blockedMessages: 0, unresolvedMessages: 0 },
        }}
      />
    );

    expect(screen.getByRole('heading', { name: 'Nothing needs you now' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Founder home' })).toHaveAttribute('href', '/founder');
    expect(screen.getByRole('link', { name: 'Operations' })).toHaveAttribute('href', '/admin/operations');
    expect(document.body.textContent).not.toMatch(/try or hire/);
  });

  it('do not claim calm when a source could not be read, and offer staff only Operations', () => {
    render(<FounderAlertsView founder={false} overview={{ operations: null }} />);

    expect(screen.getByText(/Some alerts could not be read just now/)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Founder home' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Operations' })).toHaveAttribute('href', '/admin/operations');
  });
});

describe('the one Founder page template', () => {
  it('has one heading, an intro, an optional tab bar and a card, a table and a chip', () => {
    render(
      <FounderPage
        intro="How this page works."
        tabs={[
          { href: '/a', label: 'First', current: true },
          { href: '/b', label: 'Second' },
        ]}
        tabsLabel="Sections of this page"
        title="A page"
      >
        <FounderCard level={3} title="A card">
          <FounderTable label="Rows">
            <table>
              <tbody>
                <tr>
                  <td>cell</td>
                </tr>
              </tbody>
            </table>
          </FounderTable>
          <FounderChip tone="ok">On</FounderChip>
        </FounderCard>
      </FounderPage>
    );

    const page = screen.getByRole('region', { name: 'A page' });
    expect(page).toHaveClass('founder-page');
    expect(within(page).getAllByRole('heading', { level: 1 })).toHaveLength(1);
    expect(screen.getByText('How this page works.')).toBeInTheDocument();
    expect(within(screen.getByRole('navigation', { name: 'Sections of this page' })).getAllByRole('link')).toHaveLength(
      2
    );
    expect(screen.getByRole('link', { name: 'First' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('heading', { level: 3, name: 'A card' })).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Rows' })).toHaveClass('founder-table');
    expect(screen.getByText('On')).toHaveAttribute('data-tone', 'ok');
  });
});
