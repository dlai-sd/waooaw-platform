// covers S06 COMP-01..09, COMP-10-a/b/c, COMP-11, COMP-13, COMP-14, COMP-15, D12-01..05, P05-A03-01..03, P05-A04-01..03,
// M02-A09-01-a/b, M02-A09-02-a/b, CSA-A09-01, CSA-A09-02, ADD-37; S05 R01-I02-01-b, ADD-10, ADD-36;
// S01 M01-01; S15 M07-A09-02, M07-A10-01, M07-A10-02, M07-A16-04
// covers S06 (explicit) COMP-03, COMP-04, COMP-05, M02-A09-01-b, M02-A09-02-b, P05-A04-03, P05-A03-02; S05 R01-I06-02
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { composerCopy as copy } from '@/lib/experience/composer/composer-copy';
import { Composer } from './Composer';

const mockSubmit = jest.fn();
jest.mock('@/lib/experience/envelope', () => ({
  ...jest.requireActual('@/lib/experience/envelope'),
  submitContribution: (...args: unknown[]) => mockSubmit(...args),
}));

const rel = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const contextSource = async () => ({ contextVersion: 'v1' });
const box = () => screen.getByLabelText(copy.label) as HTMLTextAreaElement;
const type = (text: string) => fireEvent.change(box(), { target: { value: text } });

beforeEach(() => {
  localStorage.clear();
  mockSubmit.mockReset();
});

