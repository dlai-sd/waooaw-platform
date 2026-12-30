'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S01, S09-S13 (outcome sections of the experience shell)
// Constitutional basis: C-001, C-059

import { useEffect, useState } from 'react';
import type { RealWorkSnapshot } from '@/lib/api/real-work-types';
import { experienceCopy } from '@/lib/experience/copy';
import { authorityFromDelegation } from '@/lib/experience/proactive/authority';
import { proactiveFromRealWork } from '@/lib/experience/proactive/artifacts';
import type { StandingAuthorityState } from '@/lib/experience/proactive/model';
import { ownerAlertsFromInbox, type OwnerAlertRef } from '@/lib/experience/proactive/notices';
import { CreativeWorkspace } from './creative/CreativeWorkspace';
import { LearningLedgerPanel } from './learning/LearningLedgerPanel';
import { ProactiveBriefing } from './proactive/ProactiveBriefing';

// The contextual outcome sections of an operational relationship, drawn beside the conversation. Every section reads its own
// authoritative source through the existing same-origin routes; nothing here computes, infers or invents a figure.
export function ExperienceOutcome({
  relationshipId,
  locale,
  stopped,
}: {
  relationshipId: string;
  locale: string;
  stopped: boolean;
}) {
  const copy = experienceCopy(locale).copy;
  const [snapshot, setSnapshot] = useState<RealWorkSnapshot | null>(null);
  const [alerts, setAlerts] = useState<OwnerAlertRef[] | null>(null);
  const [authority, setAuthority] = useState<StandingAuthorityState>('UNKNOWN');
  const id = encodeURIComponent(relationshipId);

  useEffect(() => {
    let live = true;
    fetch(`/api/relationships/${id}/real-work`, { cache: 'no-store', credentials: 'same-origin' })
      .then((response) => (response.ok ? (response.json() as Promise<RealWorkSnapshot>) : null))
      .catch(() => null)
      .then((value) => live && setSnapshot(value));
    fetch(`/api/alert-controls/alerts?relationshipId=${id}&includeSnoozed=true&limit=100`, {
      cache: 'no-store',
      credentials: 'same-origin',
    })
      .then((response) => (response.ok ? response.json() : null))
      .catch(() => null)
      .then((value) => live && setAlerts(ownerAlertsFromInbox(value)));
    fetch(`/api/relationships/${id}/delegated-autonomy`, { cache: 'no-store', credentials: 'same-origin' })
      .then(async (response) => authorityFromDelegation(response.status, await response.json().catch(() => null)))
      .catch(() => authorityFromDelegation(0, null))
      .then((value) => live && setAuthority(value));
    return () => {
      live = false;
    };
  }, [id]);

  const halted = stopped || snapshot?.timeline?.emergencyStopActive === true;
  return (
    <div className="xp-outcome-sections">
      <ProactiveBriefing
        context={{ relationshipStopped: halted, authority }}
        delivery={proactiveFromRealWork(snapshot, alerts)}
        experienceCopy={copy}
      />
      <CreativeWorkspace locale={locale} relationshipId={relationshipId} stopped={halted} />
      <LearningLedgerPanel relationshipId={relationshipId} />
    </div>
  );
}
