// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-059, C-063, C-101

import { logServerFailure } from '@/lib/server-failure';
import { Bell, Globe2, Link2, MoonStar, ShieldCheck } from 'lucide-react';
import Link from 'next/link';
import { SessionManager } from '@/components/auth/SessionManager';
import { DataRightsPanel } from '@/components/portal/DataRightsPanel';
import { SettingsEditor } from '@/components/portal/SettingsEditor';
import { LookAndFeelPanel } from '@/components/shell/SkinControls';
import { SectionTabs } from '@/components/system/SectionTabs';
import { StateView } from '@/components/system/StateView';
import { getRequestI18n } from '@/lib/i18n-server';
import { pageCopy, plainCode } from '@/lib/page-i18n';
import { getRequestAppearance } from '@/lib/skin-server';
import { getCustomerSettings, getIdentitySession } from '@/lib/api/identity';
import { resolvePlatformAccess } from '@/lib/platform-access-server';
import { getServerAccessToken, getServerSessionToken } from '@/lib/server-auth';
import { listSessions } from '@/lib/web-session-store';

export default async function SettingsPage() {
  const [{ locale, messages }, accessToken] = await Promise.all([getRequestI18n(), getServerAccessToken()]);
  const text = pageCopy(locale);
  if (!accessToken) {
    return (
      <StateView
        actionHref="/login"
        actionLabel={text.signIn}
        kind="error"
        title={text.settingsUnavailable}
        description={text.settingsSignInAgain}
      />
    );
  }

  try {
    const identity = await getIdentitySession(accessToken);
    if (identity.kind === 'registration-required') {
      if ((await resolvePlatformAccess(accessToken)).administrator) {
        return (
          <StateView
            actionHref="/home"
            actionLabel={text.settingsGoHome}
            kind="empty"
            title={text.settingsStaffTitle}
            description={text.settingsStaffBody}
          />
        );
      }
      return (
        <StateView
          actionHref="/marketplace"
          actionLabel={text.browseMarketplace}
          kind="empty"
          title={text.settingsRegisterTitle}
          description={text.settingsRegisterBody}
        />
      );
    }
    if (identity.kind !== 'ready') throw new Error('Customer identity is unavailable.');
    const sessionToken = await getServerSessionToken();
    if (!sessionToken) throw new Error('Customer session is unavailable.');
    const [settings, sessions] = await Promise.all([getCustomerSettings(accessToken), listSessions(sessionToken)]);
    const appearance = await getRequestAppearance();
    return (
      <section className="portal-page" aria-labelledby="settings-title">
        <header className="portal-heading">
          <p className="eyebrow">{messages.preferences}</p>
          <h1 id="settings-title">{messages.settings}</h1>
          <p>{messages.settingsDescription}</p>
        </header>
        <SectionTabs
          idPrefix="settings"
          label={messages.sectionsLabel}
          pickerLabel={messages.sectionPicker}
          stepWords={{ back: messages.stepBack, counter: messages.stepCounter, next: messages.stepNext }}
          sections={[
            {
              id: 'look',
              label: messages.lookAndFeel,
              content: (
                <LookAndFeelPanel
                  initial={{
                    density: appearance.density,
                    layout: appearance.layout,
                    palette: appearance.palette,
                    reduceMotion: appearance.reduceMotion,
                    skin: appearance.skin,
                  }}
                  messages={messages}
                  showLanguage={false}
                />
              ),
            },
            {
              id: 'preferences',
              label: messages.preferences,
              content: (
                <>
                  <SettingsEditor
                    locale={settings.locale}
                    notificationPreferences={settings.notificationPreferences}
                    theme={settings.theme}
                    timestampVisibility={settings.timestampVisibility}
                  />
                  <div className="settings-grid">
                    <section>
                      <Globe2 aria-hidden="true" />
                      <h2>{text.settingsLanguageTime}</h2>
                      <dl className="detail-list">
                        <div>
                          <dt>{text.settingsLanguage}</dt>
                          <dd>{settings.locale}</dd>
                        </div>
                        <div>
                          <dt>{text.settingsTimestamps}</dt>
                          <dd>{plainCode(text, settings.timestampVisibility)}</dd>
                        </div>
                      </dl>
                    </section>
                    <section>
                      <MoonStar aria-hidden="true" />
                      <h2>{text.settingsAppearance}</h2>
                      <p>
                        {text.settingsThemePreference} <strong>{plainCode(text, settings.theme)}</strong>
                      </p>
                    </section>
                    <section className="settings-wide">
                      <Bell aria-hidden="true" />
                      <h2>{text.settingsNotifications}</h2>
                      <p>{text.settingsNotificationsBody}</p>
                      <p>
                        <Link href="/alerts">{text.settingsAlertsLink}</Link>
                      </p>
                    </section>
                  </div>
                </>
              ),
            },
            {
              id: 'accounts',
              label: messages.settingsAccounts,
              content: (
                <div className="settings-grid">
                  <section className="settings-wide">
                    <Link2 aria-hidden="true" />
                    <h2>{text.settingsConnected}</h2>
                    <p>
                      {text.settingsConnectedBody} <Link href="/connections">{text.settingsSeeConnected}</Link>
                    </p>
                  </section>
                </div>
              ),
            },
            {
              id: 'security',
              label: messages.settingsSecurity,
              content: (
                <div className="settings-grid">
                  <section className="settings-wide">
                    <ShieldCheck aria-hidden="true" />
                    <h2>{text.settingsSecurityActions}</h2>
                    {settings.availableSecurityActions?.length ? (
                      <ul className="compact-list">
                        {settings.availableSecurityActions.map((action) => (
                          <li key={action}>{plainCode(text, action)}</li>
                        ))}
                      </ul>
                    ) : (
                      <p>{text.settingsNoSecurity}</p>
                    )}
                  </section>
                  <SessionManager initialSessions={sessions} />
                </div>
              ),
            },
            {
              id: 'data',
              label: messages.settingsData,
              content: (
                <div className="settings-grid">
                  <DataRightsPanel />
                </div>
              ),
            },
          ]}
        />
      </section>
    );
  } catch (error) {
    logServerFailure('web.portal.settings.request_failed', error);
    return (
      <StateView
        actionHref="/home"
        actionLabel={messages.returnHome}
        back
        kind="error"
        title={text.settingsUnavailable}
        description={text.settingsFailedBody}
      />
    );
  }
}
