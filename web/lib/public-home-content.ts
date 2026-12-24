// Implements: architecture/reference/ux/public-home-theme-amendment.md (A8, A11); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R002, R007
// Constitutional basis: C-002 (Evidence Integrity), C-042 (Vocabulary Mandate), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { publicOfferConfig } from '@/config/public-offer';
import type { SupportedLocale } from './preferences';

export type SectorKey = 'marketing' | 'farming' | 'learning' | 'markets';

export type HomeTab = Readonly<{
  id: string;
  label: string;
  sector: SectorKey;
  image: Readonly<{
    src448: string;
    src768: string;
    // The same illustration drawn for the light theme.
    light: Readonly<{ src448: string; src768: string }>;
    alt: string;
  }>;
  title: string;
  line: string;
}>;

export type HomeExpert = Readonly<{
  slug: string;
  sector: SectorKey;
  name: string;
  summary: string;
  worksOn: string;
  note: string;
}>;

export type TuningState = Readonly<{ goal: number; skills: readonly number[]; ask: number }>;

export const homeContent = {
  hero: {
    pill: 'A platform of expert AI professionals',
    headlineLead: 'Hire. Tune. Work.',
    headlineAccent: 'Trust.',
    lead: 'WAOOAW is where businesses employ expert AI professionals, in marketing, farming, learning and markets. Chat on WhatsApp. Steer on the web. Every action stays inside written rules.',
    primaryLabel: 'Start a trial',
    secondaryLabel: 'See how it works',
    chips: ['WhatsApp + web', 'Your language', 'Approve first', 'Emergency Stop, always'],
    chipsLabel: 'Key points',
    previewLabel: 'Preview of how WAOOAW works',
    tabsLabel: 'Preview',
  },
  regions: { howItWorks: 'How WAOOAW works', getStarted: 'Get started' },
  tabs: [
    {
      id: 'welcome',
      label: 'Welcome',
      sector: 'marketing',
      image: {
        src448: '/landing/hero-1-448.webp',
        src768: '/landing/hero-1-768.webp',
        light: { src448: '/landing/hero-1-light-448.webp', src768: '/landing/hero-1-light-768.webp' },
        alt: 'Four expert AI professionals for marketing, farming, learning and markets, standing side by side',
      },
      title: 'Welcome to WAOOAW',
      line: 'Meet the experts. Marketing, farming, learning, markets.',
    },
    {
      id: 'hire',
      label: 'Hire',
      sector: 'farming',
      image: {
        src448: '/landing/hero-2-448.webp',
        src768: '/landing/hero-2-768.webp',
        light: { src448: '/landing/hero-2-light-448.webp', src768: '/landing/hero-2-light-768.webp' },
        alt: 'A hand picking one AI professional card from a row, with a tick and a quick-start ticket',
      },
      title: 'Hire on the spot',
      line: 'Pick a professional. Hire now, or start a trial.',
    },
    {
      id: 'onboard',
      label: 'Onboard',
      sector: 'learning',
      image: {
        src448: '/landing/hero-3-448.webp',
        src768: '/landing/hero-3-768.webp',
        light: { src448: '/landing/hero-3-light-448.webp', src768: '/landing/hero-3-light-768.webp' },
        alt: 'A friendly AI assistant taking in business documents, a shop, a logo and brand colours while tuning its own dials',
      },
      title: 'It onboards itself',
      line: 'Share your business details. It tunes itself in minutes.',
    },
    {
      id: 'run',
      label: 'Run',
      sector: 'markets',
      image: {
        src448: '/landing/hero-4-448.webp',
        src768: '/landing/hero-4-768.webp',
        light: { src448: '/landing/hero-4-light-448.webp', src768: '/landing/hero-4-light-768.webp' },
        alt: 'A phone with a chat, a laptop with a calendar dashboard and a tablet, all connected',
      },
      title: 'Run your business',
      line: 'Chat on WhatsApp. Steer on the web. Phone or computer.',
    },
  ] as readonly HomeTab[],
  captions: {
    regionLabel: 'What the professionals do',
    pause: 'Pause scrolling captions',
    resume: 'Resume scrolling captions',
    groups: [
      {
        sector: 'marketing',
        label: 'Marketing',
        items: ['Campaign planning', 'Social content', 'Ad boost', 'Weekly report'],
      },
      {
        sector: 'farming',
        label: 'Farming',
        items: ['Season planning', 'Crop guidance', 'Weather alerts', 'Price timing'],
      },
      {
        sector: 'learning',
        label: 'Learning',
        items: ['Learning plan', 'Lesson adaptation', 'Progress checks', 'Parent updates'],
      },
      {
        sector: 'markets',
        label: 'Markets',
        items: ['Market briefings', 'Signal monitoring', 'Risk checks', 'Portfolio strategy'],
      },
    ] as readonly { sector: SectorKey; label: string; items: readonly string[] }[],
  },
  one: {
    eyebrow: '01 \u00b7 Hire',
    heading: 'One platform.',
    headingAccent: 'Many professions.',
    lead: 'Meet four experts, each with a clear role and honest limits. They all work the same trusted way, and more are on the way.',
    onDuty: 'On duty',
    joiningSoon: 'Joining soon',
    worksOn: 'Works on',
  },
  experts: [
    {
      slug: publicOfferConfig.professionalSlug,
      sector: 'marketing',
      name: 'Digital Marketing',
      summary: 'Plans, posts and improves your campaigns.',
      worksOn: 'Instagram \u00b7 Facebook \u00b7 WhatsApp \u00b7 Google Business',
      note: 'Advertising spend always waits for your yes.',
    },
    {
      slug: 'agricultural-advisory',
      sector: 'farming',
      name: 'Agricultural Advisory',
      summary: 'Season planning and practical guidance for your farm.',
      worksOn: 'WhatsApp voice, in your language',
      note: 'Advice only. You decide.',
    },
    {
      slug: 'private-tutoring',
      sector: 'learning',
      name: 'Private Tutor',
      summary: 'Adapts to the learner and keeps parents in the loop.',
      worksOn: 'Web lessons \u00b7 parent updates on WhatsApp',
      note: 'Guidance, not a guarantee of marks.',
    },
    {
      slug: 'trading-advisory',
      sector: 'markets',
      name: 'Trading Advisory',
      summary: 'Watches the markets and flags risks and opportunities.',
      worksOn: 'The web portal',
      note: 'Research, not a promise of returns.',
    },
  ] as readonly HomeExpert[],
  steer: {
    eyebrow: '02 \u00b7 Tune',
    heading: 'You steer.',
    headingAccent: 'It works.',
    lead: 'Pick a goal, switch skills on or off, and choose when it asks you first. Watch the week change as you do. Trust grows over time, never beyond your limits.',
    panelLabel: 'Illustrative tuning panel',
    professional: 'Digital Marketing',
    autoNote: 'Live demo \u00b7 tap anything to take over',
    reducedNote: 'Tap anything to try it',
    controlNote: 'You\u2019re in control',
    pause: 'Pause the demo',
    resume: 'Play the demo',
    goalLabel: 'Goal',
    goals: ['Reach', 'Enquiries', 'Bookings'],
    skillsLabel: 'Skills',
    skills: ['Campaign planning', 'Social content', 'Ad boost'],
    askLabel: 'Ask me first',
    asks: ['Every action', 'Money & big changes'],
    weekLabel: 'This week \u00b7 illustrative',
    rowPlan: 'Campaign plan to grow',
    rowPosts: 'Posts drafted for your pages',
    rowAds: 'Ad boost proposed for your approval',
    needsYes: 'Needs your yes',
    goesAhead: 'Goes ahead',
    empty: 'Nothing is scheduled. Switch a skill on.',
    presets: [
      { goal: 0, skills: [0, 1], ask: 0 },
      { goal: 1, skills: [0, 1, 2], ask: 0 },
      { goal: 2, skills: [0, 1, 2], ask: 1 },
    ] as readonly TuningState[],
  },
  channels: {
    eyebrow: '03 \u00b7 Work',
    heading: 'WhatsApp for the work.',
    headingAccent: 'The web for the wheel.',
    lead: 'Run the day from the chat you already use. Steer and review on the web.',
    seeRun: 'See the preview above',
    whatsapp: {
      tag: 'WhatsApp \u00b7 the work',
      you: 'Post the offer on Instagram.',
      bot: 'Draft ready. Approve?',
      approve: 'Approve',
      note: 'Brief it by message or voice note. Approve right in the chat.',
    },
    web: {
      tag: 'Web \u00b7 the wheel',
      goalLabel: 'Goal',
      goal: 'More enquiries this month',
      calendarLabel:
        'Week calendar of business goals: Monday theme creation, Tuesday and Wednesday post publishing, Thursday performance review, Friday post publishing, Saturday tuning',
      days: [
        { day: 'Mon', kind: 'theme', label: 'Theme creation' },
        { day: 'Tue', kind: 'post', label: 'Post publishing' },
        { day: 'Wed', kind: 'post', label: 'Post publishing' },
        { day: 'Thu', kind: 'review', label: 'Performance review' },
        { day: 'Fri', kind: 'post', label: 'Post publishing' },
        { day: 'Sat', kind: 'tune', label: 'Tuning' },
        { day: 'Sun', kind: 'rest', label: 'Rest' },
      ] as readonly { day: string; kind: 'theme' | 'post' | 'review' | 'tune' | 'rest'; label: string }[],
      key: ['Theme creation', 'Post publishing', 'Performance review', 'Tuning'],
      note: 'Plan the week, read the record and stay in charge. Billing and Emergency Stop are one click away.',
    },
  },
  rules: {
    eyebrow: '04 \u00b7 Trust',
    heading: 'An expert who never',
    headingAccent: 'goes off-script.',
    lead: 'Every WAOOAW professional works from a written job description it cannot break, and the rules are checked before each action, not after.',
    constitutionLink: 'Read the constitution',
    items: [
      { icon: '\u20b9', title: 'Your money stays yours', text: 'Advertising spend always waits for your approval.' },
      { icon: '\u2713', title: 'Your brand stays safe', text: 'Important actions wait for your yes.' },
      { icon: '\u2261', title: 'Nothing to argue about', text: 'Every action and result is written down.' },
    ] as readonly { icon: string; title: string; text: string }[],
    stop: {
      title: 'One switch stops it all',
      switchLabel: 'Emergency Stop demonstration',
      running: 'Work running. Try it.',
      paused: 'All work paused. Switch back to resume.',
    },
  },
  final: {
    heading: 'Meet your first expert.',
    primaryLabel: 'Start a trial',
    secondaryLabel: 'Meet the professionals',
  },
};

export type HomeContent = typeof homeContent;

// English is complete; every other locale falls back to it until translations are authored.
export function getPublicHomeContent(_locale: SupportedLocale): HomeContent {
  return homeContent;
}

export const publicChromeText = { menu: 'Menu', closeMenu: 'Close menu' } as const;

export type WeekRow = Readonly<{ text: string; status: 'ask' | 'go' | 'empty' }>;

// The week the tuning demonstration shows for a given set of controls.
export function deriveTuningWeek(state: TuningState, content: HomeContent['steer'] = homeContent.steer): WeekRow[] {
  const status = state.ask === 0 ? 'ask' : 'go';
  const rows: WeekRow[] = [];
  if (state.skills.includes(0))
    rows.push({ text: `${content.rowPlan} ${content.goals[state.goal]?.toLowerCase()}`, status });
  if (state.skills.includes(1)) rows.push({ text: content.rowPosts, status });
  if (state.skills.includes(2)) rows.push({ text: content.rowAds, status: 'ask' });
  return rows.length ? rows : [{ text: content.empty, status: 'empty' }];
}
