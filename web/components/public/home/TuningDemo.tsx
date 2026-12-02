'use client';

// Implements: architecture/reference/ux/public-home-theme-amendment.md (A7); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R005
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { Pause, Play } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { deriveTuningWeek, type HomeContent, type TuningState } from '@/lib/public-home-content';

type Mode = 'idle' | 'auto' | 'paused' | 'manual' | 'still';

const tickMilliseconds = 3200;

export function TuningDemo({ content }: { content: HomeContent['steer'] }) {
  const [state, setState] = useState<TuningState>(content.presets[0]);
  const [mode, setMode] = useState<Mode>('idle');
  const panel = useRef<HTMLDivElement>(null);
  const preset = useRef(0);
  const held = useRef(false);

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setMode('still');
      return;
    }
    const node = panel.current;
    if (!node || typeof IntersectionObserver === 'undefined') return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        observer.disconnect();
        setMode((current) => (current === 'idle' ? 'auto' : current));
      },
      { threshold: 0.5 }
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (mode !== 'auto') return;
    const timer = window.setInterval(() => {
      if (held.current) return;
      preset.current = (preset.current + 1) % content.presets.length;
      setState(content.presets[preset.current]);
    }, tickMilliseconds);
    return () => window.clearInterval(timer);
  }, [mode, content.presets]);

  function takeOver() {
    setMode((current) => (current === 'auto' || current === 'paused' || current === 'idle' ? 'manual' : current));
  }

  function setGoal(goal: number) {
    takeOver();
    setState((current) => ({ ...current, goal }));
  }

  function setAsk(ask: number) {
    takeOver();
    setState((current) => ({ ...current, ask }));
  }

  function toggleSkill(skill: number) {
    takeOver();
    setState((current) => ({
      ...current,
      skills: current.skills.includes(skill)
        ? current.skills.filter((value) => value !== skill)
        : [...current.skills, skill].sort(),
    }));
  }

  const rows = deriveTuningWeek(state, content);
  const note =
    mode === 'manual'
      ? content.controlNote
      : mode === 'still' || mode === 'paused'
        ? content.reducedNote
        : content.autoNote;
  const canPause = mode === 'auto' || mode === 'paused';

  return (
    <section
      aria-label={content.panelLabel}
      className="pm-tune"
      onBlur={() => {
        held.current = false;
      }}
      onFocus={() => {
        held.current = true;
      }}
      onKeyDown={takeOver}
      onPointerDown={takeOver}
      onPointerEnter={() => {
        held.current = true;
      }}
      onPointerLeave={() => {
        held.current = false;
      }}
      ref={panel}
    >
      <div className="pm-tune-head">
        <b>{content.professional}</b>
        {canPause ? (
          <button
            aria-label={mode === 'paused' ? content.resume : content.pause}
            className="pm-icon-button"
            onClick={() => setMode(mode === 'paused' ? 'auto' : 'paused')}
            type="button"
          >
            {mode === 'paused' ? <Play aria-hidden="true" size={18} /> : <Pause aria-hidden="true" size={18} />}
          </button>
        ) : (
          <span aria-hidden="true" className="pm-icon-button-space" />
        )}
        <p className="pm-tune-note">{note}</p>
      </div>

      <fieldset>
        <legend>{content.goalLabel}</legend>
        <div className="pm-segment">
          {content.goals.map((label, index) => (
            <button aria-pressed={state.goal === index} key={label} onClick={() => setGoal(index)} type="button">
              {label}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend>{content.skillsLabel}</legend>
        <div className="pm-toggles">
          {content.skills.map((label, index) => (
            <label key={label}>
              <input checked={state.skills.includes(index)} onChange={() => toggleSkill(index)} type="checkbox" />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend>{content.askLabel}</legend>
        <div className="pm-segment">
          {content.asks.map((label, index) => (
            <button aria-pressed={state.ask === index} key={label} onClick={() => setAsk(index)} type="button">
              {label}
            </button>
          ))}
        </div>
      </fieldset>

      <div className="pm-week" aria-live={mode === 'manual' ? 'polite' : 'off'}>
        <p>{content.weekLabel}</p>
        <ul>
          {rows.map((row) => (
            <li data-empty={row.status === 'empty'} key={row.text}>
              <span>{row.text}</span>
              {row.status === 'empty' ? null : (
                <span className="pm-status" data-status={row.status}>
                  {row.status === 'ask' ? content.needsYes : content.goesAhead}
                </span>
              )}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
