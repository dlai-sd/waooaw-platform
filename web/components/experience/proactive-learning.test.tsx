// covers S13 M05-A12-02, J09-06; S11 M05-A01-01..03, M05-A02-01, M05-A03-01/02, M05-A04-01..04, M05-A05-01, M05-A13-01/02, AR-07-01/02, P04-A01-01..03,
// J07-01..04, R07-01..03, ADD-18, ADD-19, ADD-20; S12 M05-A06-01..03, M05-A07-01/02, M05-A08-01..03, M05-A09-01/02, M05-A10-01/02,
// M05-A14-01..03, AR-08-01/02, P04-A02-01..03, P04-A03-01..03, J08-01..04, R08-01..04, ADD-15, ADD-16, ADD-17
// covers S11 (explicit) M05-A01-02, M05-A03-02, M05-A04-04, P04-A01-02, P04-A01-03, J07-02, R07-02
// covers S12 (explicit) M05-A06-02, M05-A06-03, M05-A07-02, M05-A08-02, M05-A08-03, M05-A09-02, M05-A14-03, P04-A03-03
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { experienceCopy } from '@/lib/experience/copy';
import { comparability, ledgerRouteState, lessonsFromExport, metricView } from '@/lib/experience/learning/model';
import { presentProactive, type ProactiveOutcomeInput } from '@/lib/experience/proactive/model';
import { LearningLedgerPanel } from './learning/LearningLedgerPanel';
import { MetricEvidenceList } from './learning/MetricEvidenceList';
import { ProactiveBriefing } from './proactive/ProactiveBriefing';

const { copy } = experienceCopy('en');
// jsdom has no Response; the panel reads only ok, status and json().
const reply = (body: unknown, status: number) =>
  ({ ok: status >= 200 && status < 300, status, json: async () => body }) as unknown as Response;
const active = { relationshipStopped: false, authority: 'ACTIVE' as const };
const outcome = (over: Partial<ProactiveOutcomeInput> = {}): ProactiveOutcomeInput => ({
  outcomeId: 'o1',
  dedupeKey: 'e1',
  conclusion: 'MATERIAL',
  attentionClass: 'OUTCOME',
  lifecycle: 'PROPOSED',
  title: 'Slow Tuesdays',
  summary: 'Bookings dipped.',
  evidenceRefs: ['ev-1'],
  occurredAt: '2026-12-01T00:00:00Z',
  ...over,
});

describe('proactive presentation', () => {
  it('drops no-action and ungrounded outcomes and collapses a repeated event to one (A01, A02, A03, AR-07)', () => {
    const result = presentProactive(
      [
        outcome(),
        outcome({ outcomeId: 'o2', revision: 2, title: 'Newer' }),
        outcome({ outcomeId: 'o3', dedupeKey: 'e2', conclusion: 'NO_ACTION' }),
        outcome({ outcomeId: 'o4', dedupeKey: 'e3', evidenceRefs: [] }),
      ],
      active
    );
    expect(result.attention.map((item) => item.title)).toEqual(['Newer']);
  });

  it('ranks decisions above outcomes and keeps raw logs out of attention (ADD-19)', () => {
    const result = presentProactive(
      [
        outcome({ dedupeKey: 'a', attentionClass: 'LOG' }),
        outcome({ dedupeKey: 'b', attentionClass: 'OUTCOME', occurredAt: '2026-12-09T00:00:00Z' }),
        outcome({ dedupeKey: 'c', attentionClass: 'DECISION' }),
      ],
      active
    );
    expect(result.attention.map((item) => item.dedupeKey)).toEqual(['c', 'b']);
    expect(result.logs.map((item) => item.dedupeKey)).toEqual(['a']);
  });

  it('fences pending work when stopped, paused or revoked but not executed work (A04, J07-04)', () => {
    const items = [outcome({ lifecycle: 'PROPOSED' }), outcome({ dedupeKey: 'x', lifecycle: 'EXECUTED' })];
    for (const context of [
      { relationshipStopped: true, authority: 'ACTIVE' as const },
      { relationshipStopped: false, authority: 'PAUSED' as const },
      { relationshipStopped: false, authority: 'REVOKED' as const },
    ])
      expect(presentProactive(items, context).attention.map((item) => item.fenced)).toEqual([true, false]);
  });

  it('shows proposed, authorised, executed and measured as distinct words (ADD-18, A05)', () => {
    render(
      <ProactiveBriefing
        context={active}
        delivery={{
          source: 'OUTCOMES',
          outcomes: ['PROPOSED', 'AUTHORISED', 'EXECUTED', 'MEASURED'].map((lifecycle, index) =>
            outcome({ dedupeKey: `k${index}`, lifecycle: lifecycle as 'PROPOSED' })
          ),
        }}
        experienceCopy={copy}
      />
    );
    expect(screen.getByText('Proposed: not done')).toBeInTheDocument();
    expect(screen.getByText('Authorised: approved, not yet done')).toBeInTheDocument();
    expect(screen.getByText('Executed: done, result not measured')).toBeInTheDocument();
    expect(screen.getByText('Measured: result recorded')).toBeInTheDocument();
  });

  it('says plainly when no delivery path exists instead of showing an empty success', () => {
    render(<ProactiveBriefing context={active} delivery={{ source: 'UNAVAILABLE' }} experienceCopy={copy} />);
    expect(screen.getByText(/not available here yet/)).toBeInTheDocument();
    expect(screen.queryByText('Nothing needs your attention.')).not.toBeInTheDocument();
  });

  it('shows nothing when nothing is meaningful', () => {
    render(
      <ProactiveBriefing
        context={active}
        delivery={{ source: 'OUTCOMES', outcomes: [outcome({ conclusion: 'NO_ACTION' })] }}
        experienceCopy={copy}
      />
    );
    expect(screen.getByText('Nothing needs your attention.')).toBeInTheDocument();
  });
});

