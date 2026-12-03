// Implements: architecture/reference/ux/public-home-theme-amendment.md (A11); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002, R007
// Constitutional basis: C-002 (Evidence Integrity), C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import Link from 'next/link';
import { formatPublicOffer, publicOfferConfig } from '@/config/public-offer';
import { listPublicProfessionals } from '@/config/professionals';
import type { SupportedLocale } from '@/lib/preferences';
import { getPublicHomeContent, type HomeContent } from '@/lib/public-home-content';
import { CapabilityCaptions } from './CapabilityCaptions';
import { HeroTabs } from './HeroTabs';
import { SeeRunLink } from './SeeRunLink';
import { StopDemo } from './StopDemo';
import { TuningDemo } from './TuningDemo';

function Hero({ hero, tabs }: Pick<HomeContent, 'hero' | 'tabs'>) {
  return (
    <section className="pm-wrap pm-hero" id="top">
      <div className="pm-hero-copy">
        <p className="pm-pill">
          <span aria-hidden="true" className="pm-dot" />
          {hero.pill}
        </p>
        <h1>
          {hero.headlineLead} <br />
          <span className="pm-grad">{hero.headlineAccent}</span>
        </h1>
        <p className="pm-lead">{hero.lead}</p>
        <div className="pm-cta-row">
          <Link className="pm-btn pm-btn-cta" href="/register">
            {hero.primaryLabel}
          </Link>
          <Link className="pm-btn pm-btn-ghost" href="#cards">
            {hero.secondaryLabel} {'\u2192'}
          </Link>
        </div>
        <ul aria-label={hero.chipsLabel} className="pm-chips">
          {hero.chips.map((chip) => (
            <li key={chip}>{chip}</li>
          ))}
        </ul>
      </div>
      <section aria-label={hero.previewLabel} className="pm-hero-stage">
        <HeroTabs label={hero.tabsLabel} tabs={tabs} />
      </section>
    </section>
  );
}

function Experts({ content }: { content: HomeContent }) {
  const published = listPublicProfessionals();
  const offer = formatPublicOffer();
  const { one } = content;
  return (
    <article aria-labelledby="pm-one" className="pm-feature" id="team">
      <div className="pm-feature-text">
        <p className="pm-eyebrow">{one.eyebrow}</p>
        <h2 id="pm-one">
          {one.heading} <br />
          {one.headingAccent}
        </h2>
        <p className="pm-section-lead">{one.lead}</p>
      </div>
      <div className="pm-experts">
        {content.experts.flatMap((expert) => {
          const professional = published.find(({ slug }) => slug === expert.slug);
          if (!professional) return [];
          const available = professional.availability === 'available';
          const priced = available && expert.slug === publicOfferConfig.professionalSlug;
          return [
            <div className="pm-expert" data-available={available} data-sector={expert.sector} key={expert.slug}>
              <span className="pm-badge">{available ? one.onDuty : one.joiningSoon}</span>
              <h3>{expert.name}</h3>
              <p>{expert.summary}</p>
              <p className="pm-where">
                <b>{one.worksOn}</b> {expert.worksOn}
              </p>
              {priced ? (
                <p className="pm-price">
                  <strong>{offer.amount}</strong>
                  {offer.detail}
                </p>
              ) : (
                <p className="pm-note">{expert.note}</p>
              )}
              {available ? (
                <Link className="pm-btn pm-btn-cta pm-btn-block" href="/register">
                  {content.hero.primaryLabel}
                </Link>
              ) : null}
            </div>,
          ];
        })}
      </div>
    </article>
  );
}

function Steer({ steer }: Pick<HomeContent, 'steer'>) {
  return (
    <article aria-labelledby="pm-steer" className="pm-feature">
      <div className="pm-feature-text">
        <p className="pm-eyebrow">{steer.eyebrow}</p>
        <h2 id="pm-steer">
          {steer.heading} <br />
          <span className="pm-grad">{steer.headingAccent}</span>
        </h2>
        <p className="pm-section-lead">{steer.lead}</p>
      </div>
      <div className="pm-feature-visual">
        <TuningDemo content={steer} />
      </div>
    </article>
  );
}

