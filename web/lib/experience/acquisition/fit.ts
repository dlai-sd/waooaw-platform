'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S08 (D05-01..03, M03-A05..A08, P02-A05, ADD-06, ADD-07, ADD-08); §5A decision 6 (CBA-1)
// Constitutional basis: C-001, C-059, C-063, C-101

import type { CardPackage } from '@/lib/native-conversation/packages';
import { type PackageFitView, pickedFit, reasonsToShow } from '@/lib/native-conversation/package-fit';

// The package-fit presentation, decided from the Business Platform's state and the server's own words. This file compares no score,
// price or capacity. The one ordering it uses is the pricing source's own list order (cheapest first, as `parsePackages` returns
// it), and only to keep a suggestion of a smaller package from ever being put to a customer who has hired (no proactive downgrade).

export type FitEntry = {
  packageCode: string;
  name: string;
  // The producer's words, as written: never a figure.
  fitText: string;
  coverageText: string;
  // The pricing source's price including GST, when it lists the package; never from the profile.
  priceInclGstPaise: number | null;
};

export type FitView =
  | { kind: 'UNAVAILABLE' }
  // No fit to claim: ask for evidence (ADD-06). `question` is the profile's own one best question, when it has one.
  | { kind: 'UNKNOWN'; question: string }
  | { kind: 'NOT_ASSESSED' }
  // An unhired owner: the producer's pick and why.
  | { kind: 'PICK'; pick: FitEntry; reasons: string[]; fromTrial: boolean; tooSmallText: string }
  // An early hire whose package matches the pick: validated.
  | { kind: 'VALIDATED'; hired: FitEntry; asQuoted: boolean }
  // An early hire whose pick is a larger package in the price list: an upgrade is justified by the producer's reasons.
  | {
      kind: 'UPGRADE';
      pick: FitEntry;
      hired: FitEntry | null;
      reasons: string[];
      tooSmallText: string;
      asQuoted: boolean;
    }
  // Any other difference: only the hired package's own fit is shown; no other package is put forward.
  | { kind: 'HIRED_ONLY'; hired: FitEntry; asQuoted: boolean };

const priceOf = (packages: readonly CardPackage[], code: string): number | null =>
  packages.find((item) => item.packageCode === code)?.priceInclGstPaise ?? null;

function isLarger(packages: readonly CardPackage[], hiredCode: string, pickCode: string): boolean {
  const hired = packages.findIndex((item) => item.packageCode === hiredCode);
  const pick = packages.findIndex((item) => item.packageCode === pickCode);
  return hired >= 0 && pick > hired;
}

export function fitView(view: PackageFitView, packages: readonly CardPackage[] = [], profileQuestion = ''): FitView {
  if (!view.available) return { kind: 'UNAVAILABLE' };
  if (view.state === 'HIRED_PACKAGE_NOT_ASSESSED') return { kind: 'NOT_ASSESSED' };
  const picked = pickedFit(view);
  if (view.state === 'NO_RECOMMENDATION_YET' || !picked) return { kind: 'UNKNOWN', question: profileQuestion };
  const pick: FitEntry = {
    packageCode: picked.packageCode,
    name: picked.displayName,
    fitText: picked.fitText || picked.fitWord,
    coverageText: picked.coverageText,
    priceInclGstPaise: priceOf(packages, picked.packageCode),
  };
  const hired: FitEntry | null = view.hiredFit
    ? {
        packageCode: view.hiredFit.packageCode,
        name: view.hiredFit.name || view.hiredFit.packageCode,
        fitText: view.hiredFit.fitText,
        coverageText: view.hiredFit.coverageText,
        priceInclGstPaise: priceOf(packages, view.hiredFit.packageCode),
      }
    : null;
  const tooSmallText = view.recommendation?.tooSmallText ?? '';
  // The pick's own reasons, else the recommendation's.
  const reasons = picked.why.length ? picked.why : reasonsToShow(view);
  if (view.state === 'RECOMMENDED')
    return { kind: 'PICK', pick, reasons, fromTrial: view.source?.relationship === 'TRIAL', tooSmallText };
  if (view.state === 'CONSISTENT')
    return { kind: 'VALIDATED', hired: hired ?? pick, asQuoted: view.hiredPackageIsAsQuoted };
  // DIFFERS
  if (isLarger(packages, view.hiredPackageCode, pick.packageCode))
    return { kind: 'UPGRADE', pick, hired, reasons, tooSmallText, asQuoted: view.hiredPackageIsAsQuoted };
  return hired ? { kind: 'HIRED_ONLY', hired, asQuoted: view.hiredPackageIsAsQuoted } : { kind: 'NOT_ASSESSED' };
}

// ---- Capacity: the server's figures from the existing wallet read, shown as they are ----

export type CapacityLine = { componentId: string; label: string; remaining: number; quantity: number };

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

export function readCapacity(json: unknown): CapacityLine[] | null {
  if (!isRecord(json) || !Array.isArray(json.components)) return null;
  return json.components.flatMap((item): CapacityLine[] =>
    isRecord(item) &&
    typeof item.componentId === 'string' &&
    typeof item.label === 'string' &&
    typeof item.remaining === 'number' &&
    typeof item.quantity === 'number'
      ? [{ componentId: item.componentId, label: item.label, remaining: item.remaining, quantity: item.quantity }]
      : []
  );
}

// GET /api/relationships/{id}/workbench/wallet (existing). Null when it cannot be read: no capacity is then invented.
export async function loadCapacity(
  relationshipId: string,
  fetcher: typeof fetch = fetch
): Promise<CapacityLine[] | null> {
  try {
    const response = await fetcher(`/api/relationships/${encodeURIComponent(relationshipId)}/workbench/wallet`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    return response.ok ? readCapacity(await response.json()) : null;
  } catch {
    return null;
  }
}
