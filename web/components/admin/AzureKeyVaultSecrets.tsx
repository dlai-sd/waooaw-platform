'use client';

// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R003
// Constitutional basis: C-023, C-059, C-063

import { Eye, EyeOff, RefreshCw } from 'lucide-react';
import { useRef, useState } from 'react';
import { StepUpCommand } from '@/components/admin/StepUpCommand';
import { azureVaultTokenSource, type AzureVaultSignIn } from '@/lib/azure-vault-token';
import type { VaultSecretSummary, VaultValueView, VaultVersion } from '@/lib/key-vault-view';
import type { RazorpayCheck } from '@/lib/razorpay-check';
import { stepUpSignedInText, useResumeAfterStepUp } from '@/lib/step-up-resume';

const revealKey = 'keyvault.reveal';
const when = (value?: string) => (value ? new Date(value).toLocaleString('en') : '-');

type Detail = { name: string; version?: string; view: VaultValueView; versions: VaultVersion[] };

const checkText: Record<RazorpayCheck['result'], string> = {
  OK: 'the pair in the vault is accepted.',
  AUTH_FAILED:
    'Razorpay refused this key pair. Check the key id and secret in the vault against the Razorpay dashboard.',
  PROVIDER_ERROR: 'Razorpay answered with an error. This is on their side or with the account, not with the keys.',
  TIMEOUT: 'Razorpay did not answer in time.',
  UNREACHABLE: 'Razorpay could not be reached from the portal.',
};

