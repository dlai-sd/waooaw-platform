// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R015
// Constitutional basis: C-048, C-049, C-063
import { scoreMaturity } from './maturity';

describe('scoreMaturity', () => {
  it('leaves an area unscored when no line is evidence for it, and does not publish below seven areas', () => {
    const result = scoreMaturity(['Website: https://example.org', 'Posting frequency: 3 a week'], ['Instagram']);

    expect(result.state).toBe('IN_PROGRESS');
    expect(result.auditScore).toBeNull();
    expect(result.coverage).toBe('2/10');
    const presence = result.rows.find((row) => row.id === 'ONLINE_PRESENCE');
    expect(presence?.evidence).toEqual(['Website: https://example.org', 'Instagram: present']);
    expect(presence?.score).toBe(6);
    expect(result.rows.find((row) => row.id === 'LEAD_HANDLING')).toMatchObject({ score: null, evidence: [] });
  });

  it('publishes the average to one decimal and a whole display level once seven areas have evidence', () => {
    const lines = [
      'Goal: 40 new patients booked',
      'Website: https://example.org',
      'Google listing claimed',
      'Posting frequency: 3 a week',
      'We reply to every comment',
      'Booking by WhatsApp',
      'Repeat patients get a reminder',
      'PAN: ABCDE1234F',
    ];
    const result = scoreMaturity(lines, []);

    expect(result.state).toBe('PUBLISHED');
    expect(result.coverage).toBe('8/10');
    expect(result.auditScore).toBe(4);
    expect(result.displayLevel).toBe(4);
    expect(
      result.rows.filter((row) => row.score !== null).every((row) => (row.score ?? 0) >= 1 && (row.score ?? 0) <= 10)
    ).toBe(true);
  });

  it('caps a score at 10', () => {
    const many = Array.from({ length: 9 }, (_, index) => `Website link ${index}`);
    expect(scoreMaturity(many, []).rows.find((row) => row.id === 'ONLINE_PRESENCE')?.score).toBe(10);
  });
});
