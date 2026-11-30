// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R009
// Constitutional basis: C-023, C-059, C-063
// A Founder who signed in with Google confirms a write by signing in with Google again, at Google's account chooser,
// never on the Keycloak password page (ADR-060). Who may write is decided by the Business Platform, not here: this only
// chooses which sign-in page the confirmation starts.

const googleStepUpPrompt = 'select_account login';

// The shape the shared step-up button sends: a forced fresh sign-in at assurance level 2.
export function isStepUpStart(search: URLSearchParams): boolean {
  return (
    search.get('acr_values') === '2' &&
    search.get('max_age') === '0' &&
    (search.get('prompt') ?? '').split(' ').includes('login')
  );
}

function claimsOf(jwt: unknown): Record<string, unknown> | undefined {
  if (typeof jwt !== 'string') return undefined;
  try {
    const payload = jwt.split('.')[1];
    const claims = payload ? JSON.parse(Buffer.from(payload, 'base64url').toString('utf8')) : undefined;
    return claims && typeof claims === 'object' ? (claims as Record<string, unknown>) : undefined;
  } catch {
    return undefined;
  }
}

// Keycloak records a brokered Google sign-in as idp=google in the ID token; the page choice survives an expired access token.
export function signedInWithGoogle(session: { idToken?: unknown; accessToken?: unknown } | null | undefined): boolean {
  if (!session) return false;
  return claimsOf(session.idToken)?.idp === 'google' || claimsOf(session.accessToken)?.idp === 'google';
}

// Sends the browser straight to Google's account chooser through Keycloak, with a fresh authentication required and no
// assurance-level request that would only be met by a password and an authenticator.
export function googleStepUpSearch(search: URLSearchParams, brokerAlias: string): URLSearchParams {
  const rewritten = new URLSearchParams(search);
  rewritten.delete('acr_values');
  rewritten.set('kc_idp_hint', brokerAlias);
  rewritten.set('prompt', googleStepUpPrompt);
  rewritten.set('max_age', '0');
  return rewritten;
}