describe('metric evidence', () => {
  it('shows missing as unknown and measured zero as 0 (A06, J08-02)', () => {
    render(
      <MetricEvidenceList
        metrics={[
          { metricId: 'm1', label: 'Bookings', role: 'OBSERVED_OUTCOME' },
          { metricId: 'm2', label: 'Refunds', role: 'OBSERVED_OUTCOME', value: 0, unit: 'count', source: 'billing' },
        ]}
      />
    );
    expect(screen.getByText('Unknown: not measured')).toBeInTheDocument();
    expect(screen.getByText('0')).toBeInTheDocument();
  });

  it('refuses a comparison across units or unequal periods and never computes a difference (A07, P04-A02)', () => {
    const week = { periodStart: '2026-11-01T00:00:00Z', periodEnd: '2026-11-08T00:00:00Z' };
    const month = { periodStart: '2026-10-01T00:00:00Z', periodEnd: '2026-11-01T00:00:00Z' };
    const base = { role: 'OBSERVED_OUTCOME' as const, value: 5, unit: 'count', source: 's' };
    const a = metricView({ metricId: 'a', label: 'a', ...base, ...week });
    expect(comparability(a, metricView({ metricId: 'b', label: 'b', ...base, ...month }))).toEqual({
      comparable: false,
      reason: 'PERIOD',
    });
    expect(comparability(a, metricView({ metricId: 'c', label: 'c', ...base, ...week, unit: 'INR' }))).toEqual({
      comparable: false,
      reason: 'UNIT',
    });
    expect(comparability(a, metricView({ metricId: 'd', label: 'd', ...base, ...week }))).toEqual({ comparable: true });
  });

  it('keeps the five kinds apart and flags missing proxy assumptions and attribution uncertainty (A08, ADD-17)', () => {
    render(
      <MetricEvidenceList
        metrics={[
          { metricId: '1', label: 'Covers', role: 'OBSERVED_OUTCOME', value: 3 },
          { metricId: '2', label: 'Share', role: 'ATTRIBUTION', value: 1 },
          { metricId: '3', label: 'Estimate', role: 'CONTRIBUTION_PROXY', value: 2 },
          { metricId: '4', label: 'Fee', role: 'ACTUAL_COST', value: 4, freshness: 'STALE' },
          { metricId: '5', label: 'Impact', role: 'VERIFIED_IMPACT' },
        ]}
      />
    );
    for (const heading of [
      'Observed outcome',
      'Attribution (what share is credited)',
      'Contribution proxy (an estimate)',
      'Actual cost (from billing)',
      'Verified impact',
    ])
      expect(screen.getByRole('heading', { name: heading })).toBeInTheDocument();
    expect(screen.getByText('Assumptions not reported')).toBeInTheDocument();
    expect(screen.getByText('Attribution uncertainty not reported')).toBeInTheDocument();
    expect(screen.getByText('Out of date')).toBeInTheDocument();
    expect(screen.getByText(/not a guaranteed result/)).toBeInTheDocument();
  });
});

