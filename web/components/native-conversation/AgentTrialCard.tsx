// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { Filter, Image as ImageIcon, PhoneCall, ShieldCheck, Store } from 'lucide-react';
import type { CSSProperties, ReactNode } from 'react';
import { siteConfig } from '@/config/site';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import { type CardPackage, componentLine, formatPrice, inclusionsOf } from '@/lib/native-conversation/packages';
import { formatDay } from '@/lib/native-conversation/trial';

// Neutral badges by position; what each stage is called comes from the agent's own signals.
const STAGE_ICONS = [Store, ShieldCheck, PhoneCall, Filter];
const PLACES = 4;

// One stage of the agent's work. `detail` is the line under the name; `metric` is the one big figure with its plain line, and
// `status` is the honest line when there is no figure yet.
export type CardStage = {
  name: string;
  detail?: string;
  status?: string;
  metric?: { value: string; note?: string };
};
// The days left, the dates and the length are billing's, read through the Business Platform; the card computes none of them (R031).
export type CardTrial = { daysLeft: number; endsOn?: string; startedOn?: string; day?: number; days?: number };
// What I noticed, the one thing to check together and how well I know the business: only what the agent declared.
export type CardInsights = {
  noticed?: { text: string; source?: string };
  question?: { text: string; why?: string };
  knowing?: { done: number; of: number; word?: string };
};

type Props = {
  copy: NativeCopy;
  locale: string;
  heading: string;
  // Empty or absent: the card shows a neutral label until the business is known.
  businessName?: string;
  stages: readonly CardStage[];
  packages?: readonly CardPackage[];
  // The trial length the professional's own terms declare; the card writes no number of days.
  trialDays?: number;
  trial?: CardTrial;
  // 1 to 3, from the server's tab facts; absent on the marketplace.
  phase?: number;
  liveLine?: string;
  // Present on My agents (even when empty): the two panels under the stage. Absent on the marketplace.
  insights?: CardInsights;
  // Emergency Stop holds this relationship: the card says so in plain words and the trial reads as paused.
  stopped?: boolean;
  // The call to action: the delivered trial start on the marketplace, the workspace link on My agents.
  children?: ReactNode;
};

// The curves from the badges to the sphere, in percent of the stage so they need no script; the stroke keeps its width when stretched.
// A tile that has no partner in its column is centred between the two rows, and its curve leaves from there.
const LINKS = [
  'M10 13 C32 13 38 22 50 29.5',
  'M10 63 C32 63 38 40 50 29.5',
  'M90 13 C68 13 62 22 50 29.5',
  'M90 63 C68 63 62 40 50 29.5',
];
const LEFT_CENTRED = 'M10 38 C32 38 38 33 50 29.5';
const RIGHT_CENTRED = 'M90 38 C68 38 62 33 50 29.5';

