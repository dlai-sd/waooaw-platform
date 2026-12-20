'use client';

// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-059, C-063, C-101

import { useState } from 'react';
import { pageCopy } from '@/lib/page-i18n';

export function ProfileEditor({
  displayName,
  organizationDisplayName,
  locale,
}: { displayName: string; organizationDisplayName: string; locale?: string }) {
  const text = pageCopy(locale);
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle');

  async function submit(formData: FormData) {
    setStatus('saving');
    const response = await fetch('/api/identity/profile', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        displayName: formData.get('displayName'),
        organizationDisplayName: formData.get('organizationDisplayName'),
        idempotencyKey: crypto.randomUUID(),
      }),
    });
    setStatus(response.ok ? 'saved' : 'error');
  }

  return (
    <form
      className="portal-form"
      onSubmit={(event) => {
        event.preventDefault();
        void submit(new FormData(event.currentTarget));
      }}
    >
      <label>
        {text.profileDisplayName}
        <input name="displayName" defaultValue={displayName} required maxLength={120} />
      </label>
      <label>
        {text.profileOrganization}
        <input name="organizationDisplayName" defaultValue={organizationDisplayName} required maxLength={160} />
      </label>
      <button className="primary-command" disabled={status === 'saving'} type="submit">
        {status === 'saving' ? text.settingsSaving : text.profileSave}
      </button>
      <output>{status === 'saved' ? text.profileSaved : status === 'error' ? text.profileSaveFailed : ''}</output>
    </form>
  );
}
