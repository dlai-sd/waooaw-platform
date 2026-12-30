// covers S01 BP03-10..12, BP03-11, BP03-12, BP09-02, BP09-03, BP09-04, BP09-05, BP09-06, BP09-07, M01-06, M01-07, M01-08, ADD-38, BP09-01..07; S13 M05-A12-01, CSA-A01-01, AR-01-01, J09-03;
// S15 ADD-32, M03-A13-01, M07-A09, R09-04; S02 CSA-A08-02, P03-A03-01..03, P03-A03-02
import { fireEvent, render, screen, within } from '@testing-library/react';
import { experienceCopy } from '@/lib/experience/copy';
import { ExperienceDeclarationRenderer } from './ExperienceDeclarationRenderer';
import { RelationshipShell, type OutcomeStatus } from './RelationshipShell';

jest.mock('@/components/constitutional/EmergencyStop', () => ({
  EmergencyStop: ({ contractId }: { contractId: string }) => <button type="button">Stop {contractId}</button>,
}));

const { copy } = experienceCopy('en');
const id = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';

function shell(status: OutcomeStatus = 'ready', extra: { stopped?: boolean; conversation?: boolean } = {}) {
  return render(
    <RelationshipShell
      conversation={extra.conversation === false ? undefined : <textarea aria-label="Message" />}
      copy={copy}
      outcome={<p>Outcome body</p>}
      relationshipId={id}
      status={status}
      stopped={extra.stopped}
    />
  );
}

describe('RelationshipShell', () => {
  it('shows conversation and contextual outcome together with landmarks and skip links', () => {
    shell();
    expect(screen.getByRole('region', { name: 'Conversation' })).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Outcome' })).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Your rights' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Skip to your rights' })).toHaveAttribute('href', '#xp-rights');
  });

  it('keeps the draft when the outcome sheet opens and closes, and returns focus', () => {
    shell();
    const draft = screen.getByLabelText('Message') as HTMLTextAreaElement;
    fireEvent.change(draft, { target: { value: 'half written' } });
    const opener = screen.getByRole('button', { name: 'Show outcome' });
    fireEvent.click(opener);
    fireEvent.click(screen.getByRole('button', { name: 'Back to conversation' }));
    expect((screen.getByLabelText('Message') as HTMLTextAreaElement).value).toBe('half written');
    expect(opener).toHaveFocus();
  });

  it('collapses the outcome without unmounting the conversation', () => {
    shell();
    fireEvent.click(screen.getByRole('button', { name: 'Collapse outcome' }));
    expect(document.getElementById('xp-outcome')).toHaveAttribute('hidden');
    expect(screen.getByLabelText('Message')).toBeInTheDocument();
  });

  it('saves the resized width through the existing workspace-layout route and says so when it fails', async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: false }) as unknown as typeof fetch;
    shell();
    fireEvent.change(screen.getByRole('slider', { name: 'Resize conversation' }), { target: { value: '50' } });
    expect(global.fetch).toHaveBeenCalledWith(
      '/api/identity/workspace-layout',
      expect.objectContaining({ method: 'PUT', body: JSON.stringify({ conversationWidthPercent: 50 }) })
    );
    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });

  it.each<[OutcomeStatus, string]>([
    ['loading', 'Loading the outcome…'],
    ['empty', 'Nothing to show yet.'],
    ['stale', 'Out of date, refresh'],
    ['offline', 'Not confirmed yet'],
    ['denied', 'You do not have access to this relationship. Your rights below still work.'],
    ['stopped', 'Work is stopped. Your rights below still work.'],
    ['error', 'The assistant is unavailable. Your rights below still work.'],
  ])('shows the %s state and still shows the rights', (status, text) => {
    shell(status);
    expect(screen.getByTestId('xp-notice')).toHaveTextContent(text);
    const rights = screen.getByRole('navigation', { name: 'Your rights' });
    expect(within(rights).getAllByRole('listitem')).toHaveLength(6);
  });

  it('keeps rights reachable when the relationship is stopped and marks the stop as stopped, not as available', () => {
    shell('ready', { stopped: true });
    const rights = screen.getByRole('navigation', { name: 'Your rights' });
    expect(within(rights).queryByRole('button', { name: /Stop 0b1f/ })).toBeNull();
    expect(within(rights).getByText(/Stopped/)).toBeInTheDocument();
    expect(within(rights).getByRole('link', { name: /Billing/ })).toHaveAttribute('href', '/billing');
  });

  it('offers the stop and plain links without any model dependency and shows non-colour status words', () => {
    shell('ready', { conversation: false });
    const rights = screen.getByRole('navigation', { name: 'Your rights' });
    expect(within(rights).getByRole('button', { name: /Stop 0b1f/ })).toBeInTheDocument();
    expect(within(rights).getByRole('link', { name: /Data requests/ })).toHaveAttribute('href', '/settings');
    expect(within(rights).getByRole('link', { name: /learned/ })).toHaveAttribute(
      'href',
      `/relationships/${id}/corrections`
    );
    expect(within(rights).getByText(/Not confirmed yet/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Show outcome' })).toBeInTheDocument();
  });

  it('offers a retry for an unavailable assistant', () => {
    const onRetry = jest.fn();
    render(<RelationshipShell copy={copy} onRetry={onRetry} outcome={null} relationshipId={id} status="error" />);
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(onRetry).toHaveBeenCalled();
  });
});

describe('ExperienceDeclarationRenderer', () => {
  const base = { outputId: 'o1', componentId: 'c1', data: {} };
  it('renders an unknown declaration as an inert truthful unavailable block with a safe way back', () => {
    render(
      <ExperienceDeclarationRenderer
        backHref="/home"
        copy={copy}
        declarations={[
          {
            ...base,
            componentKind: 'HOLOGRAM',
            kindVersion: 3,
            fallback: [{ type: 'TEXT', data: { text: '<img src=x onerror=alert(1)>' } }],
          },
        ]}
      />
    );
    expect(screen.getByTestId('xp-unavailable')).toHaveTextContent('This item cannot be shown here yet.');
    expect(screen.getByText('<img src=x onerror=alert(1)>')).toBeInTheDocument();
    expect(document.querySelector('img')).toBeNull();
    expect(screen.getByRole('link', { name: 'Back to your professional' })).toHaveAttribute('href', '/home');
  });

  it('draws a neutral list with no profession-specific branch and hands native kinds to the existing component', () => {
    render(
      <ExperienceDeclarationRenderer
        copy={copy}
        declarations={[
          {
            ...base,
            componentKind: 'LIST',
            kindVersion: 1,
            data: { items: [{ label: 'Reach', value: '12', state: 'DONE' }] },
          },
          { ...base, outputId: 'o2', componentId: 'c2', componentKind: 'PUZZLE', kindVersion: 1 },
        ]}
        renderNative={(declaration) => <p>native {declaration.componentKind}</p>}
      />
    );
    expect(screen.getByText('Reach')).toBeInTheDocument();
    expect(screen.getByText('[DONE]')).toBeInTheDocument();
    expect(screen.getByText('native PUZZLE')).toBeInTheDocument();
  });

  it('says there is nothing to show when no declaration exists', () => {
    render(<ExperienceDeclarationRenderer copy={copy} declarations={[]} />);
    expect(screen.getByRole('status')).toHaveTextContent('Nothing to show yet.');
  });
});
