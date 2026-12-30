// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S12 (M05-A06..A10, A14, ADD-15, ADD-16, ADD-17)
// Constitutional basis: C-001, C-023, C-059

// Presentation of figures the server supplies. It never computes a lift, ROI, attribution or score: it shows each figure
// with its period, unit and source, keeps the five kinds of figure apart, and says "unknown" for anything missing.

export const METRIC_ROLES = [
  'OBSERVED_OUTCOME',
  'ATTRIBUTION',
  'CONTRIBUTION_PROXY',
  'ACTUAL_COST',
  'VERIFIED_IMPACT',
] as const;
export type MetricRole = (typeof METRIC_ROLES)[number];

export type MetricInput = {
  metricId: string;
  label: string;
  role: MetricRole;
  // null or undefined means not measured: shown as unknown, never as zero.
  value?: number | null;
  unit?: string;
  periodStart?: string;
  periodEnd?: string;
  source?: string;
  freshness?: 'FRESH' | 'STALE';
  assumptions?: string[];
  uncertainty?: string;
};

export type MetricView = {
  metricId: string;
  label: string;
  role: MetricRole;
  valueText: string | null; // null: unknown
  unit: string | null;
  period: { start: string; end: string } | null;
  source: string | null;
  stale: boolean;
  assumptions: string[];
  uncertainty: string | null;
  // Roles that need disclosure the server did not give are flagged, never filled in.
  missingDisclosure: Array<'assumptions' | 'uncertainty' | 'source' | 'period' | 'unit'>;
};

export function metricView(input: MetricInput): MetricView {
  const period = input.periodStart && input.periodEnd ? { start: input.periodStart, end: input.periodEnd } : null;
  const assumptions = input.assumptions ?? [];
  const missing: MetricView['missingDisclosure'] = [];
  if (!input.unit) missing.push('unit');
  if (!period) missing.push('period');
  if (!input.source) missing.push('source');
  if (input.role === 'CONTRIBUTION_PROXY' && assumptions.length === 0) missing.push('assumptions');
  if (input.role === 'ATTRIBUTION' && !input.uncertainty) missing.push('uncertainty');
  return {
    metricId: input.metricId,
    label: input.label,
    role: input.role,
    valueText: typeof input.value === 'number' && Number.isFinite(input.value) ? String(input.value) : null,
    unit: input.unit ?? null,
    period,
    source: input.source ?? null,
    stale: input.freshness === 'STALE',
    assumptions,
    uncertainty: input.uncertainty ?? null,
    missingDisclosure: missing,
  };
}

const day = 86_400_000;
const span = (period: { start: string; end: string }) => Date.parse(period.end) - Date.parse(period.start);

// Two figures sit side by side only when unit matches and both periods are known and equally long. This returns a
// verdict, never a difference: the web derives no lift.
export function comparability(
  a: MetricView,
  b: MetricView
): { comparable: true } | { comparable: false; reason: 'UNIT' | 'PERIOD' } {
  if (!a.unit || !b.unit || a.unit !== b.unit) return { comparable: false, reason: 'UNIT' };
  if (!a.period || !b.period) return { comparable: false, reason: 'PERIOD' };
  const left = span(a.period);
  const right = span(b.period);
  if (!Number.isFinite(left) || !Number.isFinite(right) || left <= 0 || Math.abs(left - right) >= day)
    return { comparable: false, reason: 'PERIOD' };
  return { comparable: true };
}

export type LessonStage = 'RECORDED_ONLY' | 'APPLIED' | 'ERASED';

export type LessonView = {
  lessonId: string;
  stage: LessonStage;
  text: string | null;
  appliedCount: number;
  // Always unsupported by the export: it carries no measured-improvement field, so none is ever claimed.
  measuredImprovement: 'NOT_ESTABLISHED';
};

type ExportBundle = {
  lessons?: Array<{ lessonId?: unknown; text?: unknown; erased?: unknown }>;
  lessonApplications?: Array<{ lessonId?: unknown }>;
};

// A recorded lesson is not an applied lesson, and an applied lesson is not a measured improvement.
export function lessonsFromExport(bundle: unknown): LessonView[] {
  const data = (bundle ?? {}) as ExportBundle;
  const applications = new Map<string, number>();
  for (const application of data.lessonApplications ?? [])
    if (typeof application.lessonId === 'string')
      applications.set(application.lessonId, (applications.get(application.lessonId) ?? 0) + 1);
  return (data.lessons ?? []).flatMap((lesson): LessonView[] => {
    if (typeof lesson.lessonId !== 'string') return [];
    const erased = lesson.erased === true;
    const appliedCount = applications.get(lesson.lessonId) ?? 0;
    return [
      {
        lessonId: lesson.lessonId,
        stage: erased ? 'ERASED' : appliedCount > 0 ? 'APPLIED' : 'RECORDED_ONLY',
        text: !erased && typeof lesson.text === 'string' && lesson.text !== '' ? lesson.text : null,
        appliedCount,
        measuredImprovement: 'NOT_ESTABLISHED',
      },
    ];
  });
}

// What the flagged owner route answered, reduced to one customer-facing state. A 404 with the flag code is the
// environment, not the customer: it is "not available here" and points to the existing data-request path.
export type LedgerRouteState =
  | { kind: 'READY' }
  | { kind: 'NOT_AVAILABLE_HERE' }
  | { kind: 'NOT_ACCESSIBLE' }
  | { kind: 'LESSON_NOT_FOUND' }
  | { kind: 'LESSON_NOT_ERASABLE' }
  | { kind: 'FAILED' };

export function ledgerRouteState(status: number, code: string | undefined): LedgerRouteState {
  if (status >= 200 && status < 300) return { kind: 'READY' };
  if (status === 404 && code === 'owner_evidence_not_enabled') return { kind: 'NOT_AVAILABLE_HERE' };
  if (status === 404 && code === 'relationship_not_accessible') return { kind: 'NOT_ACCESSIBLE' };
  if (status === 404 && code === 'lesson_not_found') return { kind: 'LESSON_NOT_FOUND' };
  if (status === 409 && code === 'lesson_text_not_erasable') return { kind: 'LESSON_NOT_ERASABLE' };
  return { kind: 'FAILED' };
}
