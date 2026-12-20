// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.5, §6.6 (WC220-R063, WC220-R064)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R003
// Constitutional basis: C-001, C-059, C-101
// Constitutional basis: C-059, C-063, C-101

import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const root = join(__dirname, '..', '..');
const walk = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? walk(join(dir, entry.name)) : [join(dir, entry.name)]
  );
const sources = (dir: string) =>
  walk(join(root, dir)).filter((file) => /\.(tsx?|css)$/.test(file) && !/\.test\./.test(file));

// Every new file of the AI native conversation and its cards. The tokens live in globals.css, the one place a colour is written.
const newFiles = [
  ...sources('components/native-conversation'),
  ...sources('lib/native-conversation'),
  ...sources('lib/puzzle'),
  join(root, 'app/(application)/native-conversation.css'),
  join(root, 'app/(application)/native-card.css'),
  join(root, 'app/(application)/native-trial.css'),
  join(root, 'app/(application)/relationships/[relationshipId]/native/page.tsx'),
  // Waves 4 and 5: the Founder trial board.
  join(root, 'app/(founder)/founder/trials/page.tsx'),
  join(root, 'app/(founder)/founder/trials/founder-trials.css'),
  join(root, 'components/founder/TrialEconomicsBoard.tsx'),
  join(root, 'lib/api/founder-trials.ts'),
  // Wave 8A: the public-observation notice, the registration reasons, the Google invitation and the read status.
  join(root, 'app/native-notice.css'),
  join(root, 'components/acquisition/TrialStart.tsx'),
  join(root, 'lib/public-notice.ts'),
  join(root, 'lib/sha256.ts'),
  join(root, 'lib/registration-why-copy.ts'),
  join(root, 'lib/registration-site.ts'),
  join(root, 'lib/api/acquisition-notice.ts'),
  join(root, 'app/api/provider-connections/google/callback/route.ts'),
];

