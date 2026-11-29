/** @jest-environment node */

// Implements: work-contracts/WC-179-login-defects.md WC179-R002, WC179-R003, WC179-R014
// Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R003, WC180-R006
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { NextRequest } from 'next/server';
import { ResponseError } from '@/lib/api/generated/runtime';

const accessTokenFromRequest = jest.fn();
const getIdentitySession = jest.fn();
const startIdentityRegistration = jest.fn();
const startIdentityMobileVerification = jest.fn();
const completeIdentityRegistration = jest.fn();

jest.mock('server-only', () => ({}));
jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest }));
jest.mock('@/lib/auth-abuse-limiter', () => ({ enforceAuthAbuse: async () => null }));
jest.mock('@/lib/api/identity', () => ({
  createIdentityApi: () => ({
    getIdentitySession,
    startIdentityRegistration,
    startIdentityMobileVerification,
    completeIdentityRegistration,
  }),
}));

function problem(status: number, code: string) {
  return new ResponseError(new Response(JSON.stringify({ code }), { status }));
}

async function start() {
  const { POST } = await import('./route');
  return POST(
    new NextRequest('http://localhost/api/identity/registration', {
      method: 'POST',
      body: JSON.stringify({ action: 'start', languagePreference: 'en', idempotencyKey: 'key-1' }),
    })
  );
}

function events(spy: jest.SpyInstance) {
  return spy.mock.calls.map(([line]) => JSON.parse(String(line)).event);
}

describe('registration start logging and duplicate answers', () => {
  let info: jest.SpyInstance;
  let error: jest.SpyInstance;

  beforeEach(() => {
    jest.clearAllMocks();
    info = jest.spyOn(console, 'info').mockImplementation();
    error = jest.spyOn(console, 'error').mockImplementation();
    accessTokenFromRequest.mockResolvedValue('server-token');
  });

  afterEach(() => jest.restoreAllMocks());

  it('logs the expected REGISTRATION_REQUIRED answer for a new person as information, not a failure', async () => {
    getIdentitySession.mockRejectedValue(problem(409, 'REGISTRATION_REQUIRED'));
    startIdentityRegistration.mockResolvedValue({ registrationId: 'registration-1' });

    const response = await start();

    expect(response.status).toBe(200);
    expect(events(info)).toEqual(['web.identity.registration.registration_required']);
    expect(events(error)).toEqual([]);
  });

  it.each([
    [409, 'IDENTITY_IDEMPOTENCY_CONFLICT'],
    [403, 'REGISTRATION_REQUIRED'],
    [503, 'IDENTITY_DEPENDENCY_UNAVAILABLE'],
  ])('keeps start_failed for HTTP %s %s', async (status, code) => {
    getIdentitySession.mockRejectedValue(problem(status, code));

    await start();

    expect(events(error)).toContain('web.identity.registration.start_failed');
    expect(events(info)).toEqual([]);
    expect(startIdentityRegistration).not.toHaveBeenCalled();
  });

  it('passes a returning person whose sign-in is already linked on as DUPLICATE_RESOLUTION_REQUIRED', async () => {
    getIdentitySession.mockRejectedValue(problem(409, 'REGISTRATION_REQUIRED'));
    startIdentityRegistration.mockRejectedValue(problem(409, 'DUPLICATE_RESOLUTION_REQUIRED'));

    const response = await start();

    expect(response.status).toBe(409);
    expect(await response.json()).toMatchObject({ code: 'DUPLICATE_RESOLUTION_REQUIRED' });
  });
});

describe('registration number and completion duplicate answers', () => {
  let info: jest.SpyInstance;
  let error: jest.SpyInstance;

  beforeEach(() => {
    jest.clearAllMocks();
    info = jest.spyOn(console, 'info').mockImplementation();
    error = jest.spyOn(console, 'error').mockImplementation();
    accessTokenFromRequest.mockResolvedValue('server-token');
  });

  afterEach(() => jest.restoreAllMocks());

  async function command(body: Record<string, unknown>) {
    const { POST } = await import('./route');
    return POST(
      new NextRequest('http://localhost/api/identity/registration', {
        method: 'POST',
        body: JSON.stringify({ idempotencyKey: 'key-1', registrationId: 'registration-1', ...body }),
      })
    );
  }

  it('logs a duplicate WhatsApp number at the number step as information, not a failure', async () => {
    startIdentityMobileVerification.mockRejectedValue(problem(409, 'DUPLICATE_RESOLUTION_REQUIRED'));

    const response = await command({ action: 'mobile-start', mobile: '+15550100' });

    expect(response.status).toBe(409);
    expect(await response.json()).toMatchObject({ code: 'DUPLICATE_RESOLUTION_REQUIRED' });
    expect(events(info)).toEqual(['web.identity.registration.duplicate_resolution']);
    expect(events(error)).toEqual([]);
  });

  it('logs a duplicate at the final Register step as information, not a failure', async () => {
    completeIdentityRegistration.mockRejectedValue(problem(409, 'DUPLICATE_RESOLUTION_REQUIRED'));

    const response = await command({ action: 'complete' });

    expect(response.status).toBe(409);
    expect(events(info)).toEqual(['web.identity.registration.duplicate_resolution']);
    expect(events(error)).toEqual([]);
  });

  it.each([
    ['complete', 'web.identity.registration.complete_failed', 409, 'IDENTITY_IDEMPOTENCY_CONFLICT'],
    ['complete', 'web.identity.registration.complete_failed', 503, 'IDENTITY_DEPENDENCY_UNAVAILABLE'],
    ['mobile-start', 'web.identity.registration.command_failed', 429, 'IDENTITY_RATE_LIMITED'],
  ])('keeps %s at failure level for HTTP %s %s', async (action, event, status, code) => {
    completeIdentityRegistration.mockRejectedValue(problem(status, code));
    startIdentityMobileVerification.mockRejectedValue(problem(status, code));

    await command({ action, mobile: '+15550100' });

    expect(events(error)).toContain(event);
    expect(events(info)).toEqual([]);
  });
});
