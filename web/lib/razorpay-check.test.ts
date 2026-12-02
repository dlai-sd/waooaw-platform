/** @jest-environment node */
import { checkRazorpayKeys, classifyRazorpayStatus, razorpayMode } from './razorpay-check';

describe('razorpay key check', () => {
  it('names the mode from the key id and the result from the status', () => {
    expect(razorpayMode('rzp_test_abc')).toBe('test');
    expect(razorpayMode('rzp_live_abc')).toBe('live');
    expect(razorpayMode('other')).toBe('unknown');
    expect([200, 401, 403, 404, 500].map(classifyRazorpayStatus)).toEqual([
      'OK',
      'AUTH_FAILED',
      'AUTH_FAILED',
      'PROVIDER_ERROR',
      'PROVIDER_ERROR',
    ]);
  });

  it('asks Razorpay one read-only question with the pair and never returns the secret', async () => {
    const fetchMock = jest.fn().mockResolvedValue(new Response('{}', { status: 200 }));
    let tick = 0;

    const result = await checkRazorpayKeys('rzp_test_abc', 'the-secret', fetchMock as unknown as typeof fetch, () => {
      tick += 5;
      return tick;
    });

    expect(fetchMock).toHaveBeenCalledWith(
      'https://api.razorpay.com/v1/payments?count=1',
      expect.objectContaining({
        headers: { Authorization: `Basic ${Buffer.from('rzp_test_abc:the-secret').toString('base64')}` },
      })
    );
    expect(result).toEqual({ result: 'OK', httpStatus: 200, latencyMs: 5, mode: 'test', keyId: 'rzp_test_abc' });
    expect(JSON.stringify(result)).not.toContain('the-secret');
  });

  it('reports a refusal, a provider error, a timeout and an unreachable provider as different answers', async () => {
    const answer = (impl: () => Promise<Response>) =>
      checkRazorpayKeys('rzp_test_abc', 's', jest.fn(impl) as unknown as typeof fetch);

    expect((await answer(async () => new Response('{}', { status: 401 }))).result).toBe('AUTH_FAILED');
    expect((await answer(async () => new Response('{}', { status: 500 }))).result).toBe('PROVIDER_ERROR');
    expect(
      (await answer(async () => Promise.reject(Object.assign(new Error('t'), { name: 'TimeoutError' })))).result
    ).toBe('TIMEOUT');
    expect((await answer(async () => Promise.reject(new Error('down')))).result).toBe('UNREACHABLE');
  });
});