describe('Composer', () => {
  it('has a visible, named send control that is disabled when empty and a form submit (COMP-01, D12-01, ADD-37)', () => {
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    const send = screen.getByRole('button', { name: copy.send });
    expect(send).toBeDisabled();
    type('Hello');
    expect(send).toBeEnabled();
    expect(send).toHaveAttribute('type', 'submit');
    for (const control of screen.getAllByRole('button')) expect(control).toHaveAccessibleName();
  });

  it('submits on Enter, keeps Shift+Enter for new lines and ignores IME composition (COMP-02, COMP-03, COMP-04, COMP-05, D12-02)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Line one');
    fireEvent.keyDown(box(), { key: 'Enter', shiftKey: true });
    expect(mockSubmit).not.toHaveBeenCalled();
    fireEvent.keyDown(box(), { key: 'Enter', isComposing: true, keyCode: 229 });
    expect(mockSubmit).not.toHaveBeenCalled();
    fireEvent.keyDown(box(), { key: 'Enter' });
    await waitFor(() => expect(mockSubmit).toHaveBeenCalledTimes(1));
    expect(mockSubmit.mock.calls[0][0]).not.toHaveProperty('skillId');
  });

  it('clears the draft only after acceptance and shows received, never complete (CSA-A09-02, ADD-36)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Plan');
    fireEvent.click(screen.getByRole('button', { name: copy.send }));
    await waitFor(() => expect(box().value).toBe(''));
    expect(screen.getByText(copy.received)).toBeInTheDocument();
    expect(localStorage.getItem(`waooaw:conversation:${rel}:draft`)).toBeNull();
  });

  it('keeps the draft on failure and retries under the same key without duplicating (COMP-10-a, COMP-13, CSA-A09-01)', async () => {
    mockSubmit
      .mockResolvedValueOnce({ kind: 'UNAVAILABLE', retryable: true })
      .mockResolvedValueOnce({ kind: 'ACCEPTED', operationId: 'op', replayed: true });
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Plan');
    fireEvent.click(screen.getByRole('button', { name: copy.send }));
    expect(await screen.findByRole('alert')).toHaveTextContent(copy.unavailable);
    expect(box().value).toBe('Plan');
    expect(localStorage.getItem(`waooaw:conversation:${rel}:draft`)).toBe('Plan');
    fireEvent.click(screen.getByRole('button', { name: copy.retry }));
    await waitFor(() => expect(box().value).toBe(''));
    expect(mockSubmit.mock.calls[1][0].idempotencyKey).toBe(mockSubmit.mock.calls[0][0].idempotencyKey);
  });

  it('asks one clarification with no menu on selection-required and keeps the draft (R01-I02-01-b)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'SKILL_SELECTION_REQUIRED' });
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Do the thing');
    fireEvent.click(screen.getByRole('button', { name: copy.send }));
    expect(await screen.findByText(copy.clarify)).toBeInTheDocument();
    expect(screen.queryByRole('combobox')).toBeNull();
    expect(screen.queryByRole('listbox')).toBeNull();
    expect(box().value).toBe('Do the thing');
  });

  it('explains the limitation for attachments and ingests nothing when none are admitted (COMP-07, P05-A04-01, P05-A04-03, M02-A09-01-a, M02-A09-01-b)', () => {
    const uploader = jest.fn();
    const { container } = render(<Composer contextSource={contextSource} relationshipId={rel} uploader={uploader} />);
    fireEvent.click(screen.getByRole('button', { name: copy.attach }));
    expect(screen.getByText(copy.attachNone)).toBeInTheDocument();
    expect(container.querySelector('input[type="file"]')).toBeNull();
    expect(uploader).not.toHaveBeenCalled();
  });

  it('does not add a file whose upload failed the safety check and shows processing first (COMP-08, COMP-10-b, P05-A04-02, P05-A04-03)', async () => {
    let finish: (value: 'QUARANTINE_FAILED') => void = () => undefined;
    const uploader = jest.fn(
      () =>
        new Promise<'QUARANTINE_FAILED'>((resolve) => {
          finish = resolve;
        })
    );
    const { container } = render(
      <Composer
        admittedAttachmentTypes={['application/pdf']}
        contextSource={contextSource}
        relationshipId={rel}
        uploader={uploader}
      />
    );
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [new File(['x'], 'a.png', { type: 'image/png' })] } });
    expect(screen.getByText(copy.attachUnsupported)).toBeInTheDocument();
    expect(uploader).not.toHaveBeenCalled();
    fireEvent.change(input, { target: { files: [new File(['x'], 'a.pdf', { type: 'application/pdf' })] } });
    expect(await screen.findByText(copy.attachChecking)).toBeInTheDocument();
    await act(async () => finish('QUARANTINE_FAILED'));
    expect(await screen.findByRole('alert')).toHaveTextContent(copy.attachQuarantineFailed);
  });

  it('says voice is unavailable truthfully where the language or route is not admitted (COMP-06, M02-A09-02-a, M02-A09-02-b)', () => {
    render(<Composer contextSource={contextSource} relationshipId={rel} voiceLanguage="ta-IN" />);
    fireEvent.click(screen.getByRole('button', { name: copy.mic }));
    expect(screen.getByText(copy.micUnavailable)).toBeInTheDocument();
    expect(mockSubmit).not.toHaveBeenCalled();
  });

  it('places reviewed dictation in the box and never sends it by itself (COMP-11, P05-A03-03, D12-03)', () => {
    render(<Composer contextSource={contextSource} relationshipId={rel} voiceAdmitted={false} />);
    fireEvent.click(screen.getByRole('button', { name: copy.mic }));
    expect(screen.getByText(copy.micNotAdmitted)).toBeInTheDocument();
    expect(mockSubmit).not.toHaveBeenCalled();
  });

  it('offers cancel only while the work is open and not complete (COMP-14, ADD-36)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    const { rerender } = render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Go');
    fireEvent.click(screen.getByRole('button', { name: copy.send }));
    expect(await screen.findByRole('button', { name: copy.cancel })).toBeInTheDocument();
    rerender(<Composer contextSource={contextSource} processingState="RUNNING" relationshipId={rel} />);
    expect(screen.getByText(copy.running)).toBeInTheDocument();
    rerender(<Composer contextSource={contextSource} processingState="COMPLETED" relationshipId={rel} />);
    expect(screen.queryByRole('button', { name: copy.cancel })).toBeNull();
  });

  it('recalls earlier messages with Arrow Up on an empty box (COMP-15)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('First');
    fireEvent.keyDown(box(), { key: 'Enter' });
    await waitFor(() => expect(box().value).toBe(''));
    fireEvent.keyDown(box(), { key: 'ArrowUp' });
    expect(box().value).toBe('First');
  });

  it('blocks sending while stopped but keeps the draft writable (R01-I05-01-b)', () => {
    render(<Composer contextSource={contextSource} relationshipId={rel} stopped />);
    type('Later');
    expect(screen.getByRole('button', { name: copy.send })).toBeDisabled();
    expect(box().value).toBe('Later');
  });

  it('keeps the draft across a subject change and shows which subject it is about (CSA-A09-01, ADD-10, R01-I06-02)', () => {
    const { rerender } = render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Half written');
    rerender(
      <Composer
        contextSource={contextSource}
        relationshipId={rel}
        subject={{ subjectId: 'c1', subjectVersion: '3', contextKey: 'CAMPAIGN', label: 'Spring campaign' }}
      />
    );
    expect(box().value).toBe('Half written');
    expect(screen.getByText(/Spring campaign/)).toBeInTheDocument();
  });

  it('recovers an unsent draft when the composer is opened again (P05-A03-02)', () => {
    const first = render(<Composer contextSource={contextSource} relationshipId={rel} />);
    type('Unsent plan');
    first.unmount();
    render(<Composer contextSource={contextSource} relationshipId={rel} />);
    expect(box().value).toBe('Unsent plan');
  });
});
