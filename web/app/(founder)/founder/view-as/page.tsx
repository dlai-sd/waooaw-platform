// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import { ViewAsPicker } from '@/components/founder/ViewAsPicker';
import { requireFounderPage } from '@/lib/api/founder-server';
import { loadViewAsPicker } from '@/lib/view-as-server';

export const dynamic = 'force-dynamic';

const one = (value: string | string[] | undefined) => (Array.isArray(value) ? value[0] : value);

export default async function FounderViewAsPage({
  searchParams,
}: { searchParams: Promise<{ name?: string | string[]; cursor?: string | string[] }> }) {
  const { accessToken } = await requireFounderPage();
  const query = await searchParams;
  const name = one(query.name)?.slice(0, 120);
  const picker = await loadViewAsPicker(accessToken, { name, cursor: one(query.cursor) });
  return <ViewAsPicker name={name ?? ''} picker={picker} />;
}
