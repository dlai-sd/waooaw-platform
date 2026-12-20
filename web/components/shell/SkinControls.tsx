'use client';

// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004, WC200-R008
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R002, WC201-R003, WC201-R004, WC201-R005, WC201-R009
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001, WC202-R002
// Implements: architecture/reference/ux/customer-portal-layout-amendment.md L1, L2, L3, L6
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M1
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { SlidersHorizontal, X } from 'lucide-react';
import { useEffect, useRef, useState, type CSSProperties } from 'react';
import type { Messages } from '@/lib/i18n';
import { resolveTheme } from '@/lib/preferences';
import {
  accentPresets,
  applyAppearance,
  densities,
  paletteCorners,
  paletteDepths,
  palettePulses,
  paletteTones,
  skinIds,
  skinNames,
  writeAppearanceCookies,
  type Density,
  type Palette,
  type SkinId,
  type Layout,
  appearanceEvent,
  defaultLayout,
  layoutOptions,
} from '@/lib/skin';
import { ExperienceControls } from './ExperienceControls';

export type LookMessages = Pick<
  Messages,
  | 'accentColour'
  | 'accentOption'
  | 'closeLabel'
  | 'cornersLabel'
  | 'cornersRound'
  | 'cornersSharp'
  | 'cornersSoft'
  | 'customColour'
  | 'darkTheme'
  | 'densityAuto'
  | 'densityComfortable'
  | 'densityCompact'
  | 'densityLabel'
  | 'depthFlat'
  | 'depthLabel'
  | 'depthRich'
  | 'dockBottom'
  | 'dockLabel'
  | 'dockRight'
  | 'editInline'
  | 'editLabel'
  | 'editModal'
  | 'editPanel'
  | 'language'
  | 'layoutHelp'
  | 'layoutLabel'
  | 'lightTheme'
  | 'lookAndFeel'
  | 'lookAndFeelHelp'
  | 'motionLabel'
  | 'motionNormal'
  | 'motionReduce'
  | 'paletteHelp'
  | 'paletteReset'
  | 'paletteTitle'
  | 'pulseLabel'
  | 'pulseOff'
  | 'pulseOn'
  | 'sectionsSteps'
  | 'sectionsStyleLabel'
  | 'sectionsTabs'
  | 'skinPicker'
  | 'surfaceTone'
  | 'toneCool'
  | 'toneInk'
  | 'toneNeutral'
  | 'toneWarm'
  | 'voiceAgent'
  | 'voiceBoth'
  | 'voiceGuide'
  | 'voiceLabel'
>;

export type LookState = {
  skin: SkinId;
  palette: Palette;
  density?: Density;
  reduceMotion?: boolean;
  layout?: Partial<Layout>;
};

const changeEvent = appearanceEvent;

// Changes are applied to the signed-in shell in place, so nothing reloads; the cookies carry the choice to the next
// server render.
export function commit(next: LookState) {
  const shell = document.querySelector<HTMLElement>('.app-shell[data-skin]');
  if (shell) applyAppearance(shell, { ...next, theme: resolveTheme(document.documentElement.dataset.theme) });
  writeAppearanceCookies(next);
  window.dispatchEvent(new CustomEvent<LookState>(changeEvent, { detail: next }));
}

function useLook(initial: LookState) {
  const [state, setState] = useState<LookState>(initial);
  const latest = useRef(state);
  latest.current = state;
  useEffect(() => {
    function sync(event: Event) {
      // A top-bar button changes the layout alone, so the event may carry only that part.
      setState((current) => ({ ...current, ...(event as CustomEvent<Partial<LookState>>).detail }));
    }
    window.addEventListener(changeEvent, sync);
    // The accent, ink and button-text colours depend on the theme, so a theme change recomputes them at once.
    const watcher = new MutationObserver(() => {
      const shell = document.querySelector<HTMLElement>('.app-shell[data-skin]');
      if (shell) {
        applyAppearance(shell, { ...latest.current, theme: resolveTheme(document.documentElement.dataset.theme) });
      }
    });
    watcher.observe(document.documentElement, { attributeFilter: ['data-theme'], attributes: true });
    return () => {
      window.removeEventListener(changeEvent, sync);
      watcher.disconnect();
    };
  }, []);
  return {
    ...state,
    // Choosing a skin starts from that skin's own look, so the palette is cleared. Density and motion stay.
    chooseSkin: (skin: SkinId) => commit({ ...state, skin, palette: {} }),
    patch: (change: Palette) => commit({ ...state, palette: { ...state.palette, ...change } }),
    reset: () => commit({ ...state, palette: {} }),
    setDensity: (density: Density | undefined) => commit({ ...state, density }),
    setMotion: (reduceMotion: boolean) => commit({ ...state, reduceMotion }),
    setLayout: (change: Partial<Layout>) =>
      commit({ ...state, layout: { ...defaultLayout, ...state.layout, ...change } }),
  };
}

