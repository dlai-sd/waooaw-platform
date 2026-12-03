// Implements: work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002, R004, R005, R007, R009
// Constitutional basis: C-002 (Evidence Integrity), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { PublicHeader } from '@/components/shell/PublicHeader';
import { siteConfig } from '@/config/site';
import { messages } from '@/lib/i18n';
import { getPublicHomeContent, homeContent } from '@/lib/public-home-content';
import { CapabilityCaptions } from './CapabilityCaptions';
import { heroTabEvent, HeroTabs } from './HeroTabs';
import { PublicHome } from './PublicHome';
import { StopDemo } from './StopDemo';
import { TuningDemo } from './TuningDemo';

type ObserverCallback = (entries: IntersectionObserverEntry[], observer: IntersectionObserver) => void;

function stubObserver(visible: boolean) {
  (global as unknown as { IntersectionObserver: unknown }).IntersectionObserver = class {
    private readonly callback: ObserverCallback;
    constructor(callback: ObserverCallback) {
      this.callback = callback;
    }
    observe(target: Element) {
      if (visible) this.callback([{ isIntersecting: true, target } as IntersectionObserverEntry], this as never);
    }
    unobserve() {}
    disconnect() {}
  };
}

function stubMotion(reduced: boolean) {
  window.matchMedia = ((query: string) => ({
    matches: reduced && query.includes('reduce'),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
    addListener: () => {},
    removeListener: () => {},
    dispatchEvent: () => false,
  })) as unknown as typeof window.matchMedia;
}

