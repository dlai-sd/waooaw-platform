// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S02 (CSA-A08, P03-A03, D13)
// Constitutional basis: C-001, C-059, C-063

import type { OutputDeclaration } from '@/lib/puzzle/declaration';

// Profession-neutral blocks. Nothing here names a profession: a declaration is drawn by its kind and data alone, and a
// kind this build does not know is an explicit `unavailable` block, never a guess. Every string is plain text; model
// markup is data, never executed.
export type DeclaredItem = { label: string; value: string; state?: string };

export type RenderBlock =
  | { type: 'text'; text: string }
  | { type: 'list'; items: DeclaredItem[] }
  // A kind that an existing component already draws (the jigsaw, goals, plan...); the caller mounts that component.
  | { type: 'native'; declaration: OutputDeclaration }
  | { type: 'unavailable'; componentKind: string; kindVersion: number; fallbackText: string[] };

export type RenderPlan = { outputId: string; componentId: string; title: string; state: string; blocks: RenderBlock[] };

// Kinds with an existing renderer, as the native workspace declares them (outputs.ts outputCapabilities).
const NATIVE_KINDS: Record<string, number> = { PUZZLE: 1, GOALS: 1, PROFILE: 1, PLAN: 1, PREVIEW: 1, PICTURE: 1 };

// Neutral kinds this module draws itself.
const NEUTRAL_KINDS = new Set(['TEXT', 'LIST']);

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

const fallbackText = (declaration: OutputDeclaration): string[] =>
  (declaration.fallback ?? [])
    .map((block) => block?.data?.text)
    .filter((text): text is string => typeof text === 'string' && text.length > 0);

function readItems(data: Record<string, unknown>): DeclaredItem[] | null {
  if (!Array.isArray(data.items)) return null;
  const items = data.items.filter(isRecord).map((item) => ({
    label: typeof item.label === 'string' ? item.label : '',
    value: typeof item.value === 'string' ? item.value : '',
    state: typeof item.state === 'string' ? item.state : undefined,
  }));
  return items.length === data.items.length ? items : null;
}

export function renderPlan(declaration: OutputDeclaration): RenderPlan {
  const plan = {
    outputId: declaration.outputId,
    componentId: declaration.componentId,
    title: declaration.title?.text ?? '',
    state: declaration.state ?? '',
  };
  const kind = declaration.componentKind;
  if (NATIVE_KINDS[kind] === declaration.kindVersion) return { ...plan, blocks: [{ type: 'native', declaration }] };
  if (NEUTRAL_KINDS.has(kind) && declaration.kindVersion === 1) {
    const items = readItems(declaration.data);
    if (kind === 'LIST' && items) return { ...plan, blocks: [{ type: 'list', items }] };
    if (kind === 'TEXT' && typeof declaration.data.text === 'string')
      return { ...plan, blocks: [{ type: 'text', text: declaration.data.text }] };
  }
  return {
    ...plan,
    blocks: [
      {
        type: 'unavailable',
        componentKind: kind,
        kindVersion: declaration.kindVersion,
        fallbackText: fallbackText(declaration),
      },
    ],
  };
}

export const renderPlans = (declarations: readonly OutputDeclaration[]): RenderPlan[] => declarations.map(renderPlan);

// The public identity the customer sees is the disclosed name, as the server gives it (D13-01); the internal designation
// is never derived, rewritten or shown here (D13-02). With no disclosed name the neutral professional type is shown.
export function publicIdentity(disclosure: { displayName?: string | null; professionalType: string } | null): string {
  const name = disclosure?.displayName?.trim();
  return name ? name : (disclosure?.professionalType ?? '');
}
