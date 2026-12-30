// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S11 (M05-A01, ADD-18); alerts-oversight contract (GET /api/v1/alert-controls/alerts)
// Constitutional basis: C-001, C-023, C-059, C-063

// The Business Platform raises the owner's existing approvals-waiting alert when a standing finding is proposed
// (RealWorkIngestController). This reads that alert back; it never raises, sends or counts a notification.

export type OwnerAlertRef = { subjectId: string; readState: string; occurredAt: string };

// Reads the alert inbox response defensively. Anything that is not the expected shape is "not readable", never "no alerts".
export function ownerAlertsFromInbox(payload: unknown): OwnerAlertRef[] | null {
  const items = (payload as { items?: unknown } | null)?.items;
  if (!Array.isArray(items)) return null;
  const refs: OwnerAlertRef[] = [];
  for (const entry of items) {
    const alert = entry as {
      category?: unknown;
      readState?: unknown;
      occurredAt?: unknown;
      destination?: { surface?: unknown; subjectId?: unknown } | null;
    };
    if (alert.category !== 'APPROVALS' || alert.destination?.surface !== 'ALERTS') continue;
    const subjectId = alert.destination.subjectId;
    if (typeof subjectId !== 'string' || typeof alert.readState !== 'string') continue;
    refs.push({
      subjectId: subjectId.toLowerCase(),
      readState: alert.readState,
      occurredAt: typeof alert.occurredAt === 'string' ? alert.occurredAt : '',
    });
  }
  return refs;
}
