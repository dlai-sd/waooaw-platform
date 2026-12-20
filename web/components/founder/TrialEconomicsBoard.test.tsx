// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.7, §6.8 (WC220-R036, WC220-R048)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063, C-065

import { render, screen, within } from '@testing-library/react';
import { readBoard, trialSwitches, validCohort } from '@/lib/api/founder-trials';
import { TrialEconomicsBoard } from './TrialEconomicsBoard';

const readablePaise = (paise: number) => ({ readable: true, reason: null, value: null, paise });
const readableRatio = (value: number) => ({ readable: true, reason: null, value, paise: null });
const tooFew = { readable: false, reason: 'TOO_FEW_TO_READ', value: null, paise: null };

// The shape the Business Platform answers: GET api/v1/founder/trial-economics?cohort=2026-W51.
const answer = {
  schemaVersion: '1.0',
  switchOn: true,
  trialEconomics: {
    cohortWeek: '2026-W51',
    cohortFrom: '2026-12-14T00:00:00+05:30',
    costViewAvailable: true,
    trialsStarted: 60,
    minimumToRead: 50,
    acquisitionCostPerTrial: readablePaise(5200),
    acquisitionCostSpreadMin: readablePaise(1000),
    acquisitionCostSpreadMax: readablePaise(9000),
    spendByTranche: [
      { tranche: 'T1', settledPaise: 3100, trials: 60 },
      { tranche: 'T2', settledPaise: 2100, trials: 31 },
    ],
    conversion: readableRatio(0.25),
    costPerHire: readablePaise(20800),
    paybackMonths: readableRatio(2.5),
    byDomain: [
      {
        key: 'ALL',
        trialsStarted: 60,
        hires: 15,
        enoughToRead: true,
        acquisitionCostPerTrial: readablePaise(5200),
        conversion: readableRatio(0.25),
        costPerHire: readablePaise(20800),
        paybackMonths: readableRatio(2.5),
      },
      {
        key: 'dental_clinic',
        trialsStarted: 50,
        hires: 12,
        enoughToRead: true,
        acquisitionCostPerTrial: readablePaise(5000),
        conversion: readableRatio(0.24),
        costPerHire: readablePaise(21000),
        paybackMonths: { readable: false, reason: 'CONTRIBUTION_NOT_READ', value: null, paise: null },
      },
      {
        key: 'law_office',
        trialsStarted: 3,
        hires: 1,
        enoughToRead: false,
        acquisitionCostPerTrial: tooFew,
        conversion: tooFew,
        costPerHire: tooFew,
        paybackMonths: tooFew,
      },
    ],
    pathCutNote:
      'The journey path of a trial is held in the turn records; cost and payback by path are read there once they are exported to the board.',
    funnel: [
      { event: 'public_page_viewed', step: 'J0_DISCOVER', pathTag: null, count: 120 },
      { event: 'trial_started', step: 'J3_TRIAL', pathTag: 'PACKAGE_CHANGES', count: 12 },
    ],
    ceiling: {
      enabled: true,
      paused: false,
      ceilingPaise: 100000,
      remainingTodayPaise: 80000,
      firstSlicePaise: 2000,
      queued: 4,
      releasedNotBegun: 2,
    },
    packHealth: [],
    calibration: 'NOT_READ_BY_THIS_ENDPOINT',
    redaction: ['agencyMoney', 'credentials', 'perCustomerAdSpend', 'customerText'],
    // Fields the board must never carry, even if a server were to send them.
    agencyMoney: 987654,
    credentials: { token: 'secret-token-value' },
    perCustomerAdSpend: [{ customer: 'Smile Care', paise: 123456 }],
    customerText: 'Please call me back about my teeth',
  },
};

