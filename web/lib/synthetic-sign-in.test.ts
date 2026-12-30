/** @jest-environment node */

import {
  isSyntheticIdentity,
  runSyntheticOnly,
  syntheticSignInAllowed,
  syntheticSignInEnabled,
} from './synthetic-sign-in';

const synthetic = { email: 'acc-persistent05-a@synthetic.waooaw.test', preferred_username: 'acc-persistent05-a' };
const original = process.env.WAOOAW_ENVIRONMENT;

afterEach(() => {
  if (original === undefined) Reflect.deleteProperty(process.env, 'WAOOAW_ENVIRONMENT');
  else process.env.WAOOAW_ENVIRONMENT = original;
});

describe('synthetic customer sign-in', () => {
  it.each([
    ['demo', true],
    [' Demo ', true],
    ['uat', false],
    ['production', false],
    ['', false],
    [undefined, false],
  ])('is enabled only in Demo (%p)', (environment, expected) => {
    expect(syntheticSignInEnabled(environment)).toBe(expected);
  });

  it.each([
    [synthetic, true],
    [{ ...synthetic, email: 'acc-x@example.com' }, false],
    [{ ...synthetic, preferred_username: 'someone' }, false],
    [{ email: synthetic.email }, false],
    [{ preferred_username: synthetic.preferred_username }, false],
    [{ email: 42, preferred_username: 'acc-x' }, false],
    [null, false],
    [undefined, false],
  ])('recognises only synthetic identities (%j)', (profile, expected) => {
    expect(isSyntheticIdentity(profile)).toBe(expected);
  });

  it('leaves every other sign-in untouched outside the synthetic scope', () => {
    process.env.WAOOAW_ENVIRONMENT = 'production';
    expect(syntheticSignInAllowed({ email: 'person@example.com' })).toBe(true);
  });

  it('admits a synthetic identity in Demo and rejects everything else in scope', async () => {
    process.env.WAOOAW_ENVIRONMENT = 'demo';
    await runSyntheticOnly(async () => {
      expect(syntheticSignInAllowed(synthetic)).toBe(true);
      expect(syntheticSignInAllowed({ email: 'person@example.com', preferred_username: 'person' })).toBe(false);
      expect(syntheticSignInAllowed(undefined)).toBe(false);
    });
  });

  it('rejects even a synthetic identity outside Demo and when the environment is unknown', async () => {
    for (const environment of ['uat', 'production', undefined]) {
      if (environment === undefined) Reflect.deleteProperty(process.env, 'WAOOAW_ENVIRONMENT');
      else process.env.WAOOAW_ENVIRONMENT = environment;
      await runSyntheticOnly(async () => expect(syntheticSignInAllowed(synthetic)).toBe(false));
    }
  });
});
