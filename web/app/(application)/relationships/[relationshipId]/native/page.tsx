// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1, §6.2 (WC220-R059, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

import { redirect } from 'next/navigation';
import { NativeWorkspace } from '@/components/native-conversation/NativeWorkspace';
import { getRelationship } from '@/lib/api/relationships';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { getRequestI18n } from '@/lib/i18n-server';
import { nativeEntryAvailable } from '@/lib/native-conversation/outputs';
import { getServerAccessToken } from '@/lib/server-auth';
import '../../../native-conversation.css';

// The output window of the AI native conversation. The conversation itself is the delivered dock, mounted by the shell for every
// /relationships/{id} route, so this page draws only the window beside it.
export default async function NativeConversationPage({ params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await getServerAccessToken();
  if (!accessToken) redirect('/login');
  const { relationshipId } = await params;
  const [relationship, outputs, { locale }] = await Promise.all([
    getRelationship(relationshipId, accessToken),
    getWorkspaceOutputs(relationshipId, accessToken),
    getRequestI18n(),
  ]);
  // Switch off, or an agent without the puzzle: the delivered relationship page is the only place to be.
  if (!outputs || !nativeEntryAvailable(outputs)) redirect(`/relationships/${encodeURIComponent(relationshipId)}`);
  return (
    <div className="nt-page">
      <NativeWorkspace
        hired={relationship.state === 'ACTIVE'}
        initial={outputs}
        locale={locale}
        relationshipId={relationshipId}
      />
    </div>
  );
}
