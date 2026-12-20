// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R006, WC202-R009
// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R008
// Constitutional basis: C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { fireEvent, render, screen } from '@testing-library/react';
import { guideCardFor, guideCardKeys } from '@/lib/guide-cards';
import { getMessages, messages as allMessages } from '@/lib/i18n';
import { GuideStrip } from './GuideStrip';
import { LayoutChoiceProvider } from './LayoutChoice';

let pathname = '/marketplace';
jest.mock('next/navigation', () => ({ usePathname: () => pathname }));

const messages = getMessages('en');

function renderStrip(voice: 'both' | 'agent' | 'guide' = 'both') {
  return render(
    <LayoutChoiceProvider initial={{ voice }}>
      <GuideStrip messages={messages} />
    </LayoutChoiceProvider>
  );
}

describe('the written guide', () => {
  beforeEach(() => {
    pathname = '/marketplace';
    localStorage.clear();
    global.fetch = jest.fn();
  });

  it('shows the card of the screen, in words only, with no request to anything', () => {
    renderStrip();
    expect(screen.getByRole('complementary', { name: messages.guideLabel })).toHaveTextContent(
      messages.guideMarketplace
    );
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('shows nothing on a screen without a card', () => {
    pathname = '/somewhere-else';
    const { container } = renderStrip();
    expect(container).toBeEmptyDOMElement();
  });

  it('is absent when the person chose to hear from the agent only', () => {
    renderStrip('agent');
    expect(screen.queryByRole('complementary')).not.toBeInTheDocument();
  });

  it('is shown with the guide only choice, because the guide is what that person asked for', () => {
    renderStrip('guide');
    expect(screen.getByRole('complementary')).toBeInTheDocument();
  });

  it('can be hidden, stays hidden for that screen, and can be brought back', () => {
    const view = renderStrip();
    fireEvent.click(screen.getByRole('button', { name: messages.guideHide }));
    expect(screen.queryByRole('complementary')).not.toBeInTheDocument();
    expect(localStorage.getItem('waooaw:guide-hidden:guideMarketplace')).toBe('true');
    view.unmount();
    renderStrip();
    fireEvent.click(screen.getByRole('button', { name: messages.guideShow }));
    expect(screen.getByRole('complementary')).toBeInTheDocument();
    expect(localStorage.getItem('waooaw:guide-hidden:guideMarketplace')).toBeNull();
  });
});

describe('guide cards', () => {
  it.each([
    ['/professionals/mine', 'guideAgents'],
    ['/marketplace', 'guideMarketplace'],
    ['/marketplace/anything', 'guideMarketplace'],
    ['/alerts', 'guideAlerts'],
    ['/settings', 'guideSettings'],
    ['/relationships/abc', 'guideConversation'],
    ['/admin/pricing/packages', 'guidePricing'],
    ['/profile', 'guideProfile'],
    ['/billing', 'guideBilling'],
    ['/access', 'guideAccess'],
    ['/admin/providers', 'guideProviders'],
    ['/admin/operations', 'guideOperations'],
    ['/admin/money', 'guideMoney'],
    ['/admin/sales-and-money', 'guideMoney'],
    ['/admin/sales', 'guideMoney'],
    ['/admin/azure-key-vault', 'guideVault'],
    ['/founder', 'guideFounder'],
  ])('chooses %s -> %s', (path, key) => {
    expect(guideCardFor(path)).toBe(key);
  });

  it('has no card for other routes, and no route that only shares a prefix', () => {
    expect(guideCardFor('/')).toBeUndefined();
    expect(guideCardFor('/marketplaces')).toBeUndefined();
  });

  it('has every card in every locale, and no card shows a number', () => {
    for (const [locale, set] of Object.entries(allMessages)) {
      for (const key of guideCardKeys) {
        expect([locale, set[key].length > 10]).toEqual([locale, true]);
        expect(set[key]).not.toMatch(/[0-9]/);
      }
    }
  });
});
