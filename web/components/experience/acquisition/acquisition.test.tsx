// covers S03 M02-A01-01, M03-A01-01, J01-01, J01-02, P02-A01-01, P02-A01-02 (a rated dimension shows the evidence behind it), ADD-01; S08 M03-A02-01, M03-A04-01, M03-A08-02, D05-01..03, ADD-04..08; S13 CSA-A06-01, CSA-A06-03
import { fireEvent, render, screen } from '@testing-library/react';
import { acquisitionCopy } from '@/lib/experience/acquisition/copy';
import type { FitView } from '@/lib/experience/acquisition/fit';
import type { ProfileView } from '@/lib/experience/acquisition/profile';
import { FreeProfilingEntry } from './FreeProfilingEntry';
import { PackageFitCard } from './PackageFitCard';
import { ProfileAuthority } from './ProfileAuthority';

const { copy } = acquisitionCopy('en');

describe('FreeProfilingEntry', () => {
  it('offers a free start with no payment and no employment wording (M02-A01-01, J01-01, ADD-01)', () => {
    const onStart = jest.fn();
    render(<FreeProfilingEntry copy={copy} onStart={onStart} profileHref="/profile" state={{ kind: 'READY' }} />);
    expect(screen.getByText(copy.freeNoPayment)).toBeInTheDocument();
    expect(screen.queryByText(/employ/i)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: copy.freeStart }));
    expect(onStart).toHaveBeenCalled();
    expect(screen.getByRole('link', { name: copy.freeReadFinished })).toHaveAttribute('href', '/profile');
  });

  it('shows the server words for a queue or a closed admission and the start stays honest', () => {
    const { rerender } = render(
      <FreeProfilingEntry
        copy={copy}
        onStart={jest.fn()}
        state={{ kind: 'QUEUED', message: 'Waiting for room.', position: 2 }}
      />
    );
    expect(screen.getByRole('status')).toHaveTextContent('Waiting for room.');
    expect(screen.getByRole('heading', { level: 3 })).toHaveTextContent('number 2');
    rerender(<FreeProfilingEntry copy={copy} onStart={jest.fn()} state={{ kind: 'CLOSED', message: '' }} />);
    expect(screen.getByRole('status')).toHaveTextContent(copy.freeClosedFallback);
    expect(screen.queryByRole('button', { name: copy.freeStart })).toBeNull();
    rerender(<FreeProfilingEntry copy={copy} onStart={jest.fn()} state={{ kind: 'STARTING' }} />);
    expect(screen.getByRole('button', { name: copy.freeStart })).toBeDisabled();
  });
});

const view = (over: Partial<ProfileView> = {}): ProfileView => ({
  state: 'READY',
  completeness: { done: 4, total: 9 },
  maturity: { kind: 'RANGE', low: 1, high: 3, of: 5, word: 'Early', confidence: '' },
  dimensions: [
    { dimId: 'd1', name: 'Local search', rated: true, low: 1, high: 2, word: 'Basic', evidence: ['Listing found'] },
    { dimId: 'd2', name: 'Reviews', rated: false, low: 0, high: 0, word: '', evidence: [] },
  ],
  limits: ['I cannot see paid ads'],
  opportunities: { leak: '', lifts: [] },
  question: 'Which area matters most?',
  intro: '',
  ...over,
});

describe('ProfileAuthority', () => {
  it('shows completeness, maturity and dimensions apart, with an unrated dimension as uncertain (ADD-04, M03-A02-01)', () => {
    render(<ProfileAuthority copy={copy} onPoint={jest.fn()} pointedId={null} view={view()} />);
    expect(screen.getByText('4 of 9 pieces are in place')).toBeInTheDocument();
    expect(screen.getByText(copy.completenessNote)).toBeInTheDocument();
    expect(screen.getByText(/Between 1 and 3 on a scale of 5/)).toBeInTheDocument();
    expect(screen.getByText(copy.dimensionUncertain)).toBeInTheDocument();
    expect(screen.getByText('Listing found')).toBeInTheDocument();
    expect(screen.getByText(copy.profileStandsAlone)).toBeInTheDocument();
    expect(screen.queryByText(/price|₹|quote/i)).toBeNull();
  });

  it('binds a chosen dimension to the declaration version (M03-A04-01)', () => {
    const onPoint = jest.fn();
    const onSubject = jest.fn();
    render(
      <ProfileAuthority
        copy={copy}
        declaration={{ outputId: '0011', componentId: 'profile', componentKind: 'PROFILE', kindVersion: 1, data: {} }}
        onPoint={onPoint}
        onSubject={onSubject}
        pointedId="d1"
        view={view()}
      />
    );
    fireEvent.click(screen.getByRole('button', { name: 'Local search' }));
    expect(onPoint).toHaveBeenCalledWith('d1', 'Local search: Basic');
    expect(onSubject).toHaveBeenCalledWith({ subjectId: 'd1', subjectVersion: '0011' });
  });

  it('says maturity is unknown instead of guessing, and waits when the server says it lacks what it needs', () => {
    const { rerender } = render(
      <ProfileAuthority
        copy={copy}
        onPoint={jest.fn()}
        pointedId={null}
        view={view({ maturity: { kind: 'UNKNOWN' } })}
      />
    );
    expect(screen.getByText(copy.maturityUnknown)).toBeInTheDocument();
    rerender(
      <ProfileAuthority
        copy={copy}
        onPoint={jest.fn()}
        pointedId={null}
        view={view({ state: 'WAITING', dimensions: [], maturity: { kind: 'UNKNOWN' } })}
      />
    );
    expect(screen.getByText(copy.profileWaiting)).toBeInTheDocument();
    expect(screen.queryByText(copy.maturityLabel)).toBeNull();
    rerender(
      <ProfileAuthority
        copy={copy}
        onPoint={jest.fn()}
        pointedId={null}
        view={view({ state: 'ABSENT', completeness: null, dimensions: [], limits: [], question: '' })}
      />
    );
    expect(screen.getByText(copy.profileNotThere)).toBeInTheDocument();
  });
});

