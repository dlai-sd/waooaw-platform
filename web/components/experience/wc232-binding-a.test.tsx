// covers S01 BP03-01, BP03-04, BP03-05, BP03-06, BP03-08, BP03-09, M01-05, CSA-A06-04, D01-03; S02 CSA-A08-01;
// S13 J09-02, J09-07, P06-06; S15 M01-05, M02-A08-02, M03-A13-02, M04-A12-02, M04-A12-03, M04-A12-04, M07-A01-01, M07-A03-01,
// M07-A03-02, M07-A03-03, M07-A03-04, M07-A07-01, M07-A07-02, M07-A08-04, M07-A09-03, M07-A11-01, M07-A12-04, M07-A13-01,
// M07-A13-02, M07-A14-01, M07-A14-02, M07-A14-03, M07-A14-04, M07-A15-01, M07-A15-02, M07-A15-03, R09-01, R09-02, R09-03,
// D02-01, D02-02, ADD-33, AR-10-01, AR-10-02, P05-A06-01, P05-A06-02, P05-A06-03, P05-A06-04, P05-A06-05; S16 CSA-A07-03,
// CSA-A07-04, AR-11-02, AR-11-03
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { useState } from 'react';
import { DelegatedAutonomyControl } from '@/components/relationships/DelegatedAutonomyControl';
import { ExperienceControls } from '@/components/shell/ExperienceControls';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';
import { composerCopy, composerCopyFor } from '@/lib/experience/composer/composer-copy';
import { experienceCopy } from '@/lib/experience/copy';
import { creativeCopy, type CreativeCopy } from '@/lib/experience/creative/copy';
import { postFacts } from '@/lib/experience/creative/model';
import { handoffCopy } from '@/lib/experience/channels/copy';
import { decideHandoff, type HandoffDecision } from '@/lib/experience/channels/handoff';
import { type LegacyPath, type ParityRecord, retirementActive } from '@/lib/experience/retirement';
import { RIGHTS, rightsFor } from '@/lib/experience/rights';
import { skinPropertyNames } from '@/lib/skin';
import { supportedLocales } from '@/lib/preferences';
import { readCss } from '../../tests/contracts/css-blocks';
import { Composer } from './composer/Composer';
import { HandoffSurface } from './channels/HandoffSurface';
import { ArtifactView } from './creative/ArtifactView';
import { DecisionPanel } from './creative/DecisionPanel';
import { ExperienceDeclarationRenderer } from './ExperienceDeclarationRenderer';
import { RelationshipShell } from './RelationshipShell';

jest.mock('@/components/constitutional/EmergencyStop', () => ({
  EmergencyStop: ({ contractId }: { contractId: string }) => <button type="button">Stop {contractId}</button>,
}));
const mockSubmit = jest.fn();
jest.mock('@/lib/experience/envelope', () => ({
  ...jest.requireActual('@/lib/experience/envelope'),
  submitContribution: (...args: unknown[]) => mockSubmit(...args),
}));

const { copy } = experienceCopy('en');
const id = '0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11';
const context = { workspaceVersion: 'w1', manifestVersion: 'm1', decisionSpaceVersion: 1 };
const digest = 'a'.repeat(64);
const approval = { kind: 'APPROVAL' as const, evidenceId: 'e', decidedAt: '2026-01-01T00:00:00Z' };
const artifact = (
  decisions: Partial<RealWorkArtifactItem['decisions']> = {},
  content: unknown = {}
): RealWorkArtifactItem => ({
  artifact: {
    artifactId: id,
    artifactType: 'CALENDAR_POST_DRAFT',
    version: 2,
    digest,
    status: 'PROPOSED',
    plainLanguageSummary: 'A post',
    limitations: [],
    content,
  },
  decisions: { approval: null, scopeConfirmation: null, executable: false, blockedReason: null, ...decisions },
});

// A stand-in for another language: every word differs, every structure is the same.
function translate<T>(value: T): T {
  if (typeof value === 'string') return `ur:${value}` as T;
  if (Array.isArray(value)) return value.map(translate) as T;
  if (value && typeof value === 'object')
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, translate(item)])) as T;
  return value;
}

