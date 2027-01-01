'use client';

// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.2, §6.3, §6.4, §6.5, §6.8 (WC220-R031, WC220-R032, WC220-R033, WC220-R035)
// Constitutional basis: C-001, C-048, C-049, C-059, C-101

import { Heart, Handshake, ScrollText } from 'lucide-react';
import Link from 'next/link';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import {
  type HireDefaults,
  type NativeTrialFacts,
  currentHireStep,
  formatDay,
  hireHref,
} from '@/lib/native-conversation/trial';

type Props = {
  copy: NativeCopy;
  locale: string;
  facts: NativeTrialFacts;
  hired: boolean;
  // A hire has started and the plan waits for the confirmation turn (R034).
  approvePending: boolean;
  hireDefaults?: HireDefaults;
};

// What we did together, and the one clear path to hire. No countdown, no scarcity or loss wording, no pre-ticked choice and no
// hidden limit: the story shows only what has a source and states what I would and would not do, and the offer is the billing
// owner's own statement of its rule (R032, R033). Every date and every day count is billing's, never computed here (R031).
export function TrialEndPanel({ copy, locale, facts, hired, approvePending, hireDefaults }: Props) {
  if (hired) {
    const start = facts.hireStart;
    const offer = start?.offer;
    if (!approvePending && !(start?.available && start.hireStartedOn)) return null;
    return (
      <section aria-label={copy.hireStartedLabel} className="nt-end">
        {start?.available && start.hireStartedOn ? (
          <div className="nt-card-panel nt-hire">
            {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
            <i aria-hidden="true" className="nt-ci">
              <Handshake size={22} />
            </i>
            <div>
              <p>{fillCopy(copy.hireStartedOn, { date: formatDay(start.hireStartedOn, locale) })}</p>
              {start.source === 'SERVER_FALLBACK' ? <p className="nt-hint">{copy.hireStartFallback}</p> : null}
              {offer?.appliesIf ? (
                <p className="nt-offer-rule">
                  <b>{copy.hireOfferTitle}:</b> {offer.appliesIf}
                  {offer.applies === null ? '' : ` ${offer.applies ? copy.offerApplies : copy.offerNotApply}`}
                </p>
              ) : null}
            </div>
          </div>
        ) : null}
        {approvePending ? (
          // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
          <p className="nt-card-panel nt-ready ok nt-banner" role="status">
            {copy.hiredApproveBanner}
          </p>
        ) : null}
      </section>
    );
  }

  const status = facts.status;
  const story = facts.story?.available ? facts.story.story : null;
  const ended = status?.status === 'EXPIRED';
  const step = currentHireStep(facts);
  const href = hireHref(step, hireDefaults);
  // WC235-R008: a live trial can be hired before it has a story, and the link carries the trial's own id so the picture is carried over once. When the
  // server cannot offer the hire it says why in plain words, and the owner reads that and not silence.
  if ((!ended && !story && !step) || step?.reason === 'ALREADY_HIRED') return null;

  const retention = status?.retention ?? null;
  const retained = retention?.retainUntil ? formatDay(retention.retainUntil, locale) : '';
  return (
    <section aria-labelledby="nt-end-h" className="nt-end">
      {ended ? (
        <div className="nt-card-panel nt-ended">
          {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
          <i aria-hidden="true" className="nt-ci">
            <Heart size={22} />
          </i>
          <div>
            <h2 id="nt-end-h">{copy.endedTitle}</h2>
            <p>{copy.endedBody}</p>
            <p className="nt-hint">{retained ? fillCopy(copy.endedKeep, { date: retained }) : copy.endedKeepNoDate}</p>
            {retention?.canReturn ? <p className="nt-hint">{copy.endedBack}</p> : null}
          </div>
        </div>
      ) : null}

      {story ? (
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        <div aria-labelledby="nt-story-h" className="nt-card-panel nt-story" role="group">
          <header>
            {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
            <i aria-hidden="true" className="nt-ci">
              <ScrollText size={22} />
            </i>
            <div>
              <h2 id="nt-story-h">{story.title || copy.storyTitle}</h2>
              <p className="nt-hint">{story.waiting ? copy.storyWaiting : copy.storyLead}</p>
            </div>
          </header>
          {story.lines.length ? (
            <ul className="nt-story-lines">
              {story.lines.map((line) => (
                <li key={`${line.evidenceRef}-${line.text}`}>{line.text}</li>
              ))}
            </ul>
          ) : null}
          {story.next.length ? (
            <>
              <h3 className="nt-plan-h3">{copy.storyNext}</h3>
              <ul className="nt-story-lines">
                {story.next.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </>
          ) : null}
          {story.limits.length ? (
            <>
              <h3 className="nt-plan-h3">{copy.storyLimits}</h3>
              <ul className="nt-story-lines">
                {story.limits.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </>
          ) : null}
          {story.sources.length ? (
            <p className="nt-hint nt-story-src">
              {copy.storySources}:{' '}
              {story.sources
                .map((source) =>
                  fillCopy(copy.storySource, { label: source.label, date: formatDay(source.asOf, locale) })
                )
                .join(' · ')}
            </p>
          ) : null}
        </div>
      ) : null}

      {step ? (
        <div className="nt-card-panel nt-hire">
          {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
          <i aria-hidden="true" className="nt-ci">
            <Handshake size={22} />
          </i>
          <div>
            <h2 id={ended ? undefined : 'nt-end-h'}>{copy.hireTitle}</h2>
            {href ? (
              <>
                <p>{copy.hireLead}</p>
                {retention?.offerApplies && retention.plainMessage ? (
                  <p className="nt-offer-rule">
                    <b>{copy.hireOfferTitle}:</b> {retention.plainMessage}
                  </p>
                ) : null}
                <Link className="nt-hire-link" href={href}>
                  {copy.hireStep}
                </Link>
                {ended ? null : <p className="nt-hint">{copy.hireTakeTime}</p>}
              </>
            ) : (
              <p className="nt-hint">{step.plainMessage || copy.hireNotOpen}</p>
            )}
          </div>
        </div>
      ) : null}
    </section>
  );
}