describe('WC220-R063 no colour literal in the new surface', () => {
  it('scans at least the components, the libraries and the stylesheets, the trial ones included', () => {
    expect(newFiles.length).toBeGreaterThan(15);
    expect(newFiles.some((file) => file.endsWith('native-conversation.css'))).toBe(true);
    for (const name of [
      'native-trial.css',
      'PlanPanel.tsx',
      'PreviewPanel.tsx',
      'TrialEndPanel.tsx',
      'trial-outputs.ts',
      'trial-copy.ts',
      'TrialEconomicsBoard.tsx',
      'founder-trials.css',
    ])
      expect(newFiles.some((file) => file.endsWith(name))).toBe(true);
  });

  it.each(newFiles.map((file) => [file.replace(root, '')]))('%s writes no hex, rgb, hsl or named colour', (name) => {
    const text = readFileSync(join(root, name), 'utf8');
    expect(text).not.toMatch(/#[0-9a-fA-F]{3,8}\b(?![-\w])/);
    expect(text).not.toMatch(/\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(/);
    expect(text).not.toMatch(/:\s*(?:white|black|red|blue|green|orange|yellow|gray|grey)\s*[;}]/);
  });
});

describe('WC220-R064 no price, capacity or enquiry number in a page', () => {
  const cardFiles = [
    ...sources('components/native-conversation'),
    ...sources('lib/native-conversation'),
    join(root, 'app/(application)/marketplace/page.tsx'),
    join(root, 'app/(application)/professionals/mine/page.tsx'),
  ];

  it.each(cardFiles.map((file) => [file.replace(root, '')]))('%s carries no currency amount', (name) => {
    const text = readFileSync(join(root, name), 'utf8');
    expect(text).not.toMatch(/₹\s*\d/);
    expect(text).not.toMatch(/\b(?:Rs\.?|INR)\s*\d/);
    expect(text).not.toMatch(/\b\d{1,3},\d{3}\b/);
    expect(text).not.toMatch(/\b\d+\s*(?:enquir|leads?|bookings?|posts a month|ad boosts)/i);
  });
});

describe('WC220 plan, preview, story and end: motion, targets and the Founder board', () => {
  const trialCss = readFileSync(join(root, 'app/(application)/native-trial.css'), 'utf8');

  it('keeps the trial stylesheet inside the canvas, so the reduced-motion rules of the conversation stylesheet cover it', () => {
    const rules = trialCss.split('\n').filter((line) => /^\s*\./.test(line));
    expect(rules.length).toBeGreaterThan(20);
    for (const rule of rules) expect(rule.trimStart().startsWith('.nt-canvas')).toBe(true);
    expect(trialCss).not.toMatch(/@keyframes|animation\s*:/);
    expect(readFileSync(join(root, 'app/(application)/native-conversation.css'), 'utf8')).toMatch(
      /prefers-reduced-motion: reduce[\s\S]*\.nt-canvas \*/
    );
  });

  it('gives every pressable of the new panels a 44px target and a visible focus ring', () => {
    expect(trialCss).toMatch(/\.nt-plan-pt[^{]*\{[^}]*min-height: 44px/);
    expect(trialCss).toMatch(/\.nt-wk\s*\{[^}]*min-height: 44px/);
    expect(trialCss).toMatch(/\.nt-cap\s*\{[^}]*min-height: 44px/);
    expect(trialCss).toMatch(/\.nt-track\s*\{[^}]*min-height: 52px/);
    expect(trialCss).toMatch(/:focus-visible[^{]*\{[^}]*outline: 3px solid var\(--color-focus\)/);
  });

  it('keeps the Founder board free of agency money, credentials, tokens and customer text', () => {
    for (const file of [
      'components/founder/TrialEconomicsBoard.tsx',
      'lib/api/founder-trials.ts',
      'app/(founder)/founder/trials/page.tsx',
    ]) {
      const text = readFileSync(join(root, file), 'utf8').replace(/\/\/.*$/gm, '');
      expect(text).not.toMatch(
        /agencyMoney|credential|accessToken\b.*render|perCustomerAdSpend|customerText|refreshToken/
      );
    }
  });
});

describe('WC220 D14: goals are judged in words, with no range, likelihood figure or slider', () => {
  const goalFiles = [
    'components/native-conversation/GoalsPanel.tsx',
    'components/native-conversation/PlanPanel.tsx',
    'lib/native-conversation/panels.ts',
  ];

  it.each(goalFiles.map((file) => [file]))(
    '%s reads and draws no range, likelihood object, slider or percentage',
    (file) => {
      const text = readFileSync(join(root, file), 'utf8').replace(/\/\/.*$/gm, '');
      expect(text).not.toMatch(/rangeWords|howLikely|basisWords|type="range"|role="slider"|<input\b|\d\s*%/);
    }
  );

  it('keeps the goal stylesheet free of range and slider rules', () => {
    const css = [
      readFileSync(join(root, 'app/(application)/native-trial.css'), 'utf8'),
      readFileSync(join(root, 'app/(application)/native-conversation.css'), 'utf8'),
    ].join('\n');
    expect(css).not.toMatch(/\.nt-(?:range|slider|likely)\b|input\[type=["']?range/);
  });

  it('gives the pressable parts of a goal a 44px target, a visible focus ring and no motion of their own', () => {
    const css = readFileSync(join(root, 'app/(application)/native-trial.css'), 'utf8');
    expect(css).toMatch(/\.nt-canvas \.nt-gpt\s*\{[^}]*min-height: 44px/);
    expect(css).toMatch(/\.nt-canvas \.nt-gpt:focus-visible\s*\{[^}]*outline: 3px solid var\(--color-focus\)/);
    expect(css).not.toMatch(/\.nt-(?:gpt|gq|fit)[^{]*\{[^}]*(?:transition|animation)/);
  });
});

describe('WC220-R067 the notice, the Google invitation and the read status: tokens, targets, focus, motion and the output-window rule', () => {
  const trialCss = readFileSync(join(root, 'app/(application)/native-trial.css'), 'utf8');
  const noticeCss = readFileSync(join(root, 'app/native-notice.css'), 'utf8');
  const strip = (file: string) => readFileSync(join(root, file), 'utf8').replace(/\/\/.*$/gm, '');

  it('keeps every rule of the invitation inside the canvas, so the reduced-motion rules cover it, and writes no motion of its own', () => {
    const rules = trialCss.split('\n').filter((line) => /^\s*\.nt-canvas \.nt-(?:invite|see|src)/.test(line));
    expect(rules.length).toBeGreaterThan(10);
    for (const rule of rules) expect(rule).not.toMatch(/transition|animation|@keyframes/);
    expect(noticeCss).not.toMatch(/@keyframes|animation\s*:|transition\s*:/);
  });

  it('gives each pressable of the invitation and the notice a 44px target and the shared focus ring', () => {
    expect(trialCss).toMatch(
      /\.nt-canvas \.nt-invite-go,\s*\.nt-canvas \.nt-invite-skip,\s*\.nt-canvas \.nt-invite-link\s*\{[^}]*min-height: 44px/
    );
    expect(trialCss).toMatch(
      /\.nt-canvas \.nt-invite-go:focus-visible[^{]*\{[^}]*outline: 3px solid var\(--color-focus\)/
    );
    expect(noticeCss).toMatch(/\.nt-notice-later\s*\{[^}]*min-height: 44px/);
    expect(noticeCss).toMatch(/\.nt-notice-site input\s*\{[^}]*min-height: 48px/);
    expect(noticeCss).toMatch(/\.nt-notice-later:focus-visible[^{]*\{[^}]*outline: 3px solid var\(--color-focus\)/);
  });

  it('colours the notice with delivered tokens only, so it holds in light and in dark', () => {
    expect(noticeCss).toMatch(/var\(--color-text\)/);
    expect(noticeCss).toMatch(/var\(--color-surface\)/);
    expect(noticeCss.replace(/\/\*[\s\S]*?\*\//g, '')).not.toMatch(/#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/);
  });

  it('keeps the invitation out of the output window and the sources free of any action', () => {
    const workspace = strip('components/native-conversation/NativeWorkspace.tsx');
    expect(workspace.indexOf('<GoogleInvitation')).toBeGreaterThan(-1);
    expect(workspace.indexOf('<GoogleInvitation')).toBeLessThan(workspace.indexOf('role="tablist"'));
    expect(workspace.indexOf('<SourcesStrip')).toBeLessThan(workspace.indexOf('role="tabpanel"'));
    const sources = strip('components/native-conversation/SourcesStrip.tsx');
    expect(sources).not.toMatch(/<button|<a\b|<Link|onClick|<input/);
  });

  it('uses the delivered connect flow and builds no second OAuth flow', () => {
    for (const file of [
      'lib/native-conversation/google-connection.ts',
      'components/native-conversation/GoogleInvitation.tsx',
      'components/native-conversation/useGoogleConnection.ts',
    ]) {
      const text = strip(file);
      expect(text).not.toMatch(/accounts\.google\.com|oauth2|client_id|redirect_uri|window\.open|location\.href\s*=/i);
    }
    expect(strip('lib/native-conversation/google-connection.ts')).toMatch(/connectionCall/);
    expect(strip('lib/native-conversation/google-connection.ts')).toMatch(/navigateTo/);
  });

  it('names no domain in the shared source code: the labels come from the declaration', () => {
    for (const file of ['lib/native-conversation/sources.ts', 'components/native-conversation/SourcesStrip.tsx'])
      expect(strip(file)).not.toMatch(/clinic|patient|dental|doctor|restaurant|salon|lawyer|court/i);
  });

  it('never writes the second person in the notice, the registration reasons or the invitation', () => {
    for (const file of [
      'lib/public-notice.ts',
      'lib/registration-why-copy.ts',
      'lib/native-conversation/connection-copy.ts',
    ]) {
      const text = strip(file).replace(/'[^']*[\u0900-\u097F][^']*'/g, '');
      expect(text).not.toMatch(/\byou(?:r|rs|rself)?\b/i);
    }
  });
});

describe('WC220-R067 connect by asking, the connected piece and our website at sign-up', () => {
  const read = (file: string) => readFileSync(join(root, file), 'utf8');
  const strip = (file: string) => read(file).replace(/\/\/.*$/gm, '');
  const added = [
    'lib/native-conversation/connection-offer.ts',
    'lib/native-conversation/connected-pieces.ts',
    'lib/registration-site.ts',
  ];

  it('opens every new file with its traceability lines and writes no colour', () => {
    for (const file of added) {
      const head = read(file).split('\n').slice(0, 3).join('\n');
      expect(head).toMatch(
        /^\/\/ Implements: architecture\/reference\/components\/ai-native-trial-.*\(WC220-R0\d\d.*\)/
      );
      expect(head).toContain('// Constitutional basis: C-001, C-059, C-101');
      expect(strip(file)).not.toMatch(/#[0-9a-fA-F]{3,8}\b(?![-\w])|\b(?:rgba?|hsla?)\(/);
    }
    expect(newFiles.some((file) => file.endsWith('registration-site.ts'))).toBe(true);
  });

  it('never writes the second person in the new words, and names no domain or piece in the shared code', () => {
    for (const file of added) {
      expect(strip(file).replace(/'[^']*[\u0900-\u097F][^']*'/g, '')).not.toMatch(/\byou(?:r|rs|rself)?\b/i);
      expect(strip(file)).not.toMatch(/clinic|patient|dental|doctor|restaurant|salon|lawyer|court/i);
    }
    expect(strip('lib/native-conversation/connected-pieces.ts')).not.toMatch(
      /pieceId\s*===|piece\.label|categoryId\s*===/
    );
  });

  it('keeps the connected piece line a plain status: tokens only, nothing pressable and no motion of its own', () => {
    const css = read('app/(application)/native-conversation.css');
    const rules = css.split('\n').filter((line) => /\.nt-pfc|\.nt-pc\.conn/.test(line));
    expect(rules.length).toBeGreaterThanOrEqual(3);
    for (const rule of rules) {
      expect(rule).not.toMatch(/transition|animation|cursor:\s*pointer/);
      expect(rule).not.toMatch(/#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/);
    }
    expect(css).toMatch(/\.nt-pfc\s*\{[^}]*color: var\(--color-puzzle-ink\)/);
    expect(strip('components/native-conversation/PuzzleSvg.tsx')).toMatch(
      /<span className="nt-pfc">\{copy\.pieceConnected\}<\/span>/
    );
  });

  it('gives the website field of the sign-up form a 48px target and the shared focus ring, and colours its note with tokens', () => {
    const globals = read('app/globals.css');
    expect(globals).toMatch(/\.identity-form input\s*\{[^}]*min-height: 48px/);
    expect(globals).toMatch(/\.identity-form input:focus-visible\s*\{[^}]*outline: 3px solid var\(--color-focus\)/);
    expect(read('app/native-notice.css')).toMatch(
      /\.identity-form \.nt-field-optional\s*\{[^}]*color: var\(--color-text-muted\)/
    );
  });

  it('keeps the website out of the identity registration: it is only in the browser session', () => {
    expect(strip('app/api/identity/registration/route.ts')).not.toMatch(/website/i);
    expect(strip('components/auth/RegistrationFlow.tsx')).not.toMatch(/\.\.\.draft[\s\S]{0,80}website/);
    expect(strip('lib/registration-site.ts')).not.toMatch(/fetch\(|localStorage|document\.cookie/);
  });

  it('only shows the card on a request and never connects by itself', () => {
    expect(strip('lib/native-conversation/connection-offer.ts')).not.toMatch(
      /startGoogleConnect|navigateTo|authorizationUrl|fetch\(/
    );
    const hook = strip('components/native-conversation/useGoogleConnection.ts');
    const listener = hook.match(/subscribeOwnerMessage\(\(text\) => \{[^}]*\}\)/)?.[0] ?? '';
    expect(listener).toMatch(/requestConnectionOffer\('GOOGLE'\)/);
    expect(listener).not.toMatch(/startGoogleConnect|connect\(/);
    const offerOnce = hook.match(/const offerOnce = useCallback\([\s\S]*?\}, \[\]\);/)?.[0] ?? '';
    expect(offerOnce).toMatch(/requestConnectionOffer\('GOOGLE'\)/);
    expect(offerOnce).not.toMatch(/startGoogleConnect|connect\(/);
  });
});

describe('WC-221 the tile states, the card and the board follow the theme', () => {
  const css = readFileSync(join(root, 'app/(application)/native-conversation.css'), 'utf8');
  const card = readFileSync(join(root, 'app/(application)/native-card.css'), 'utf8');

  it('defines the review tokens for light and for dark, from delivered tokens only', () => {
    expect(css).toMatch(/\.nt-canvas\s*\{[^}]*--color-puzzle-review-fill:[^;]*var\(--color-brand-orange\)/);
    expect(css).toMatch(/:root\[data-theme="dark"\] \.nt-canvas\s*\{[^}]*--color-puzzle-review-fill:/);
    expect(css).toMatch(/\.nt-pc\.seen \.nt-pcp\s*\{[^}]*fill: var\(--color-puzzle-review-fill\)/);
    expect(css).toMatch(/\.nt-pc\.ok \.nt-pcp\s*\{[^}]*--color-puzzle-ok/);
  });

  it('keeps the card on the theme: no navy background in light, the dark mixes only under the dark theme', () => {
    const base = card.slice(card.indexOf('.nt-offer {'), card.indexOf(':root[data-theme="dark"] .nt-offer'));
    expect(base).not.toMatch(/--color-puzzle-(?:deep|card)\)/);
    expect(base).toMatch(/--nt-light: var\(--color-text\)/);
    expect(card).toMatch(/:root\[data-theme="dark"\] \.nt-offer\s*\{[^}]*--nt-bg-1:/);
  });

  it('draws no stopped or pointing bar above the board and no breadcrumb at any time', () => {
    const workspace = readFileSync(join(root, 'components/native-conversation/NativeWorkspace.tsx'), 'utf8');
    expect(workspace).not.toMatch(/className="nt-pnt"/);
    expect(workspace).not.toMatch(/className="nt-crumbs"/);
    expect(workspace).toMatch(/boardFirst \|\| !trialLine \? null : \(\s*<div className="nt-top">/);
    expect(css).not.toMatch(/\.nt-pnt/);
  });

  it('respects reduced motion for the tile celebration and the brain', () => {
    expect(css).toMatch(/prefers-reduced-motion: reduce[\s\S]*\.nt-canvas \*/);
    const board = readFileSync(join(root, 'components/native-conversation/PuzzleBoard.tsx'), 'utf8');
    expect(board).toMatch(/if \(!motionAllowed\(\)\)/);
  });
});
