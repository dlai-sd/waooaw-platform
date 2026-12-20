import { logServerFailure } from '@/lib/server-failure';
// Implements: architecture/reference/ux/hybrid-application-shell.md §Navigation Contract
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import { BadgeCheck, CircleAlert, Mail, Smartphone } from 'lucide-react';
import { BillingProfileForm } from '@/components/billing/BillingProfileForm';
import { ProfileEditor } from '@/components/portal/ProfileEditor';
import { WhatsAppAccountLink } from '@/components/portal/WhatsAppAccountLink';
import { StateView } from '@/components/system/StateView';
import { getRequestI18n } from '@/lib/i18n-server';
import { pageCopy, plainCode } from '@/lib/page-i18n';
import { getCustomerProfile, getIdentitySession, listCustomerLoginMethods } from '@/lib/api/identity';
import { listEmploymentRelationships } from '@/lib/api/relationships';
import type { EmploymentRelationshipSummaryV1 } from '@/lib/api/generated/models/EmploymentRelationshipSummaryV1';
import { getServerAccessToken } from '@/lib/server-auth';

export default async function ProfilePage() {
  const [{ locale, messages }, accessToken] = await Promise.all([getRequestI18n(), getServerAccessToken()]);
  const text = pageCopy(locale);
  if (!accessToken) {
    return (
      <StateView
        actionHref="/login"
        actionLabel={text.signIn}
        kind="error"
        title={text.profileUnavailable}
        description={text.profileSignInAgain}
      />
    );
  }

  try {
    const identity = await getIdentitySession(accessToken);
    if (identity.kind === 'registration-required') {
      return (
        <StateView
          actionHref="/marketplace"
          actionLabel={text.browseMarketplace}
          kind="empty"
          title={text.profileReadyTitle}
          description={text.profileReadyBody}
        />
      );
    }
    if (identity.kind !== 'ready') throw new Error('Customer identity is unavailable.');
    const [profile, loginMethods] = await Promise.all([
      getCustomerProfile(accessToken),
      listCustomerLoginMethods(accessToken),
    ]);
    let whatsappRelationships: { relationshipId: string; label: string }[] = [];
    let whatsappRelationshipsUnavailable = false;
    if (identity.session.roles.has('OWNER') && profile.mobileVerified) {
      try {
        const relationshipItems: EmploymentRelationshipSummaryV1[] = [];
        let cursor: string | undefined;
        for (let page = 0; page < 20; page += 1) {
          const relationships = await listEmploymentRelationships(accessToken, cursor);
          relationshipItems.push(...relationships.items);
          cursor = relationships.nextCursor;
          if (!cursor) break;
        }
        if (cursor) throw new Error('Relationship list exceeded the supported page bound.');
        const attachableStates = new Set(['TRIAL_ACTIVE', 'ACTIVE']);
        whatsappRelationships = relationshipItems
          .filter((item) => attachableStates.has(item.lifecycleState))
          .map((item) => ({
            relationshipId: item.relationshipId,
            label: `${item.professionalDisplayName} - ${plainCode(text, item.lifecycleState)}`,
          }));
      } catch (error) {
        logServerFailure('web.portal.profile.whatsapp_relationships_failed', error);
        whatsappRelationshipsUnavailable = true;
      }
    }
    return (
      <section className="portal-page" aria-labelledby="profile-title">
        <header className="portal-heading">
          <p className="eyebrow">{text.profileEyebrow}</p>
          <h1 id="profile-title">{messages.profile}</h1>
          <p>{text.profileIntro}</p>
        </header>
        <div className="portal-sections">
          <section aria-labelledby="identity-heading">
            <h2 id="identity-heading">{text.profileIdentity}</h2>
            <ProfileEditor
              displayName={profile.displayName}
              locale={locale}
              organizationDisplayName={profile.organizationDisplayName}
            />
            <dl className="detail-list">
              <div>
                <dt>{text.profileRole}</dt>
                <dd>{plainCode(text, profile.activeRole)}</dd>
              </div>
              <div>
                <dt>{text.profileEmail}</dt>
                <dd>
                  {profile.email}{' '}
                  {profile.emailVerified ? (
                    <BadgeCheck aria-label={text.profileVerified} size={16} />
                  ) : (
                    <CircleAlert aria-label={text.profileNotVerified} size={16} />
                  )}
                </dd>
              </div>
              <div>
                <dt>{text.profileMobile}</dt>
                <dd>{profile.mobileVerified ? text.profileVerified : text.profileNotVerified}</dd>
              </div>
            </dl>
          </section>
          {identity.session.roles.has('OWNER') && profile.mobileVerified ? (
            <WhatsAppAccountLink
              key={identity.session.accountReference}
              relationships={whatsappRelationships}
              relationshipsUnavailable={whatsappRelationshipsUnavailable}
            />
          ) : null}
          <section aria-labelledby="login-methods-heading">
            <h2 id="login-methods-heading">{text.profileLoginMethods}</h2>
            <ul className="method-list">
              {loginMethods.items.map((method) => (
                <li key={method.provider}>
                  {method.provider === 'EMAIL' ? <Mail aria-hidden="true" /> : <Smartphone aria-hidden="true" />}
                  <div>
                    <strong>{plainCode(text, method.provider)}</strong>
                    <span>{method.maskedIdentifier ?? text.profileWithheld}</span>
                  </div>
                  <span className="status-label">{plainCode(text, method.state)}</span>
                </li>
              ))}
            </ul>
          </section>
          <section id="billing" aria-labelledby="billing-heading">
            <h2 id="billing-heading">{text.profileBilling}</h2>
            <BillingProfileForm />
          </section>
        </div>
      </section>
    );
  } catch (error) {
    logServerFailure('web.portal.profile.request_failed', error);
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.returnHome}
        back
        kind="error"
        title={text.profileUnavailable}
        description={messages.profileUnavailableDescription}
      />
    );
  }
}
