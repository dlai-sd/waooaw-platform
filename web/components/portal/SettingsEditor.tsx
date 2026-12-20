'use client';

// Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R004
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-042 (Localization), C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import { useState } from 'react';
import type { NotificationPreferences } from '@/lib/api/generated/models/NotificationPreferences';
import { NotificationChannel } from '@/lib/api/generated/models/NotificationChannel';
import { type PageCopy, pageCopy } from '@/lib/page-i18n';
import { resolveLocale, supportedLocales, type SupportedLocale } from '@/lib/preferences';

const languageNames: Record<SupportedLocale, string> = {
  en: 'English',
  hi: 'हिन्दी (Hindi)',
  mr: 'मराठी (Marathi)',
  ta: 'தமிழ் (Tamil)',
  te: 'తెలుగు (Telugu)',
  kn: 'ಕನ್ನಡ (Kannada)',
  gu: 'ગુજરાતી (Gujarati)',
  bn: 'বাংলা (Bengali)',
  ml: 'മലയാളം (Malayalam)',
  pa: 'ਪੰਜਾਬੀ (Punjabi)',
  ur: 'اردو (Urdu)',
};

const channelLabels = (text: PageCopy): Array<[NotificationChannel, string]> => [
  [NotificationChannel.InApp, text.settingsInApp],
  [NotificationChannel.Email, text.settingsEmail],
  [NotificationChannel.Whatsapp, 'WhatsApp'],
];

const kinds = (text: PageCopy): Array<[keyof NotificationPreferences, string]> => [
  ['approvalRequests', text.settingsApprovalRequests],
  ['maturityReports', text.settingsMaturityReports],
  ['monthlyNarratives', text.settingsMonthlyNarratives],
  ['selfGovernanceAlerts', text.settingsSelfGovernanceAlerts],
];

export function SettingsEditor({
  locale,
  notificationPreferences,
  theme,
  timestampVisibility,
}: { locale: string; notificationPreferences: NotificationPreferences; theme: string; timestampVisibility: string }) {
  const text = pageCopy(locale);
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved' | 'error' | 'approvals'>('idle');
  const selectedTheme = theme === 'LIGHT' ? 'LIGHT' : 'DARK';
  async function submit(formData: FormData) {
    const chosen = Object.fromEntries(
      kinds(text).map(([kind]) => [kind, formData.getAll(kind).map(String) as NotificationChannel[]])
    ) as unknown as NotificationPreferences;
    // An approval request that reaches nowhere would silently block work, so at least one channel stays on.
    if (chosen.approvalRequests.length === 0) {
      setStatus('approvals');
      return;
    }
    setStatus('saving');
    const response = await fetch('/api/identity/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        idempotencyKey: crypto.randomUUID(),
        settings: {
          schemaVersion: '1.0.0',
          locale: formData.get('locale'),
          theme: formData.get('theme'),
          timestampVisibility: formData.get('timestampVisibility'),
          notificationPreferences: chosen,
        },
      }),
    });
    setStatus(response.ok ? 'saved' : 'error');
    if (response.ok) {
      document.cookie = `waooaw-locale=${formData.get('locale')}; Path=/; Max-Age=31536000; SameSite=Lax`;
      document.cookie = `waooaw-theme=${String(formData.get('theme')).toLowerCase()}; Path=/; Max-Age=31536000; SameSite=Lax`;
    }
  }
  return (
    <form
      className="portal-form portal-form-inline"
      onSubmit={(event) => {
        event.preventDefault();
        void submit(new FormData(event.currentTarget));
      }}
    >
      <label>
        {text.settingsLanguage}
        <select name="locale" defaultValue={resolveLocale(locale)}>
          {supportedLocales.map((code) => (
            <option key={code} value={code}>
              {languageNames[code]}
            </option>
          ))}
        </select>
      </label>
      <label>
        {text.settingsTheme}
        <select name="theme" defaultValue={selectedTheme}>
          <option value="LIGHT">{text.settingsLight}</option>
          <option value="DARK">{text.settingsDark}</option>
        </select>
      </label>
      <label>
        {text.settingsTimestamps}
        <select name="timestampVisibility" defaultValue={timestampVisibility}>
          <option value="RELATIVE">{text.settingsRelative}</option>
          <option value="ABSOLUTE">{text.settingsAbsolute}</option>
        </select>
      </label>
      {kinds(text).map(([kind, label]) => (
        <fieldset key={kind}>
          <legend>{label}</legend>
          {channelLabels(text).map(([channel, channelLabel]) => (
            <label key={channel}>
              <input
                type="checkbox"
                name={kind}
                value={channel}
                defaultChecked={notificationPreferences[kind].includes(channel)}
              />
              {channelLabel}
            </label>
          ))}
        </fieldset>
      ))}
      <button className="primary-command" disabled={status === 'saving'} type="submit">
        {status === 'saving' ? text.settingsSaving : text.settingsSave}
      </button>
      <output>
        {status === 'saved'
          ? text.settingsSaved
          : status === 'error'
            ? text.settingsSaveFailed
            : status === 'approvals'
              ? text.settingsKeepApprovals
              : ''}
      </output>
    </form>
  );
}