// The one panel for how the portal looks. It is the left-menu popover and a section of Settings.
export function LookAndFeelPanel({
  messages,
  initial,
  showLanguage = true,
}: { messages: LookMessages; initial: LookState; showLanguage?: boolean }) {
  const { skin, palette, density, reduceMotion, layout, chooseSkin, patch, reset, setDensity, setMotion, setLayout } =
    useLook(initial);
  const chosen = { ...defaultLayout, ...layout };
  const presetChosen = accentPresets.some((preset) => preset.value === palette.accent);
  const toneLabels = {
    neutral: messages.toneNeutral,
    cool: messages.toneCool,
    warm: messages.toneWarm,
    ink: messages.toneInk,
  };
  const cornerLabels = { sharp: messages.cornersSharp, soft: messages.cornersSoft, round: messages.cornersRound };
  const depthLabels = { flat: messages.depthFlat, rich: messages.depthRich };
  const pulseLabels = { on: messages.pulseOn, off: messages.pulseOff };
  const densityLabels: Record<Density, string> = {
    comfortable: messages.densityComfortable,
    compact: messages.densityCompact,
  };
  return (
    <section aria-labelledby="look-title" className="skin-studio">
      <div>
        <h2 id="look-title">{messages.lookAndFeel}</h2>
        <p>{messages.lookAndFeelHelp}</p>
      </div>
      <fieldset>
        <legend>{messages.skinPicker}</legend>
        <div className="skin-row">
          {skinIds.map((id) => (
            <button aria-pressed={skin === id} key={id} onClick={() => chooseSkin(id)} type="button">
              {skinNames[id]}
            </button>
          ))}
        </div>
      </fieldset>
      <ExperienceControls messages={messages} showLanguage={showLanguage} />
      <div>
        <h3>{messages.paletteTitle}</h3>
        <p>{messages.paletteHelp}</p>
      </div>
      <fieldset>
        <legend>{messages.accentColour}</legend>
        <div className="skin-row">
          {accentPresets.map((preset, index) => (
            <button
              aria-label={`${messages.accentOption} ${index + 1}`}
              aria-pressed={palette.accent === preset.value}
              className="skin-swatch"
              key={preset.id}
              onClick={() => patch({ accent: preset.value })}
              style={{ '--swatch': preset.value } as CSSProperties}
              type="button"
            />
          ))}
          <label className="skin-custom" data-active={Boolean(palette.accent) && !presetChosen}>
            <input
              aria-label={messages.customColour}
              onChange={(event) => patch({ accent: event.target.value.toLowerCase() })}
              type="color"
              value={palette.accent ?? '#1a66c2'}
            />
            <span>{messages.customColour}</span>
          </label>
        </div>
      </fieldset>
      <Choice
        label={messages.surfaceTone}
        labels={toneLabels}
        onPick={(tone) => patch({ tone })}
        options={paletteTones}
        selected={palette.tone}
      />
      <Choice
        label={messages.cornersLabel}
        labels={cornerLabels}
        onPick={(corners) => patch({ corners })}
        options={paletteCorners}
        selected={palette.corners}
      />
      <Choice
        label={messages.depthLabel}
        labels={depthLabels}
        onPick={(depth) => patch({ depth })}
        options={paletteDepths}
        selected={palette.depth}
      />
      <Choice
        label={messages.pulseLabel}
        labels={pulseLabels}
        onPick={(pulse) => patch({ pulse })}
        options={palettePulses}
        selected={palette.pulse}
      />
      <fieldset>
        <legend>{messages.densityLabel}</legend>
        <div className="skin-row">
          <button aria-pressed={density === undefined} onClick={() => setDensity(undefined)} type="button">
            {messages.densityAuto}
          </button>
          {densities.map((option) => (
            <button aria-pressed={density === option} key={option} onClick={() => setDensity(option)} type="button">
              {densityLabels[option]}
            </button>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend>{messages.motionLabel}</legend>
        <div className="skin-row">
          <button aria-pressed={!reduceMotion} onClick={() => setMotion(false)} type="button">
            {messages.motionNormal}
          </button>
          <button aria-pressed={Boolean(reduceMotion)} onClick={() => setMotion(true)} type="button">
            {messages.motionReduce}
          </button>
        </div>
      </fieldset>
      <div>
        <h3>{messages.layoutLabel}</h3>
        <p>{messages.layoutHelp}</p>
      </div>
      <Choice
        label={messages.dockLabel}
        labels={{ right: messages.dockRight, bottom: messages.dockBottom }}
        onPick={(dock) => setLayout({ dock })}
        options={layoutOptions.dock}
        selected={chosen.dock}
      />
      <Choice
        label={messages.editLabel}
        labels={{ panel: messages.editPanel, modal: messages.editModal, inline: messages.editInline }}
        onPick={(edit) => setLayout({ edit })}
        options={layoutOptions.edit}
        selected={chosen.edit}
      />
      <Choice
        label={messages.voiceLabel}
        labels={{ both: messages.voiceBoth, agent: messages.voiceAgent, guide: messages.voiceGuide }}
        onPick={(voice) => setLayout({ voice })}
        options={layoutOptions.voice}
        selected={chosen.voice}
      />
      <Choice
        label={messages.sectionsStyleLabel}
        labels={{ tabs: messages.sectionsTabs, steps: messages.sectionsSteps }}
        onPick={(sections) => setLayout({ sections })}
        options={layoutOptions.sections}
        selected={chosen.sections}
      />
      <div>
        <button onClick={reset} type="button">
          {messages.paletteReset}
        </button>
      </div>
    </section>
  );
}

export function Choice<T extends string>({
  label,
  labels,
  onPick,
  options,
  selected,
}: {
  label: string;
  labels: Record<T, string>;
  onPick: (value: T) => void;
  options: readonly T[];
  selected: T | undefined;
}) {
  return (
    <fieldset>
      <legend>{label}</legend>
      <div className="skin-row">
        {options.map((option) => (
          <button aria-pressed={selected === option} key={option} onClick={() => onPick(option)} type="button">
            {labels[option]}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

// The last entry of the left menu. One button opens the one panel.
export function LookAndFeelMenu({ messages, initial }: { messages: LookMessages; initial: LookState }) {
  const [open, setOpen] = useState(false);
  const holder = useRef<HTMLDivElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    function dismiss(event: PointerEvent) {
      if (holder.current && event.target instanceof Node && !holder.current.contains(event.target)) setOpen(false);
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape') return;
      setOpen(false);
      opener.current?.focus();
    }
    document.addEventListener('pointerdown', dismiss);
    window.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('pointerdown', dismiss);
      window.removeEventListener('keydown', closeOnEscape);
    };
  }, [open]);
  return (
    <div className="look-menu" ref={holder}>
      <button
        aria-expanded={open}
        aria-haspopup="dialog"
        className="look-menu-button"
        onClick={() => setOpen((value) => !value)}
        ref={opener}
        title={messages.lookAndFeel}
        type="button"
      >
        <SlidersHorizontal aria-hidden="true" size={20} />
        <span>{messages.lookAndFeel}</span>
      </button>
      {open ? (
        <dialog aria-label={messages.lookAndFeel} className="look-menu-panel" open>
          <button
            aria-label={messages.closeLabel}
            className="look-menu-close icon-command"
            onClick={() => {
              setOpen(false);
              opener.current?.focus();
            }}
            type="button"
          >
            <X aria-hidden="true" size={18} />
          </button>
          <LookAndFeelPanel initial={initial} messages={messages} />
        </dialog>
      ) : null}
    </div>
  );
}