beforeEach(() => {
  localStorage.clear();
  mockSubmit.mockReset();
  global.fetch = jest
    .fn()
    .mockResolvedValue({ ok: true, status: 200, json: async () => ({}) }) as unknown as typeof fetch;
});

function Outcome() {
  const [picked, setPicked] = useState(false);
  return (
    <div data-testid="outcome-scroll">
      <p>Outcome body</p>
      <button aria-pressed={picked} onClick={() => setPicked((current) => !current)} type="button">
        Tile A
      </button>
      <DecisionPanel
        claim={{ kind: 'PLAN_ONLY' }}
        commandContext={context}
        copy={creativeCopy('en').copy}
        facts={postFacts({})}
        item={artifact()}
        onDecided={jest.fn()}
        relationshipId={id}
      />
    </div>
  );
}

function shell(extra: { translated?: boolean; status?: 'ready' | 'stale' } = {}) {
  return (
    <RelationshipShell
      conversation={
        <div data-testid="conversation-scroll">
          <textarea aria-label="Message" />
        </div>
      }
      copy={copy}
      outcome={<Outcome />}
      relationshipId={id}
      status={extra.status ?? 'ready'}
      translated={extra.translated}
    />
  );
}

describe('the shell keeps the customer where they were', () => {
  it('opens, collapses, expands, resizes and revisits the outcome without touching the draft, the scroll position or the outcome (BP03-01, BP03-04, BP03-05, BP03-06, BP03-08, BP03-09)', async () => {
    const { container } = render(shell());
    const draft = screen.getByLabelText('Message') as HTMLTextAreaElement;
    fireEvent.change(draft, { target: { value: 'half written' } });
    const conversationScroll = screen.getByTestId('conversation-scroll');
    conversationScroll.scrollTop = 140;
    const outcomeScroll = screen.getByTestId('outcome-scroll');
    outcomeScroll.scrollTop = 60;
    const body = screen.getByText('Outcome body');
    const shellRoot = container.querySelector('.xp-shell') as HTMLElement;

    const opener = screen.getByRole('button', { name: 'Show outcome' });
    fireEvent.click(opener);
    expect(shellRoot.dataset.sheet).toBe('open');
    expect(opener).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Back to conversation' }));
    expect(shellRoot.dataset.sheet).toBe('closed');

    fireEvent.click(screen.getByRole('button', { name: 'Collapse outcome' }));
    expect(shellRoot.dataset.collapsed).toBe('true');
    expect(document.getElementById('xp-outcome')).toHaveAttribute('hidden');
    fireEvent.change(screen.getByRole('slider', { name: 'Resize conversation' }), { target: { value: '55' } });
    await act(async () => {});
    fireEvent.click(screen.getByRole('button', { name: 'Expand outcome' }));
    expect(document.getElementById('xp-outcome')).not.toHaveAttribute('hidden');

    expect(screen.getByLabelText('Message')).toBe(draft);
    expect(draft.value).toBe('half written');
    expect(screen.getByTestId('conversation-scroll').scrollTop).toBe(140);
    expect(screen.getByTestId('outcome-scroll')).toBe(outcomeScroll);
    expect(outcomeScroll.scrollTop).toBe(60);
    expect(screen.getByText('Outcome body')).toBe(body);
  });

  it('does not take focus from the box when the state or the outcome changes, and keeps a logical focus order (M01-05)', () => {
    const { rerender } = render(shell());
    const draft = screen.getByLabelText('Message');
    draft.focus();
    rerender(shell({ status: 'stale' }));
    expect(screen.getByLabelText('Message')).toHaveFocus();
    const order = [
      screen.getByRole('navigation', { name: 'Skip links' }),
      screen.getByRole('region', { name: 'Conversation' }),
      screen.getByRole('region', { name: 'Outcome' }),
      screen.getByRole('navigation', { name: 'Your rights' }),
    ];
    for (let index = 1; index < order.length; index += 1)
      expect(order[index - 1].compareDocumentPosition(order[index]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('says a failed width save is out of date, recovers on the next save, and loses no work (M07-A15-01, M07-A15-02, M07-A15-03)', async () => {
    global.fetch = jest.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValue({ ok: true });
    render(shell());
    const draft = screen.getByLabelText('Message') as HTMLTextAreaElement;
    fireEvent.change(draft, { target: { value: 'keep me' } });
    const slider = screen.getByRole('slider', { name: 'Resize conversation' });
    fireEvent.change(slider, { target: { value: '50' } });
    expect(await screen.findByRole('alert')).toHaveTextContent(copy.availabilityStale);
    expect(slider).toHaveAttribute('aria-valuetext', '50%');
    expect(draft.value).toBe('keep me');
    fireEvent.change(slider, { target: { value: '55' } });
    await waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
    expect(slider).toHaveAttribute('aria-valuetext', '55%');
    expect(draft.value).toBe('keep me');
  });
});

describe('a theme or language switch changes the look, never the work', () => {
  const messages = { darkTheme: 'Dark theme', lightTheme: 'Light theme', language: 'Language' };
  const rightsNames = () =>
    within(screen.getByRole('navigation', { name: 'Your rights' }))
      .getAllByRole('listitem')
      .map((item) => item.textContent);

  it('keeps the draft, selection, scroll anchor, work id and review actions across a theme switch (M07-A03-01, M07-A03-02, M07-A03-03, M07-A03-04, M04-A12-03, R09-01)', () => {
    document.documentElement.dataset.theme = 'dark';
    render(
      <>
        <ExperienceControls messages={messages} showLanguage={false} />
        {shell()}
      </>
    );
    const draft = screen.getByLabelText('Message') as HTMLTextAreaElement;
    fireEvent.change(draft, { target: { value: 'unsent words' } });
    const tile = screen.getByRole('button', { name: 'Tile A' });
    fireEvent.click(tile);
    const scroller = screen.getByTestId('outcome-scroll');
    scroller.scrollTop = 75;
    const approve = screen.getByRole('button', { name: creativeCopy('en').copy.approveAction });
    const before = rightsNames();

    fireEvent.click(screen.getByRole('button', { name: 'Light theme' }));
    expect(document.documentElement.dataset.theme).toBe('light');
    expect(screen.getByLabelText('Message')).toBe(draft);
    expect(draft.value).toBe('unsent words');
    expect(screen.getByRole('button', { name: 'Tile A' })).toBe(tile);
    expect(tile).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByTestId('outcome-scroll').scrollTop).toBe(75);
    expect(screen.getByRole('button', { name: creativeCopy('en').copy.approveAction })).toBe(approve);
    expect(approve).toBeEnabled();
    expect(
      within(screen.getByRole('navigation', { name: 'Your rights' })).getByRole('link', { name: /Working on its own/ })
    ).toHaveAttribute('href', `/relationships/${id}`);
    expect(rightsNames()).toEqual(before);
  });

  it('changes the language by a reload and leaves the unsent draft and its stored copy as they were (M07-A07-01, AR-10-01)', () => {
    localStorage.setItem(`waooaw:conversation:${id}:draft`, 'a half written message');
    const reload = jest.fn();
    render(
      <>
        <ExperienceControls messages={messages} reload={reload} />
        <Composer contextSource={async () => ({ contextVersion: 'v1' })} relationshipId={id} />
      </>
    );
    const box = screen.getByLabelText(composerCopy.label) as HTMLTextAreaElement;
    expect(box.value).toBe('a half written message');
    fireEvent.change(screen.getByLabelText('Language'), { target: { value: 'ur' } });
    expect(reload).toHaveBeenCalledTimes(1);
    expect(localStorage.getItem(`waooaw:conversation:${id}:draft`)).toBe('a half written message');
    expect(box.value).toBe('a half written message');
  });

  it('shows the approved digest, version and summary from the record whatever the language of the chrome (M07-A07-02, AR-10-02)', () => {
    const item = artifact({ approval });
    const english = creativeCopy('en').copy;
    const other = translate(english) as CreativeCopy;
    const draw = (words: CreativeCopy) =>
      render(<ArtifactView caption="Hello" chain={[item]} copy={words} item={item} />).container;
    const first = draw(english);
    const second = draw(other);
    for (const container of [first, second]) {
      expect(container.querySelector('code')?.textContent).toBe(digest.slice(0, 12));
      expect(container.textContent).toContain('A post');
      expect(container.textContent).toContain('Hello');
    }
    expect(second.textContent).toContain('ur:');
  });
});

describe('every essential action is present in every locale, direction, skin and state', () => {
  it.each(supportedLocales)(
    '%s: the rights are all there and operable, and a fallback is stated, never hidden (R09-02, M07-A08-04)',
    (locale) => {
      const { copy: words, translated } = experienceCopy(locale);
      render(<RelationshipShell copy={words} outcome={<p>Body</p>} relationshipId={id} translated={translated} />);
      const rights = screen.getByRole('navigation', { name: words.rightsRegion });
      expect(within(rights).getAllByRole('listitem')).toHaveLength(RIGHTS.length);
      expect(within(rights).getByRole('button', { name: `Stop ${id}` })).toBeEnabled();
      expect(within(rights).getAllByRole('link').length).toBeGreaterThanOrEqual(4);
      if (locale === 'en') expect(screen.queryByTestId('xp-fallback')).toBeNull();
      else expect(screen.getByTestId('xp-fallback')).toHaveTextContent(words.localeFallbackNotice);
    }
  );

  it.each(['classic', 'pulse', 'sunrise'])('keeps the same essential actions under the %s skin (R09-01)', (skin) => {
    render(
      <div data-skin={skin}>
        <RelationshipShell copy={copy} outcome={<p>Body</p>} relationshipId={id} />
      </div>
    );
    const names = within(screen.getByRole('navigation', { name: 'Your rights' }))
      .getAllByRole('listitem')
      .map((item) => item.textContent);
    expect(names).toHaveLength(6);
    expect(names[0]).toContain(`Stop ${id}`);
  });

  it('keeps the rights and each status word with its decorative cue, in the same order, in a right-to-left page (R09-03, M03-A13-02)', () => {
    const ltr = render(<RelationshipShell copy={copy} outcome={<p>Body</p>} relationshipId={id} />);
    const order = (root: HTMLElement) =>
      Array.from(root.querySelectorAll('[data-right]')).map((item) => (item as HTMLElement).dataset.right);
    const ltrOrder = order(ltr.container);
    ltr.unmount();
    const { container } = render(
      <div dir="rtl" lang="ur">
        <RelationshipShell copy={copy} outcome={<p>Body</p>} relationshipId={id} stopped />
      </div>
    );
    expect(order(container)).toEqual(ltrOrder);
    const chips = container.querySelectorAll('.xp-status');
    expect(chips).toHaveLength(RIGHTS.length);
    for (const chip of Array.from(chips)) {
      const cue = chip.firstElementChild as HTMLElement;
      expect(cue.getAttribute('aria-hidden')).toBe('true');
      expect(cue.textContent?.trim()).not.toBe('');
      expect((chip.textContent ?? '').replace(cue.textContent ?? '', '').trim().length).toBeGreaterThan(2);
      expect(chip.getAttribute('style') ?? '').not.toMatch(/scaleX\(-1\)|direction/);
    }
  });

  it('draws two different professions with the same shell, landmarks and rights (CSA-A08-01)', () => {
    const landmarks = (label: string, title: string) => {
      const { container, unmount } = render(
        <RelationshipShell
          copy={copy}
          outcome={
            <ExperienceDeclarationRenderer
              copy={copy}
              declarations={[
                {
                  outputId: label,
                  componentId: label,
                  componentKind: 'TEXT',
                  kindVersion: 1,
                  title: { text: title },
                  data: { text: label },
                } as never,
              ]}
            />
          }
          relationshipId={id}
        />
      );
      const found = Array.from(container.querySelectorAll('nav,section,[data-right]')).map(
        (node) => `${node.tagName}:${node.getAttribute('aria-label') ?? node.getAttribute('data-right') ?? ''}`
      );
      unmount();
      return found.filter((entry) => !entry.includes(label) && !entry.includes(title));
    };
    expect(landmarks('legal', 'Contract review')).toEqual(landmarks('marketing', 'Campaign calendar'));
    expect(landmarks('legal', 'Contract review').length).toBeGreaterThan(6);
  });
});

describe('the composer keeps the draft and one send', () => {
  const box = () => screen.getByLabelText(composerCopy.label) as HTMLTextAreaElement;
  const source = async () => ({ contextVersion: 'v1' });

  it('keeps the draft and a named, enabled Send through a resize, a viewport change and a reload (P05-A06-01, P05-A06-02, P05-A06-04, AR-10-01)', () => {
    const { unmount, rerender } = render(<Composer contextSource={source} relationshipId={id} />);
    fireEvent.change(box(), { target: { value: 'Plan the launch' } });
    act(() => {
      window.dispatchEvent(new Event('resize'));
      window.visualViewport?.dispatchEvent(new Event('resize'));
    });
    expect(box().value).toBe('Plan the launch');
    expect(screen.getByRole('button', { name: composerCopy.send })).toBeEnabled();
    rerender(<Composer contextSource={source} locale="ur" relationshipId={id} />);
    expect((screen.getByLabelText(composerCopyFor('ur').label) as HTMLTextAreaElement).value).toBe('Plan the launch');
    unmount();
    render(<Composer contextSource={source} relationshipId={id} />);
    expect(box().value).toBe('Plan the launch');
    expect(screen.getByRole('button', { name: composerCopy.send })).toBeEnabled();
  });

  it('keeps focus in the box after Enter sends (P05-A06-03)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    render(<Composer contextSource={source} relationshipId={id} />);
    fireEvent.change(box(), { target: { value: 'Hello' } });
    box().focus();
    fireEvent.keyDown(box(), { key: 'Enter' });
    await waitFor(() => expect(box().value).toBe(''));
    expect(box()).toHaveFocus();
  });

  it('sends once however many times Enter is pressed while the first send is open (P05-A06-05)', async () => {
    let finish: (value: unknown) => void = () => undefined;
    mockSubmit.mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        })
    );
    render(<Composer contextSource={source} relationshipId={id} />);
    fireEvent.change(box(), { target: { value: 'Once only' } });
    fireEvent.keyDown(box(), { key: 'Enter' });
    fireEvent.keyDown(box(), { key: 'Enter' });
    fireEvent.submit(box().closest('form') as HTMLFormElement);
    await waitFor(() => expect(mockSubmit).toHaveBeenCalledTimes(1));
    await act(async () => finish({ kind: 'ACCEPTED', operationId: 'op', replayed: false }));
    expect(mockSubmit).toHaveBeenCalledTimes(1);
  });

  it('shows no conversation counter or invented allowance (CSA-A06-04)', async () => {
    mockSubmit.mockResolvedValue({ kind: 'ACCEPTED', operationId: 'op', replayed: false });
    const { container } = render(<Composer contextSource={source} relationshipId={id} />);
    fireEvent.change(box(), { target: { value: 'Hello' } });
    fireEvent.click(screen.getByRole('button', { name: composerCopy.send }));
    await screen.findByText(composerCopy.received);
    expect(container.textContent).not.toMatch(
      /\b\d+\s*(of|\/)\s*\d+\b|remaining|messages? left|credits?|allowance|quota/i
    );
  });
});

