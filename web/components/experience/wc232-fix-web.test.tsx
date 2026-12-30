// covers M07-A06-01, M07-A06-02, M07-A06-03 (bidi isolation of identifiers, prices and timestamps); M02-A05-03 (the unsent draft survives the hire); D04-01, D04-02 (goals and opportunities on the profile surface)
import { render, screen } from '@testing-library/react';
import { acquisitionCopy } from '@/lib/experience/acquisition/copy';
import type { FitView } from '@/lib/experience/acquisition/fit';
import type { ProfileView } from '@/lib/experience/acquisition/profile';
import { creativeCopy } from '@/lib/experience/creative/copy';
import { carryTrialDraft, conversationDraftKey } from '@/lib/experience/induction/draft-carry';
import type { GoalsData } from '@/lib/native-conversation/panels';
import { ProfileAuthority } from './acquisition/ProfileAuthority';
import { PackageFitCard } from './acquisition/PackageFitCard';
import { ExecutionPanel } from './creative/DecisionPanel';

const { copy } = acquisitionCopy('en');

describe('bidi isolation in right-to-left text (M07-A06-01..03)', () => {
  it('isolates a server price and a receipt time and digest', () => {
    const fit: FitView = {
      kind: 'PICK',
      pick: { packageCode: 'p', name: 'Growth', fitText: '', coverageText: '', priceInclGstPaise: 59900 },
      reasons: [],
      fromTrial: false,
      tooSmallText: '',
    };
    const { container, unmount } = render(<PackageFitCard copy={copy} fit={fit} locale="ur" />);
    expect(screen.getByText(/599/).tagName).toBe('BDI');
    expect(container).toHaveTextContent('Current price: ₹599 including GST');
    unmount();
    const claim = {
      kind: 'DONE' as const,
      receipt: {
        eventId: 'e1',
        digest: 'abcdef0123456789',
        evidenceRefs: [],
        providerReference: null,
        occurredAt: '2026-12-02T10:00:00Z',
      },
    };
    render(<ExecutionPanel claim={claim} copy={creativeCopy('ur').copy} />);
    expect(screen.getByText('2026-12-02T10:00:00Z').closest('bdi')).not.toBeNull();
    expect(screen.getByText('abcdef012345').closest('bdi')).not.toBeNull();
  });
});

describe('the unsent draft survives the hire (M02-A05-03)', () => {
  const store = (initial: Record<string, string>) => {
    const data = new Map(Object.entries(initial));
    return {
      data,
      getItem: (key: string) => data.get(key) ?? null,
      setItem: (key: string, value: string) => void data.set(key, value),
      removeItem: (key: string) => void data.delete(key),
    };
  };

  it('moves the trial draft to the hire key once, without overwriting a draft the hire already has', () => {
    const trial = conversationDraftKey('trial-1');
    const hire = conversationDraftKey('hire-1');
    const empty = store({ [trial]: 'Plan the launch' });
    expect(carryTrialDraft('trial-1', 'hire-1', empty)).toBe(true);
    expect(empty.data.get(hire)).toBe('Plan the launch');
    expect(empty.data.has(trial)).toBe(false);
    expect(carryTrialDraft('trial-1', 'hire-1', empty)).toBe(false);

    const own = store({ [trial]: 'Trial words', [hire]: 'Hire words' });
    expect(carryTrialDraft('trial-1', 'hire-1', own)).toBe(false);
    expect(own.data.get(hire)).toBe('Hire words');
    expect(own.data.get(trial)).toBe('Trial words');
    expect(carryTrialDraft(null, 'hire-1', store({}))).toBe(false);
  });
});

describe('goals and opportunities on the profile surface (D04-01, D04-02)', () => {
  const view: ProfileView = {
    state: 'READY',
    completeness: null,
    maturity: { kind: 'UNKNOWN' },
    dimensions: [],
    limits: [],
    question: '',
    intro: '',
  };
  const goals = { goals: [{ goalId: 'g1', text: 'More local calls', by: 'by March' }] } as unknown as GoalsData;

  it('renders the declared goals and says plainly that no opportunities are declared', () => {
    render(<ProfileAuthority copy={copy} goals={goals} onPoint={jest.fn()} pointedId={null} view={view} />);
    expect(screen.getByText('More local calls · by March')).toBeInTheDocument();
    expect(screen.getByText(copy.opportunitiesNone)).toBeInTheDocument();
  });

  it('says no goals are declared when the declaration is absent, and shows nothing extra when not given', () => {
    const { rerender } = render(
      <ProfileAuthority copy={copy} goals={null} onPoint={jest.fn()} pointedId={null} view={view} />
    );
    expect(screen.getByText(copy.goalsNone)).toBeInTheDocument();
    rerender(<ProfileAuthority copy={copy} onPoint={jest.fn()} pointedId={null} view={view} />);
    expect(screen.queryByText(copy.goalsNone)).toBeNull();
  });
});
