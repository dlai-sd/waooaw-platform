// covers S11 M05-A01, ADD-18 (D15 reuse: the existing approvals-waiting alert read back onto the finding)
import { render, screen } from '@testing-library/react';
import type { RealWorkArtifactItem, RealWorkSnapshot } from '@/lib/api/real-work-types';
import { experienceCopy } from '@/lib/experience/copy';
import { proactiveFromRealWork } from '@/lib/experience/proactive/artifacts';
import { ownerAlertsFromInbox } from '@/lib/experience/proactive/notices';
import { ProactiveBriefing } from './proactive/ProactiveBriefing';

const { copy } = experienceCopy('en');

const artifact = (id: string, version: number, origin: string): RealWorkArtifactItem =>
  ({
    artifact: {
      artifactId: id,
      artifactType: 'CALENDAR_POST_DRAFT',
      version,
      digest: 'a'.repeat(64),
      status: 'PROPOSED',
      plainLanguageSummary: 'A Friday post.',
      limitations: [],
      originDispatchId: origin,
    },
    decisions: { approval: null, scopeConfirmation: null, executable: false, blockedReason: null },
  }) as RealWorkArtifactItem;

const snapshot = (items: RealWorkArtifactItem[]): RealWorkSnapshot => ({
  artifacts: { commandContext: null, items },
  timeline: { relationshipId: 'r', events: [], workItems: [], emergencyStopActive: false },
  outcomes: null,
});

const inbox = (items: unknown[]) => ({ schemaVersion: '1.0.0', items });
const alert = (subjectId: string, readState = 'UNREAD', category = 'APPROVALS') => ({
  alertId: 'al1',
  category,
  readState,
  occurredAt: '2026-12-02T00:00:00Z',
  destination: { surface: 'ALERTS', subjectId },
});

describe('owner alert read back onto a standing finding', () => {
  it('reads only approvals alerts that name a subject, and treats an unreadable inbox as unknown, not empty', () => {
    expect(ownerAlertsFromInbox(null)).toBeNull();
    expect(ownerAlertsFromInbox({ items: 'x' })).toBeNull();
    const refs = ownerAlertsFromInbox(inbox([alert('A1'), alert('b', 'READ', 'SAFETY'), { category: 'APPROVALS' }]));
    expect(refs).toEqual([{ subjectId: 'a1', readState: 'UNREAD', occurredAt: '2026-12-02T00:00:00Z' }]);
  });

  it('marks ALERTED when an alert names any artifact version of the dispatch, NOT_ALERTED when none does', () => {
    const delivery = proactiveFromRealWork(
      snapshot([artifact('a1', 1, 'd1'), artifact('a2', 2, 'd1'), artifact('b1', 1, 'd2')]),
      ownerAlertsFromInbox(inbox([alert('a1')]))
    );
    if (delivery.source !== 'OUTCOMES') throw new Error('expected outcomes');
    expect(delivery.alertsChecked).toBe(true);
    const byKey = Object.fromEntries(delivery.outcomes.map((outcome) => [outcome.dedupeKey, outcome.notice]));
    expect(byKey.d1).toMatchObject({ state: 'ALERTED', readState: 'UNREAD' });
    expect(byKey.d2).toEqual({ state: 'NOT_ALERTED' });
  });

  it('claims nothing about alerts when the inbox could not be read', () => {
    const delivery = proactiveFromRealWork(snapshot([artifact('a1', 1, 'd1')]), null);
    if (delivery.source !== 'OUTCOMES') throw new Error('expected outcomes');
    expect(delivery.alertsChecked).toBe(false);
    expect(delivery.outcomes[0].notice).toBeUndefined();
  });

  it('renders the alert state truthfully and drops the "not notified" line only when alerts were checked', () => {
    const outcomes = (alerts: ReturnType<typeof ownerAlertsFromInbox>) =>
      proactiveFromRealWork(snapshot([artifact('a1', 1, 'd1')]), alerts);
    const context = { relationshipStopped: false, authority: 'ACTIVE' as const };
    const { rerender } = render(
      <ProactiveBriefing
        context={context}
        delivery={outcomes(ownerAlertsFromInbox(inbox([alert('a1', 'READ')])))}
        experienceCopy={copy}
      />
    );
    expect(screen.getByText(/Told to you in your alerts/)).toHaveTextContent('read');
    expect(screen.queryByText(/not notified of these automatically/)).toBeNull();
    rerender(
      <ProactiveBriefing context={context} delivery={outcomes(ownerAlertsFromInbox(inbox([])))} experienceCopy={copy} />
    );
    expect(screen.getByText(/No alert was recorded/)).toBeTruthy();
    rerender(<ProactiveBriefing context={context} delivery={outcomes(null)} experienceCopy={copy} />);
    expect(screen.getByText(/not notified of these automatically/)).toBeTruthy();
  });
});
