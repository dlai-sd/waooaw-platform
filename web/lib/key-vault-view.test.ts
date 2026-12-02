import {
  fingerprint,
  hasFreshFounderSignIn,
  nameFromSecretId,
  secretKind,
  summarizeVaultList,
  summarizeVersions,
  versionFromSecretId,
  viewValue,
} from './key-vault-view';

const vault = 'https://kv-waooaw-demo.vault.azure.net';
const version = 'a'.repeat(32);

function token(claims: Record<string, unknown>) {
  return `header.${Buffer.from(JSON.stringify(claims)).toString('base64url')}.signature`;
}

describe('key vault view', () => {
  it('treats identifiers as readable and everything else as a credential', () => {
    for (const name of ['razorpay-test-key-id', 'google-client-id', 'meta-app-id', 'billing-api-url'])
      expect(secretKind(name)).toBe('identifier');
    for (const name of [
      'razorpay-test-key-secret',
      'razorpay-test-webhook-secret',
      'db-billing-runtime',
      'keycloak-password',
    ])
      expect(secretKind(name)).toBe('secret');
  });

  it('reads the name and version from a vault id', () => {
    expect(nameFromSecretId(`${vault}/secrets/razorpay-test-key-id`)).toBe('razorpay-test-key-id');
    expect(nameFromSecretId(`${vault}/secrets/razorpay-test-key-id/${version}`)).toBe('razorpay-test-key-id');
    expect(versionFromSecretId(`${vault}/secrets/razorpay-test-key-id/${version}`)).toBe(version);
    expect(versionFromSecretId(`${vault}/secrets/razorpay-test-key-id`)).toBeUndefined();
    expect(nameFromSecretId(`${vault}/keys/other`)).toBeUndefined();
  });

  it('lists names with when they changed and who wrote them, ignoring anything that is not a secret', () => {
    const items = summarizeVaultList([
      { id: `${vault}/secrets/zeta`, attributes: { enabled: false, created: 1_700_000_000, updated: 1_700_000_100 } },
      {
        id: `${vault}/secrets/alpha-key-id`,
        attributes: { created: 1_700_000_000, updated: 1_800_000_000 },
        tags: { updatedVia: 'waooaw-customer-portal' },
      },
      { id: `${vault}/certificates/x` },
      { nope: true },
    ]);

    expect(items.map((item) => item.name)).toEqual(['alpha-key-id', 'zeta']);
    expect(items[0]).toMatchObject({ kind: 'identifier', enabled: true, updatedVia: 'waooaw-customer-portal' });
    expect(items[0].updatedAt).toBe(new Date(1_800_000_000 * 1000).toISOString());
    expect(items[1]).toMatchObject({ kind: 'secret', enabled: false });
    expect(summarizeVaultList('x')).toEqual([]);
  });

  it('lists versions newest first', () => {
    const older = 'b'.repeat(32);
    const versions = summarizeVersions([
      { id: `${vault}/secrets/s/${older}`, attributes: { created: 100 } },
      { id: `${vault}/secrets/s/${version}`, attributes: { created: 200 } },
    ]);

    expect(versions.map((item) => item.version)).toEqual([version, older]);
  });

  it('shows an identifier in full and a credential only as its last four characters and a fingerprint', () => {
    const identifier = viewValue('razorpay-test-key-id', 'rzp_test_Abc123');
    const credential = viewValue('razorpay-test-key-secret', 'super-secret-value-1234');

    expect(identifier).toMatchObject({ kind: 'identifier', value: 'rzp_test_Abc123', length: 15 });
    expect(credential).toEqual({
      kind: 'secret',
      lastFour: '1234',
      length: 23,
      fingerprint: fingerprint('super-secret-value-1234'),
    });
    expect(JSON.stringify(credential)).not.toContain('super-secret');
    expect(viewValue('short-secret', 'abc')).toMatchObject({ kind: 'secret', lastFour: '' });
    expect(fingerprint('x')).toMatch(/^sha256:[0-9a-f]{8}$/);
  });

  it('accepts a fresh Google or multi-factor sign-in and nothing else for a full reveal', () => {
    const now = 1_800_000_000;
    expect(hasFreshFounderSignIn(token({ auth_time: now - 60, idp: 'google' }), now)).toBe(true);
    expect(hasFreshFounderSignIn(token({ auth_time: now - 60, acr: '2', amr: ['pwd', 'otp'] }), now)).toBe(true);
    expect(hasFreshFounderSignIn(token({ auth_time: now - 600, idp: 'google' }), now)).toBe(false);
    expect(hasFreshFounderSignIn(token({ auth_time: now - 60, idp: 'facebook' }), now)).toBe(false);
    expect(hasFreshFounderSignIn(token({ auth_time: now + 3600, idp: 'google' }), now)).toBe(false);
    expect(hasFreshFounderSignIn(token({ idp: 'google' }), now)).toBe(false);
    expect(hasFreshFounderSignIn('not-a-token', now)).toBe(false);
  });
});
