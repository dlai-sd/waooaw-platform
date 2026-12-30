'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S08 package suitability)
// Constitutional basis: C-001, C-059, C-101

import { type Recommendation, readRecommendation, text, wordOnly } from './trial-outputs';

// GET /api/relationships/{id}/package-fit (proxy of employment/relationships/{id}/package-fit, schemaVersion 1.0).
// The package the producer's suggestion is read against is the hire's current plan from billing (the Business Platform reads it); this file computes no score,
// price, capacity or direction, and it never suggests a smaller package. Entitlement and capacity are rendered from the existing wallet read (workbench/wallet), not from here.

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

export type PackageFitState =
  | 'RECOMMENDED'
  | 'CONSISTENT'
  | 'DIFFERS'
  | 'HIRED_PACKAGE_NOT_ASSESSED'
  | 'NO_RECOMMENDATION_YET';

const states = new Set<string>([
  'RECOMMENDED',
  'CONSISTENT',
  'DIFFERS',
  'HIRED_PACKAGE_NOT_ASSESSED',
  'NO_RECOMMENDATION_YET',
]);

export type HiredFit = { packageCode: string; name: string; fitText: string; coverageText: string };
export type PackageFitSource = {
  componentKind: string;
  outputId: string;
  declaredAt: string;
  // Where the recommendation was made: on this relationship, or on the trial it came from.
  relationship: 'SELF' | 'TRIAL' | '';
  sourceTrialId: string;
};

export type PackageFitView = {
  // False while the Founder switch is off or the answer cannot be read: show nothing, never a pass.
  available: boolean;
  state: PackageFitState;
  hiredPackageCode: string;
  recommendation: Recommendation | null;
  hiredFit: HiredFit | null;
  source: PackageFitSource | null;
  // Billing's current plan is the source. True only before billing has a plan, when the quote locked at hire is the only package on record.
  hiredPackageIsAsQuoted: boolean;
  // BILLING_CURRENT | QUOTED_BEFORE_BILLING_STARTS | NONE_ON_RECORD | BILLING_UNREADABLE ('' when not stated).
  hiredPackageBasis: string;
};

export const noPackageFit: PackageFitView = {
  available: false,
  state: 'NO_RECOMMENDATION_YET',
  hiredPackageCode: '',
  recommendation: null,
  hiredFit: null,
  source: null,
  hiredPackageIsAsQuoted: false,
  hiredPackageBasis: '',
};

export function parsePackageFit(json: unknown): PackageFitView {
  if (!isRecord(json) || json.switchOn !== true || !states.has(text(json.state))) return noPackageFit;
  const recommendation = readRecommendation(json.recommendation);
  const fit = isRecord(json.hiredFit) && typeof json.hiredFit.packageCode === 'string' ? json.hiredFit : null;
  const source = isRecord(json.source) ? json.source : null;
  const relationship = text(source?.relationship);
  return {
    available: true,
    state: text(json.state) as PackageFitState,
    hiredPackageCode: text(json.hiredPackageCode),
    recommendation,
    hiredFit: fit
      ? {
          packageCode: text(fit.packageCode),
          name: text(fit.name),
          fitText: wordOnly(text(fit.fitText)),
          coverageText: text(fit.coverageText),
        }
      : null,
    source: source
      ? {
          componentKind: text(source.componentKind),
          outputId: text(source.outputId),
          declaredAt: text(source.declaredAt),
          relationship: relationship === 'SELF' || relationship === 'TRIAL' ? relationship : '',
          sourceTrialId: text(source.sourceTrialId),
        }
      : null,
    hiredPackageIsAsQuoted:
      Array.isArray(json.limitations) && json.limitations.includes('HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE'),
    hiredPackageBasis: text(json.hiredPackageBasis),
  };
}

// The package the producer picked, for an owner who has not hired one yet (or for the "validate" line of an early hire).
export const pickedFit = (view: PackageFitView) => view.recommendation?.packages.find((item) => item.pick) ?? null;

// The producer's reasons, shown only when the hired package differs from its pick: a justification to read, never a prompt to change plan.
export const reasonsToShow = (view: PackageFitView): string[] =>
  view.state === 'DIFFERS' || view.state === 'RECOMMENDED' ? (view.recommendation?.why ?? []) : [];

// Never throws: an unreadable answer is "not available", which the page states as unavailable rather than as a pass.
export async function loadPackageFit(relationshipId: string, fetcher: typeof fetch = fetch): Promise<PackageFitView> {
  try {
    const response = await fetcher(`/api/relationships/${encodeURIComponent(relationshipId)}/package-fit`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    return response.ok ? parsePackageFit(await response.json()) : noPackageFit;
  } catch {
    return noPackageFit;
  }
}
