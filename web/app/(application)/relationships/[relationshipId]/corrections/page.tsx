// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009
// Constitutional basis: C-001, C-059, C-063

import { redirect } from 'next/navigation';
import { CorrectionsPanel } from '@/components/corrections/CorrectionsPanel';
import { correctionsMessages } from '@/lib/corrections-i18n';
import { getRequestI18n } from '@/lib/i18n-server';
import { getServerAccessToken } from '@/lib/server-auth';

// The corrections to figures the owner was shown: the list is read by the browser through its own route, so the page draws only the frame.
export default async function CorrectionsPage({ params }: { params: Promise<{ relationshipId: string }> }) {
  if (!(await getServerAccessToken())) redirect('/login');
  const { relationshipId } = await params;
  const { locale } = await getRequestI18n();
  return <CorrectionsPanel copy={correctionsMessages(locale)} relationshipId={relationshipId} />;
}
