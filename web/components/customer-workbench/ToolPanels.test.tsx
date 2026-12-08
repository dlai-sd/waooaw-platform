import { act, fireEvent, render, screen, within } from '@testing-library/react';
import type { BusinessRow, WbPage } from '@/lib/workbench/types';
import { subscribeNotices, type ConversationNotice } from '@/lib/conversation/notices';
import { BusinessPanel, TunePanel } from './ToolPanels';

const row = (id: string, label: string, given: boolean, required = true): BusinessRow => ({
  id,
  label,
  required,
  given,
  detail: given ? `${label}: given` : '',
  addPrefix: label,
});

describe('BusinessPanel', () => {
  it('explains why a field is asked, with an example', () => {
    const rows: BusinessRow[] = [
      {
        ...row('location', 'Primary location', false),
        why: 'It tells me where your customers are.',
        example: 'Viman Nagar, Pune.',
      },
      row('plain', 'Plain row', false),
    ];
    render(<BusinessPanel evidence={{ lines: [], platforms: [] }} onAdd={async () => true} rows={rows} />);

    expect(screen.queryByText(/It tells me where your customers are/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Why do you ask about Plain row?' })).not.toBeInTheDocument();
    const why = screen.getByRole('button', { name: 'Why do you ask about Primary location?' });
    expect(why).toHaveAttribute('aria-expanded', 'false');

    fireEvent.click(why);
    expect(screen.getByText(/It tells me where your customers are/)).toBeInTheDocument();
    expect(screen.getByText('For example: Viman Nagar, Pune.')).toBeInTheDocument();
    expect(why).toHaveAttribute('aria-expanded', 'true');

    fireEvent.click(why);
    expect(screen.queryByText(/It tells me where your customers are/)).not.toBeInTheDocument();

    expect(screen.getByLabelText('What I know')).toBeVisible();
  });

  it('keeps the rating it runs and shows the saved one again with its date until a new one is run', async () => {
    const save = jest.fn(async () => undefined);
    const rows = [row('a', 'Business location', true)];
    const lines = [
      'Goal: 40 patients',
      'Website: https://x.org',
      'Google listing',
      'Posting frequency: 3 a week',
      'Booking by WhatsApp',
      'Repeat patients',
      'PAN: ABCDE1234F',
    ];
    const savedRating = {
      state: 'PUBLISHED' as const,
      auditScore: 5.4,
      displayLevel: 5,
      coverage: '8/10',
      rows: [{ id: 'ONLINE_PRESENCE', label: 'Online presence', score: 6, evidence: ['Website: x'] }],
      assessedAt: '2026-12-06T10:00:00Z',
    };
    const { rerender } = render(
      <BusinessPanel evidence={{ lines: [], platforms: [] }} onAdd={async () => true} rows={rows} saved={savedRating} />
    );
    fireEvent.click(screen.getByRole('tab', { name: /Review/ }));

    expect(screen.getByText('Digital marketing maturity: 5.4 of 10 (level 5)')).toBeInTheDocument();
    expect(screen.getByText(/last run 6 Dec 2026/)).toBeInTheDocument();

    rerender(
      <BusinessPanel
        evidence={{ lines, platforms: ['Instagram'] }}
        onAdd={async () => true}
        onSaveMaturity={save}
        rows={rows}
        saved={savedRating}
      />
    );
    fireEvent.click(screen.getByRole('button', { name: 'Check I have enough' }));
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Run my digital marketing assessment' }));
    });

    expect(save).toHaveBeenCalledTimes(1);
    expect(save.mock.calls[0]).toEqual([expect.objectContaining({ coverage: expect.stringMatching(/^\d+\/10$/) })]);
    expect(screen.queryByText(/last run/)).not.toBeInTheDocument();
  });

  it('runs the digital marketing assessment after the sufficiency check passes and shows the evidence it used', () => {
    const rows = [row('a', 'Business location', true), row('b', 'Website', true, false)];
    render(
      <BusinessPanel
        evidence={{
          lines: [
            'Goal: 40 new patients',
            'Website: https://example.org',
            'Google listing claimed',
            'Posting frequency: 3 a week',
            'Booking by WhatsApp',
            'Repeat patients',
            'PAN: ABCDE1234F',
          ],
          platforms: ['Instagram'],
        }}
        onAdd={async () => true}
        rows={rows}
      />
    );
    fireEvent.click(screen.getByRole('tab', { name: /Review/ }));
    const run = screen.getByRole('button', { name: 'Run my digital marketing assessment' });
    expect(run).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: 'Check I have enough' }));
    expect(screen.getByRole('status')).toHaveTextContent('I have enough to assess your digital marketing maturity');
    fireEvent.click(run);

    const report = screen.getByRole('region', { name: 'Digital marketing assessment' });
    expect(within(report).getByRole('heading')).toHaveTextContent(/Digital marketing maturity: [\d.]+ of 10/);
    expect(
      within(report).getByText(/Based on: Website: https:\/\/example\.org · Instagram: present/)
    ).toBeInTheDocument();
    expect(within(report).getByText(/No AI was\s+used/)).toBeInTheDocument();
  });

  it('lets the customer correct a given field from its row, sending the field id so the line is replaced', async () => {
    const add = jest.fn(async () => true);
    render(
      <BusinessPanel
        evidence={{ lines: [], platforms: [] }}
        onAdd={add}
        rows={[
          {
            ...row('location', 'Primary location', true),
            detail: 'Kothrud, Pune',
            fieldId: 'location',
            confirmed: false,
          },
        ]}
      />
    );
    expect(screen.getByText(/Kothrud, Pune · waits for your approval/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Change' }));
    // WC202-R005: the correction opens on the shared edit surface, in the person's own layout.
    expect(screen.getByRole('dialog', { name: 'Change Primary location' })).toBeInTheDocument();
    const box = screen.getByRole('textbox', { name: 'Change Primary location' });
    fireEvent.change(box, { target: { value: 'Baner, Pune' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Save' }));
    });

    expect(add).toHaveBeenCalledWith('Primary location', 'Baner, Pune', 'location');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('lets the customer answer whether the business is on a platform from its own row', () => {
    const answer = jest.fn(async () => true);
    render(
      <BusinessPanel
        evidence={{ lines: [], platforms: [] }}
        onAdd={async () => true}
        onAnswerPlatform={answer}
        rows={[{ ...row('platform:p1', 'Facebook', false), addPrefix: null, platformId: 'p1' }]}
      />
    );
    fireEvent.click(screen.getByRole('tab', { name: /Online/ }));
    const group = screen.getByRole('group', { name: 'Is your business on Facebook?' });
    fireEvent.click(within(group).getByRole('button', { name: 'Not on it' }));
    fireEvent.click(within(group).getByRole('button', { name: 'We are on it' }));
    expect(answer.mock.calls).toEqual([
      ['p1', 'NOT_PRESENT'],
      ['p1', 'PRESENT'],
    ]);
  });

  it('says what is still missing and keeps the assessment off while something required is missing', () => {
    render(
      <BusinessPanel
        evidence={{ lines: [], platforms: [] }}
        onAdd={async () => true}
        rows={[row('a', 'Business location', false)]}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: 'Check I have enough' }));

    expect(screen.getByRole('status')).toHaveTextContent('Not enough yet. Still needed: Business location.');
    expect(screen.getByRole('button', { name: 'Run my digital marketing assessment' })).toBeDisabled();
  });

  it('does not list an empty profile page as waiting for the customer', () => {
    const page = (id: string, rows: number): WbPage => ({
      id,
      kind: 'profile',
      title: id,
      file: `${id}.md`,
      text: '',
      state: 'draft',
      version: 1,
      lockedVersion: 0,
      readOnly: false,
      itemIds: [],
      rows,
    });
    render(
      <TunePanel
        onDecide={() => undefined}
        onOpenPage={() => undefined}
        pages={[page('Sources', 0), page('Audience', 2)]}
        tuning={[]}
      />
    );

    expect(screen.getByRole('button', { name: 'Audience' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Sources' })).not.toBeInTheDocument();
  });
});

describe('BusinessPanel as a wizard (WC205-R007)', () => {
  const field = (id: string, label: string, given: boolean, required = true): BusinessRow => ({
    ...row(id, label, given, required),
    fieldId: id,
    confirmed: given,
  });
  const rows = [
    field('identity', 'Business identity', true),
    field('location', 'Primary location', false),
    field('domain', 'Domain and specialization', false),
    field('customers', 'Prospective customers', false),
    field('financials', 'Financials', false, false),
    field('website', 'Website', false, false),
  ];
  const renderPanel = (add = jest.fn(async () => true)) =>
    render(<BusinessPanel evidence={{ lines: [], platforms: [] }} onAdd={add} rows={rows} />);

  beforeEach(() => {
    document.documentElement.lang = 'en';
  });

  it('shows required and optional counts and splits the fields over tabs', () => {
    renderPanel();

    expect(screen.getByText('Required 1 of 4')).toBeInTheDocument();
    expect(screen.getByText('Optional 0 of 2')).toBeInTheDocument();
    expect(screen.getAllByRole('tab').map((tab) => tab.textContent)).toEqual([
      'Basics1/3',
      'Market0/1',
      'Money0/1',
      'Online0/1',
      'Connect accounts',
      'Review',
    ]);
    expect(screen.getByText('Business identity')).toBeInTheDocument();
    expect(screen.queryByText('Prospective customers')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: /Market/ }));
    expect(screen.getByText('Prospective customers')).toBeInTheDocument();
  });

  it('moves between tabs with the round arrows, which are the one forward control', () => {
    renderPanel();

    expect(screen.queryAllByRole('button', { name: /^Next:/ })).toHaveLength(0);
    fireEvent.click(screen.getByRole('button', { name: 'Next step: Market' }));
    expect(screen.getByRole('tab', { name: /Market/ })).toHaveAttribute('aria-selected', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Previous step: Basics' }));
    expect(screen.getByRole('tab', { name: /Basics/ })).toHaveAttribute('aria-selected', 'true');
  });

  it('continues where the customer left off, at the first required answer still missing', () => {
    renderPanel();
    fireEvent.click(screen.getByRole('tab', { name: /Online/ }));

    fireEvent.click(screen.getByRole('button', { name: 'Continue where you left off' }));

    expect(screen.getByRole('tab', { name: /Basics/ })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('textbox', { name: 'Add Primary location' })).toHaveFocus();
  });

  it('says in the conversation what was saved and offers the next question', async () => {
    const posted: ConversationNotice[] = [];
    const stop = subscribeNotices((notice) => posted.push(notice));
    renderPanel();

    const input = screen.getByRole('textbox', { name: 'Add Primary location' });
    fireEvent.change(input, { target: { value: 'Pune' } });
    await act(async () => {
      fireEvent.click(within(input.closest('form') as HTMLElement).getByRole('button', { name: 'Add' }));
    });

    expect(posted).toHaveLength(1);
    expect(posted[0].kind).toBe('saved');
    expect(posted[0].text).toContain('Saved: Primary location.');
    expect(posted[0].action?.label).toBe('Take me to Domain and specialization');
    act(() => posted[0].action?.run());
    expect(screen.getByRole('textbox', { name: 'Add Domain and specialization' })).toHaveFocus();
    stop();
  });

  it('celebrates a section, and all required items, only when they really are complete', async () => {
    const posted: ConversationNotice[] = [];
    const stop = subscribeNotices((notice) => posted.push(notice));
    const small = [field('identity', 'Business identity', true), field('location', 'Primary location', false)];
    render(<BusinessPanel evidence={{ lines: [], platforms: [] }} onAdd={async () => true} rows={small} />);

    fireEvent.change(screen.getByRole('textbox', { name: 'Add Primary location' }), { target: { value: 'Pune' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Add' }));
    });

    expect(posted[0].kind).toBe('all');
    stop();
  });

  it('opens the Review tab for "Check I have enough" and lists what is missing', () => {
    renderPanel();

    fireEvent.click(screen.getByRole('button', { name: 'Check I have enough' }));

    expect(screen.getByRole('tab', { name: /Review/ })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('1 of 4 required items are done. These remain:')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Go to Market' })).toBeInTheDocument();
  });
});