function Channels({ channels }: Pick<HomeContent, 'channels'>) {
  const { whatsapp, web } = channels;
  return (
    <article aria-labelledby="pm-channels" className="pm-feature">
      <div className="pm-feature-text">
        <p className="pm-eyebrow">{channels.eyebrow}</p>
        <h2 id="pm-channels">
          {channels.heading} <br />
          <span className="pm-grad">{channels.headingAccent}</span>
        </h2>
        <p className="pm-section-lead">
          {channels.lead} <SeeRunLink label={channels.seeRun} />
        </p>
      </div>
      <div className="pm-feature-visual pm-surfaces">
        <div className="pm-surface pm-surface-chat">
          <span className="pm-tag">{whatsapp.tag}</span>
          <div className="pm-bubbles">
            <p className="pm-bubble pm-bubble-you">{whatsapp.you}</p>
            <p className="pm-bubble pm-bubble-pro">
              {whatsapp.bot}
              <span className="pm-bubble-action">{whatsapp.approve}</span>
            </p>
          </div>
          <p className="pm-surface-note">{whatsapp.note}</p>
        </div>
        <div className="pm-surface pm-surface-web">
          <span className="pm-tag">{web.tag}</span>
          <p className="pm-goal-line">
            <b>{web.goalLabel}</b> {web.goal}
          </p>
          <ol aria-label={web.calendarLabel} className="pm-calendar">
            {web.days.map((day) => (
              <li data-kind={day.kind} key={day.day}>
                <small>{day.day}</small>
                <span>{day.label}</span>
              </li>
            ))}
          </ol>
          <ul aria-hidden="true" className="pm-key">
            {web.key.map((label, index) => (
              <li data-kind={['theme', 'post', 'review', 'tune'][index]} key={label}>
                {label}
              </li>
            ))}
          </ul>
          <p className="pm-surface-note">{web.note}</p>
        </div>
      </div>
    </article>
  );
}

function Rules({ rules }: Pick<HomeContent, 'rules'>) {
  return (
    <article aria-labelledby="pm-rules" className="pm-feature pm-feature-rules">
      <div className="pm-feature-text">
        <p className="pm-eyebrow">{rules.eyebrow}</p>
        <h2 id="pm-rules">
          {rules.heading} <br />
          <span className="pm-grad">{rules.headingAccent}</span>
        </h2>
        <p className="pm-section-lead">
          {rules.lead}{' '}
          <Link className="pm-inline-link" href="/constitution">
            {rules.constitutionLink} {'\u2192'}
          </Link>
        </p>
      </div>
      <div className="pm-feature-visual">
        <ul className="pm-rules">
          {rules.items.map((item) => (
            <li className="pm-rule" key={item.title}>
              <span aria-hidden="true" className="pm-icon">
                {item.icon}
              </span>
              <div>
                <strong>{item.title}</strong>
                <span>{item.text}</span>
              </div>
            </li>
          ))}
          <StopDemo stop={rules.stop} />
        </ul>
      </div>
    </article>
  );
}

export function PublicHome({ locale }: { locale: SupportedLocale }) {
  const content = getPublicHomeContent(locale);
  return (
    <div className="pm-home">
      <Hero hero={content.hero} tabs={content.tabs} />
      <CapabilityCaptions captions={content.captions} />
      <section aria-label={content.regions.howItWorks} className="pm-wrap pm-features" id="cards">
        <Experts content={content} />
        <Steer steer={content.steer} />
        <Channels channels={content.channels} />
        <Rules rules={content.rules} />
      </section>
      <section aria-label={content.regions.getStarted} className="pm-wrap pm-final">
        <h2>{content.final.heading}</h2>
        <div className="pm-cta-row pm-cta-row-center">
          <Link className="pm-btn pm-btn-cta pm-btn-lg" href="/register">
            {content.final.primaryLabel}
          </Link>
          <Link className="pm-btn pm-btn-ghost pm-btn-lg" href="/professionals">
            {content.final.secondaryLabel}
          </Link>
        </div>
      </section>
    </div>
  );
}
