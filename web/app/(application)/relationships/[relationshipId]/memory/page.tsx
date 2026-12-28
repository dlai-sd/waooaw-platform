// Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R006 (A6)
// Constitutional basis: C-001, C-059, C-063

import Link from 'next/link';
import { redirect } from 'next/navigation';
import { OwnerMemoryPanel } from '@/components/owner-memory/OwnerMemoryPanel';
import { correctionsMessages } from '@/lib/corrections-i18n';
import { getRequestI18n } from '@/lib/i18n-server';
import { ownerMemoryMessages } from '@/lib/owner-memory-i18n';
import { getServerAccessToken } from '@/lib/server-auth';

// What the owner said and the platform remembers: the list is read by the browser through its own route, so the page draws only the frame.
export default async function OwnerMemoryPage({ params }: { params: Promise<{ relationshipId: string }> }) {
  if (!(await getServerAccessToken())) redirect('/login');
  const { relationshipId } = await params;
  const { locale } = await getRequestI18n();
  return (
    <>
      <OwnerMemoryPanel copy={ownerMemoryMessages(locale)} relationshipId={relationshipId} />
      <p>
        <Link href={`/relationships/${encodeURIComponent(relationshipId)}/corrections`}>
          {correctionsMessages(locale).title}
        </Link>
      </p>
    </>
  );
}
