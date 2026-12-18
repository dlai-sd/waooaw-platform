// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Constitutional basis: C-001, C-059, C-101

import { fireEvent, render, screen } from '@testing-library/react';
import { PUBLIC_NOTICE_VERSION, noticeDigest, noticeWords, publicNoticeCatalogues } from '@/lib/public-notice';
import { PublicNoticeStep } from './PublicNoticeStep';

describe('the public-observation notice step (R008, R019)', () => {
  it('shows exactly the words that are digested, in the owner’s language, before anything is read', () => {
    const { container } = render(<PublicNoticeStep locale="en" onDecide={jest.fn()} />);

    const shown = container.querySelector('[data-notice]');
    expect(shown?.textContent).toBe(noticeWords('en').join(''));
    expect(screen.getByRole('heading', { name: 'Before I read anything' })).toBeInTheDocument();
    expect(screen.getByText(/our own public pages/)).toBeInTheDocument();
    expect(screen.getByText(/nearby businesses like ours/)).toBeInTheDocument();
    expect(screen.getByText(/post nothing, send nothing and spend nothing/)).toBeInTheDocument();
  });

  it.each(['hi', 'mr'] as const)('shows the %s notice in its own words and marks the language', (language) => {
    const { container } = render(<PublicNoticeStep locale={language} onDecide={jest.fn()} />);

    expect(container.querySelector('[data-notice]')?.textContent).toBe(noticeWords(language).join(''));
    expect(container.querySelector('section')).toHaveAttribute('lang', language);
    expect(screen.getByRole('button', { name: publicNoticeCatalogues[language].readAction })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: publicNoticeCatalogues[language].notYetAction })).toBeInTheDocument();
  });

  it('shows English for a language without a notice of its own, and sends that language', () => {
    const onDecide = jest.fn();
    render(<PublicNoticeStep locale="ta" onDecide={onDecide} />);

    fireEvent.click(screen.getByRole('button', { name: 'Read our public pages' }));

    expect(onDecide).toHaveBeenCalledWith({ kind: 'agreed', notice: expect.objectContaining({ language: 'en' }) });
  });

  it('records the agreement with the version, the digest of the words shown, the language and the scope', () => {
    const onDecide = jest.fn();
    render(<PublicNoticeStep locale="hi" onDecide={onDecide} />);

    fireEvent.click(screen.getByRole('button', { name: 'हमारे सार्वजनिक पेज पढ़ें' }));

    expect(onDecide).toHaveBeenCalledTimes(1);
    expect(onDecide).toHaveBeenCalledWith({
      kind: 'agreed',
      notice: {
        noticeVersion: PUBLIC_NOTICE_VERSION,
        textDigest: noticeDigest('hi'),
        language: 'hi',
        scope: ['OWNER_PUBLIC_PAGES', 'NEARBY_BUSINESS_PUBLIC_PAGES'],
      },
    });
  });

  it('sends the website when it is given, and says beside the field why it is asked', () => {
    const onDecide = jest.fn();
    render(<PublicNoticeStep locale="en" onDecide={onDecide} />);

    const field = screen.getByLabelText(/Our website/);
    expect(field).toHaveAccessibleDescription(/So I can start with our own pages\. It is optional/);
    fireEvent.change(field, { target: { value: 'example.org' } });
    fireEvent.click(screen.getByRole('button', { name: 'Read our public pages' }));

    expect(onDecide).toHaveBeenCalledWith({
      kind: 'agreed',
      notice: expect.objectContaining({ websiteUrl: 'https://example.org/' }),
    });
  });

  it('never blocks on the optional website: with none, or one that cannot be used, both choices still go through', () => {
    const onDecide = jest.fn();
    render(<PublicNoticeStep locale="en" onDecide={onDecide} />);

    expect(screen.getByRole('button', { name: 'Read our public pages' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Not yet' })).toBeEnabled();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Our website/), { target: { value: 'http://not-secure.example' } });
    expect(screen.getByRole('status')).toHaveTextContent('Nothing is blocked');
    expect(screen.getByLabelText(/Our website/)).toHaveAccessibleDescription(/Nothing is blocked/);
    expect(screen.getByRole('button', { name: 'Read our public pages' })).toBeEnabled();

    fireEvent.click(screen.getByRole('button', { name: 'Read our public pages' }));
    const [decision] = onDecide.mock.calls[0];
    expect(decision.kind).toBe('agreed');
    expect(Object.keys(decision.notice)).not.toContain('websiteUrl');
  });

  it('“Not yet” sends no notice and says plainly that no public page will be read', () => {
    const onDecide = jest.fn();
    render(<PublicNoticeStep locale="en" onDecide={onDecide} />);

    const notYet = screen.getByRole('button', { name: 'Not yet' });
    expect(notYet).toHaveAccessibleDescription(/the trial still starts, but I will read no public pages/);
    fireEvent.change(screen.getByLabelText(/Our website/), { target: { value: 'example.org' } });
    fireEvent.click(notYet);

    expect(onDecide).toHaveBeenCalledWith({ kind: 'not-yet' });
  });

  it('puts the heading in focus for a keyboard reader and keeps both choices as real buttons in reading order', () => {
    render(<PublicNoticeStep locale="en" onDecide={jest.fn()} />);

    expect(screen.getByRole('heading', { name: 'Before I read anything' })).toHaveFocus();
    expect(screen.getByRole('region', { name: 'Before I read anything' })).toBeInTheDocument();
    const buttons = screen.getAllByRole('button');
    expect(buttons.map((button) => button.textContent)).toEqual(['Read our public pages', 'Not yet']);
    for (const button of buttons) expect(button).toHaveAttribute('type', 'button');
  });

  it('is written in the shared-team voice: no you or your on the screen', () => {
    const { container } = render(<PublicNoticeStep locale="en" onDecide={jest.fn()} />);

    expect(container.textContent).not.toMatch(/\byou(?:r|rs|rself)?\b/i);
  });
});
