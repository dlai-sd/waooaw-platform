'use client';

// Implements: work-contracts/WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md WC195-R002, R003
// Constitutional basis: C-001, C-023, C-042, C-063

import { useCallback, useEffect, useState } from 'react';
import { monthRange, operationApi, type ItemView, type OperationFrame } from '@/lib/agent-operation';

export type WorkbenchData = {
  nodes: ItemView[];
  events: ItemView[];
  posts: ItemView[];
  labels: ItemView[];
  digests: ItemView[];
};

// One place that reads everything the workbench shows, so the counts, the table and the editor never disagree.
export function useWorkbenchData(relationshipId: string, initialFrame: OperationFrame, year: number, month: number) {
  const [frame, setFrame] = useState(initialFrame);
  const [data, setData] = useState<WorkbenchData | null>(null);
  const [failed, setFailed] = useState(false);

  const load = useCallback(async () => {
    const range = monthRange(year, month);
    const [nextFrame, tree, calendar, posts, labels, digests] = await Promise.all([
      operationApi.frame(relationshipId),
      operationApi.planTree(relationshipId),
      operationApi.calendar(relationshipId, range.from, range.to),
      operationApi.items(relationshipId, 'CONTENT'),
      operationApi.items(relationshipId, 'PROFILE_LABEL'),
      operationApi.items(relationshipId, 'DIGEST'),
    ]);
    if (!nextFrame.ok || !tree.ok || !calendar.ok) {
      setFailed(true);
      return;
    }
    setFailed(false);
    setFrame(nextFrame.data);
    setData({
      nodes: tree.data.nodes,
      events: calendar.data.entries.filter((entry) => entry.kind === 'EVENT' || entry.kind === 'PLACEHOLDER'),
      posts: posts.ok ? posts.data : [],
      labels: labels.ok ? labels.data : [],
      digests: digests.ok ? digests.data : [],
    });
  }, [relationshipId, year, month]);

  useEffect(() => {
    void load();
  }, [load]);

  return { frame, data, failed, reload: load };
}
