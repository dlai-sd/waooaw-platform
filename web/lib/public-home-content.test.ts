// Implements: work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002, R005
// Constitutional basis: C-059 (Implementation Traceability)
import { deriveTuningWeek, homeContent } from './public-home-content';

describe('tuning week', () => {
  const steer = homeContent.steer;

  it('asks for a yes on every action unless the customer allows more', () => {
    expect(deriveTuningWeek({ goal: 0, skills: [0, 1], ask: 0 })).toEqual([
      { text: 'Campaign plan to grow reach', status: 'ask' },
      { text: 'Posts drafted for your pages', status: 'ask' },
    ]);
    expect(deriveTuningWeek({ goal: 1, skills: [0, 1], ask: 1 }).map((row) => row.status)).toEqual(['go', 'go']);
  });

  it('always asks before an ad boost, whatever the approval choice', () => {
    expect(deriveTuningWeek({ goal: 2, skills: [2], ask: 1 })).toEqual([{ text: steer.rowAds, status: 'ask' }]);
  });

  it('says plainly when nothing is switched on', () => {
    expect(deriveTuningWeek({ goal: 0, skills: [], ask: 0 })).toEqual([{ text: steer.empty, status: 'empty' }]);
  });

  it('declares presets that stay inside the controls', () => {
    for (const preset of steer.presets) {
      expect(preset.goal).toBeLessThan(steer.goals.length);
      expect(preset.ask).toBeLessThan(steer.asks.length);
      for (const skill of preset.skills) expect(skill).toBeLessThan(steer.skills.length);
    }
  });
});
