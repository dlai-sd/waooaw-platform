'use client';

// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R007
// Implements: work-contracts/WC-204-demo-walk-defects-and-landing-polish.md WC204-R002
// Implements: architecture/reference/ux/customer-portal-appearance-account-amendment.md N4
// Constitutional basis: C-001 (Human Override), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { useState, type CSSProperties } from 'react';
import { EditSurface } from '@/components/system/EditSurface';
import type { Messages } from '@/lib/i18n';
import { accentPresets, layoutOptions, readCookieLook, skinIds, skinNames, type SavedLook } from '@/lib/skin';
import { Choice, commit, type LookMessages } from './SkinControls';

export type WelcomeMessages = LookMessages &
  Pick<
    Messages,
    'stepBack' | 'stepCounter' | 'stepNext' | 'welcomeDone' | 'welcomeHelp' | 'welcomeSkip' | 'welcomeTitle'
  >;

const steps = 3;

// Offered once, to a person who has not chosen how the portal looks. Three short steps on the shared edit surface, in
// the person's own layout. Every choice applies at once, nothing is required, and skipping is always one press away.
export function LookWelcome({ messages, onFinish }: { messages: WelcomeMessages; onFinish: () => void }) {
  const [step, setStep] = useState(0);
  const [look, setLook] = useState<SavedLook>(() => readCookieLook(document.cookie));

  function change(next: Partial<SavedLook>) {
    commit({
      skin: next.skin ?? look.skin,
      palette: next.palette ?? look.palette,
      density: look.density,
      reduceMotion: look.reduceMotion,
      layout: { ...look.layout, ...next.layout },
    });
    setLook(readCookieLook(document.cookie));
  }

  const last = step === steps - 1;
  return (
    <EditSurface closeLabel={messages.welcomeSkip} onClose={onFinish} title={messages.welcomeTitle}>
      <div className="look-welcome skin-studio">
        <p>{messages.welcomeHelp}</p>
        {step === 0 ? (
          <fieldset>
            <legend>{messages.skinPicker}</legend>
            <div className="skin-row">
              {skinIds.map((id) => (
                <button
                  aria-pressed={look.skin === id}
                  key={id}
                  onClick={() => change({ skin: id, palette: {} })}
                  type="button"
                >
                  {skinNames[id]}
                </button>
              ))}
            </div>
          </fieldset>
        ) : null}
        {step === 1 ? (
          <fieldset>
            <legend>{messages.accentColour}</legend>
            <div className="skin-row">
              {accentPresets.map((preset, index) => (
                <button
                  aria-label={`${messages.accentOption} ${index + 1}`}
                  aria-pressed={look.palette.accent === preset.value}
                  className="skin-swatch"
                  key={preset.id}
                  onClick={() => change({ palette: { ...look.palette, accent: preset.value } })}
                  style={{ '--swatch': preset.value } as CSSProperties}
                  type="button"
                />
              ))}
            </div>
          </fieldset>
        ) : null}
        {step === 2 ? (
          <>
            <Choice
              label={messages.dockLabel}
              labels={{ right: messages.dockRight, bottom: messages.dockBottom }}
              onPick={(dock) => change({ layout: { ...look.layout, dock } })}
              options={layoutOptions.dock}
              selected={look.layout.dock}
            />
            <Choice
              label={messages.editLabel}
              labels={{ panel: messages.editPanel, modal: messages.editModal, inline: messages.editInline }}
              onPick={(edit) => change({ layout: { ...look.layout, edit } })}
              options={layoutOptions.edit}
              selected={look.layout.edit}
            />
          </>
        ) : null}
        <div className="section-steps-bar">
          <button disabled={step === 0} onClick={() => setStep(step - 1)} type="button">
            {messages.stepBack}
          </button>
          <p aria-live="polite">
            {messages.stepCounter.replace('{current}', String(step + 1)).replace('{total}', String(steps))}
          </p>
          <button onClick={onFinish} type="button">
            {messages.welcomeSkip}
          </button>
          <button onClick={() => (last ? onFinish() : setStep(step + 1))} type="button">
            {last ? messages.welcomeDone : messages.stepNext}
          </button>
        </div>
      </div>
    </EditSurface>
  );
}
