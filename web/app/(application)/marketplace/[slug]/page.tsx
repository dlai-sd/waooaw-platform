import { logServerFailure } from '@/lib/server-failure';
// Implements: work-contracts/WC-097-marketplace-acquisition-experience.md A04-A06
// Implements: work-contracts/WC-169-paid-hire-and-connected-accounts.md WC169-R021
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { ArrowLeft, BadgeCheck, BarChart3, ShieldCheck, Sparkles, Target } from 'lucide-react';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { DisclosureContinuation } from '@/components/acquisition/DisclosureContinuation';
import { resolveHireQuote } from '@/lib/api/hire-quote';
import { getProfessionalDisclosure } from '@/lib/api/professionals';
import { getServerAccessToken } from '@/lib/server-auth';

type AcquisitionIntent = 'trial' | 'hire';

export default async function MarketplaceOfferPage({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{
    professionalType?: string;
    version?: string;
    intent?: string;
    fromTrial?: string;
  }>;
}) {
  const [{ slug }, query] = await Promise.all([params, searchParams]);
  const intent = query.intent as AcquisitionIntent | undefined;
  // The trial this hire comes from (WC220-R033), from the native workspace; anything that is not an id is ignored.
  const fromTrialId =
    intent === 'hire' &&
    query.fromTrial &&
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(query.fromTrial)
      ? query.fromTrial
      : undefined;
  if (
    !query.professionalType ||
    !/^[A-Z][A-Z0-9_]{0,63}$/.test(query.professionalType) ||
    !query.version ||
    !/^\d+\.\d+\.\d+$/.test(query.version) ||
    (intent !== 'trial' && intent !== 'hire')
  )
    notFound();

  const disclosure = await getProfessionalDisclosure(query.professionalType).catch((error) => {
    logServerFailure('web.portal.marketplace.slug.load_failed', error);
    return undefined;
  });
  if (
    !disclosure ||
    disclosure.customerRouteSlug !== slug ||
    disclosure.projectionVersion !== query.version ||
    (intent === 'trial' && !disclosure.trial.available)
  )
    notFound();

  const accessToken = intent === 'hire' ? await getServerAccessToken() : undefined;
  const quoted = accessToken
    ? await resolveHireQuote(accessToken, disclosure.professionalType, disclosure.projectionVersion)
    : undefined;
  const quote = quoted?.kind === 'quote' ? quoted.quote : undefined;
  const price = quote
    ? new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: quote.currency,
      }).format(quote.grossAmountInrPaise / 100)
    : undefined;

  return (
    <section className="portal-page marketplace-detail" aria-labelledby="offer-title">
      <Link className="offer-back" href="/marketplace">
        <ArrowLeft aria-hidden="true" size={18} />
        Marketplace
      </Link>
      <header className="offer-detail-heading">
        <div>
          <p className="eyebrow">Your digital growth partner</p>
          <h1 id="offer-title">{disclosure.displayName}</h1>
          <p>{disclosure.suitability[0]}</p>
        </div>
        <span className="offer-mark offer-mark-large">
          <Sparkles aria-hidden="true" size={28} />
        </span>
      </header>

      <div className="offer-detail-grid">
        <section className="offer-detail-main" aria-labelledby="included-title">
          <p className="offer-intent">
            <BadgeCheck aria-hidden="true" size={18} />
            You chose to {intent === 'trial' ? 'start a trial' : 'hire this professional'}.
          </p>
          <h2 id="included-title">What you can achieve</h2>
          <ul className="offer-outcomes offer-outcomes-detail">
            {disclosure.suitability.map((item, index) => (
              <li key={item}>
                {index === 0 ? <Target aria-hidden="true" size={20} /> : <BarChart3 aria-hidden="true" size={20} />}
                <span>{item}</span>
              </li>
            ))}
          </ul>
          <h2>Included capabilities</h2>
          <ul className="offer-capabilities">
            {disclosure.skills.map((skill) => (
              <li key={skill.skillId}>
                <BadgeCheck aria-hidden="true" size={18} />
                <span>
                  <strong>{skill.displayName}</strong>
                  {skill.applicableInTrial ? <small>Included in trial</small> : null}
                </span>
              </li>
            ))}
          </ul>
          <details className="offer-details">
            <summary>Scope, safeguards and your control</summary>
            <div>
              <h3>Honest limits</h3>
              <ul>
                {disclosure.limitations.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <h3>Your control</h3>
              <ul>
                {disclosure.customerRights.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </details>
        </section>

        <aside className="offer-decision" aria-label={`${intent === 'trial' ? 'Trial' : 'Hire'} summary`}>
          <ShieldCheck aria-hidden="true" size={24} />
          <p className="eyebrow">
            {intent === 'trial' ? `${disclosure.trial.durationDays}-day trial` : 'Professional plan'}
          </p>
          <p className="offer-decision-price">
            <strong>{intent === 'trial' ? 'No paid tools' : (price ?? 'Price not available right now')}</strong>
            {intent === 'hire' ? (
              quote ? (
                <span>/ {quote.cadence.toLowerCase()} including GST</span>
              ) : null
            ) : (
              <span>during your trial</span>
            )}
          </p>
          <p>
            {intent === 'trial'
              ? 'Explore planning, research and strategy without publishing, external actions or paid API usage.'
              : 'Final included capability and provider costs are confirmed before contract acceptance.'}
          </p>
          <DisclosureContinuation
            disclosureRevision={disclosure.disclosureRevision}
            hireUnavailable={intent === 'hire' && !quote}
            hireUnavailableReason={quoted?.kind === 'unavailable' ? 'temporary' : 'not-for-sale'}
            initialIntent={intent}
            notOpenYet={disclosure.eligibility.eligible === false}
            packageCode={quote?.packageCode}
            priceInrPaise={quote?.grossAmountInrPaise}
            professionalType={disclosure.professionalType}
            professionalVersion={disclosure.projectionVersion}
            quoteVersion={quote?.quoteVersion}
            fromTrialId={fromTrialId}
            termsVersion={disclosure.termsVersion}
            trialAvailable={disclosure.trial.available}
            trialDurationDays={disclosure.trial.durationDays}
          />
        </aside>
      </div>
    </section>
  );
}
