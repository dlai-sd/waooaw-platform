// Implements: work-contracts/WC-097-marketplace-acquisition-experience.md A01-A03
// Implements: work-contracts/WC-169-paid-hire-and-connected-accounts.md WC169-R021
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003, WC222-R005
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import { ArrowRight, Sparkles } from 'lucide-react';
import Link from 'next/link';
import { AcquisitionContinuation } from '@/components/acquisition/AcquisitionContinuation';
import { DisclosureContinuation } from '@/components/acquisition/DisclosureContinuation';
import { TrialStart } from '@/components/acquisition/TrialStart';
import { AgentTrialCard } from '@/components/native-conversation/AgentTrialCard';
import { StateView } from '@/components/system/StateView';
import { getRequestI18n } from '@/lib/i18n-server';
import { pageCopy } from '@/lib/page-i18n';
import { type HireQuoteResult, resolveHireQuote } from '@/lib/api/hire-quote';
import { getCustomerProfile, getIdentitySession } from '@/lib/api/identity';
import { listAgentPackages } from '@/lib/api/native-packages';
import { nativeUiOn } from '@/lib/api/native-outputs';
import { nativeCopy } from '@/lib/native-conversation/copy';
import { browseMarketplaceProfessionals } from '@/lib/api/professionals';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import { describePortalFailure } from '@/lib/api/portal-failure';
import { portalMessages } from '@/lib/portal-i18n';
import { logServerFailure } from '@/lib/server-failure';
import { getServerAccessToken } from '@/lib/server-auth';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import '../native-card.css';

interface MarketplacePageProps {
  searchParams: Promise<{
    cursor?: string;
    professionalType?: string;
    q?: string;
    version?: string;
    intent?: string;
    disclosureRevision?: string;
    termsVersion?: string;
    idempotencyKey?: string;
    couponCode?: string;
  }>;
}

async function needsRegistration(accessToken: string): Promise<boolean> {
  try {
    return (await getIdentitySession(accessToken)).kind === 'registration-required';
  } catch (error) {
    logServerFailure('web.marketplace.identity_session_failed', error);
    // Unknown is treated as registered: the server still refuses an unregistered checkout with its own code.
    return false;
  }
}

// The relationships My Agents already lists tell which professionals this customer is trying now.
async function professionalsWithActiveTrial(
  accessToken: string
): Promise<{ trialTypes: Set<string>; probeId?: string }> {
  try {
    const { items } = await listEmploymentRelationships(accessToken);
    return {
      trialTypes: new Set(
        items
          .filter(
            (item) =>
              item.acquisitionMode === 'TRIAL' &&
              item.lifecycleState === 'TRIAL_ACTIVE' &&
              (item.trialStatus === undefined || item.trialStatus === 'ACTIVE')
          )
          .map((item) => item.professionalType)
      ),
      probeId: items[0]?.relationshipId,
    };
  } catch (error) {
    logServerFailure('web.marketplace.relationships_failed', error);
    // Unknown is treated as no Trial: starting one again is safe, the server answers the same Trial.
    return { trialTypes: new Set() };
  }
}

// The account's own organisation name is the business on the sphere; when it cannot be read the card shows its neutral label.
async function organizationNameOf(accessToken: string): Promise<string | undefined> {
  try {
    return (await getCustomerProfile(accessToken)).organizationDisplayName || undefined;
  } catch (error) {
    logServerFailure('web.marketplace.business_name_failed', error);
    return undefined;
  }
}

