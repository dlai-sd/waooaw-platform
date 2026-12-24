'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003
// Implements: architecture/reference/ux/customer-portal-workbench-amendment.md Q2
// Constitutional basis: C-023, C-026 (Tenant Isolation), C-059, C-063 (Data Minimisation)
// The name the customer gives their professional. It is kept with the hire; the browser keeps a copy so a name chosen while
// the service is out of reach is not lost, and a failed save is silent. One small store lets the workbench and the
// conversation read the same name without a prop on every component.

import identityFile from '@/config/expert-identity.json';
import { useSyncExternalStore } from 'react';

export type ExpertIdentity = { familyName: string; avatarPath: string };

const identities: Record<string, ExpertIdentity> = identityFile.identities;

/** The identity this professional type declared. A type with no declared identity is refused, never given another's. */
export function identityFor(professionalType: string): ExpertIdentity {
  const found = Object.prototype.hasOwnProperty.call(identities, professionalType)
    ? identities[professionalType]
    : undefined;
  if (!found) throw new Error(`The professional type '${professionalType}' has not declared an expert identity.`);
  return found;
}

// The workbench serves the one professional the web admits; with none or several the caller must name a type.
function admittedIdentity(): ExpertIdentity {
  const admitted = Object.values(identities);
  if (admitted.length !== 1)
    throw new Error(`The web admits ${admitted.length} expert identities; name the one needed.`);
  return admitted[0];
}

export const FAMILY_NAME: string = admittedIdentity().familyName;
export const AVATAR_PATH: string = admittedIdentity().avatarPath;
export const NAME_IDEAS = [FAMILY_NAME, 'Dima', 'Mitra', 'Spark', 'Maya'] as const;
const NAME_PATTERN = /^[\p{L}\p{N}][\p{L}\p{M}\p{N} .'-]{1,23}$/u;

export type ExpertState = { name: string; named: boolean };

/** The name the way the server checks it: trimmed, inner spaces collapsed, 2 to 24 allowed characters. Null if invalid. */
export function cleanExpertName(raw: string): string | null {
  const text = raw.trim().replace(/\s+/g, ' ');
  return NAME_PATTERN.test(text) ? text : null;
}

const localKey = (relationshipId: string) => `waooaw:expert-name:${relationshipId}`;
const listeners = new Set<() => void>();
let state: ExpertState = { name: FAMILY_NAME, named: false };

function publish(next: ExpertState) {
  if (next.name === state.name && next.named === state.named) return;
  state = next;
  for (const listener of listeners) listener();
}

export function useExpert(): ExpertState {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => state,
    () => state
  );
}

function readLocal(relationshipId: string): string | null {
  try {
    return window.localStorage.getItem(localKey(relationshipId));
  } catch {
    return null;
  }
}

function writeLocal(relationshipId: string, name: string) {
  try {
    window.localStorage.setItem(localKey(relationshipId), name);
  } catch {
    // Storage may be unavailable; the name then lasts for this visit only.
  }
}

const endpoint = (relationshipId: string) => `/api/relationships/${encodeURIComponent(relationshipId)}/expert-name`;

/** Reads the name kept with the hire. If the service cannot be reached the browser's copy is used. */
export async function loadExpert(relationshipId: string): Promise<void> {
  try {
    const response = await fetch(endpoint(relationshipId), { cache: 'no-store' });
    if (response.ok) {
      const body = (await response.json()) as { name?: unknown; isDefault?: unknown };
      const name = typeof body.name === 'string' ? cleanExpertName(body.name) : null;
      if (name && body.isDefault === false) {
        publish({ name, named: true });
        return;
      }
    }
  } catch {
    // Fall through to the browser's copy.
  }
  const local = readLocal(relationshipId);
  const name = local ? cleanExpertName(local) : null;
  publish(name ? { name, named: true } : { name: FAMILY_NAME, named: false });
}

/** Keeps the chosen name. The page shows it at once; the save may fail quietly and the browser keeps the name. */
export async function saveExpert(relationshipId: string, rawName: string): Promise<boolean> {
  const name = cleanExpertName(rawName);
  if (!name) return false;
  writeLocal(relationshipId, name);
  publish({ name, named: true });
  try {
    const response = await fetch(endpoint(relationshipId), {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    return response.ok;
  } catch {
    return false;
  }
}

/** For tests: put the store back to its first state. */
export function resetExpertForTest() {
  state = { name: FAMILY_NAME, named: false };
  for (const listener of listeners) listener();
}
