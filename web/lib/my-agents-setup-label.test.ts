import { setupLabel } from './my-agents-wording';

describe('setupLabel', () => {
  it('says no skills are enabled while setup is complete with none', () => {
    expect(setupLabel('COMPLETE', 0)).toBe('Setup complete, no skills enabled yet');
  });

  it('keeps the plain state once a skill is enabled or setup is not complete', () => {
    expect(setupLabel('COMPLETE', 1)).toBe('COMPLETE');
    expect(setupLabel('IN_PROGRESS', 0)).toBe('IN PROGRESS');
  });
});
