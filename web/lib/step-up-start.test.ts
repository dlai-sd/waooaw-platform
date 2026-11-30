// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R009
// Constitutional basis: C-023, C-059, C-063

import { googleStepUpSearch, isStepUpStart, signedInWithGoogle } from './step-up-start';

const jwt = (claims: Record<string, unknown>) =>
  `header.${Buffer.from(JSON.stringify(claims)).toString('base64url')}.signature`;

describe('step-up start', () => {
  it('recognises the shared step-up request and nothing else', () => {
    expect(isStepUpStart(new URLSearchParams({ prompt: 'login', max_age: '0', acr_values: '2' }))).toBe(true);
    expect(isStepUpStart(new URLSearchParams({ max_age: '0', prompt: 'select_account' }))).toBe(false);
    expect(isStepUpStart(new URLSearchParams({ prompt: 'login', max_age: '0' }))).toBe(false);
    expect(isStepUpStart(new URLSearchParams({ prompt: 'login', acr_values: '2' }))).toBe(false);
    expect(isStepUpStart(new URLSearchParams())).toBe(false);
  });

  it('sends the confirmation to the Google account chooser with a forced fresh sign-in and no password level', () => {
    const search = googleStepUpSearch(
      new URLSearchParams({ prompt: 'login', max_age: '0', acr_values: '2', callbackUrl: '/admin/pricing' }),
      'google'
    );

    expect(search.get('kc_idp_hint')).toBe('google');
    expect(search.get('prompt')).toBe('select_account login');
    expect(search.get('max_age')).toBe('0');
    expect(search.has('acr_values')).toBe(false);
    expect(search.get('callbackUrl')).toBe('/admin/pricing');
  });

  it('chooses Google only for a session that came in through Google, even after the access token has expired', () => {
    expect(signedInWithGoogle({ idToken: jwt({ idp: 'google' }), accessToken: 'expired-opaque' })).toBe(true);
    expect(signedInWithGoogle({ accessToken: jwt({ idp: 'google' }) })).toBe(true);
    expect(signedInWithGoogle({ idToken: jwt({ idp: 'facebook' }) })).toBe(false);
    expect(signedInWithGoogle({ idToken: jwt({ sub: 'a-password-user' }) })).toBe(false);
    expect(signedInWithGoogle({ idToken: 'not-a-jwt', accessToken: '###.@@@.###' })).toBe(false);
    expect(signedInWithGoogle(null)).toBe(false);
  });
});
