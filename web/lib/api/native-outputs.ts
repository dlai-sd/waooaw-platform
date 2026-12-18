import 'server-only';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1, §6.2 (WC220-R059, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

import { workbenchExperienceCapabilities } from '@/lib/api/workbench-capabilities';
import { type OutputsResponse, outputCapabilities, parseOutputsResponse } from '@/lib/native-conversation/outputs';
import { logServerFailure } from '@/lib/server-failure';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

// Never throws: a switch that is off, an agent without the puzzle or an unreachable service each mean "show only the
// delivered conversation entry".
export async function getWorkspaceOutputs(relationshipId: string, accessToken: string): Promise<OutputsResponse | null> {
  try {
    const response = await fetch(
      `${businessPlatformUrl}/api/v1/relationships/${encodeURIComponent(relationshipId)}/workspace/outputs`,
      {
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${accessToken}`,
          'X-Experience-Capabilities': `${workbenchExperienceCapabilities};${outputCapabilities}`,
        },
        cache: 'no-store',
      }
    );
    if (!response.ok) return null;
    return parseOutputsResponse(await response.json());
  } catch (error) {
    logServerFailure('web.api.native_outputs.failed', error);
    return null;
  }
}

// The Founder switch rides on the outputs answer of any relationship; a customer with none cannot tell, and the delivered cards stay.
export async function nativeUiOn(accessToken: string, relationshipId: string | undefined): Promise<boolean> {
  if (!relationshipId) return false;
  const outputs = await getWorkspaceOutputs(relationshipId, accessToken);
  return outputs !== null && outputs.switchOn;
}
