// covers S14 R05-02, R05-03, R05-04, P05-A02-01..04, M06-A01-02, M05-A11-02, M06-A09-02, ADD-21, ADD-22, ADD-23, ADD-24
// covers S14 (explicit) M04-A11-01-a, M04-A11-01-b, M04-A11-02, M05-A11-01, AR-09-01, AR-09-02, J10-02, R05-01, M06-A01-01, M06-A08-02, P05-A02-03, M01-02, M06-A14-02
import { render, screen } from '@testing-library/react';
import { handoffCopy } from '@/lib/experience/channels/copy';
import { canResubmit, decideHandoff, parseHandoffLink } from '@/lib/experience/channels/handoff';
import { HandoffSurface } from './HandoffSurface';

const rel = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const target = { relationshipId: rel, subjectId: 'piece-1', subjectVersion: '3' };
const { copy } = handoffCopy('en');

describe('decideHandoff', () => {
  const current = { memberRelationshipIds: [rel], subjectVersion: '3' };
  it('opens the exact subject for a member', () => {
    expect(decideHandoff(target, current, true)).toEqual({ kind: 'OPEN', subject: target });
  });
  it('refuses a stale version and a foreign relationship without revealing the other', () => {
    expect(decideHandoff(target, { ...current, subjectVersion: '4' }, true)).toEqual({
      kind: 'STALE',
      currentSubjectVersion: '4',
    });
    expect(decideHandoff(target, { memberRelationshipIds: ['x'], subjectVersion: '9' }, true)).toEqual({
      kind: 'FOREIGN',
    });
    expect(decideHandoff(target, null, true)).toEqual({ kind: 'FOREIGN' });
  });
  it('never opens signed out and explains a superseded subject', () => {
    expect(decideHandoff(target, current, false).kind).toBe('SIGNED_OUT');
    expect(
      decideHandoff(target, { ...current, supersededBy: { subjectId: 'piece-1', subjectVersion: '5' } }, true).kind
    ).toBe('SUPERSEDED');
  });
  it('allows a resubmit only against an open target with a valid key', () => {
    const open = decideHandoff(target, current, true);
    expect(canResubmit(crypto.randomUUID(), open)).toBe(true);
    expect(canResubmit('not-a-key', open)).toBe(false);
    expect(canResubmit(crypto.randomUUID(), decideHandoff(target, null, true))).toBe(false);
  });
});

describe('parseHandoffLink', () => {
  it('accepts only the relationship path and one opaque reference', () => {
    expect(parseHandoffLink(`https://app.example/relationships/${rel}?handoff=hAbc_-1`)).toEqual({
      relationshipId: rel,
      reference: 'hAbc_-1',
    });
  });
  it.each([
    `/relationships/${rel}?handoff=h&token=secret`,
    `/relationships/${rel}?phone=%2B919999999999`,
    `/relationships/${rel}?handoff=h#frag`,
    '/relationships/not-an-id?handoff=h',
    `/relationships/${rel}`,
    `https://user:pw@app.example/relationships/${rel}?handoff=h`,
  ])('refuses %s', (href) => {
    expect(parseHandoffLink(href)).toBeNull();
  });
});

describe('HandoffSurface', () => {
  it('renders the subject only when open and states drafts are not carried', () => {
    render(
      <HandoffSurface copy={copy} decision={{ kind: 'OPEN', subject: target }} recoverHref="/" showMediaNotice>
        <p>Subject body</p>
      </HandoffSurface>
    );
    expect(screen.getByText('Subject body')).toBeInTheDocument();
    expect(screen.getByText(copy.draftNotCarried)).toBeInTheDocument();
    expect(screen.getByText(copy.mediaClientControlled)).toBeInTheDocument();
  });
  it('lets a right-to-left subject read in its own direction with its identifiers and figures intact (M06-A14-02)', () => {
    const words = 'تم قبول الخطة رقم INV-2041 بمبلغ ₹1,234.56';
    render(
      <HandoffSurface copy={copy} decision={{ kind: 'OPEN', subject: target }} recoverHref="/">
        <p>{words}</p>
      </HandoffSurface>
    );
    const body = screen.getByText(words);
    expect(body.parentElement).toHaveAttribute('dir', 'auto');
    expect(body.textContent).toBe(words);
  });
  it('shows no subject for a foreign target and offers authenticated recovery', () => {
    render(
      <HandoffSurface copy={copy} decision={{ kind: 'FOREIGN' }} recoverHref="/portal">
        <p>Subject body</p>
      </HandoffSurface>
    );
    expect(screen.queryByText('Subject body')).toBeNull();
    expect(screen.getByRole('alert')).toHaveTextContent(copy.handoffForeign);
    expect(screen.getByRole('link', { name: copy.handoffRecover })).toHaveAttribute('href', '/portal');
  });
});
