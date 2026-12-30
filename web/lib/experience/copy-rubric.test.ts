// covers D06-01, D06-03, D06-04, J01-02, D12-05 (Founder copy rubric, validation/evidence/wc232/capture/copy-rubric-assessment.md)
import { acquisitionCopy } from './acquisition/copy';
import { composerCopy } from './composer/composer-copy';
import { inductionCopy } from './induction/copy';

const induction = inductionCopy('en').copy;
const acquisition = acquisitionCopy('en').copy;
const welcomeNext = [
  induction.welcomeNextBefore,
  induction.welcomeNextDuring,
  induction.welcomeNextAfter,
  induction.welcomeNextUnknown,
];
const sentences = (text: string) => text.split(/(?<=[.!?])\s+/).filter(Boolean);
const NO_PROMISE = /guarantee|ensure|assured|certain(ly)? (to|will)|always works|100%/i;

describe('copy rubric: the hire welcome (D06-01, D06-03, D06-04)', () => {
  it('thanks the customer and shows excitement (D06-01)', () => {
    expect(induction.welcomeTitle).toMatch(/thank you/i);
    expect(induction.welcomeLine).toMatch(/excited/i);
  });

  it('speaks of "our business" with shared ownership, never trial language (D06-03)', () => {
    expect(induction.welcomeLine).toMatch(/our business/i);
    expect(induction.welcomeRegion).toMatch(/our business/i);
    for (const next of welcomeNext) expect(next).toMatch(/\bour\b|\bwe\b/i);
    expect(induction.welcomeLine).not.toMatch(/trial|free profiling/i);
  });

  it.each(welcomeNext)('is at most three short sentences and makes no promise: %s (D06-04)', (next) => {
    const spoken = sentences(`${induction.welcomeLine} ${next}`);
    expect(spoken.length).toBeLessThanOrEqual(3);
    for (const sentence of spoken) expect(sentence.split(/\s+/).length).toBeLessThanOrEqual(22);
    expect(`${induction.welcomeTitle} ${spoken.join(' ')}`).not.toMatch(NO_PROMISE);
  });
});

describe('copy rubric: free-profiling welcome (J01-02)', () => {
  it('states plainly what happens next without employment wording or promises', () => {
    expect(acquisition.freeLead).toMatch(/I will learn about our business/i);
    expect(acquisition.freeNoPayment).toMatch(/no payment/i);
    const welcome = [
      acquisition.freeTitle,
      acquisition.freeLead,
      acquisition.freeNoPayment,
      acquisition.freeHireAnyTime,
    ].join(' ');
    expect(welcome).not.toMatch(/employ/i);
    expect(welcome).not.toMatch(NO_PROMISE);
  });
});

describe('copy rubric: composer (D12-05)', () => {
  it('invites asking, directing and collaborating', () => {
    expect(composerCopy.placeholder).toMatch(/\bask\b/i);
    expect(composerCopy.placeholder).toMatch(/direction|direct\b/i);
    expect(composerCopy.placeholder).toMatch(/together/i);
  });

  it('is professional: no emoji, slang or promise words, and nothing completes before it is complete', () => {
    const all = Object.values(composerCopy).join(' ');
    expect(all).not.toMatch(/\p{Extended_Pictographic}|!|\b(lol|oops|yay|awesome|gonna)\b/iu);
    expect(all).not.toMatch(NO_PROMISE);
    for (const key of ['received', 'queued', 'running'] as const)
      expect(composerCopy[key]).toMatch(/not (complete|started)|has not|yet|nothing is complete/i);
  });
});
