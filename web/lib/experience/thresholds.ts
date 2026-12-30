// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01 (CSA-A10, ADD-35)
// Constitutional basis: C-059

// The Founder-accepted measures. They are constants for the measured task set; the web computes no score from them.
export const EXPERIENCE_THRESHOLDS = {
  maxTapsToProfessional: 2,
  reviewMedianSeconds: 30,
  reviewP90Seconds: 60,
  maxReaskedAcrossChannels: 0,
} as const;

export type TaskSample = { taps: number; reviewSeconds: number; reasked: number };

const percentile = (sorted: number[], p: number): number => {
  if (sorted.length === 0) return Number.NaN;
  const index = Math.min(sorted.length - 1, Math.ceil(p * sorted.length) - 1);
  return sorted[Math.max(0, index)];
};

// Pure check used by tests and by recorded task evidence. An empty sample set passes nothing.
export function meetsThresholds(samples: readonly TaskSample[]): { ok: boolean; failures: string[] } {
  if (samples.length === 0) return { ok: false, failures: ['no samples recorded'] };
  const failures: string[] = [];
  if (samples.some((sample) => sample.taps > EXPERIENCE_THRESHOLDS.maxTapsToProfessional))
    failures.push('taps to the professional');
  const review = samples.map((sample) => sample.reviewSeconds).sort((a, b) => a - b);
  if (percentile(review, 0.5) > EXPERIENCE_THRESHOLDS.reviewMedianSeconds) failures.push('review median');
  if (percentile(review, 0.9) > EXPERIENCE_THRESHOLDS.reviewP90Seconds) failures.push('review p90');
  if (samples.some((sample) => sample.reasked > EXPERIENCE_THRESHOLDS.maxReaskedAcrossChannels))
    failures.push('re-asking across channels');
  return { ok: failures.length === 0, failures };
}
