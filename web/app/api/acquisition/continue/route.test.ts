/** @jest-environment node */

import { persistAcquisitionIntent } from '@/lib/api/acquisition-intent';
import { getIdentitySession } from '@/lib/api/identity';
import { createMyAgentsSelection } from '@/lib/api/my-agents-selection';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { NextRequest } from 'next/server';

const continueAcquisition = jest.fn();

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));
jest.mock('@/lib/api/identity', () => ({ getIdentitySession: jest.fn() }));
jest.mock('@/lib/api/acquisition-intent', () => ({ persistAcquisitionIntent: jest.fn() }));
jest.mock('@/lib/api/my-agents-selection', () => ({
  createMyAgentsSelection: jest.fn(),
  myAgentsSelectionCookie: 'waooaw_my_agents_selection',
}));
jest.mock('@/lib/api/generated/apis/ProfessionalsApi', () => ({
  ProfessionalsApi: jest.fn(() => ({ continueAcquisition })),
}));

function request() {
  return new NextRequest('http://localhost/api/acquisition/continue', {
    method: 'POST',
    body: JSON.stringify({
      professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
      professionalVersion: '1.0.0',
      intent: 'trial',
      disclosureRevision: '1.0.0',
      termsVersion: '2026-07-18',
      idempotencyKey: '11111111-1111-4111-8111-111111111111',
      contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT',
    }),
  });
}

describe('acquisition continuation identity boundary', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(accessTokenFromRequest).mockResolvedValue('access-token');
    jest
      .mocked(persistAcquisitionIntent)
      .mockResolvedValue(new Response('{}', { status: 201, headers: { 'Content-Type': 'application/json' } }));
    jest.mocked(createMyAgentsSelection).mockResolvedValue({
      handle: 'a'.repeat(64),
      expiresAt: '2026-09-28T12:05:00.000Z',
    });
  });

  it('does not call acquisition without a secure session', async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValue(undefined);
    const { POST } = await import('./route');

    expect((await POST(request())).status).toBe(401);
    expect(getIdentitySession).not.toHaveBeenCalled();
    expect(continueAcquisition).not.toHaveBeenCalled();
  });

  it('does not call acquisition before customer registration', async () => {
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'registration-required' });
    const { POST } = await import('./route');

    const response = await POST(request());
    expect(response.status).toBe(409);
    expect(await response.json()).toEqual({
      code: 'REGISTRATION_REQUIRED',
      title: 'Complete registration before starting a professional.',
    });
    expect(persistAcquisitionIntent).toHaveBeenCalledWith(
      'access-token',
      '11111111-1111-4111-8111-111111111111',
      expect.objectContaining({ intent: 'TRIAL', professionalVersion: '1.0.0' })
    );
    expect(continueAcquisition).not.toHaveBeenCalled();
  });

  it('rejects Trial continuation without explicit Employment Contract acceptance', async () => {
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });
    const { POST } = await import('./route');
    const invalid = new NextRequest('http://localhost/api/acquisition/continue', {
      method: 'POST',
      body: JSON.stringify({
        professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
        professionalVersion: '1.0.0',
        intent: 'trial',
        disclosureRevision: '1.0.0',
        termsVersion: '2026-07-18',
        idempotencyKey: '11111111-1111-4111-8111-111111111111',
      }),
    });

    expect((await POST(invalid)).status).toBe(400);
    expect(continueAcquisition).not.toHaveBeenCalled();
  });

  it('forwards acquisition only for a ready customer identity', async () => {
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });
    continueAcquisition.mockResolvedValue({
      relationshipId: '22222222-2222-4222-8222-222222222222',
      resumePath: '/relationships/22222222-2222-4222-8222-222222222222',
    });
    const { POST } = await import('./route');

    const response = await POST(request());
    expect(response.status).toBe(200);
    expect(continueAcquisition).toHaveBeenCalledTimes(1);
    expect(createMyAgentsSelection).toHaveBeenCalledWith(
      'access-token',
      '22222222-2222-4222-8222-222222222222',
      'TRIAL_STARTED'
    );
    expect(await response.json()).toEqual(expect.objectContaining({ resumePath: '/professionals/mine' }));
    expect(response.headers.get('set-cookie')).toEqual(
      expect.stringMatching(
        /^waooaw_my_agents_selection=[a-f0-9]{64};.*Path=\/professionals\/mine;.*Expires=.*Secure;.*HttpOnly;.*SameSite=strict$/i
      )
    );
  });

  it('still reports a started Trial when only the confirmation banner cannot be saved', async () => {
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });
    continueAcquisition.mockResolvedValue({
      relationshipId: '22222222-2222-4222-8222-222222222222',
      resumePath: '/relationships/22222222-2222-4222-8222-222222222222',
    });
    jest.mocked(createMyAgentsSelection).mockRejectedValue(new Error('selection handoff failed with 500'));
    const { POST } = await import('./route');

    const response = await POST(request());

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual(expect.objectContaining({ resumePath: '/professionals/mine' }));
    expect(response.headers.get('set-cookie')).toBeNull();
  });

  it('tells the customer in plain words, without internal names, when the Business Platform refuses', async () => {
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });
    const { ResponseError } = await import('@/lib/api/generated/runtime');
    continueAcquisition.mockRejectedValue(
      new ResponseError(
        new Response(JSON.stringify({ title: 'Acquisition continuation unavailable', detail: 'wallet_buckets' }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        })
      )
    );
    const { POST } = await import('./route');

    const response = await POST(request());
    const body = (await response.json()) as { title: string };

    expect(response.status).toBe(503);
    expect(body.title).toMatch(/nothing was charged/);
    expect(body.title).not.toMatch(/Acquisition continuation/);
  });
});

