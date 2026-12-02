import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AzureKeyVaultSecrets } from './AzureKeyVaultSecrets';

jest.mock('@/lib/azure-vault-token', () => ({ azureVaultTokenSource: () => async () => 'azure-token' }));
jest.mock('@/components/admin/StepUpCommand', () => ({
  StepUpCommand: ({ pendingKey, payload }: { pendingKey?: string; payload?: unknown }) => (
    <button data-key={pendingKey} data-payload={JSON.stringify(payload)} type="button">
      Confirm step-up
    </button>
  ),
}));

const props = { adminEmail: 'yogesh.khandge@dlaisd.com', clientId: 'client', tenantId: 'tenant' };
const version = 'e'.repeat(32);

type Reply = { status?: number; body: unknown };
function install(routes: Record<string, Reply>) {
  const calls: Array<{ url: string; method: string; authorization?: string }> = [];
  global.fetch = jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    calls.push({
      url,
      method: init?.method ?? 'GET',
      authorization: (init?.headers as Record<string, string> | undefined)?.Authorization,
    });
    const key = Object.keys(routes)
      .filter((path) => url.includes(path))
      .sort((left, right) => right.length - left.length)[0];
    const { status = 200, body } = key ? routes[key] : { status: 404, body: {} };
    return { ok: status < 300, status, json: async () => body } as Response;
  }) as jest.Mock;
  return calls;
}

const list = {
  environment: 'demo',
  items: [
    { name: 'razorpay-test-key-id', kind: 'identifier', enabled: true, updatedAt: '2026-12-01T10:00:00Z' },
    {
      name: 'razorpay-test-key-secret',
      kind: 'secret',
      enabled: true,
      updatedAt: '2026-12-01T10:05:00Z',
      updatedVia: 'waooaw-customer-portal',
    },
  ],
};

const credential = {
  name: 'razorpay-test-key-secret',
  version,
  view: { kind: 'secret', lastFour: '9876', length: 24, fingerprint: 'sha256:abcd1234' },
  versions: [{ version, enabled: true, createdAt: '2026-12-01T10:05:00Z' }],
};

async function openCredential() {
  fireEvent.click(screen.getByRole('button', { name: 'Show secrets' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Details of razorpay-test-key-secret' }));
  await screen.findByText('sha256:abcd1234');
}

test('lists the secrets with their type and who wrote them, using the administrator Azure sign-in', async () => {
  const calls = install({ '/api/admin/azure-key-vault': { body: list } });
  render(<AzureKeyVaultSecrets {...props} />);

  fireEvent.click(screen.getByRole('button', { name: 'Show secrets' }));

  expect(await screen.findByText('razorpay-test-key-id')).toBeVisible();
  expect(screen.getByText('Identifier')).toBeVisible();
  expect(screen.getByText('This screen')).toBeVisible();
  expect(calls[0].authorization).toBe('Bearer azure-token');
});

test('shows a credential as its last four characters and keeps the full value hidden until it is asked for', async () => {
  install({
    '/api/admin/azure-key-vault': { body: list },
    '/api/admin/azure-key-vault?name=razorpay-test-key-secret': { body: credential },
  });
  render(<AzureKeyVaultSecrets {...props} />);
  await openCredential();

  expect(screen.getByText(/…9876/)).toBeVisible();
  expect(screen.getByText('sha256:abcd1234')).toBeVisible();
  expect(screen.queryByText(/Full value/)).not.toBeInTheDocument();
  expect(screen.getByText(/restarts or is deployed again/)).toBeVisible();
});

test('shows an identifier in full', async () => {
  install({
    '/api/admin/azure-key-vault': { body: list },
    '/api/admin/azure-key-vault?name=razorpay-test-key-id': {
      body: {
        name: 'razorpay-test-key-id',
        version,
        view: { kind: 'identifier', value: 'rzp_test_Abc', length: 12, fingerprint: 'sha256:1' },
        versions: [],
      },
    },
  });
  render(<AzureKeyVaultSecrets {...props} />);
  fireEvent.click(screen.getByRole('button', { name: 'Show secrets' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Details of razorpay-test-key-id' }));

  expect(await screen.findByText('rzp_test_Abc')).toBeVisible();
  expect(screen.queryByRole('button', { name: 'Show full value' })).not.toBeInTheDocument();
});

test('a full reveal asks for a fresh sign-in when the server says the sign-in is too old, and remembers the secret', async () => {
  install({
    '/api/admin/azure-key-vault/reveal': {
      status: 403,
      body: { code: 'STEP_UP_REQUIRED', title: 'Sign in again to reveal a secret.' },
    },
    '/api/admin/azure-key-vault': { body: list },
    '/api/admin/azure-key-vault?name=razorpay-test-key-secret': { body: credential },
  });
  render(<AzureKeyVaultSecrets {...props} />);
  await openCredential();

  fireEvent.click(screen.getByRole('button', { name: 'Show full value' }));

  const step = await screen.findByRole('button', { name: 'Confirm step-up' });
  expect(step).toHaveAttribute('data-key', 'keyvault.reveal');
  expect(JSON.parse(step.getAttribute('data-payload') ?? '{}')).toEqual({ name: 'razorpay-test-key-secret' });
});

test('a full reveal shows the value once and can be hidden again', async () => {
  install({
    '/api/admin/azure-key-vault/reveal': {
      body: { name: 'razorpay-test-key-secret', version, value: 'the-full-value' },
    },
    '/api/admin/azure-key-vault': { body: list },
    '/api/admin/azure-key-vault?name=razorpay-test-key-secret': { body: credential },
  });
  render(<AzureKeyVaultSecrets {...props} />);
  await openCredential();

  fireEvent.click(screen.getByRole('button', { name: 'Show full value' }));
  expect(await screen.findByText('the-full-value')).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: 'Hide' }));

  expect(screen.queryByText('the-full-value')).not.toBeInTheDocument();
});

test('tests the Razorpay keys in the vault and says what Razorpay answered', async () => {
  install({
    '/razorpay-check': {
      body: {
        provider: 'razorpay',
        result: 'AUTH_FAILED',
        httpStatus: 401,
        latencyMs: 120,
        mode: 'test',
        keyId: 'rzp_test_Abc',
      },
    },
  });
  render(<AzureKeyVaultSecrets {...props} />);

  fireEvent.click(screen.getByRole('button', { name: 'Test Razorpay keys' }));

  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Razorpay refused this key pair'));
  expect(screen.getByRole('status')).toHaveTextContent('rzp_test_Abc');
  expect(screen.getByRole('status')).toHaveTextContent('HTTP 401');
});

test('shows the server title when the list cannot be read', async () => {
  install({ '/api/admin/azure-key-vault': { status: 403, body: { title: 'Azure denied this read.' } } });
  render(<AzureKeyVaultSecrets {...props} />);

  fireEvent.click(screen.getByRole('button', { name: 'Show secrets' }));

  expect(await screen.findByRole('alert')).toHaveTextContent('Azure denied this read.');
});