describe('the trial economics read model', () => {
  it('keeps only what the board draws, so redacted fields cannot reach the page', () => {
    const state = readBoard(answer);
    expect(state.kind).toBe('ok');
    const json = JSON.stringify(state);
    expect(json).not.toMatch(
      /agencyMoney|credentials|secret-token-value|perCustomerAdSpend|Smile Care|987654|call me back|redaction/
    );
    if (state.kind !== 'ok') return;
    expect(state.data.cohortWeek).toBe('2026-W51');
    expect(state.data.minimumToRead).toBe(50);
    expect(state.data.tranches).toEqual([
      { tranche: 'T1', settledPaise: 3100, trials: 60 },
      { tranche: 'T2', settledPaise: 2100, trials: 31 },
    ]);
    expect(state.data.byDomain.map((cut) => cut.key)).toEqual(['ALL', 'dental_clinic', 'law_office']);
    expect(state.data.ceiling).toMatchObject({
      enabled: true,
      ceilingPaise: 100000,
      remainingTodayPaise: 80000,
      queued: 4,
      releasedNotBegun: 2,
    });
  });

  it('reads a metric as readable only when the server says so and sends a number', () => {
    const state = readBoard({
      switchOn: true,
      trialEconomics: {
        trialsStarted: 1,
        conversion: { readable: false, reason: 'TOO_FEW_TO_READ', value: 0.9, paise: null },
        costPerHire: readablePaise(5),
        acquisitionCostPerTrial: { readable: true, paise: 'x', value: null },
      },
    });
    expect(state.kind === 'ok' && state.data.conversion).toMatchObject({
      readable: false,
      value: null,
      reason: 'TOO_FEW_TO_READ',
    });
    expect(state.kind === 'ok' && state.data.costPerHire).toMatchObject({ readable: true, paise: 5 });
    expect(state.kind === 'ok' && state.data.acquisitionCost.readable).toBe(false);
  });

  it('says "switched off" when the server answers switchOn false, and refuses an answer that is not a board', () => {
    expect(readBoard({ schemaVersion: '1.0', switchOn: false })).toEqual({ kind: 'switch-off' });
    expect(readBoard(null)).toEqual({ kind: 'error' });
    expect(readBoard({ switchOn: true })).toEqual({ kind: 'error' });
    expect(readBoard({ hello: 'world' })).toEqual({ kind: 'error' });
  });

  it('lists only the trial switches, and accepts only a real week as a cohort', () => {
    const list = {
      switches: [
        { key: 'trial_admission_enabled', title: 'New trials', effectiveValue: 'true' },
        { key: 'ai_native_trial_ui', title: 'The native page', effectiveValue: 'false' },
        { key: 'dma_publication_enabled', title: 'Publishing', effectiveValue: 'true' },
      ],
    };
    expect(trialSwitches(list).map((item) => [item.key, item.on])).toEqual([
      ['trial_admission_enabled', true],
      ['ai_native_trial_ui', false],
    ]);
    expect(trialSwitches(null)).toEqual([]);
    expect(validCohort('2026-W52')).toBe('2026-W52');
    expect(validCohort('2026-52; drop')).toBeUndefined();
    expect(validCohort(undefined)).toBeUndefined();
  });
});

