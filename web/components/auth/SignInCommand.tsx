'use client';

// Implements: architecture/reference/ux/hybrid-application-shell.md §Web and Mobile Authentication Layout
// Constitutional basis: C-059 (Implementation Traceability)

import { startSignIn } from '@/lib/sign-in-start';
import { ArrowRight } from 'lucide-react';
import { useState } from 'react';

export function SignInCommand({
  callbackUrl = '/home',
  intent = 'LOGIN',
  label,
}: {
  callbackUrl?: string;
  intent?: 'LOGIN' | 'SYNTHETIC_LOGIN';
  label: string;
}) {
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);
  async function start() {
    setPending(true);
    setFailed(false);
    try {
      await startSignIn('keycloak', { callbackUrl, waooawIntent: intent });
    } catch {
      setPending(false);
      setFailed(true);
    }
  }

  return (
    <>
      <button className="primary-command" disabled={pending} type="button" onClick={() => void start()}>
        {label} <ArrowRight aria-hidden="true" size={18} />
      </button>
      {failed ? <p role="alert">Sign-in could not start. Please try again.</p> : null}
    </>
  );
}
