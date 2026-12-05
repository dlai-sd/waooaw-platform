// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R015
// Constitutional basis: C-042, C-048, C-049, C-051, C-063
// A preview of the digital marketing maturity score, worked out from the customer's own business lines by fixed rules.
// No model is called and nothing is spent or saved. Each score names the lines it used as evidence, and an area with no
// evidence is left unscored rather than guessed. The ten areas and the way they are combined follow the agent's own
// assessment (at least seven scored areas to publish; the average to one decimal place).
//
// Recorded exception to WC-174 R033 (no agent-specific rules in the platform), approved by the Founder on 2026-12-05 so the
// assessment can go live; the rules move into the agent's own operation when the platform can call it on demand.

export type MaturityRow = { id: string; label: string; score: number | null; evidence: string[] };

export type MaturityResult = {
  state: 'PUBLISHED' | 'IN_PROGRESS';
  auditScore: number | null;
  displayLevel: number | null;
  coverage: string;
  rows: MaturityRow[];
};

const AREAS: { id: string; label: string; match: RegExp }[] = [
  {
    id: 'BUSINESS_DIRECTION',
    label: 'Business direction',
    match: /goal|aspiration|outcome|vision|objective|target|offering|service|product|domain|special/i,
  },
  { id: 'ONLINE_PRESENCE', label: 'Online presence', match: /website|https?:|www\.|link|profile page/i },
  { id: 'SEARCH_VISIBILITY', label: 'Search visibility', match: /google|search|seo|listing|keyword|maps/i },
  {
    id: 'CONTENT_CONSISTENCY',
    label: 'Content consistency',
    match: /posting|post(?:s)? (?:a|per|each)|frequency|per week|a week|calendar|schedule/i,
  },
  {
    id: 'CUSTOMER_ENGAGEMENT',
    label: 'Customer engagement',
    match: /engage|comment|repl(?:y|ies)|respon|follower|community/i,
  },
  {
    id: 'LEAD_HANDLING',
    label: 'Lead handling',
    match: /lead|enquir|inquir|booking|appointment|whatsapp|call back/i,
  },
  {
    id: 'CUSTOMER_RETENTION',
    label: 'Customer retention',
    match: /retention|repeat|loyal|review|referral|returning/i,
  },
  { id: 'MEASUREMENT', label: 'Measurement', match: /analytics|measure|track|report|kpi|ga4|insight|result/i },
  {
    id: 'IMPROVEMENT_DISCIPLINE',
    label: 'Improvement discipline',
    match: /improv|experiment|a\/b|learn|feedback|monthly review/i,
  },
  {
    id: 'GOVERNANCE_AND_TRUST',
    label: 'Governance and trust',
    match: /\bpan\b|\bgst\b|registration|private limited|pvt|opc|llp|compliance|privacy|consent|licen[cs]e/i,
  },
];

const clamp = (value: number) => Math.max(1, Math.min(10, value));

/** Scores each area from the lines that mention it: no evidence, no score; each extra line adds two points. */
export function scoreMaturity(lines: string[], presentPlatforms: string[]): MaturityResult {
  const rows: MaturityRow[] = AREAS.map((area) => {
    const evidence = lines.filter((line) => area.match.test(line));
    if (area.id === 'ONLINE_PRESENCE') evidence.push(...presentPlatforms.map((name) => `${name}: present`));
    return {
      id: area.id,
      label: area.label,
      score: evidence.length ? clamp(2 + 2 * evidence.length) : null,
      evidence: evidence.slice(0, 4),
    };
  });
  const scored = rows.filter((row) => row.score !== null) as (MaturityRow & { score: number })[];
  const coverage = `${scored.length}/${rows.length}`;
  if (scored.length < 7) return { state: 'IN_PROGRESS', auditScore: null, displayLevel: null, coverage, rows };
  const average = scored.reduce((sum, row) => sum + row.score, 0) / scored.length;
  const auditScore = Math.round(average * 10 + Number.EPSILON) / 10;
  return { state: 'PUBLISHED', auditScore, displayLevel: Math.round(auditScore), coverage, rows };
}
