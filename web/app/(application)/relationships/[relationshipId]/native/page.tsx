// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1, §6.2 (WC220-R059, WC220-R060)
// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.4 (WC220-R033)
// Constitutional basis: C-001, C-059, C-101

import { redirect } from 'next/navigation';
import { NativeWorkspace } from '@/components/native-conversation/NativeWorkspace';
import { getRelationship } from '@/lib/api/relationships';
import { getWorkspaceOutputs } from '@/lib/api/native-outputs';
import { listAgentPackages } from '@/lib/api/native-packages';
import { getNativeTrialFacts } from '@/lib/api/native-trial';
import { getProfessionalDisclosure } from '@/lib/api/professionals';
import { getRequestI18n } from '@/lib/i18n-server';
import { logServerFailure } from '@/lib/server-failure';
import { nativeEntryAvailable, findByKind } from '@/lib/native-conversation/outputs';
import { readPuzzle } from '@/lib/puzzle/declaration';
import { ExperienceHirePanels } from '@/components/experience/ExperienceHirePanels';
import { ExperienceNativePanels } from '@/components/experience/ExperienceNativePanels';
import { RelationshipShell } from '@/components/experience/RelationshipShell';
import { experienceCopy } from '@/lib/experience/copy';
import { isStopped } from '@/lib/native-conversation/stopped';
import { getServerAccessToken } from '@/lib/server-auth';
import '../../../native-conversation.css';
import '../../../native-trial.css';
import '../../../experience.css';

// The output window of the AI native conversation. The conversation itself is the delivered dock, mounted by the shell for every
// /relationships/{id} route, so this page draws only the window beside it.
// WC232: with the experience on, the same RelationshipShell as the relationship page wraps it (skip links, rights dock).
export default async function NativeConversationPage(props: { params: Promise<{ relationshipId: string }> }) {
  const content = await NativeConversationContent(props);
  if (process.env.WC232_EXPERIENCE_ENABLED !== 'true') return content;
  const accessToken = await getServerAccessToken();
  if (!accessToken) return content;
  const { relationshipId } = await props.params;
  const [relationship, { locale }] = await Promise.all([
    getRelationship(relationshipId, accessToken),
    getRequestI18n(),
  ]);
  const { copy, translated } = experienceCopy(locale);
  return (
    <RelationshipShell
      copy={copy}
      translated={translated}
      outcome={content}
      relationshipId={relationshipId}
      stopped={isStopped(relationship.state)}
    />
  );
}

async function NativeConversationContent({ params }: { params: Promise<{ relationshipId: string }> }) {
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
  // The pricing source names and prices the packages; the disclosure names the hire page. A failure of either shows nothing of its own.
  const version = relationship.professionalVersion;
  const hired = relationship.state === 'ACTIVE';
  const [packages, disclosure, facts] = await Promise.all([
    version ? listAgentPackages(accessToken, relationship.professionalType, version) : Promise.resolve([]),
    getProfessionalDisclosure(relationship.professionalType).catch((error) => {
      logServerFailure('web.native.disclosure_unavailable', error);
      return undefined;
    }),
    // Days left, the story, the hire start and the plan to confirm are the Business Platform's own answers, read here and again by
    // the browser through its routes; a part that cannot be read is null and the page says nothing about it.
    getNativeTrialFacts(relationshipId, accessToken, hired),
  ]);
  return (
    <div className="nt-page">
      <NativeWorkspace
        hireDefaults={
          disclosure
            ? {
                professionalType: relationship.professionalType,
                professionalVersion: disclosure.projectionVersion,
                slug: disclosure.customerRouteSlug,
              }
            : undefined
        }
        hired={hired}
        initial={outputs}
        locale={locale}
        packages={packages}
        relationshipId={relationshipId}
        stopped={isStopped(relationship.state)}
        trial={facts}
      />
      {process.env.WC232_EXPERIENCE_ENABLED === 'true' ? (
        <ExperienceNativePanels locale={locale} outputs={outputs.outputs} />
      ) : null}
      {process.env.WC232_EXPERIENCE_ENABLED === 'true' ? (
        <ExperienceHirePanels
          hired={hired}
          locale={locale}
          packages={packages}
          puzzle={(() => {
            const declaration = findByKind(outputs.outputs, 'PUZZLE');
            return declaration ? readPuzzle(declaration) : null;
          })()}
          relationshipId={relationshipId}
          trial={facts}
        />
      ) : null}
    </div>
  );
}
