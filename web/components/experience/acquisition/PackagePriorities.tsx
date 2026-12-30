'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S08 (M03-A07-02, P02-A05-01)
// Constitutional basis: C-001, C-059, C-063, C-101

import type { AcquisitionCopy } from '@/lib/experience/acquisition/copy';
import { fillCopy } from '@/lib/native-conversation/copy';
import type { PlanData, TrackLevel } from '@/lib/native-conversation/trial-outputs';
import './acquisition.css';

const levelLine = (copy: AcquisitionCopy, level: TrackLevel): string =>
  level === 'ACTING' ? copy.prioritiesActing : level === 'WATCHING' ? copy.prioritiesWatching : copy.prioritiesOff;

// The priorities the current package can cover, as the plan declaration already counted them from this month's package units
// (Acting, Watching or Off). Nothing is ranked, counted or promised here; each priority can be pointed at like any plan track,
// and one the package does not cover says so in the server's words.
export function PackagePriorities({
  copy,
  plan,
  pointedId,
  onPoint,
}: {
  copy: AcquisitionCopy;
  plan: PlanData | null;
  pointedId: string | null;
  onPoint: (targetId: string, label: string) => void;
}) {
  if (!plan?.tracks.length) return null;
  return (
    <section aria-label={copy.prioritiesTitle} className="xa-block" data-measure="priorities">
      <h3>{copy.prioritiesTitle}</h3>
      <ul>
        {plan.tracks.map((track) => {
          const line = levelLine(copy, track.level);
          return (
            <li data-level={track.level} key={track.trackRef}>
              <button
                aria-pressed={pointedId === track.targetId}
                onClick={() => onPoint(track.targetId, `${track.label}: ${track.levelText || line}`)}
                title={copy.dimensionPoint}
                type="button"
              >
                {track.label}
              </button>{' '}
              <span>{fillCopy(copy.prioritiesLine, { level: track.levelText || line })}</span>
              {track.reasonText ? <small> {track.reasonText}</small> : null}
            </li>
          );
        })}
      </ul>
      <p className="xa-note">{copy.prioritiesNote}</p>
    </section>
  );
}
