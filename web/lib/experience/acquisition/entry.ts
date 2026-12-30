// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S03 (M02-A01-01, J01-01, D03-01, P02-A01-01, ADD-01)
// Constitutional basis: C-023, C-059, C-063

// Free profiling is the existing trial start (`POST /api/acquisition/continue`, intent `trial`): admission and offerability are the
// server's results, read here as words and a state. Nothing about payment is asked or implied, and the server's own message wins
// over any wording written here.

export type EntryState =
  | { kind: 'READY' }
  | { kind: 'STARTING' }
  | { kind: 'STARTED'; resumePath: string }
  | { kind: 'QUEUED'; message: string; position: number | null }
  | { kind: 'CLOSED'; message: string }
  | { kind: 'SIGNED_OUT' }
  | { kind: 'REGISTER' }
  | { kind: 'FAILED' };

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown): string => (typeof value === 'string' ? value : '');

// Only a same-site path is followed after a start.
const safePath = (value: string): string =>
  value.startsWith('/') && !value.startsWith('//') ? value : '/professionals/mine';

export function readStartOutcome(status: number, json: unknown): EntryState {
  const body = isRecord(json) ? json : {};
  if (status === 202) {
    const waiting = isRecord(body.queuedAdmission) ? body.queuedAdmission : {};
    const position =
      typeof waiting.position === 'number' && Number.isFinite(waiting.position) ? waiting.position : null;
    return { kind: 'QUEUED', message: text(waiting.plainMessage), position };
  }
  if (status >= 200 && status < 300) return { kind: 'STARTED', resumePath: safePath(text(body.resumePath)) };
  if (status === 401) return { kind: 'SIGNED_OUT' };
  if (status === 409 && text(body.code) === 'REGISTRATION_REQUIRED') return { kind: 'REGISTER' };
  if ((status === 403 || status === 409 || status === 422) && text(body.title))
    return { kind: 'CLOSED', message: text(body.title) };
  return { kind: 'FAILED' };
}

// ADD-01: a trial or free-profiling line never claims employment. The check is used on every piece of wording written for the
// trial state; a confirmed hire is the only place those words belong.
export const claimsEmployment = (value: string): boolean =>
  /\b(employ\w*|hired|our new hire|on the payroll)\b/i.test(value);