describe('review actions', () => {
  const english = creativeCopy('en').copy;
  const panel = (item: RealWorkArtifactItem, words: CreativeCopy) =>
    render(
      <DecisionPanel
        claim={{ kind: 'PLAN_ONLY' }}
        commandContext={context}
        copy={words}
        facts={postFacts({})}
        item={item}
        onDecided={jest.fn()}
        relationshipId={id}
      />
    );

  it('are named native buttons in a labelled region that take focus, and a fresh-sign-in answer is spoken, not hidden (M04-A12-02, M07-A09-03, J09-07)', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue({ ok: false, status: 403, json: async () => ({}) }) as unknown as typeof fetch;
    panel(artifact(), english);
    const region = screen.getByRole('region', { name: english.decisionTitle });
    const approve = within(region).getByRole('button', { name: english.approveAction });
    expect(approve.tagName).toBe('BUTTON');
    expect(approve).toHaveAttribute('type', 'button');
    approve.focus();
    expect(approve).toHaveFocus();
    fireEvent.click(approve);
    expect(await screen.findByText(english.strongSignIn)).toBeInTheDocument();
    expect(region.querySelector('output[aria-live="polite"]')).toHaveTextContent(english.strongSignIn);
  });

  it('keep their stage and which action is allowed when the words are in another language (M04-A12-04)', () => {
    const items = [
      artifact(),
      artifact({ approval, blockedReason: 'APPROVAL_EXPIRED' }),
      artifact({ approval, scopeConfirmation: approval, executable: true }),
    ];
    const state = (words: CreativeCopy, item: RealWorkArtifactItem) => {
      const { container, unmount } = panel(item, words);
      const result = [
        container.querySelector('[data-stage]')?.getAttribute('data-stage'),
        (screen.getByRole('button', { name: words.approveAction }) as HTMLButtonElement).disabled,
        (screen.getByRole('button', { name: words.scopeAction }) as HTMLButtonElement).disabled,
      ];
      unmount();
      return result;
    };
    const other = translate(english) as CreativeCopy;
    for (const item of items) expect(state(other, item)).toEqual(state(english, item));
  });
});

