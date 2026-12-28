'use client';

import { usePathname } from 'next/navigation';
import { AskForHelp } from '@/components/constitutional/AskForHelp';

export function RouteAwareAskForHelp() {
  const pathname = usePathname();
  const match = pathname.match(/^\/relationships\/([^/]+)(?:\/|$)/);
  return <AskForHelp relationshipId={match ? decodeURIComponent(match[1]) : null} />;
}
