// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R064)
// Constitutional basis: C-001, C-049, C-059, C-101

import { nativeCopy } from './copy';
import { customerWord, isStopped, looksLikeCode, plainCode, withoutCodes } from './stopped';

const copy = nativeCopy('en');

describe('plain words for the codes the platform names (WC-221 G-20 to G-22)', () => {
  it('knows a stopped relationship however the platform spells it', () => {
    for (const state of ['STOPPED_EMERGENCY', 'stopped_emergency', 'STOPPED']) expect(isStopped(state)).toBe(true);
    for (const state of ['TRIAL_ACTIVE', 'ACTIVE', 'PAUSED', '', null, undefined]) expect(isStopped(state)).toBe(false);
  });

  it('writes each known code in plain words', () => {
    expect(plainCode('STOPPED_EMERGENCY', copy)).toBe('Work is stopped');
    expect(plainCode('TRIAL_ACTIVE', copy)).toBe('Free trial');
    expect(plainCode('NO_ACCEPTED_SKILL', copy)).toBe('No work is set up for this professional yet');
    expect(plainCode('CONTRACT_ACCEPTED_PENDING_PAYMENT', copy)).toBe('Waiting for payment');
  });

  it('never gives a code back: an unknown one becomes plain words or the fallback given', () => {
    expect(plainCode('SOME_NEW_INTERNAL_STATE', copy)).toBe('Not available right now');
    expect(plainCode('DIGITAL_MARKETING_LOCAL_SERVICE', copy, 'Digital Marketing Professional')).toBe(
      'Digital Marketing Professional'
    );
  });

  it('cleans free text of every code, keeping the words around them', () => {
    const line = withoutCodes(
      'No accepted Skills. Reason: NO_ACCEPTED_SKILL while DIGITAL_MARKETING_LOCAL_SERVICE waits',
      copy
    );
    expect(line).toBe('No accepted Skills. Reason: No work is set up for this professional yet while waits');
    expect(line).not.toMatch(/[A-Z]+_[A-Z]+/);
  });

  it('leaves a one-word status as it came and writes an internal code in plain words', () => {
    expect(customerWord('ACTIVE', copy)).toBe('ACTIVE');
    expect(customerWord('EXPIRED', copy)).toBe('EXPIRED');
    expect(customerWord('TRIAL_ACTIVE', copy)).toBe('Free trial');
    expect(customerWord('STOPPED', copy)).toBe('Work is stopped');
    expect(looksLikeCode('STOPPED_EMERGENCY')).toBe(true);
    expect(looksLikeCode('Work is stopped')).toBe(false);
  });

  it('has the same words in Hindi and Marathi, none of them a code', () => {
    for (const locale of ['hi', 'mr']) {
      const words = nativeCopy(locale);
      for (const code of ['STOPPED_EMERGENCY', 'TRIAL_ACTIVE', 'NO_ACCEPTED_SKILL', 'PAUSED']) {
        const plain = plainCode(code, words);
        expect(plain).toMatch(/[\u0900-\u097F]/);
        expect(plain).not.toMatch(/_/);
      }
    }
  });
});