export default async function MarketplacePage({ searchParams }: MarketplacePageProps) {
  const { locale, messages } = await getRequestI18n();
  const text = pageCopy(locale);
  const [accessToken, filters] = await Promise.all([getServerAccessToken(), searchParams]);
  if (!accessToken) {
    return (
      <StateView
        actionHref="/login"
        actionLabel={text.signIn}
        kind="error"
        title={text.marketplaceUnavailable}
        description={text.marketplaceSignInAgain}
      />
    );
  }

  const continuation =
    filters.professionalType &&
    filters.version &&
    (filters.intent === 'trial' || filters.intent === 'hire') &&
    filters.disclosureRevision &&
    filters.termsVersion &&
    filters.idempotencyKey ? (
      // WC222-R003: coming back from registration, the terms were accepted already; a trial starts with the consent record.
      filters.intent === 'trial' ? (
        <TrialStart
          contractAcceptance="ACCEPT_EMPLOYMENT_CONTRACT"
          couponCode={filters.couponCode}
          disclosureRevision={filters.disclosureRevision}
          idempotencyKey={filters.idempotencyKey}
          intent={filters.intent}
          locale={locale}
          professionalType={filters.professionalType}
          professionalVersion={filters.version}
          termsVersion={filters.termsVersion}
        />
      ) : (
        <AcquisitionContinuation
          disclosureRevision={filters.disclosureRevision}
          idempotencyKey={filters.idempotencyKey}
          intent={filters.intent}
          professionalType={filters.professionalType}
          professionalVersion={filters.version}
          termsVersion={filters.termsVersion}
          couponCode={filters.couponCode}
          contractAcceptance="ACCEPT_EMPLOYMENT_CONTRACT"
        />
      )
    ) : null;

  try {
    const page = await browseMarketplaceProfessionals(accessToken, filters);
    // A signed-in person who has not registered has no customer account yet: the price and the checkout both need one,
    // so ask for registration first instead of failing after the contract is accepted.
    const registrationRequired = await needsRegistration(accessToken);
    const copy = nativeCopy(locale);
    // A Founder or staff account has no customer account to register: the card's call to action is replaced by one calm line.
    const founderAccount = registrationRequired && (await resolvePlatformAccess(accessToken)).administrator;
    const { trialTypes, probeId } = registrationRequired
      ? { trialTypes: new Set<string>(), probeId: undefined }
      : await professionalsWithActiveTrial(accessToken);
    // WC220-R064: the browse answer carries the Founder switch, so a customer with no trial still gets the frozen card;
    // an older answer without the flag falls back to the probe through an existing relationship.
    const nativeCards = page.nativeTrialCard ?? (await nativeUiOn(accessToken, probeId));
    const businessName = nativeCards && !registrationRequired ? await organizationNameOf(accessToken) : undefined;
    const packageLists = await Promise.all(
      page.items.map((professional) =>
        nativeCards
          ? listAgentPackages(accessToken, professional.professionalType, professional.version)
          : Promise.resolve([])
      )
    );
    // The amount is the server-resolved quote from the for-sale packages; the listing itself carries no price.
    const quotes = await Promise.all(
      page.items.map((professional) =>
        professional.availableIntents.has('HIRE') && !registrationRequired
          ? resolveHireQuote(accessToken, professional.professionalType, professional.version)
          : Promise.resolve<HireQuoteResult>({ kind: 'not-offered' })
      )
    );
    const founderNote = (
      <output className="nt-founder-note">
        {copy.founderLine} <Link href="/founder">{copy.founderLink}</Link>
      </output>
    );
    return (
      <section className="portal-page" aria-labelledby="marketplace-title">
        <header className="portal-heading marketplace-heading">
          <p className="eyebrow">{text.marketplaceEyebrow}</p>
          <h1 id="marketplace-title">{portalMessages[locale].marketplace}</h1>
          <p>{text.marketplaceIntro}</p>
        </header>
        {continuation}
        {page.items.length === 0 ? (
          <StateView
            actionHref="/marketplace"
            actionLabel={text.marketplaceClearFilters}
            kind="empty"
            title={text.marketplaceNoneTitle}
            description={text.marketplaceNoneBody}
          />
        ) : (
          <ul className="marketplace-grid">
            {page.items.map((professional, index) => {
              const quoted = quotes[index];
              const quote = quoted.kind === 'quote' ? quoted.quote : undefined;
              const hireOffered = professional.availableIntents.has('HIRE');
              const notOpenYet = professional.eligibility.eligible === false;
              const continuationControl = (
                <DisclosureContinuation
                  disclosureRevision={professional.disclosureRevision}
                  hireUnavailable={hireOffered && !quote}
                  hireUnavailableReason={quoted.kind === 'unavailable' ? 'temporary' : 'not-for-sale'}
                  locale={locale}
                  notOpenYet={notOpenYet}
                  packageCode={quote?.packageCode}
                  priceInrPaise={quote?.grossAmountInrPaise}
                  professionalType={professional.professionalType}
                  professionalVersion={professional.version}
                  registrationRequired={registrationRequired}
                  activeTrial={trialTypes.has(professional.professionalType)}
                  quoteVersion={quote?.quoteVersion}
                  termsVersion={professional.termsVersion}
                  trialAvailable={professional.availableIntents.has('TRIAL')}
                  trialDurationDays={professional.trial.durationDays}
                />
              );
              const control = founderAccount ? founderNote : continuationControl;
              return (
                <li
                  className={nativeCards ? 'marketplace-offer nt-offer-item' : 'marketplace-offer'}
                  key={`${professional.professionalType}:${professional.version}`}
                >
                  {nativeCards ? (
                    <AgentTrialCard
                      businessName={businessName}
                      copy={copy}
                      heading={professional.displayName}
                      locale={locale}
                      packages={packageLists[index]}
                      stages={professional.capabilitySignals.map((name) => ({ name }))}
                      trialDays={
                        professional.availableIntents.has('TRIAL') ? professional.trial.durationDays : undefined
                      }
                    >
                      {control}
                    </AgentTrialCard>
                  ) : (
                    <>
                      <header className="marketplace-offer-heading">
                        <span className="offer-mark">
                          <Sparkles aria-hidden="true" size={22} />
                        </span>
                        <div>
                          <p className="eyebrow">{text.marketplaceGrowth}</p>
                          <h2>{professional.displayName}</h2>
                        </div>
                        <span className={notOpenYet ? 'offer-available offer-unavailable' : 'offer-available'}>
                          <span aria-hidden="true" />
                          {notOpenYet ? text.marketplaceNotOpen : text.marketplaceAvailableNow}
                        </span>
                      </header>
                      {professional.suitability?.[0] ? (
                        <p className="offer-promise">{professional.suitability[0]}</p>
                      ) : null}
                      <ul className="offer-capabilities" aria-label={text.marketplaceCapabilities}>
                        {professional.capabilitySignals.map((capability) => (
                          <li key={capability}>{capability}</li>
                        ))}
                      </ul>
                      <div className="offer-commercial">
                        {quote ? (
                          <p>
                            <span>{text.marketplaceFrom}</span>
                            <strong>
                              {new Intl.NumberFormat(locale, {
                                style: 'currency',
                                currency: quote.currency,
                              }).format(quote.grossAmountInrPaise / 100)}
                            </strong>
                            <span>
                              / {quote.cadence === 'MONTHLY' ? text.marketplacePerMonth : quote.cadence.toLowerCase()}
                            </span>
                            <small>{text.marketplaceMonthlyNote}</small>
                          </p>
                        ) : founderAccount ? null : hireOffered && registrationRequired ? (
                          <p>{text.marketplaceRegisterForPrice}</p>
                        ) : hireOffered ? (
                          <p>
                            {quoted.kind === 'unavailable'
                              ? text.marketplacePriceUnavailable
                              : text.marketplaceHireNotSet}
                          </p>
                        ) : null}
                        {professional.trialTerms ? (
                          <p>
                            <strong>{professional.trialTerms}</strong>
                          </p>
                        ) : null}
                      </div>
                    </>
                  )}
                  <details className="offer-details">
                    <summary>{copy.pageDetails}</summary>
                    <h3>{copy.pageLimits}</h3>
                    <ul>
                      {professional.limitations.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                    <h3>{copy.pageControl}</h3>
                    <ul>
                      {professional.customerRights.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                    <Link
                      href={`${professional.disclosurePath}?${new URLSearchParams({
                        professionalType: professional.professionalType,
                        version: professional.version,
                        intent: professional.availableIntents.has('TRIAL') ? 'trial' : 'hire',
                      })}`}
                    >
                      {copy.pageDisclosure}
                    </Link>
                  </details>
                  {nativeCards ? null : control}
                  <p className="offer-footnote">{copy.pageFootnote}</p>
                </li>
              );
            })}
          </ul>
        )}
        {page.nextCursor ? (
          <Link
            className="secondary-link portal-next"
            href={`/marketplace?cursor=${encodeURIComponent(page.nextCursor)}${filters.q ? `&q=${encodeURIComponent(filters.q)}` : ''}`}
          >
            {copy.pageNext} <ArrowRight aria-hidden="true" size={18} />
          </Link>
        ) : null}
      </section>
    );
  } catch (error) {
    const failure = await describePortalFailure(error, 'MARKETPLACE');
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.returnHome}
        back
        correlationId={failure.correlationId}
        kind="error"
        reasonCode={failure.reasonCode}
        referenceLabel={text.reference}
        title={text.marketplaceUnavailable}
        description={text.marketplaceFailedBody}
      />
    );
  }
}
