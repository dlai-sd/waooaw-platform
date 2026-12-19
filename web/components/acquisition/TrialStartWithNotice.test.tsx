// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { fireEvent, render, screen } from '@testing-library/react';
import { noticeDigest } from '@/lib/public-notice';
import { TrialStartWithNotice } from './TrialStartWithNotice';

jest.mock('./AcquisitionContinuation', () => ({
  AcquisitionContinuation: (props: object) => <output data-testid="continuation">{JSON.stringify(props)}</output>,
}));

const start = {
  professionalType: 'DIGITAL_MARKETING_LOCAL_SERVICE',
  professionalVersion: '1.0.0',
  intent: 'trial' as const,
  disclosureRevision: '1.0.0',
  termsVersion: '2026-07-18',
  idempotencyKey: '11111111-1111-4111-8111-111111111111',
  contractAcceptance: 'ACCEPT_EMPLOYMENT_CONTRACT' as const,
};
const continuation = () => JSON.parse(screen.getByTestId('continuation').textContent ?? '{}');

describe('the trial start path shows the notice before anything starts (R007, R008)', () => {
  it('starts nothing until the notice has been answered', () => {
    render(<TrialStartWithNotice {...start} locale="en" />);

    expect(screen.getByRole('heading', { name: 'Before I read anything' })).toBeInTheDocument();
    expect(screen.queryByTestId('continuation')).not.toBeInTheDocument();
  });

  it('sends the notice with the continuation when we choose to read our public pages', () => {
    render(<TrialStartWithNotice {...start} locale="hi" />);

    fireEvent.change(screen.getByLabelText(/हमारी वेबसाइट/), { target: { value: 'https://example.org' } });
    fireEvent.click(screen.getByRole('button', { name: 'हमारे सार्वजनिक पेज पढ़ें' }));

    expect(continuation()).toEqual({
      ...start,
      publicNotice: {
        noticeVersion: expect.stringMatching(/^PN-/),
        textDigest: noticeDigest('hi'),
        language: 'hi',
        scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
        websiteUrl: 'https://example.org/',
      },
    });
    expect(screen.queryByRole('heading', { name: 'कुछ भी पढ़ने से पहले' })).not.toBeInTheDocument();
  });

  it('with “Not yet” still starts the same trial, with no notice, so nothing public is read', () => {
    render(<TrialStartWithNotice {...start} locale="en" />);

    fireEvent.click(screen.getByRole('button', { name: 'Not yet' }));

    expect(continuation()).toEqual(start);
    expect(Object.keys(continuation())).not.toContain('publicNotice');
  });

  it('never passes the language on to the continuation as part of the request', () => {
    render(<TrialStartWithNotice {...start} locale="mr" />);

    fireEvent.click(screen.getByRole('button', { name: 'आत्ता नको' }));

    expect(Object.keys(continuation())).not.toContain('locale');
  });

  it('uses the page’s own language when the page passes none', () => {
    document.documentElement.lang = 'mr';
    render(<TrialStartWithNotice {...start} />);

    expect(screen.getByRole('heading', { name: 'काही वाचण्यापूर्वी' })).toBeInTheDocument();
    document.documentElement.lang = '';
  });

  it('keeps the same safe request, so a retry after the notice is the same trial start', () => {
    render(<TrialStartWithNotice {...start} locale="en" />);

    fireEvent.click(screen.getByRole('button', { name: 'Read our public pages' }));

    expect(continuation().idempotencyKey).toBe(start.idempotencyKey);
    expect(continuation().intent).toBe('trial');
  });
});