function linksFor(count: number): string[] {
  if (count >= 4) return LINKS;
  if (count === 3) return [LINKS[0], LINKS[1], RIGHT_CENTRED];
  if (count === 2) return [LEFT_CENTRED, RIGHT_CENTRED];
  return count === 1 ? [LEFT_CENTRED] : [];
}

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
  insights,
  stopped = false,
  children,
}: Props) {
  const phases = [
    [copy.cardPhase1, copy.cardPhase1Note],
    [copy.cardPhase2, copy.cardPhase2Note],
    [copy.cardPhase3, copy.cardPhase3Note],
  ];
  const titleId = `nt-card-${heading.replace(/\W+/g, '-')}`;
  // On My agents the call to action closes the card, as in the wireframe; on the marketplace it opens the packages.
  const ownsCta = phase !== undefined;
  return (
    <section aria-labelledby={titleId} className="nt-offer">
      <header className="nt-offer-head">
        <h2 id={titleId}>{heading}</h2>
        {trial || stopped ? (
          <span className="nt-offer-chips">
            {stopped ? <span className="nt-offer-chip stopped">{copy.stoppedBadge}</span> : null}
            <span className={stopped ? 'nt-offer-chip paused' : 'nt-offer-chip live'}>
              {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
              <i aria-hidden="true" />
              {copy.trialChip}
              {stopped ? ` · ${copy.trialPaused}` : ''}
              {!stopped && trial?.day && trial.days
                ? ` · ${fillCopy(copy.trialDay, { day: trial.day, days: trial.days })}`
                : ''}
            </span>
            {trial ? (
              <span className="nt-offer-chip">
                {trial.endsOn && trial.startedOn
                  ? `${fillCopy(copy.cardDates, {
                      from: formatDay(trial.startedOn, locale),
                      to: formatDay(trial.endsOn, locale),
                    })} · `
                  : trial.endsOn
                    ? `${fillCopy(copy.trialEndsOn, { date: formatDay(trial.endsOn, locale) })} · `
                    : ''}
                {trial.daysLeft === 1 ? copy.trialLeftOne : fillCopy(copy.trialLeft, { n: trial.daysLeft })}
              </span>
            ) : null}
          </span>
        ) : null}
      </header>
      {stopped ? (
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        <p className="nt-stopped-line" role="status">
          {copy.stoppedLine} <a href={`mailto:${siteConfig.contactEmail}`}>{copy.stoppedAsk}</a>
        </p>
      ) : null}

      {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
      <div aria-label={copy.cardStages} className="nt-stage" role="group">
        <svg aria-hidden="true" className="nt-links" focusable="false" preserveAspectRatio="none" viewBox="0 0 100 100">
          {linksFor(Math.min(stages.length, PLACES)).map((path) => (
            <path d={path} key={path} />
          ))}
        </svg>
        <div className="nt-orb">
          <div className="nt-orb-stack">
            <div aria-hidden="true" className="nt-orb-art">
              <i className="nt-beam" />
              <i className="nt-glow" />
              <span className="nt-platform">
                <i />
                <i />
                <i />
              </span>
              <span className="nt-sphere">
                <ImageIcon size={44} />
                <span>{copy.cardLogo}</span>
              </span>
            </div>
            <p className="nt-orb-name">{businessName?.trim() || copy.cardBusinessBlank}</p>
          </div>
          {/* biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout */}
          <p className={liveLine ? 'nt-live reading' : 'nt-live'} role="status">
            {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
            <i aria-hidden="true" />
            {liveLine ?? copy.cardWhatsApp}
          </p>
        </div>
        <div aria-hidden="true" className="nt-rail" />
        <ul className="nt-tiles" data-count={Math.min(stages.length, PLACES)}>
          {stages.slice(0, PLACES).map((stage, index) => {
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
                {stage.detail ? <small>{stage.detail}</small> : null}
                {stage.metric ? (
                  <p className="nt-metric">
                    <strong>{stage.metric.value}</strong>
                    {stage.metric.note ? <span>{stage.metric.note}</span> : null}
                  </p>
                ) : stage.status ? (
                  <p className="nt-tile-note">{stage.status}</p>
                ) : null}
              </li>
            );
          })}
        </ul>
      </div>

      {insights ? (
        <div className="nt-insights">
          <section aria-labelledby={`${titleId}-noticed`} className="nt-insight">
            <h3 className="nt-ins-title" id={`${titleId}-noticed`}>
              {copy.cardNoticedTitle}
            </h3>
            {insights.noticed ? (
              <>
                <p className="nt-ins-big">{insights.noticed.text}</p>
                {insights.noticed.source ? <p className="nt-ins-note">{insights.noticed.source}</p> : null}
              </>
            ) : (
              <p className="nt-ins-note">{copy.cardNoticedEmpty}</p>
            )}
            {insights.knowing ? (
              <div className="nt-know">
                <span>{copy.cardKnowLabel}</span>
                {insights.knowing.word ? <strong>{insights.knowing.word}</strong> : null}
                <span
                  aria-label={fillCopy(copy.cardKnowBasics, { done: insights.knowing.done, of: insights.knowing.of })}
                  className="nt-know-bar"
                  role="img"
                >
                  <i style={{ width: `${Math.round((100 * insights.knowing.done) / insights.knowing.of)}%` }} />
                </span>
                <small>{fillCopy(copy.cardKnowBasics, { done: insights.knowing.done, of: insights.knowing.of })}</small>
              </div>
            ) : null}
          </section>
          <section aria-labelledby={`${titleId}-ask`} className="nt-insight">
            <h3 className="nt-ins-title" id={`${titleId}-ask`}>
              {copy.cardAskTitle}
            </h3>
            {insights.question ? (
              <>
                <p className="nt-ins-big">{insights.question.text}</p>
                {insights.question.why ? <p className="nt-ins-note">{insights.question.why}</p> : null}
                <p className="nt-ins-note">{copy.cardAskWhere}</p>
              </>
            ) : (
              <p className="nt-ins-note">{copy.cardAskEmpty}</p>
            )}
          </section>
        </div>
      ) : null}

      {packages ? (
        <section aria-labelledby={`${titleId}-packages`} className="nt-packages">
          <div className="nt-trial-row">
            {ownsCta ? null : children}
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
      ) : null}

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
      {ownsCta ? (
        <div className="nt-trial-row nt-cta-row">
          {children}
          <p className="nt-cta-hint">{copy.cardWhatsApp}</p>
        </div>
      ) : null}
    </section>
  );
}
