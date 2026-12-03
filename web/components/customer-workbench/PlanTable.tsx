'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002, R003, R013
// Constitutional basis: C-001, C-042, C-063

import type { ReactNode } from 'react';
import { trustMark, trustOf } from '@/lib/workbench/grammar';
import type { Counts, WeekDay, WeekRow } from '@/lib/workbench/types';

export function StatusCounts({
  counts,
  onOpen,
}: { counts: Counts; onOpen: (key: 'events' | 'themes' | 'posts' | 'perf') => void }) {
  const rows: { key: 'events' | 'themes' | 'posts' | 'perf'; label: string; value: string }[] = [
    { key: 'events', label: 'Events', value: counts.events },
    { key: 'themes', label: 'Themes', value: counts.themes },
    { key: 'posts', label: 'Posts', value: counts.posts },
    { key: 'perf', label: 'Performance', value: counts.performance },
  ];
  return (
    <section aria-label="Status" className="wb-status">
      {rows.map((row) => (
        <button className="wb-count" key={row.key} onClick={() => onOpen(row.key)} type="button">
          <span>{row.label}</span>
          <span>{row.value}</span>
        </button>
      ))}
    </section>
  );
}

function DayStrip({ week, onOpen }: { week: WeekRow; onOpen: (pageId: string) => void }) {
  return (
    <div className="wb-strip">
      {week.days.map((day: WeekDay) => (
        <div className={`wb-day${day.inMonth ? '' : ' wb-day-out'}${day.today ? ' wb-day-today' : ''}`} key={day.date}>
          <p className="wb-day-name">
            {new Date(`${day.date}T00:00:00Z`).toLocaleDateString('en', { weekday: 'short', timeZone: 'UTC' })}{' '}
            {day.day}
            {day.today ? <span> · today</span> : null}
          </p>
          {day.inMonth
            ? day.events.map((event) => {
                const trust = trustOf(event);
                return (
                  <button
                    className={`wb-event wb-event-${trust}`}
                    key={event.itemId}
                    onClick={() => onOpen('events')}
                    title={`${event.title} · ${trust}`}
                    type="button"
                  >
                    <span aria-hidden="true">{trustMark(trust)} </span>
                    {event.title.replace(/^★\s*/, '')}
                  </button>
                );
              })
            : null}
          {day.inMonth
            ? day.posts.map(({ page, locked }) => (
                <button
                  className={`wb-post${locked ? ' wb-post-ok' : ''}`}
                  key={page.id}
                  onClick={() => onOpen(page.id)}
                  type="button"
                >
                  {page.title}
                  <span className="wb-visually-hidden"> {locked ? 'approved' : 'draft'}</span>
                </button>
              ))
            : null}
        </div>
      ))}
    </div>
  );
}

type TableProps = {
  weeks: WeekRow[];
  monthLabel: string;
  monthThemeTitle: string;
  monthGoal: string;
  monthEvents: string;
  monthStatus: string;
  selectedId: string | null;
  openWeek: number | null;
  onToggleWeek: (index: number) => void;
  onOpen: (pageId: string) => void;
  onShiftMonth: (by: number) => void;
};

// Month row, then one row per week; one week opens at a time into its Monday to Sunday strip.
export function PlanTable(props: TableProps) {
  const { weeks, selectedId } = props;
  const cell = (text: string, pageId: string | null) =>
    pageId ? (
      <button
        aria-current={selectedId === pageId ? 'true' : undefined}
        className="wb-link"
        onClick={() => props.onOpen(pageId)}
        title={text}
        type="button"
      >
        {text}
      </button>
    ) : (
      <span>{text}</span>
    );
  return (
    <section aria-label="Plan" className="wb-plan">
      <table className="wb-table">
        <thead>
          <tr>
            <th scope="col">Month</th>
            <th scope="col">Events</th>
            <th scope="col">Theme</th>
            <th scope="col">Goal</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          <tr className="wb-row-month">
            <th scope="row">
              <button
                aria-label="Previous month"
                className="wb-mini"
                onClick={() => props.onShiftMonth(-1)}
                type="button"
              >
                ‹
              </button>
              {props.monthLabel}
              <button aria-label="Next month" className="wb-mini" onClick={() => props.onShiftMonth(1)} type="button">
                ›
              </button>
            </th>
            <td>{cell(props.monthEvents, 'events')}</td>
            <td>{cell(props.monthThemeTitle, props.monthThemeTitle === '–' ? null : 'theme-month')}</td>
            <td>{cell(props.monthGoal, props.monthGoal === '–' ? null : 'goals')}</td>
            <td>{props.monthStatus}</td>
          </tr>
          {weeks.map((week) => (
            <WeekRows key={week.index} week={week} {...props} cell={cell} />
          ))}
        </tbody>
      </table>
    </section>
  );
}

function WeekRows({
  week,
  openWeek,
  onToggleWeek,
  onOpen,
  cell,
}: TableProps & { week: WeekRow; cell: (text: string, pageId: string | null) => ReactNode }) {
  const open = openWeek === week.index;
  return (
    <>
      <tr className="wb-row-week">
        <th scope="row">
          <button aria-expanded={open} className="wb-toggle" onClick={() => onToggleWeek(week.index)} type="button">
            {open ? '▾' : '▸'} {week.label}
          </button>
        </th>
        <td>{cell(week.eventsText, 'events')}</td>
        <td>{cell(week.themeTitle, week.themeId)}</td>
        <td>{cell(week.goal, week.themeId && week.goal !== '–' ? 'goals' : null)}</td>
        <td>
          <span className={`wb-state wb-state-${week.statusTone}`}>{week.statusText}</span>
        </td>
      </tr>
      {open ? (
        <tr className="wb-row-strip">
          <td colSpan={5}>
            <DayStrip onOpen={onOpen} week={week} />
          </td>
        </tr>
      ) : null}
    </>
  );
}
