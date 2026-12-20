// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows S-08, G-15
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Client-side only: the Guide's knowledge and its answers are decided on the server. This only keeps the panel from showing the
// same reply twice and from offering a link to the page the customer is already on.

import type { PortalInteractionMessageV1 } from '@/lib/api/generated/models/PortalInteractionMessageV1';
import type { PortalInteractionSurfaceV1 } from '@/lib/api/generated/models/PortalInteractionSurfaceV1';

type Capability = PortalInteractionMessageV1['capabilities'][number];

export interface GuideEntry {
  message: PortalInteractionMessageV1;
  /** True when the same reply text was already shown above; the panel then says so briefly instead of repeating it. */
  repeated: boolean;
  /** Only the links that lead somewhere new. */
  capabilities: Capability[];
}

const surfaceRoutes: Partial<Record<PortalInteractionSurfaceV1, string>> = {
  MY_AGENTS: '/professionals/mine',
  MARKETPLACE: '/marketplace',
  ALERTS: '/alerts',
  SETTINGS: '/settings',
};

const pathOf = (destination: string) => destination.split(/[?#]/)[0].replace(/\/+$/, '') || '/';

const replyText = (message: PortalInteractionMessageV1) =>
  message.content
    .map((block) => block.text)
    .join('\n')
    .replace(/\s+/g, ' ')
    .trim()
    .toLowerCase();

export function guideEntries(
  messages: PortalInteractionMessageV1[],
  currentSurface: PortalInteractionSurfaceV1,
  pathname: string | null | undefined
): GuideEntry[] {
  const here = new Set<string>();
  const surfaceRoute = surfaceRoutes[currentSurface];
  if (surfaceRoute) here.add(surfaceRoute);
  if (pathname) here.add(pathOf(pathname));
  const shown = new Set<string>();
  return messages.map((message) => {
    if (message.actor === 'CUSTOMER') return { message, repeated: false, capabilities: message.capabilities };
    const text = replyText(message);
    const repeated = text !== '' && shown.has(text);
    if (text) shown.add(text);
    return {
      message,
      repeated,
      capabilities: repeated
        ? []
        : message.capabilities.filter((capability) => !here.has(pathOf(capability.destination))),
    };
  });
}