describe('the public-observation notice at the start of a trial (WC220-R008)', () => {
  const notice = {
    noticeVersion: 'PN-2026-12-18',
    textDigest: `sha256:${'a'.repeat(64)}`,
    language: 'hi',
    scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
    websiteUrl: 'https://example.org/',
  };
  const withNotice = (publicNotice: unknown) =>
    new NextRequest('http://localhost/api/acquisition/continue', {
      method: 'POST',
      body: JSON.stringify({
        professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
        professionalVersion: '1.0.0',
        intent: 'trial',
        disclosureRevision: '1.0.0',
        termsVersion: '2026-07-18',
        idempotencyKey: '11111111-1111-4111-8111-111111111111',
        contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT',
        publicNotice,
      }),
    });

  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(accessTokenFromRequest).mockResolvedValue('access-token');
    jest
      .mocked(persistAcquisitionIntent)
      .mockResolvedValue(new Response('{}', { status: 201, headers: { 'Content-Type': 'application/json' } }));
    jest.mocked(getIdentitySession).mockResolvedValue({ kind: 'ready', session: {} as never });
    jest
      .mocked(createMyAgentsSelection)
      .mockResolvedValue({ handle: 'a'.repeat(64), expiresAt: '2026-09-28T12:05:00.000Z' });
    continueAcquisition.mockResolvedValue({ relationshipId: '22222222-2222-4222-8222-222222222222', resumePath: '/r' });
  });

  it('sends the notice to the Business Platform inside the continuation request, exactly as agreed', async () => {
    const { POST } = await import('./route');

    expect((await POST(withNotice(notice))).status).toBe(200);

    const [, init] = continueAcquisition.mock.calls[0];
    expect(typeof init).toBe('function');
    const sent = await init({
      init: { body: { professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE', intent: 'TRIAL' } },
    });
    expect(sent.body).toEqual({
      professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
      intent: 'TRIAL',
      publicNotice: notice,
    });
    expect(sent.cache).toBe('no-store');
  });

  it('starts the trial with no notice at all when the owner chose “Not yet”', async () => {
    const { POST } = await import('./route');

    expect((await POST(withNotice(undefined))).status).toBe(200);
    expect((await POST(withNotice(null))).status).toBe(200);

    for (const [, init] of continueAcquisition.mock.calls) expect(init).toEqual({ cache: 'no-store' });
  });

  it.each([
    ['a digest that is not sha256', { ...notice, textDigest: 'sha256:abc' }],
    ['a scope it does not know', { ...notice, scope: ['EVERYTHING'] }],
    ['a website the platform would not register', { ...notice, websiteUrl: 'http://example.org' }],
    ['something that is not a notice', 'yes'],
  ])('refuses %s and starts nothing', async (_name, publicNotice) => {
    const { POST } = await import('./route');

    expect((await POST(withNotice(publicNotice))).status).toBe(400);
    expect(continueAcquisition).not.toHaveBeenCalled();
    expect(persistAcquisitionIntent).not.toHaveBeenCalled();
  });
});