describe('the Founder trial board', () => {
  const state = readBoard(answer);
  const switches = trialSwitches({
    switches: [
      { key: 'trial_admission_enabled', title: 'New trials', effectiveValue: 'true' },
      { key: 'ai_native_trial_ui', title: 'The native page', effectiveValue: 'false' },
    ],
  });

  it('shows the cost per trial, the conversion, the cost per hire and the payback, with the first-review count', () => {
    render(<TrialEconomicsBoard cohort="2026-W51" state={state} switches={switches} />);

    expect(screen.getByRole('heading', { level: 1, name: 'Trial economics' })).toBeInTheDocument();
    const headline = screen
      .getByRole('heading', { name: 'Trials started in 2026-W51' })
      .closest('section') as HTMLElement;
    expect(within(headline).getByText('INR 52.00')).toBeInTheDocument();
    expect(within(headline).getByText('INR 10.00')).toBeInTheDocument();
    expect(within(headline).getByText('INR 90.00')).toBeInTheDocument();
    expect(within(headline).getByText('25%')).toBeInTheDocument();
    expect(within(headline).getByText('INR 208.00')).toBeInTheDocument();
    expect(within(headline).getByText('2.5 months')).toBeInTheDocument();
    expect(within(headline).getByText(/fewer than 50 trials shows no percentage/)).toBeInTheDocument();
  });

  it('cuts by domain, says "too few to read" for a small cut and why a payback is not read', () => {
    render(<TrialEconomicsBoard cohort={undefined} state={state} switches={switches} />);

    const domains = screen.getByRole('table', { name: 'By domain' });
    expect(within(domains).getByRole('row', { name: /All domains/ })).toHaveTextContent('25%');
    expect(within(domains).getByRole('row', { name: /dental clinic/ })).toHaveTextContent('24%');
    expect(within(domains).getByRole('row', { name: /dental clinic/ })).toHaveTextContent(
      'The monthly contribution of a hire is not read yet'
    );
    expect(within(domains).getByRole('row', { name: /law office/ })).toHaveTextContent('Too few to read');
    expect(within(domains).getByRole('row', { name: /law office/ })).not.toHaveTextContent('%');
  });

  it('shows spend by tranche, the funnel by journey path and the path note', () => {
    render(<TrialEconomicsBoard cohort={undefined} state={state} switches={switches} />);

    expect(within(screen.getByRole('table', { name: 'Spend by tranche' })).getByText('INR 31.00')).toBeInTheDocument();
    const funnel = screen.getByRole('table', { name: 'The funnel by journey path' });
    expect(within(funnel).getByRole('row', { name: /J3 TRIAL/ })).toHaveTextContent('PACKAGE CHANGES');
    expect(screen.getByText(/The journey path of a trial is held in the turn records/)).toBeInTheDocument();
  });

  it('shows the ceiling and its use, the queue, the pause state and the switches, linking and never duplicating the settings', () => {
    render(<TrialEconomicsBoard cohort={undefined} state={state} switches={switches} />);

    const ceiling = screen
      .getByRole('heading', { name: 'The daily ceiling and its use' })
      .closest('section') as HTMLElement;
    expect(within(ceiling).getByText('INR 1,000.00')).toBeInTheDocument();
    expect(within(ceiling).getByText('INR 800.00')).toBeInTheDocument();
    expect(within(ceiling).getByText('20% of the ceiling used today')).toBeInTheDocument();
    expect(within(ceiling).getByText('INR 20.00')).toBeInTheDocument();
    expect(within(ceiling).getByText('Admitting')).toBeInTheDocument();
    expect(within(ceiling).getByRole('link', { name: 'trial grants' })).toHaveAttribute(
      'href',
      '/admin/pricing/grants'
    );
    expect(within(ceiling).getByRole('link', { name: 'budgets' })).toHaveAttribute('href', '/admin/pricing/budgets');
    const list = screen.getByRole('heading', { name: 'The switches' }).closest('section') as HTMLElement;
    expect(within(list).getByText('New trials').nextSibling).toHaveTextContent('On');
    expect(within(list).getByText('The native page').nextSibling).toHaveTextContent('Off');
    expect(within(list).getByRole('link', { name: 'feature switches' })).toHaveAttribute('href', '/founder/switches');
  });

  it('says the ceiling is not switched on, and when new trials are paused', () => {
    const off = readBoard({
      switchOn: true,
      trialEconomics: {
        trialsStarted: 0,
        ceiling: {
          enabled: false,
          paused: true,
          ceilingPaise: null,
          remainingTodayPaise: null,
          firstSlicePaise: null,
          queued: 0,
          releasedNotBegun: 0,
        },
      },
    });
    render(<TrialEconomicsBoard cohort={undefined} state={off} switches={[]} />);
    expect(screen.getByText(/The daily ceiling is not switched on/)).toHaveTextContent('New trials are paused.');
  });

  it('shows no agency money, credential or customer text', () => {
    render(<TrialEconomicsBoard cohort={undefined} state={state} switches={switches} />);
    expect(document.body.textContent).not.toMatch(/987654|9,876|secret-token|Smile Care|call me back|agency/i);
  });

  it('says "switched off" or "not available yet" with no figure of its own, and an alert when it fails', () => {
    const { unmount } = render(
      <TrialEconomicsBoard cohort={undefined} state={{ kind: 'switch-off' }} switches={null} />
    );
    expect(screen.getByRole('status')).toHaveTextContent('The trial economics board is switched off');
    unmount();
    const second = render(
      <TrialEconomicsBoard cohort={undefined} state={{ kind: 'not-available-yet' }} switches={null} />
    );
    expect(screen.getByRole('status')).toHaveTextContent('The trial economics are not available yet');
    expect(document.body.textContent).not.toMatch(/INR|%/);
    second.unmount();
    render(<TrialEconomicsBoard cohort={undefined} state={{ kind: 'error' }} switches={null} />);
    expect(screen.getByRole('alert')).toHaveTextContent('could not be read just now');
  });

  it('links the switched off message to the switch that turns the board on', () => {
    render(<TrialEconomicsBoard cohort={undefined} state={{ kind: 'switch-off' }} switches={null} />);
    expect(within(screen.getByRole('status')).getByRole('link', { name: 'the trial board switch' })).toHaveAttribute(
      'href',
      '/founder/switches?switch=trial_founder_board_enabled'
    );
  });

  it('shows an unreadable measure in words, never as zero, and offers a labelled cohort field', () => {
    const empty = readBoard({ switchOn: true, trialEconomics: { trialsStarted: 0, acquisitionCostPerTrial: tooFew } });
    render(<TrialEconomicsBoard cohort="2026-W51" state={empty} switches={[]} />);
    expect(screen.getAllByText('Too few to read').length).toBeGreaterThan(0);
    expect(screen.getByLabelText('Cohort week')).toHaveValue('2026-W51');
    expect(screen.getByText('No trial switch is listed yet.')).toBeInTheDocument();
  });
});
