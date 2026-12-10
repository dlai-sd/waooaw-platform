/** @jest-environment node */

import { NextRequest } from 'next/server';
import middleware from '../../middleware';

describe('session migration middleware', () => {
  afterEach(() => {
    Reflect.deleteProperty(process.env, 'WAOOAW_SERVER_SESSION_MODE');
  });

  it('expires and rejects a legacy JWT cookie while enforced', async () => {
    process.env.WAOOAW_SERVER_SESSION_MODE = 'enforced';
    const response = await middleware(
      new NextRequest('https://app.example/settings', {
        headers: { cookie: 'next-auth.session-token=legacy-jwt' },
      })
    );

    expect(response.status).toBe(307);
    expect(response.headers.get('location')).toBe('https://app.example/login?returnTo=%2Fsettings');
    expect(response.headers.get('set-cookie')).toContain('next-auth.session-token=;');
  });

  it('returns a signed-out visit to the page it asked for only when that page is on the closed return list', async () => {
    process.env.WAOOAW_SERVER_SESSION_MODE = 'enforced';
    const listed = await middleware(new NextRequest('https://app.example/connections'));
    const unlisted = await middleware(new NextRequest('https://app.example/alerts'));
    const home = await middleware(new NextRequest('https://app.example/home'));

    expect(listed.headers.get('location')).toBe('https://app.example/login?returnTo=%2Fconnections');
    expect(unlisted.headers.get('location')).toBe('https://app.example/login');
    expect(home.headers.get('location')).toBe('https://app.example/login');
  });

  it('serves the working papers under their own closed policy and keeps them out of search', async () => {
    const response = await middleware(new NextRequest('https://app.example/dma-brainstorm/index.html'));

    expect(response.status).toBe(200);
    expect(response.headers.get('content-security-policy')).toContain("script-src 'self' 'unsafe-inline'");
    expect(response.headers.get('content-security-policy')).toContain("default-src 'none'");
    expect(response.headers.get('x-robots-tag')).toBe('noindex, nofollow');
    const blog = await middleware(new NextRequest('https://app.example/blogs'));
    expect(blog.headers.get('content-security-policy')).toContain("'strict-dynamic'");
    expect(blog.headers.get('content-security-policy')).not.toContain("'unsafe-inline'; style");
  });

  it('keeps the legacy JWT cookie authoritative while disabled', async () => {
    process.env.WAOOAW_SERVER_SESSION_MODE = 'disabled';
    const response = await middleware(
      new NextRequest('https://app.example/settings', {
        headers: { cookie: 'next-auth.session-token=legacy-jwt' },
      })
    );

    expect(response.status).toBe(200);
    expect(response.headers.get('x-middleware-next')).toBe('1');
    expect(response.headers.get('set-cookie')).toBeNull();
  });

  it('accepts a chunked legacy JWT cookie while disabled', async () => {
    process.env.WAOOAW_SERVER_SESSION_MODE = 'disabled';
    const response = await middleware(
      new NextRequest('https://app.example/home', {
        headers: {
          cookie: '__Secure-next-auth.session-token.0=chunk-a; __Secure-next-auth.session-token.1=chunk-b',
        },
      })
    );

    expect(response.status).toBe(200);
    expect(response.headers.get('x-middleware-next')).toBe('1');
  });

  it('expires every chunk of a legacy JWT cookie while enforced', async () => {
    process.env.WAOOAW_SERVER_SESSION_MODE = 'enforced';
    const response = await middleware(
      new NextRequest('https://app.example/home', {
        headers: {
          cookie: '__Secure-next-auth.session-token.0=chunk-a; __Secure-next-auth.session-token.1=chunk-b',
        },
      })
    );

    expect(response.status).toBe(307);
    const cleared = response.headers.get('set-cookie') ?? '';
    expect(cleared).toContain('__Secure-next-auth.session-token.0=;');
    expect(cleared).toContain('__Secure-next-auth.session-token.1=;');
  });
});