describe('learning ledger', () => {
  it('separates recorded, applied and erased lessons and never claims measured improvement (A09, J08-04, R08-02)', () => {
    const lessons = lessonsFromExport({
      lessons: [
        { lessonId: 'l1', text: 'a' },
        { lessonId: 'l2', text: 'b' },
        { lessonId: 'l3', text: '', erased: true },
      ],
      lessonApplications: [{ lessonId: 'l2' }],
    });
    expect(lessons.map((lesson) => lesson.stage)).toEqual(['RECORDED_ONLY', 'APPLIED', 'ERASED']);
    expect(lessons.every((lesson) => lesson.measuredImprovement === 'NOT_ESTABLISHED')).toBe(true);
  });

  it('maps the flagged route answers (P04-A03-02)', () => {
    expect(ledgerRouteState(404, 'owner_evidence_not_enabled').kind).toBe('NOT_AVAILABLE_HERE');
    expect(ledgerRouteState(404, 'relationship_not_accessible').kind).toBe('NOT_ACCESSIBLE');
    expect(ledgerRouteState(409, 'lesson_text_not_erasable').kind).toBe('LESSON_NOT_ERASABLE');
    expect(ledgerRouteState(200, undefined).kind).toBe('READY');
  });

  it('shows a plain not-available state with the data-request path when the flag is off, and no consent control', async () => {
    global.fetch = jest.fn(async (url: string) =>
      String(url).endsWith('/learning-ledger/export')
        ? reply({ code: 'owner_evidence_not_enabled' }, 404)
        : reply({}, 404)
    ) as unknown as typeof fetch;
    render(<LearningLedgerPanel relationshipId="r1" />);
    expect(await screen.findByText('Export and erasure are not available in this environment.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Make a data request' })).toHaveAttribute('href', '/settings');
    expect(screen.queryByText(/withdraw/i)).not.toBeInTheDocument();
  });

  it('erases one lesson through the proxy and reloads (R08-03)', async () => {
    const calls: string[] = [];
    window.confirm = jest.fn(() => true);
    global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
      calls.push(`${init?.method ?? 'GET'} ${url}`);
      if (String(url).endsWith('/erasure')) return reply({ outcome: 'ERASED' }, 200);
      if (String(url).endsWith('/learning-ledger/export'))
        return reply({ lessons: [{ lessonId: 'l1', text: 'Post on Fridays' }] }, 200);
      return reply({ items: [] }, 200);
    }) as unknown as typeof fetch;
    render(<LearningLedgerPanel relationshipId="r1" />);
    fireEvent.click(await screen.findByRole('button', { name: /Erase this lesson/ }));
    await waitFor(() => expect(screen.getByText('The lesson text is erased.')).toBeInTheDocument());
    expect(calls).toContain('POST /api/relationships/r1/learning-ledger/lessons/l1/erasure');
    expect(screen.getByText(/does not delete the relationship/)).toBeInTheDocument();
  });
});

describe('S12 evidence honesty', () => {
  it('shows each figure with its period, unit and source and makes no causal, ROI or attribution claim of its own (M05-A14-02, AR-08-02, P04-A02-02, P04-A02-03, J08-03)', () => {
    const week = { periodStart: '2026-11-01T00:00:00Z', periodEnd: '2026-11-08T00:00:00Z' };
    const { container } = render(
      <MetricEvidenceList
        compare={[['a', 'b']]}
        metrics={[
          {
            metricId: 'a',
            label: 'Bookings',
            role: 'OBSERVED_OUTCOME',
            value: 12,
            unit: 'count',
            source: 'booking-log',
            ...week,
          },
          {
            metricId: 'b',
            label: 'Share credited',
            role: 'ATTRIBUTION',
            value: 40,
            unit: 'percent',
            source: 'model',
            ...week,
          },
        ]}
      />
    );
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('booking-log')).toBeInTheDocument();
    expect(screen.getAllByText('2026-11-01T00:00:00Z – 2026-11-08T00:00:00Z', { selector: 'dd' })).toHaveLength(2);
    expect(screen.getByText(/do not prove cause/)).toBeInTheDocument();
    expect(screen.getByText(/Attribution uncertainty not reported/)).toBeInTheDocument();
    expect(screen.getByText(/Not comparable: the units differ/)).toBeInTheDocument();
    expect(container.textContent ?? '').not.toMatch(/\b(lift|ROI|caused|because of)\b/i);
  });

  it('keeps the earlier figure beside the corrected one and offers the export (M05-A10-02, R08-04)', async () => {
    global.fetch = jest.fn(async (url: string) =>
      String(url).endsWith('/learning-corrections')
        ? reply(
            {
              items: [{ metric: 'Bookings', unit: 'count', was: 10, now: 8, reason: 'Duplicates removed', told: true }],
            },
            200
          )
        : String(url).endsWith('/learning-ledger/export')
          ? reply({ lessons: [] }, 200)
          : reply({}, 404)
    ) as unknown as typeof fetch;
    render(<LearningLedgerPanel relationshipId="r1" />);
    expect(await screen.findByText(/Bookings \(count\): 10 → 8\. Duplicates removed/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Download everything learned' })).toHaveAttribute(
      'href',
      '/api/relationships/r1/learning-ledger/export'
    );
  });
});
