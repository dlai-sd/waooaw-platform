/** @jest-environment node */

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R011
// Constitutional basis: C-049 (Honest Limitation), C-059

import type { ConversationMessageV1 } from '@/lib/api/generated/models/ConversationMessageV1';
import { failedRuns } from './ConversationExperience';

const message = (id: string, actor: 'CUSTOMER' | 'PROFESSIONAL', processingState: string, text = id) =>
  ({ messageId: id, actor, processingState, content: [{ text }] }) as unknown as ConversationMessageV1;

describe('failedRuns: repeated failed replies fold into one calm line', () => {
  it('folds two or more customer messages that failed in a row, with the last one to send again', () => {
    const runs = failedRuns([
      message('m1', 'CUSTOMER', 'FAILED', 'hello'),
      message('m2', 'PROFESSIONAL', 'FAILED'),
      message('m3', 'CUSTOMER', 'FAILED', 'hi'),
      message('m4', 'PROFESSIONAL', 'FAILED'),
    ]);

    expect(runs).toHaveLength(1);
    expect(runs[0]).toMatchObject({ first: 'm1', customers: 2, lastCustomerText: 'hi' });
    expect(runs[0].ids).toEqual(['m1', 'm2', 'm3', 'm4']);
  });

  it('leaves a single failed exchange as it is, because nothing is repeated', () => {
    expect(failedRuns([message('m1', 'CUSTOMER', 'FAILED'), message('m2', 'PROFESSIONAL', 'FAILED')])).toEqual([]);
  });

  it('never folds a message that was processed, so a good reply between failures breaks the run', () => {
    const runs = failedRuns([
      message('m1', 'CUSTOMER', 'FAILED'),
      message('m2', 'PROFESSIONAL', 'COMPLETED'),
      message('m3', 'CUSTOMER', 'FAILED'),
    ]);

    expect(runs).toEqual([]);
  });
});
