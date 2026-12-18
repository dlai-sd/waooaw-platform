'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7; ai-native-trial-end-hire-and-handoff-build-pack.md §6.6 (WC220-R029, WC220-R034)
// Constitutional basis: C-001, C-059, C-101

import { CalendarRange, Eye, Hammer, Minus } from 'lucide-react';
import type { ReactNode } from 'react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import type { CardPackage } from '@/lib/native-conversation/packages';
import type { PlanData, TrackLevel } from '@/lib/native-conversation/trial-outputs';
import { likelihoodWord } from '@/lib/native-conversation/words';

type Props = {
  copy: NativeCopy;
  locale: string;
  data: PlanData;
  packages?: readonly CardPackage[];
  // After payment the plan waits for the explicit confirmation turn: the title says so.
  approving: boolean;
  confirmed: boolean;
  pointedId: string | null;
  onPoint: (targetId: string, label: string) => void;
  // The confirmation turn, drawn under the plan when one is waiting (R034).
  children?: ReactNode;
};

function monthName(value: string, locale: string): string {
  const date = new Date(`${value}-01T00:00:00Z`);
  if (!value || Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat(locale, { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(date);
}

const LEVEL_ICON = { ACTING: Hammer, WATCHING: Eye, OFF: Minus } as const;
const levelWord = (copy: NativeCopy, level: TrackLevel) =>
  level === 'ACTING' ? copy.trackActing : level === 'WATCHING' ? copy.trackWatching : copy.trackOff;

// "Our 90 days". A proposal until we confirm it in the conversation; nothing here locks a goal in a trial and no number is
// promised. It shows the goal line, the tracks (each can be pointed at, R013; its point target is its profile dimension), what we
// need from us and the recommended package in words, with the benchmark note when the declaration carries one.
export function PlanPanel({
  copy,
  locale,
  data,
  packages = [],
  approving,
  confirmed,
  pointedId,
  onPoint,
  children,
}: Props) {
  const heading = approving ? copy.planApproveTitle : data.title || copy.planTitle;
  const pick = data.recommendation?.packages.find((item) => item.pick);
  const pickName = pick
    ? (packages.find((item) => item.packageCode === pick.packageCode)?.displayName ?? pick.displayName)
    : '';
  const pickFit = pick ? (pick.fitWord ? likelihoodWord(copy, pick.fitWord) : pick.fitText) : '';
  const pickWhy = pick?.why.length ? pick.why : (data.recommendation?.why ?? []);
  return (
    <section aria-labelledby="nt-plan-h" className={`nt-card-panel nt-plan${confirmed ? ' ok' : ''}`}>
      <header className="nt-plan-head">
        {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
        <i aria-hidden="true" className="nt-ci">
          <CalendarRange size={22} />
        </i>
        <div>
          <h2 id="nt-plan-h">{heading}</h2>
          <span className={`nt-chip ${confirmed ? 'ok' : 'ask'}`}>
            {confirmed ? copy.planConfirmed : copy.planProposal}
          </span>
        </div>
      </header>
      <dl className="nt-plan-dl">
        {data.goalLine ? (
          <div className="wide">
            <dt>{copy.planGoal}</dt>
            <dd>
              <b>{data.goalLine}</b>
              {data.horizon ? ` · ${copy.planHorizon} ${data.horizon}` : ''}
            </dd>
          </div>
        ) : null}
      </dl>
      {data.tracks.length ? (
        <>
          <h3 className="nt-plan-h3">{copy.planTracks}</h3>
          <ul aria-label={copy.planTracks} className="nt-tracks">
            {data.tracks.map((track) => {
              const Icon = LEVEL_ICON[track.level];
              const label = fillCopy(copy.pointTrack, { track: track.label });
              const level = levelWord(copy, track.level);
              return (
                <li key={track.trackRef}>
                  <button
                    aria-label={`${label}. ${level}`}
                    aria-pressed={pointedId === track.targetId}
                    className={`nt-track ${track.level.toLowerCase()}`}
                    onClick={() => onPoint(track.targetId, label)}
                    type="button"
                  >
                    <Icon aria-hidden="true" size={18} />
                    <span>
                      <b>{track.label}</b>
                      <small>{track.reasonText || level}</small>
                    </span>
                    <em>{level}</em>
                  </button>
                </li>
              );
            })}
          </ul>
        </>
      ) : null}
      {data.curve.length ? (
        <>
          <h3 className="nt-plan-h3">{copy.planCurve}</h3>
          <ol className="nt-curve">
            {data.curve.map((entry) => (
              <li key={entry.key}>
                <b>{monthName(entry.month, locale) || fillCopy(copy.planMonthN, { n: entry.monthIndex })}</b>
                {entry.seasonText ? <span>{entry.seasonText}</span> : null}
              </li>
            ))}
          </ol>
        </>
      ) : null}
      {data.needsFromUs.length ? (
        <>
          <h3 className="nt-plan-h3">{copy.planNeeds}</h3>
          <ul className="nt-plan-list">
            {data.needsFromUs.map((need) => (
              <li key={need}>{need}</li>
            ))}
          </ul>
        </>
      ) : null}
      {data.levers.length ? (
        <>
          <h3 className="nt-plan-h3">{copy.planLevers}</h3>
          <ul className="nt-plan-list">
            {data.levers.map((lever) => (
              <li key={lever}>{lever}</li>
            ))}
          </ul>
        </>
      ) : null}
      {pickName ? (
        <p className="nt-plan-pick">
          {copy.recTitle}: <b>{pickName}</b>
          {pickFit ? ` · ${pickFit}` : ''}
          {pickWhy.length ? ` · ${pickWhy.join(' · ')}` : ''}
        </p>
      ) : null}
      {data.benchmarkNote ? <p className="nt-hint nt-bench">{data.benchmarkNote}</p> : null}
      <p className="nt-hint">
        {confirmed ? '' : approving ? copy.planApproveNote : copy.planProposalNote}
        {data.calibrationText || copy.planCalibrating ? ` ${data.calibrationText || copy.planCalibrating}` : ''}
      </p>
      {children}
    </section>
  );
}