export function AzureKeyVaultSecrets({ adminEmail, clientId, tenantId }: AzureVaultSignIn) {
  const token = useRef<() => Promise<string>>();
  const [items, setItems] = useState<VaultSecretSummary[] | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [revealed, setRevealed] = useState<{ name: string; value: string } | null>(null);
  const [needsStepUp, setNeedsStepUp] = useState<string | null>(null);
  const [returnedFor, setReturnedFor] = useState<string | null>(null);
  const [message, setMessage] = useState('');
  const [check, setCheck] = useState<RazorpayCheck | null>(null);

  useResumeAfterStepUp<{ name?: unknown }>(revealKey, (payload) => {
    if (typeof payload.name === 'string') setReturnedFor(payload.name);
  });

  async function call(path: string, init?: RequestInit): Promise<Response> {
    token.current ??= azureVaultTokenSource({ adminEmail, clientId, tenantId });
    const azureAccessToken = await token.current();
    return fetch(path, {
      ...init,
      headers: {
        ...(init?.headers ?? {}),
        Authorization: `Bearer ${azureAccessToken}`,
        'Content-Type': 'application/json',
      },
    });
  }

  async function checkRazorpay() {
    setMessage('');
    setCheck(null);
    try {
      const response = await call('/api/admin/azure-key-vault/razorpay-check', { method: 'POST', body: '{}' });
      const body = (await response.json().catch(() => ({}))) as Partial<RazorpayCheck> & { title?: string };
      if (!response.ok || !body.result) throw new Error(body.title ?? 'The Razorpay keys could not be checked.');
      setCheck(body as RazorpayCheck);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'The Razorpay keys could not be checked.');
    }
  }

  async function loadList() {
    setMessage('');
    try {
      const response = await call('/api/admin/azure-key-vault');
      const body = (await response.json().catch(() => ({}))) as { items?: VaultSecretSummary[]; title?: string };
      if (!response.ok) throw new Error(body.title ?? 'The secrets could not be listed.');
      setItems(body.items ?? []);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'The secrets could not be listed.');
    }
  }

  async function open(name: string) {
    setMessage('');
    setRevealed(null);
    setNeedsStepUp(null);
    try {
      const response = await call(`/api/admin/azure-key-vault?name=${encodeURIComponent(name)}`);
      const body = (await response.json().catch(() => ({}))) as Detail & { title?: string };
      if (!response.ok) throw new Error(body.title ?? 'The secret could not be read.');
      setDetail({ name, version: body.version, view: body.view, versions: body.versions });
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'The secret could not be read.');
    }
  }

  async function reveal(name: string) {
    setMessage('');
    try {
      const response = await call('/api/admin/azure-key-vault/reveal', {
        method: 'POST',
        body: JSON.stringify({ name }),
      });
      const body = (await response.json().catch(() => ({}))) as { value?: string; title?: string; code?: string };
      if (response.status === 403 && body.code === 'STEP_UP_REQUIRED') {
        setNeedsStepUp(name);
        return;
      }
      if (!response.ok || typeof body.value !== 'string')
        throw new Error(body.title ?? 'The secret could not be revealed.');
      setReturnedFor(null);
      setRevealed({ name, value: body.value });
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'The secret could not be revealed.');
    }
  }

  return (
    <section aria-labelledby="key-vault-secrets-title" className="key-vault-writer">
      <header>
        <div>
          <h2 id="key-vault-secrets-title">Secrets in this vault</h2>
          <p>
            Names, versions and when they changed. Identifiers such as key ids are shown in full; a credential shows its
            last four characters and a fingerprint. Showing a credential in full needs a fresh sign-in and is logged.
          </p>
        </div>
      </header>
      <button className="secondary-link" onClick={() => void loadList()} type="button">
        <RefreshCw aria-hidden="true" size={16} />
        {items === null ? 'Show secrets' : 'Refresh'}
      </button>
      <button className="secondary-link" onClick={() => void checkRazorpay()} type="button">
        Test Razorpay keys
      </button>
      {check ? (
        <output>
          Razorpay {check.mode} mode, key {check.keyId}: {checkText[check.result]}
          {check.httpStatus ? ` (HTTP ${check.httpStatus}, ${check.latencyMs} ms)` : ` (${check.latencyMs} ms)`}
        </output>
      ) : null}
      {message ? (
        <p className="error-copy" role="alert">
          {message}
        </p>
      ) : null}
      {items !== null && items.length === 0 ? <p>No secrets in this vault.</p> : null}
      {items !== null && items.length > 0 ? (
        <div className="admin-table-wrap">
          <table aria-label="Secrets">
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Type</th>
                <th scope="col">Updated</th>
                <th scope="col">Written by</th>
                <th scope="col">Details</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.name}>
                  <th scope="row">{item.name}</th>
                  <td>{item.kind === 'identifier' ? 'Identifier' : 'Credential'}</td>
                  <td>{when(item.updatedAt ?? item.createdAt)}</td>
                  <td>
                    {item.updatedVia === 'waooaw-customer-portal' ? 'This screen' : (item.updatedVia ?? 'Deployment')}
                  </td>
                  <td>
                    <button
                      aria-label={`Details of ${item.name}`}
                      className="secondary-link"
                      onClick={() => void open(item.name)}
                      type="button"
                    >
                      Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {detail ? (
        <section aria-label={`Secret ${detail.name}`}>
          <h3>{detail.name}</h3>
          <p>
            Current version {detail.version ?? 'unknown'}; {detail.view.length} characters; fingerprint{' '}
            <code>{detail.view.fingerprint}</code>.
          </p>
          {detail.view.kind === 'identifier' ? (
            <p>
              Value: <code>{detail.view.value}</code>
            </p>
          ) : (
            <>
              <p>Value: {detail.view.lastFour ? `…${detail.view.lastFour}` : 'hidden (too short to echo)'}</p>
              {returnedFor === detail.name ? <p>{stepUpSignedInText('Show full value')}</p> : null}
              {revealed?.name === detail.name ? (
                <p>
                  Full value: <code>{revealed.value}</code>{' '}
                  <button className="secondary-link" onClick={() => setRevealed(null)} type="button">
                    <EyeOff aria-hidden="true" size={16} />
                    Hide
                  </button>
                </p>
              ) : (
                <button className="secondary-link" onClick={() => void reveal(detail.name)} type="button">
                  <Eye aria-hidden="true" size={16} />
                  Show full value
                </button>
              )}
              {needsStepUp === detail.name ? (
                <>
                  <p>Showing a credential needs a fresh sign-in.</p>
                  <StepUpCommand payload={{ name: detail.name }} pendingKey={revealKey} />
                </>
              ) : null}
            </>
          )}
          {detail.versions.length > 0 ? (
            <ul aria-label="Versions">
              {detail.versions.map((version) => (
                <li key={version.version}>
                  {version.version.slice(0, 8)}… created {when(version.createdAt)}
                  {version.enabled ? '' : ' (disabled)'}
                  {version.version === detail.version ? ' (current)' : ''}
                </li>
              ))}
            </ul>
          ) : null}
          <p>
            A changed value reaches an app only when that app restarts or is deployed again; the app keeps the value it
            read at its last start.
          </p>
        </section>
      ) : null}
    </section>
  );
}
