// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { Filter, Globe, Phone, ShieldCheck } from 'lucide-react';
import type { CSSProperties, ReactNode } from 'react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import { type CardPackage, componentLine, formatPrice, inclusionsOf } from '@/lib/native-conversation/packages';
import { formatDay } from '@/lib/native-conversation/trial';

// Neutral badges by position; what each stage is called comes from the agent's own capability signals.
const STAGE_ICONS = [Globe, ShieldCheck, Phone, Filter];

export type CardStage = { name: string; status?: string };
// The days left and the end date are billing's, read through the Business Platform; the card computes none of them (R031).
export type CardTrial = { daysLeft: number; endsOn?: string };

type Props = {
  copy: NativeCopy;
  locale: string;
  heading: string;
  businessName: string;
  stages: readonly CardStage[];
  packages: readonly CardPackage[];
  // The trial length the professional's own terms declare; the card writes no number of days.
  trialDays?: number;
  trial?: CardTrial;
  // 1 to 3, from the server's tab facts; absent on the marketplace.
  phase?: number;
  liveLine?: string;
  // The call to action: the delivered trial start on the marketplace, the workspace link on My agents.
  children?: ReactNode;
};

// The frozen card, built on the delivered portal card list: the business at the centre, the stages around it, the packages as an
// accordion and the three phases of the trial. Package names, prices and inclusions are the pricing source's (R064).
export function AgentTrialCard({
  copy,
  locale,
  heading,
  businessName,
  stages,
  packages,
  trialDays,
  trial,
  phase,
  liveLine,
  children,
}: Props) {
  const phases = [
    [copy.cardPhase1, copy.cardPhase1Note],
    [copy.cardPhase2, copy.cardPhase2Note],
    [copy.cardPhase3, copy.cardPhase3Note],
  ];
  const titleId = `nt-card-${heading.replace(/\W+/g, '-')}`;
  return (
    <section aria-labelledby={titleId} className="nt-offer">
      <header className="nt-offer-head">
        <h2 id={titleId}>{heading}</h2>
        {trial ? (
          <span className="nt-offer-chips">
            <span className="nt-offer-chip live">
              {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
              <i aria-hidden="true" />
              {copy.trialChip}
            </span>
            <span className="nt-offer-chip">
              {trial.endsOn ? `${fillCopy(copy.trialEndsOn, { date: formatDay(trial.endsOn, locale) })} · ` : ''}
              {trial.daysLeft === 1 ? copy.trialLeftOne : fillCopy(copy.trialLeft, { n: trial.daysLeft })}
            </span>
          </span>
        ) : null}
      </header>

      {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
      <div aria-label={copy.cardStages} className="nt-stage" role="group">
        <div className="nt-orb">
          <span className="nt-sphere-card">{businessName}</span>
          {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
          <p className="nt-live" role="status">
            {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
            <i aria-hidden="true" />
            {liveLine ?? copy.cardWhatsApp}
          </p>
        </div>
        <ul className="nt-tiles">
          {stages.slice(0, 4).map((stage, index) => {
            const Icon = STAGE_ICONS[index % STAGE_ICONS.length];
            return (
              <li className={`nt-tile t${index + 1}`} key={`${stage.name}-${index}`}>
                <span
                  aria-hidden="true"
                  className="nt-badge"
                  style={{ '--tint': `var(--color-puzzle-${index + 1})` } as CSSProperties}
                >
                  <Icon size={36} />
                </span>
                <b>{stage.name}</b>
                {stage.status ? <small>{stage.status}</small> : null}
              </li>
            );
          })}
        </ul>
      </div>

      <section aria-labelledby={`${titleId}-packages`} className="nt-packages">
        <div className="nt-trial-row">
          {children}
          {trialDays ? <h3>{fillCopy(copy.cardTitleTrial, { days: trialDays })}</h3> : null}
        </div>
        <h3 className="visually-hidden" id={`${titleId}-packages`}>
          {copy.cardPackages}
        </h3>
        {packages.length ? (
          <ul className="nt-pkg-list">
            {packages.map((item, index) => {
              const { includes, own } = inclusionsOf(packages[index - 1], item);
              return (
                <li className="nt-pkg" key={item.packageCode}>
                  <details name={`${titleId}-pkg`}>
                    <summary>
                      <span className="nt-pkg-top">
                        <span className="nt-pkg-head">
                          <b>{item.displayName}</b>
                          <span aria-hidden="true" className="nt-steps">
                            {packages.slice(0, index + 1).map((step) => (
                              <i key={step.packageCode} />
                            ))}
                          </span>
                        </span>
                        <span className="nt-price">
                          <strong>{formatPrice(item.priceInclGstPaise, locale)}</strong>
                          {copy.cardPerMonth}
                        </span>
                      </span>
                      <span aria-hidden="true" className="nt-chev" />
                    </summary>
                    <ul className="nt-inc">
                      {includes ? <li>{fillCopy(copy.cardIncludes, { name: includes })}</li> : null}
                      {own.map((component) => (
                        <li key={component.componentId}>{componentLine(component)}</li>
                      ))}
                    </ul>
                  </details>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="nt-note-line">{copy.cardPackagesEmpty}</p>
        )}
      </section>

      <ol aria-label={copy.cardPhasesLabel} className="nt-phases">
        {phases.map(([title, note], index) => (
          <li className={phase === index + 1 ? 'now' : undefined} key={title}>
            <span aria-hidden="true" className="nt-num">
              {index + 1}
            </span>
            <span>
              <b>{title}</b>
              <small>{note}</small>
            </span>
            {phase === index + 1 ? <em className="nt-here">{copy.cardHere}</em> : null}
          </li>
        ))}
      </ol>
    </section>
  );
}