describe('media and the WhatsApp fallback do not rely on sight, colour or autoplay', () => {
  it('gives a picture a text alternative, and a brief-only or motion item its words (M07-A12-04, M07-A13-02)', async () => {
    const { copy: words } = creativeCopy('en');
    URL.createObjectURL = jest.fn(() => 'blob:local');
    URL.revokeObjectURL = jest.fn();
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => 'image/png' },
      blob: async () => new Blob(['x']),
    }) as unknown as typeof fetch;
    const withPicture = artifact({}, { media: [{ assetRef: 'asset-1', aiGenerated: false }] });
    const picture = render(
      <ArtifactView caption={null} chain={[withPicture]} copy={words} item={withPicture} relationshipId={id} />
    );
    const image = await screen.findByRole('img');
    expect(image.getAttribute('alt')).toContain('asset-1');
    expect((image.getAttribute('alt') ?? '').trim().length).toBeGreaterThan(0);
    expect(image.getAttribute('style') ?? '').not.toMatch(/filter|mix-blend|opacity/);
    picture.unmount();

    const brief = artifact({}, { imageBrief: 'A sunrise over the shop front', format: 'reel' });
    const { container } = render(<ArtifactView caption={null} chain={[brief]} copy={words} item={brief} />);
    expect(screen.getByText('A sunrise over the shop front')).toBeInTheDocument();
    expect(screen.getByText(/No video or audio exists/)).toBeInTheDocument();
    expect(container.querySelector('img, video, audio')).toBeNull();
  });

  it('keeps the subject and says the status in words on a WhatsApp handoff, with no media or autoplay (M07-A14-01, M07-A14-02, M07-A14-03, M07-A14-04)', () => {
    const { copy: words } = handoffCopy('en');
    const target = { relationshipId: id, subjectId: 's1', subjectVersion: '2' };
    const current = (subjectVersion: string) => ({ memberRelationshipIds: [id], subjectVersion });
    const decisions: HandoffDecision[] = [
      decideHandoff(target, current('2'), true),
      decideHandoff(target, current('3'), true),
      decideHandoff(target, null, true),
      decideHandoff(target, current('2'), false),
    ];
    expect(decisions.map((decision) => decision.kind)).toEqual(['OPEN', 'STALE', 'FOREIGN', 'SIGNED_OUT']);
    for (const decision of decisions) {
      const { container, unmount } = render(
        <HandoffSurface copy={words} decision={decision} recoverHref="/portal" showMediaNotice>
          <p>Subject body</p>
        </HandoffSurface>
      );
      const message = container.querySelector('[role="status"], [role="alert"]') as HTMLElement;
      expect(message.textContent?.trim().length).toBeGreaterThan(10);
      const shown = decision.kind === 'OPEN' || decision.kind === 'STALE';
      expect(screen.queryByText('Subject body') !== null).toBe(shown);
      expect(container.querySelector('video, audio, [autoplay]')).toBeNull();
      expect(screen.getByText(words.mediaClientControlled)).toBeInTheDocument();
      unmount();
    }
  });
});