describe('public home composition', () => {
  beforeEach(() => {
    stubObserver(true);
    stubMotion(false);
    window.scrollTo = jest.fn();
    Element.prototype.scrollIntoView = jest.fn();
  });

  it('renders the approved headline, four feature sections and the final action from the catalogue', () => {
    render(<PublicHome locale="en" />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Hire. Tune. Work. Trust.');
    const headings = screen.getAllByRole('heading', { level: 2 }).map((heading) => heading.textContent);
    expect(headings).toEqual([
      'One platform. Many professions.',
      'You steer. It works.',
      'WhatsApp for the work. The web for the wheel.',
      'An expert who never goes off-script.',
      'Meet your first expert.',
    ]);
    expect(screen.getByRole('link', { name: /Read the constitution/ })).toHaveAttribute('href', '/constitution');
    expect(screen.getByRole('link', { name: 'Meet the professionals' })).toHaveAttribute('href', '/professionals');
  });

  it('shows only the available professional as hireable, with the price teaser from typed configuration', () => {
    const { container } = render(<PublicHome locale="en" />);
    const experts = [...container.querySelectorAll('.pm-expert')];
    expect(experts).toHaveLength(4);
    const available = experts.filter((card) => card.getAttribute('data-available') === 'true');
    expect(available).toHaveLength(1);
    expect(available[0]).toHaveTextContent('Digital Marketing');
    expect(available[0]).toHaveTextContent('On duty');
    expect(available[0]).toHaveTextContent('From ₹2,000');
    expect(available[0]).toHaveTextContent('GST included');
    for (const card of experts.filter((item) => item !== available[0])) {
      expect(card).toHaveTextContent('Joining soon');
      expect(card.querySelector('a')).toBeNull();
      expect(card.textContent).not.toMatch(/₹/);
    }
    expect(screen.getAllByRole('link', { name: 'Start a trial' })).toHaveLength(3);
    for (const link of screen.getAllByRole('link', { name: 'Start a trial' }))
      expect(link).toHaveAttribute('href', '/register');
  });

  it('carries no funder wording, Platform DNA band, trial terms, outcome figures or testimonials', () => {
    const { container } = render(<PublicHome locale="en" />);
    const text = container.textContent ?? '';
    expect(text).not.toMatch(/Platform DNA|Yashus|investor|funder/i);
    expect(text).not.toMatch(/\b\d+\s?%|\b\d+\s?(minutes?|mins?|days?|hours?)\b|testimonial|\brated\b|★/i);
    expect(text).not.toMatch(/free trial|trial terms|no card/i);
    expect(JSON.stringify(homeContent)).not.toMatch(/\b\d+\s?(minutes?|mins?|days?)\b/i);
  });

  it('keeps every locale on the complete English catalogue until translations exist', () => {
    expect(getPublicHomeContent('ur')).toBe(homeContent);
    expect(getPublicHomeContent('hi').hero.headlineLead).toBe('Hire. Tune. Work.');
  });
});

describe('hero tabs', () => {
  it('follows the tabs pattern, loads only the first image eagerly and answers the keyboard', () => {
    render(<HeroTabs label="Preview" tabs={homeContent.tabs} />);
    const tabs = screen.getAllByRole('tab');
    expect(tabs.map((tab) => tab.textContent)).toEqual(['Welcome', 'Hire', 'Onboard', 'Run']);
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    expect(tabs[1]).toHaveAttribute('tabindex', '-1');
    const images = document.querySelectorAll('img.pm-img-dark');
    expect(images).toHaveLength(4);
    expect(document.querySelectorAll('img.pm-img-light')).toHaveLength(4);
    for (const light of document.querySelectorAll('img.pm-img-light')) expect(light).toHaveAttribute('loading', 'lazy');
    expect(images[0]).toHaveAttribute('loading', 'eager');
    expect(images[0]).toHaveAttribute('fetchpriority', 'high');
    expect(images[1]).toHaveAttribute('fetchpriority', 'low');
    expect(images[1]).toHaveAttribute('loading', 'lazy');
    expect(images[0]).toHaveAttribute('srcset', expect.stringContaining('448w'));
    expect(images[0]).toHaveAttribute('width', '768');
    expect(screen.getAllByRole('tabpanel', { hidden: false })).toHaveLength(1);

    fireEvent.keyDown(tabs[0], { key: 'ArrowRight' });
    expect(tabs[1]).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(tabs[1], { key: 'ArrowLeft' });
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(tabs[0], { key: 'ArrowLeft' });
    expect(tabs[3]).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(tabs[3], { key: 'Home' });
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(tabs[0], { key: 'End' });
    expect(tabs[3]).toHaveAttribute('aria-selected', 'true');
    fireEvent.keyDown(tabs[3], { key: 'a' });
    expect(tabs[3]).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Run your business');
  });

  it('shows the tab named by the page event and ignores unknown names', () => {
    render(<HeroTabs label="Preview" tabs={homeContent.tabs} />);
    act(() => {
      window.dispatchEvent(new CustomEvent(heroTabEvent, { detail: 'nothing' }));
    });
    expect(screen.getByRole('tab', { name: 'Welcome' })).toHaveAttribute('aria-selected', 'true');
    act(() => {
      window.dispatchEvent(new CustomEvent(heroTabEvent, { detail: 'run' }));
    });
    expect(screen.getByRole('tab', { name: 'Run' })).toHaveAttribute('aria-selected', 'true');
  });

  it('selects a tab by click and renders no title bar or caption label', () => {
    render(<HeroTabs label="Preview" tabs={homeContent.tabs} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Onboard' }));
    expect(screen.getByRole('tabpanel')).toHaveTextContent('It onboards itself');
    expect(document.body.textContent).not.toMatch(/Illustrative preview/);
  });
});

describe('capability captions', () => {
  it('lists every capability in text, hides the moving copy from assistive technology and pauses on request', () => {
    const { container } = render(<CapabilityCaptions captions={homeContent.captions} />);
    const list = container.querySelector('ul.pm-visually-hidden');
    expect(list).toHaveTextContent('Marketing: Campaign planning, Social content, Ad boost, Weekly report');
    expect(list).toHaveTextContent('Markets: Market briefings, Signal monitoring, Risk checks, Portfolio strategy');
    expect(container.querySelector('.pm-captions-window')).toHaveAttribute('aria-hidden', 'true');
    expect(container.querySelectorAll('.pm-caption-group')).toHaveLength(8);
    const pause = screen.getByRole('button', { name: 'Pause scrolling captions' });
    expect(pause).toHaveAttribute('aria-pressed', 'false');
    fireEvent.click(pause);
    expect(screen.getByRole('button', { name: 'Resume scrolling captions' })).toHaveAttribute('aria-pressed', 'true');
    expect(container.querySelector('.pm-captions')).toHaveAttribute('data-paused', 'true');
  });
});

describe('tuning demonstration', () => {
  beforeEach(() => {
    jest.useFakeTimers();
    stubObserver(true);
    stubMotion(false);
  });
  afterEach(() => jest.useRealTimers());

  it('plays by itself when visible, holds while the pointer is over it, and pauses on request', () => {
    const { container } = render(<TuningDemo content={homeContent.steer} />);
    const panel = container.querySelector('section') as HTMLElement;
    expect(screen.getByText('Live demo · tap anything to take over')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Reach' })).toHaveAttribute('aria-pressed', 'true');
    act(() => jest.advanceTimersByTime(3200));
    expect(screen.getByRole('button', { name: 'Enquiries' })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.pointerEnter(panel);
    act(() => jest.advanceTimersByTime(3200));
    expect(screen.getByRole('button', { name: 'Enquiries' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.pointerLeave(panel);
    act(() => jest.advanceTimersByTime(3200));
    expect(screen.getByRole('button', { name: 'Bookings' })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.click(screen.getByRole('button', { name: 'Pause the demo' }));
    act(() => jest.advanceTimersByTime(9600));
    expect(screen.getByRole('button', { name: 'Bookings' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Play the demo' }));
    act(() => jest.advanceTimersByTime(3200));
    expect(screen.getByRole('button', { name: 'Reach' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.focus(panel);
    fireEvent.blur(panel);
  });

  it('stops for good on the first interaction and rebuilds the week from the controls', () => {
    render(<TuningDemo content={homeContent.steer} />);
    fireEvent.click(screen.getByRole('button', { name: 'Bookings' }));
    expect(screen.getByText('You’re in control')).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Pause the demo' })).not.toBeInTheDocument();
    act(() => jest.advanceTimersByTime(10000));
    expect(screen.getByRole('button', { name: 'Bookings' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('Campaign plan to grow bookings')).toBeVisible();

    fireEvent.click(screen.getByRole('checkbox', { name: 'Ad boost' }));
    expect(screen.getByText('Ad boost proposed for your approval')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Money & big changes' }));
    expect(screen.getAllByText('Goes ahead')).toHaveLength(2);
    expect(screen.getAllByText('Needs your yes')).toHaveLength(1);

    for (const name of ['Campaign planning', 'Social content', 'Ad boost'])
      fireEvent.click(screen.getByRole('checkbox', { name }));
    expect(screen.getByText('Nothing is scheduled. Switch a skill on.')).toBeVisible();
    fireEvent.click(screen.getByRole('checkbox', { name: 'Campaign planning' }));
    expect(screen.getByText('Campaign plan to grow bookings')).toBeVisible();
  });

  it('never moves for visitors who ask for reduced motion', () => {
    stubMotion(true);
    render(<TuningDemo content={homeContent.steer} />);
    expect(screen.getByText('Tap anything to try it')).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Pause the demo' })).not.toBeInTheDocument();
    act(() => jest.advanceTimersByTime(10000));
    expect(screen.getByRole('button', { name: 'Reach' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.pointerDown(screen.getByRole('button', { name: 'Reach' }));
    expect(screen.getByText('Tap anything to try it')).toBeVisible();
  });

  it('waits until visible before it starts', () => {
    stubObserver(false);
    render(<TuningDemo content={homeContent.steer} />);
    act(() => jest.advanceTimersByTime(10000));
    expect(screen.getByRole('button', { name: 'Reach' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.queryByRole('button', { name: 'Pause the demo' })).not.toBeInTheDocument();
  });
});

describe('Emergency Stop demonstration', () => {
  it('flips a switch and says what it would do, without stopping anything', () => {
    render(
      <ul>
        <StopDemo stop={homeContent.rules.stop} />
      </ul>
    );
    const control = screen.getByRole('switch', { name: 'Emergency Stop demonstration' });
    expect(control).toHaveAttribute('aria-checked', 'false');
    expect(screen.getByText('Work running. Try it.')).toBeVisible();
    fireEvent.click(control);
    expect(control).toHaveAttribute('aria-checked', 'true');
    expect(screen.getByText('All work paused. Switch back to resume.')).toBeVisible();
    fireEvent.click(control);
    expect(control).toHaveAttribute('aria-checked', 'false');
  });
});

describe('public header', () => {
  it('keeps Log in and Register outside the menu and toggles the menu for the navigation and controls', () => {
    document.documentElement.lang = 'en';
    document.documentElement.dataset.theme = 'dark';
    render(<PublicHeader links={siteConfig.publicNavigation} messages={messages.en} />);
    expect(screen.getByRole('link', { name: messages.en.login })).toHaveAttribute('href', '/login');
    expect(screen.getByRole('link', { name: messages.en.register })).toHaveAttribute('href', '/register');
    const navigation = screen.getByRole('navigation', { name: messages.en.publicNavigation });
    expect(
      within(navigation)
        .getAllByRole('link')
        .map((link) => link.textContent)
    ).toEqual(['Home', 'Professionals', 'Blog', 'About']);
    const toggle = screen.getByRole('button', { name: 'Menu' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(toggle);
    expect(screen.getByRole('button', { name: 'Close menu' })).toHaveAttribute('aria-expanded', 'true');
    expect(document.getElementById('pm-menu')).toHaveAttribute('data-open', 'true');
    fireEvent.click(within(navigation).getByRole('link', { name: 'About' }));
    expect(document.getElementById('pm-menu')).toHaveAttribute('data-open', 'false');
  });
});
