'use client';

// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004, WC200-R008
// Implements: architecture/reference/ux/customer-portal-skin-amendment.md A1, A2, A7
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { Palette as PaletteIcon } from 'lucide-react';
import Link from 'next/link';
import { useEffect, useRef, useState, type CSSProperties } from 'react';
import type { Messages } from '@/lib/i18n';
import { resolveTheme } from '@/lib/preferences';
import {
  accentPresets,
  applyAppearance,
  paletteCorners,
  paletteDepths,
  palettePulses,
  paletteTones,
  skinIds,
  skinNames,
  writeAppearanceCookies,
  type Palette,
  type SkinId,
} from '@/lib/skin';

export type SkinMessages = Pick<
  Messages,
  | 'accentColour'
  | 'accentOption'
  | 'appearanceHelp'
  | 'appearanceTitle'
  | 'cornersLabel'
  | 'cornersRound'
  | 'cornersSharp'
  | 'cornersSoft'
  | 'customColour'
  | 'depthFlat'
  | 'depthLabel'
  | 'depthRich'
  | 'moreAppearance'
  | 'paletteHelp'
  | 'paletteReset'
  | 'paletteTitle'
  | 'pulseLabel'
  | 'pulseOff'
  | 'pulseOn'
  | 'skinPicker'
  | 'surfaceTone'
  | 'toneCool'
  | 'toneInk'
  | 'toneNeutral'
  | 'toneWarm'
>;

type State = { skin: SkinId; palette: Palette };

const changeEvent = 'waooaw:appearance';

// Changes are applied to the shell in place, so nothing reloads; the cookies carry the choice to the next server render.
function commit(next: State) {
  const shell = document.querySelector<HTMLElement>('.app-shell-customer');
  if (shell) applyAppearance(shell, { ...next, theme: resolveTheme(document.documentElement.dataset.theme) });
  writeAppearanceCookies(next.skin, next.palette);
  window.dispatchEvent(new CustomEvent<State>(changeEvent, { detail: next }));
}

function useAppearance(initial: State) {
  const [state, setState] = useState<State>(initial);
  useEffect(() => {
    function sync(event: Event) {
      setState((event as CustomEvent<State>).detail);
    }
    window.addEventListener(changeEvent, sync);
    return () => window.removeEventListener(changeEvent, sync);
  }, []);
  return {
    ...state,
    // Choosing a skin starts from that skin's own look, so the palette is cleared.
    chooseSkin: (skin: SkinId) => commit({ skin, palette: {} }),
    patch: (change: Palette) => commit({ skin: state.skin, palette: { ...state.palette, ...change } }),
    reset: () => commit({ skin: state.skin, palette: {} }),
  };
}

export function SkinQuickSwitch({ messages, initial }: { messages: SkinMessages; initial: State }) {
  const { skin, chooseSkin } = useAppearance(initial);
  const drawer = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    function dismiss(event: PointerEvent) {
      const element = drawer.current;
      if (element?.open && event.target instanceof Node && !element.contains(event.target)) element.open = false;
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape' && drawer.current?.open) drawer.current.open = false;
    }
    document.addEventListener('pointerdown', dismiss);
    window.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('pointerdown', dismiss);
      window.removeEventListener('keydown', closeOnEscape);
    };
  }, []);
  return (
    <details className="skin-quick" ref={drawer}>
      <summary aria-label={messages.skinPicker} className="icon-command" title={messages.skinPicker}>
        <PaletteIcon aria-hidden="true" size={20} />
      </summary>
      <div>
        {skinIds.map((id) => (
          <button aria-pressed={skin === id} key={id} onClick={() => chooseSkin(id)} type="button">
            {skinNames[id]}
          </button>
        ))}
        <Link href="/settings">{messages.moreAppearance}</Link>
      </div>
    </details>
  );
}

export function SkinStudio({ messages, initial }: { messages: SkinMessages; initial: State }) {
  const { skin, palette, chooseSkin, patch, reset } = useAppearance(initial);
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
  return (
    <section aria-labelledby="skin-studio-title" className="skin-studio">
      <div>
        <h2 id="skin-studio-title">{messages.appearanceTitle}</h2>
        <p>{messages.appearanceHelp}</p>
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
      <div>
        <button onClick={reset} type="button">
          {messages.paletteReset}
        </button>
      </div>
    </section>
  );
}

function Choice<T extends string>({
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