describe('S13 rights that need no model', () => {
  it('lets the owner switch off working on its own with one explicit act (J09-02)', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ state: 'ACTIVE', revision: 1, allowed: ['PAUSE', 'REVOKE'] }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ state: 'REVOKED', revision: 2, allowed: ['GRANT'] }),
      }) as unknown as typeof fetch;
    render(<DelegatedAutonomyControl relationshipId={id} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Switch off working on its own' }));
    expect(await screen.findByText(/switched off/)).toBeVisible();
    expect(JSON.parse(String(jest.mocked(fetch).mock.calls[1][1]?.body))).toEqual({ action: 'REVOKE' });
  });

  it('keeps erasing one lesson apart from a request about all the data (P06-06)', () => {
    const rights = rightsFor(id);
    const lesson = rights.find((right) => right.id === 'LEARNING');
    const data = rights.find((right) => right.id === 'DATA_REQUESTS');
    expect(lesson?.route).toContain('/learning-corrections');
    expect(data?.route).toBe('/api/customer-data-requests');
    expect(lesson?.href).not.toBe(data?.href);
    expect(copy.rightLearning).not.toBe(copy.rightDataRequests);
  });
});

describe('S16 retirement changes the presentation only', () => {
  const records = (status: ParityRecord['status']): Record<LegacyPath, ParityRecord> => ({
    LEGACY_SKILL_SELECTOR: { journeys: ['J02'], status, evidence: 'qualification run' },
    LEGACY_RELATIONSHIP_BODY: { journeys: ['J01'], status, evidence: 'qualification run' },
    LEGACY_MATURITY_SCORE: { journeys: ['J04'], status, evidence: 'qualification run' },
  });
  const on = { LEGACY_SKILL_SELECTOR: 'true', LEGACY_RELATIONSHIP_BODY: 'true', LEGACY_MATURITY_SCORE: 'true' };

  it('keeps every right reachable once a path is retired, and rolls back by the switch with nothing read or written (CSA-A07-03, CSA-A07-04, AR-11-02, AR-11-03)', () => {
    const calls = jest.fn();
    global.fetch = calls as unknown as typeof fetch;
    const setItem = jest.spyOn(Storage.prototype, 'setItem');
    const removeItem = jest.spyOn(Storage.prototype, 'removeItem');
    expect(retirementActive('LEGACY_RELATIONSHIP_BODY', records('PASS'), on)).toBe(true);
    render(<RelationshipShell copy={copy} outcome={<p>Body</p>} relationshipId={id} />);
    const rights = screen.getByRole('navigation', { name: 'Your rights' });
    expect(within(rights).getAllByRole('listitem')).toHaveLength(6);
    expect(within(rights).getByRole('link', { name: /Billing/ })).toHaveAttribute('href', '/billing');
    expect(within(rights).getByRole('link', { name: /Data requests/ })).toHaveAttribute('href', '/settings');
    const retired = (path: LegacyPath) => retirementActive(path, records('PASS'), on);
    expect(retired('LEGACY_RELATIONSHIP_BODY')).toBe(true);
    expect(retirementActive('LEGACY_RELATIONSHIP_BODY', records('PASS'), {})).toBe(false);
    expect(retirementActive('LEGACY_RELATIONSHIP_BODY', records('FAIL'), on)).toBe(false);
    expect(calls).not.toHaveBeenCalled();
    expect(setItem).not.toHaveBeenCalled();
    expect(removeItem).not.toHaveBeenCalled();
    setItem.mockRestore();
    removeItem.mockRestore();
  });
});

