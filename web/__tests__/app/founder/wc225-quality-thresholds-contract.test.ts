/** @jest-environment node */

// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §9
// Constitutional basis: C-009, C-049, C-059, C-063, C-065

import {
  allowedValue,
  asThresholdChange,
  isLooser,
  parseSnapshotReceipt,
  parseThresholdList,
  problemFrom,
  typeLabel,
} from '@/lib/founder-quality-thresholds';
import { founderThresholdRouteAllowed } from '@/lib/founder-quality-thresholds-server';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { NextRequest } from 'next/server';

jest.mock('@/lib/server-auth', () => ({ accessTokenFromRequest: jest.fn() }));

const context = (path?: string[]) => ({ params: Promise.resolve({ path }) });
const origin = 'http://localhost';
const root = `${origin}/api/platform/quality-thresholds`;

function send(method: 'PUT' | 'DELETE' | 'POST', path: string, body?: string, headers: Record<string, string> = {}) {
  return new NextRequest(`${root}/${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', Origin: origin, ...headers },
    body,
  });
}

const row = {
  key: 'turn_cost_paise_mean',
  label: 'Slowest reply time',
  unit: 'seconds',
  language: '*',
  value: 6,
  source: 'initial',
  min: 3,
  max: 15,
  step: 0.5,
  initial: 6,
  basis: 'b',
  provisional: true,
  accepted: false,
  perLanguage: true,
  direction: 'LOWER_IS_STRICTER',
  lastChange: null,
};

describe('founder quality thresholds proxy', () => {
  const originalFetch = global.fetch;
  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(accessTokenFromRequest).mockResolvedValue('tok');
  });
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('wc225_qt_ui_20 requires a secure session and refuses a cross-origin write before anything is sent', async () => {
    global.fetch = jest.fn();
    const { GET, PUT } = await import('@/app/api/platform/quality-thresholds/[[...path]]/route');
    jest.mocked(accessTokenFromRequest).mockResolvedValueOnce(undefined);

    expect((await GET(new NextRequest(root), context())).status).toBe(401);
    const crossSite = send('PUT', '*/a_key', '{}', { Origin: 'https://evil.example', 'Sec-Fetch-Site': 'cross-site' });
    expect((await PUT(crossSite, context(['*', 'a_key']))).status).toBe(403);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('wc225_qt_ui_21 forwards the list, a change, a clear, a keep and an export to the Founder routes with the bearer', async () => {
    const fetchMock = jest.fn().mockImplementation(async () => new Response('{"ok":true}', { status: 200 }));
    global.fetch = fetchMock;
    const { GET, PUT, DELETE, POST } = await import('@/app/api/platform/quality-thresholds/[[...path]]/route');

    expect((await GET(new NextRequest(root), context())).status).toBe(200);
    expect(
      (
        await PUT(
          send('PUT', '*/turn_latency_p95_seconds?language=mr', '{"value":5}'),
          context(['*', 'turn_latency_p95_seconds'])
        )
      ).status
    ).toBe(200);
    expect(
      (
        await DELETE(
          send('DELETE', 'alpha_professional/turn_latency_p95_seconds', '{"reason":"r"}'),
          context(['alpha_professional', 'turn_latency_p95_seconds'])
        )
      ).status
    ).toBe(200);
    expect(
      (
        await POST(
          send('POST', '*/turn_latency_p95_seconds/accept', '{"reason":"r"}'),
          context(['*', 'turn_latency_p95_seconds', 'accept'])
        )
      ).status
    ).toBe(200);
    expect((await POST(send('POST', 'snapshots', '{}'), context(['snapshots']))).status).toBe(200);

    const calls = fetchMock.mock.calls.map(([url, init]) => [url, init.method, init.headers.Authorization, init.body]);
    expect(calls).toEqual([
      ['http://localhost:5001/api/v1/founder/quality-thresholds', 'GET', 'Bearer tok', undefined],
      [
        'http://localhost:5001/api/v1/founder/quality-thresholds/*/turn_latency_p95_seconds?language=mr',
        'PUT',
        'Bearer tok',
        '{"value":5}',
      ],
      [
        'http://localhost:5001/api/v1/founder/quality-thresholds/alpha_professional/turn_latency_p95_seconds',
        'DELETE',
        'Bearer tok',
        '{"reason":"r"}',
      ],
      [
        'http://localhost:5001/api/v1/founder/quality-thresholds/*/turn_latency_p95_seconds/accept',
        'POST',
        'Bearer tok',
        '{"reason":"r"}',
      ],
      ['http://localhost:5001/api/v1/founder/quality-thresholds/snapshots', 'POST', 'Bearer tok', undefined],
    ]);
  });

  it('wc225_qt_ui_22 passes a refusal through, answers 503 when unreachable, 400 for a bad body and 404 for any other path', async () => {
    const { PUT, GET, POST } = await import('@/app/api/platform/quality-thresholds/[[...path]]/route');
    global.fetch = jest.fn().mockResolvedValue(new Response('{"code":"step_up_required"}', { status: 403 }));
    const refused = await PUT(send('PUT', '*/a_key', '{}'), context(['*', 'a_key']));
    expect(refused.status).toBe(403);
    expect(await refused.json()).toEqual({ code: 'step_up_required' });

    jest.spyOn(console, 'error').mockImplementation();
    global.fetch = jest.fn().mockRejectedValue(new Error('down'));
    expect((await PUT(send('PUT', '*/a_key', '{}'), context(['*', 'a_key']))).status).toBe(503);

    global.fetch = jest.fn();
    expect((await PUT(send('PUT', '*/a_key'), context(['*', 'a_key']))).status).toBe(400);
    expect(
      (await PUT(send('PUT', '*/a_key', JSON.stringify({ reason: 'x'.repeat(9000) })), context(['*', 'a_key']))).status
    ).toBe(400);
    expect((await GET(new NextRequest(`${root}/a_key`), context(['a_key']))).status).toBe(404);
    expect((await PUT(send('PUT', '*/a_key?language=fr', '{}'), context(['*', 'a_key']))).status).toBe(404);
    expect((await POST(send('POST', 'snapshots/verify', '{}'), context(['snapshots', 'verify']))).status).toBe(404);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('wc225_qt_ui_23 allows only the routes the screen needs', () => {
    expect(founderThresholdRouteAllowed('GET', [])).toBe(true);
    expect(founderThresholdRouteAllowed('GET', ['*'])).toBe(false);
    expect(founderThresholdRouteAllowed('PUT', ['*', 'scenario_pass_share'])).toBe(true);
    expect(founderThresholdRouteAllowed('DELETE', ['alpha_professional', 'scenario_pass_share'])).toBe(true);
    expect(founderThresholdRouteAllowed('POST', ['*', 'scenario_pass_share', 'accept'])).toBe(true);
    expect(founderThresholdRouteAllowed('POST', ['snapshots'])).toBe(true);
    expect(founderThresholdRouteAllowed('PUT', ['../admin', 'a_key'])).toBe(false);
    expect(founderThresholdRouteAllowed('PUT', ['Bad Type', 'scenario_pass_share'])).toBe(false);
    expect(founderThresholdRouteAllowed('POST', ['snapshots', 'verify'])).toBe(false);
    expect(founderThresholdRouteAllowed('POST', ['*', 'scenario_pass_share', 'other'])).toBe(false);
    expect(founderThresholdRouteAllowed('PATCH', ['*', 'scenario_pass_share'])).toBe(false);
  });
});

describe('founder quality thresholds contract', () => {
  it('wc225_qt_ui_30 reads the list the Business Platform promises and rejects anything else', () => {
    const parsed = parseThresholdList({
      setVersion: 2,
      chainHead: 'h',
      catalogueDigest: 'd',
      types: [{ professionalTypeId: '*', values: [row, { key: 'broken' }] }, { professionalTypeId: 7 }],
      floors: [{ key: 'critical_failures', label: 'Critical', value: '0', lockedReason: 'floor' }, { nope: true }],
    });
    expect(parsed?.types).toHaveLength(1);
    expect(parsed?.types[0].rows).toHaveLength(1);
    expect(parsed?.floors).toHaveLength(1);
    expect(parsed?.types[0].rows[0].direction).toBe('LOWER_IS_STRICTER');
    expect(parseThresholdList({})).toBeNull();
    expect(parseThresholdList(null)).toBeNull();
    expect(parseSnapshotReceipt({ digest: 'd', chainHead: 'h', setVersion: 4 })).toEqual({
      digest: 'd',
      chainHead: 'h',
      setVersion: 4,
    });
    expect(parseSnapshotReceipt({ digest: 'd' })).toBeNull();
  });

  it('wc225_qt_ui_31 decides looser by the direction of each value and checks range and step exactly', () => {
    const parsed = parseThresholdList({ types: [{ professionalTypeId: '*', values: [row] }] })?.types[0].rows[0];
    if (!parsed) throw new Error('row missing');
    expect(isLooser(parsed, 8)).toBe(true);
    expect(isLooser(parsed, 4)).toBe(false);
    const higher = {
      ...parsed,
      direction: 'HIGHER_IS_STRICTER' as const,
      min: 0.6,
      max: 1,
      step: 0.05,
      value: 0.8,
      initial: 0.8,
    };
    expect(isLooser(higher, 0.7)).toBe(true);
    expect(allowedValue(higher, 0.85)).toBe(true);
    expect(allowedValue(higher, 0.87)).toBe(false);
    expect(allowedValue(higher, 1.05)).toBe(false);
    expect(allowedValue(parsed, Number.NaN)).toBe(false);
    expect(allowedValue(parsed, 6.5)).toBe(true);
  });

  it('wc225_qt_ui_32 turns the platform codes into plain words and names the types readably', () => {
    expect(problemFrom(403, { code: 'step_up_required' }).kind).toBe('step_up');
    expect(problemFrom(422, { code: 'acknowledge_loosening' }).kind).toBe('acknowledge');
    expect(problemFrom(403, { code: 'threshold_locked' }).message).toMatch(/locked/);
    expect(problemFrom(401, {}).message).toBe('Sign in again to continue.');
    expect(problemFrom(500, {}).message).toBe('The change could not be saved.');
    expect(typeLabel('*')).toBe('All professionals (the default)');
    expect(typeLabel('alpha_professional')).toBe('Alpha professional');
  });

  it('wc225_qt_ui_33 restores an interrupted change only when it has every field', () => {
    const full = {
      method: 'EXPORT',
      typeId: '*',
      key: 'snapshot',
      language: '*',
      title: 't',
      value: null,
      reason: 'r',
      requestId: 'q',
    };
    expect(asThresholdChange(full)).toMatchObject({ method: 'EXPORT', value: null, acknowledgeLoosening: false });
    expect(asThresholdChange({ ...full, method: 'POST' })).toBeNull();
    expect(asThresholdChange({ ...full, requestId: undefined })).toBeNull();
    expect(asThresholdChange(null)).toBeNull();
  });
});