const entry = {
  packageCode: 'GROWTH',
  name: 'Growth',
  fitText: 'A good fit',
  coverageText: 'Your plan',
  priceInclGstPaise: 250000,
};

describe('PackageFitCard', () => {
  const card = (fit: FitView | null, extra: Partial<Parameters<typeof PackageFitCard>[0]> = {}) =>
    render(<PackageFitCard copy={copy} fit={fit} locale="en" {...extra} />);

  it('an unhired pick shows the server words, reasons and price', () => {
    card({ kind: 'PICK', pick: entry, reasons: ['Because of the plan'], fromTrial: true, tooSmallText: '' });
    expect(screen.getByText('For us I would suggest Growth.')).toBeInTheDocument();
    expect(screen.getByText('Because of the plan')).toBeInTheDocument();
    expect(screen.getByText(/Current price/)).toBeInTheDocument();
    expect(screen.getByText(copy.fitNoPromise)).toBeInTheDocument();
  });

  it('an early hire is validated, or an upgrade is justified with a link to billing and no change made (D05-02, M03-A08-02)', () => {
    const { rerender } = card({ kind: 'VALIDATED', hired: entry, asQuoted: true });
    expect(screen.getByText('The package you hired fits what I see: Growth.')).toBeInTheDocument();
    expect(screen.getByText(copy.fitHiredAsQuoted)).toBeInTheDocument();
    rerender(
      <PackageFitCard
        copy={copy}
        fit={{
          kind: 'UPGRADE',
          pick: entry,
          hired: { ...entry, name: 'Starter' },
          reasons: ['More to do'],
          tooSmallText: '',
          asQuoted: false,
        }}
        locale="en"
      />
    );
    expect(screen.getByText('More to do')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: copy.fitOptions })).toHaveAttribute('href', '/billing');
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('a hired difference that is not an upgrade shows only the hired package (D05-03)', () => {
    card({ kind: 'HIRED_ONLY', hired: { ...entry, name: 'Growth' }, asQuoted: false });
    expect(screen.getByText('About the package you hired, Growth:')).toBeInTheDocument();
    expect(screen.queryByText(/would suggest|closest fit/i)).toBeNull();
  });

  it('unknown fit asks for evidence and claims none; unavailable and not-assessed claim none either (ADD-06)', () => {
    const ask = jest.fn();
    const { rerender } = card({ kind: 'UNKNOWN', question: '' }, { onAskEvidence: ask });
    expect(screen.getByText(copy.fitUnknown)).toBeInTheDocument();
    expect(screen.getByText(copy.fitAskEvidence)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: copy.fitAskButton }));
    expect(ask).toHaveBeenCalled();
    rerender(<PackageFitCard copy={copy} fit={{ kind: 'UNAVAILABLE' }} locale="en" />);
    expect(screen.getByText(copy.fitUnavailable)).toBeInTheDocument();
    rerender(<PackageFitCard copy={copy} fit={{ kind: 'NOT_ASSESSED' }} locale="en" />);
    expect(screen.getByText(copy.fitNotAssessed)).toBeInTheDocument();
    rerender(<PackageFitCard copy={copy} fit={null} locale="en" />);
    expect(screen.getByText(copy.fitChecking)).toBeInTheDocument();
  });

  it('renders the wallet figures as given and keeps the producer disclaimer', () => {
    card(
      { kind: 'VALIDATED', hired: entry, asQuoted: false },
      { capacity: [{ componentId: 'c', label: 'Posts', remaining: 3, quantity: 10 }], disclaimer: 'Producer words' }
    );
    expect(screen.getByText('Posts: 3 of 10 left')).toBeInTheDocument();
    expect(screen.getByText('Producer words')).toBeInTheDocument();
  });
});