describe('the stylesheets and the build keep the existing token, skin and motion system', () => {
  const files = [
    'app/(application)/experience.css',
    'components/experience/acquisition/acquisition.css',
    'components/experience/induction/induction.css',
  ];
  const css = files.map((file) => readCss(file)).join('\n');
  const experience = readCss('app/(application)/experience.css');
  const defined = new Set(
    [readCss('app/globals.css'), readCss('app/skins.css')].flatMap((source) =>
      Array.from(source.matchAll(/(--[a-z0-9-]+)\s*:/g)).map((match) => match[1])
    )
  );

  it('uses only existing semantic tokens and no colour of its own (M07-A01-01, D02-01, D02-02)', () => {
    const used = Array.from(css.matchAll(/var\((--[a-z0-9-]+)/g)).map((match) => match[1]);
    expect(used.length).toBeGreaterThan(20);
    const own = new Set(['--xp-conversation', ...skinPropertyNames.filter((name) => !defined.has(name))]);
    for (const name of used) expect(defined.has(name) || own.has(name)).toBe(true);
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/);
  });

  it('keeps density, dock placement and the corner tokens the customer chose in force (ADD-33, D02-02)', () => {
    expect(experience).toMatch(/\.app-shell\[data-density="compact"\] \.xp-shell/);
    expect(experience).toMatch(/\.app-shell\[data-dock="bottom"\] \.xp-shell/);
    expect(experience).toMatch(/var\(--skin-r-l/);
    expect(readFileSync(join(process.cwd(), 'components/shell/AppShell.tsx'), 'utf8')).toMatch(
      /data-density=[\s\S]*data-dock=/
    );
  });

  it('uses logical properties only, so right-to-left layout is not mirrored out of meaning (R09-03, M03-A13-02)', () => {
    expect(css).not.toMatch(/(^|[;{\s])(left|right)\s*:/m);
    expect(css).not.toMatch(/(margin|padding|border)-(left|right)|text-align\s*:\s*(left|right)|float\s*:/);
    expect(css).toMatch(/inset-inline-start|border-inline-start|padding-inline/);
  });

  it('removes animation and transition when reduced motion is asked for, and moves nothing otherwise unasked (M02-A08-02, M07-A11-01)', () => {
    expect(experience).toMatch(
      /prefers-reduced-motion: reduce\)\s*\{[^}]*\.xp-shell \*\s*\{[^}]*animation:\s*none !important/
    );
    expect(experience).toMatch(/prefers-reduced-motion: reduce\)\s*\{[^}]*transition:\s*none !important/);
    const outsideMotion = experience.replace(/@media \(prefers-reduced-motion: no-preference\)[\s\S]*?\n\}\n/, '');
    expect(outsideMotion.replace(/@media \(prefers-reduced-motion: reduce\)[\s\S]*?\n\}\n/, '')).not.toMatch(
      /transition\s*:(?!\s*none)|animation\s*:(?!\s*none)/
    );
  });

  it('gives the shell buttons and links a 44 by 44 minimum target and a visible focus ring (M07-A16-02, M07-A16-03)', () => {
    expect(experience).toMatch(
      /\.xp-body button,\s*\.xp-notice button,\s*\.xp-rights a\s*\{[^}]*min-block-size:\s*44px[^}]*min-inline-size:\s*44px/
    );
    expect(experience).toMatch(/\.xp-rights a:focus-visible[^{]*\{[^}]*outline:\s*2px solid var\(--color-focus\)/);
  });

  it('declares no filter or blend on media, so creative colours stay as made in every skin (M07-A13-01)', () => {
    expect(css).not.toMatch(/filter\s*:|mix-blend-mode|\bimg\b|\bvideo\b|\bpicture\b/);
  });
});

describe('the product stays a web product', () => {
  it('ships no native app stack (D01-03)', () => {
    const manifest = JSON.parse(readFileSync(join(process.cwd(), 'package.json'), 'utf8')) as {
      dependencies?: Record<string, string>;
      devDependencies?: Record<string, string>;
    };
    const names = Object.keys({ ...manifest.dependencies, ...manifest.devDependencies });
    const native = names.filter((name) =>
      /^(react-native|expo|@capacitor\/|@ionic\/|cordova|electron|@tauri-apps\/|nativescript|@nativescript\/|flutter)/.test(
        name
      )
    );
    expect(native).toEqual([]);
  });
});
