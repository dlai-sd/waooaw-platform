import { endDateLabel } from './my-agents-wording';

describe('endDateLabel', () => {
  const now = new Date('2026-12-05T06:00:00Z');

  it('names the recorded end date and the days left', () => {
    expect(endDateLabel('2026-12-12T06:00:00Z', 'TRIAL', now)).toBe('Trial ends 12 Dec 2026 · 7 days left');
    expect(endDateLabel(new Date('2026-12-06T06:00:00Z'), 'HIRE_ENDING', now)).toBe(
      'Hire ends 6 Dec 2026 · 1 day left'
    );
  });

  it('says plainly when it has already ended or the date is unusable', () => {
    expect(endDateLabel('2026-12-01T06:00:00Z', 'TRIAL', now)).toBe('Trial ended 1 Dec 2026');
    expect(endDateLabel('not a date', 'TRIAL', now)).toBe('Trial end date to be confirmed');
  });
});
