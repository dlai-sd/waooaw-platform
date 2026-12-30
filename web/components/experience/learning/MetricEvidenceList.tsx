// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S12 (M05-A06..A08, A14, ADD-15, ADD-16, ADD-17)
// Constitutional basis: C-001, C-023, C-059

import { learningCopy, type LearningCopy } from '@/lib/experience/learning/copy';
import {
  comparability,
  METRIC_ROLES,
  metricView,
  type MetricInput,
  type MetricView,
} from '@/lib/experience/learning/model';

function Metric({ copy, view }: { copy: LearningCopy; view: MetricView }) {
  const missing = new Set(view.missingDisclosure);
  return (
    <li data-role={view.role} data-unknown={view.valueText === null}>
      <h5>{view.label}</h5>
      <p>
        <strong>{view.valueText === null ? copy.unknown : view.valueText}</strong>
        {view.stale ? (
          <>
            {' '}
            · <output>{copy.stale}</output>
          </>
        ) : null}
      </p>
      <dl>
        <dt>{copy.unit}</dt>
        <dd>{view.unit ?? copy.notReported}</dd>
        <dt>{copy.period}</dt>
        <dd>{view.period ? `${view.period.start} – ${view.period.end}` : copy.notReported}</dd>
        <dt>{copy.source}</dt>
        <dd>{view.source ?? copy.notReported}</dd>
      </dl>
      {view.assumptions.length > 0 ? (
        <p>
          {copy.assumptions}: {view.assumptions.join('; ')}
        </p>
      ) : missing.has('assumptions') ? (
        <p>{copy.missingAssumptions}</p>
      ) : null}
      {view.uncertainty ? (
        <p>
          {copy.uncertainty}: {view.uncertainty}
        </p>
      ) : missing.has('uncertainty') ? (
        <p>{copy.missingUncertainty}</p>
      ) : null}
    </li>
  );
}

// Mount in the RelationshipShell outcome slot. Figures are grouped by kind so observed outcome, attribution, contribution
// proxy, actual cost and verified impact are never blended. `compare` pairs ids the server says belong together; the web
// only reports whether the pair is comparable and shows no difference.
export function MetricEvidenceList({
  compare = [],
  metrics,
}: {
  compare?: Array<[string, string]>;
  metrics: MetricInput[];
}) {
  const copy = learningCopy;
  const views = metrics.map(metricView);
  return (
    <section aria-labelledby="xp-metrics-title">
      <h3 id="xp-metrics-title">{copy.metricsRegion}</h3>
      <p>{copy.metricsIntro}</p>
      {METRIC_ROLES.map((role) => {
        const group = views.filter((view) => view.role === role);
        return group.length === 0 ? null : (
          <section aria-label={copy[role]} key={role}>
            <h4>{copy[role]}</h4>
            <ul>
              {group.map((view) => (
                <Metric copy={copy} key={view.metricId} view={view} />
              ))}
            </ul>
          </section>
        );
      })}
      {compare.map(([leftId, rightId]) => {
        const left = views.find((view) => view.metricId === leftId);
        const right = views.find((view) => view.metricId === rightId);
        if (!left || !right) return null;
        const verdict = comparability(left, right);
        return (
          <p data-comparable={verdict.comparable} key={`${leftId}:${rightId}`}>
            {left.label} / {right.label}:{' '}
            {verdict.comparable
              ? copy.comparable
              : verdict.reason === 'UNIT'
                ? copy.notComparableUnit
                : copy.notComparablePeriod}
          </p>
        );
      })}
      <p>{copy.noGuarantee}</p>
    </section>
  );
}
