'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.1 (WC220-R067)
// Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.3 (WC220-R008, WC220-R019)
// Constitutional basis: C-001, C-059, C-101

import { useEffect, useId, useRef, useState } from 'react';
import {
  type PublicNoticePayload,
  buildPublicNotice,
  noticeLanguage,
  normaliseWebsite,
  publicNoticeText,
} from '@/lib/public-notice';
import { forgetOurWebsite, readOurWebsite } from '@/lib/registration-site';

export type NoticeDecision = { kind: 'agreed'; notice: PublicNoticePayload } | { kind: 'not-yet' };

type Props = {
  locale?: string;
  onDecide: (decision: NoticeDecision) => void;
};

// The short confirmation step before the trial starts: what will be read, in the owner's language, before anything is read. Agreeing
// records the notice with the start; "Not yet" starts the trial with no notice, so nothing public is read. The website is optional and
// never blocks either choice.
export function PublicNoticeStep({ locale, onDecide }: Props) {
  const language = noticeLanguage(locale);
  const text = publicNoticeText(language);
  const [website, setWebsite] = useState('');
  const headingId = useId();
  const websiteId = useId();
  const whyId = useId();
  const invalidId = useId();
  const laterId = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  const websiteGiven = website.trim().length > 0;
  const websiteUnusable = websiteGiven && normaliseWebsite(website) === null;

  useEffect(() => {
    heading.current?.focus();
    // The website given at sign-up, if any, is shown ready here to keep, change or clear; nothing is read until we agree.
    setWebsite((current) => current || readOurWebsite());
  }, []);

  const decide = (decision: NoticeDecision) => {
    forgetOurWebsite();
    onDecide(decision);
  };

  return (
    <section aria-labelledby={headingId} className="nt-notice" lang={language}>
      <div className="nt-notice-words" data-notice>
        <h2 id={headingId} ref={heading} tabIndex={-1}>
          {text.title}
        </h2>
        <p>{text.lead}</p>
        <ul>
          {text.items.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        <p>{text.foot}</p>
      </div>
      <div className="nt-notice-site">
        <label htmlFor={websiteId}>
          {text.websiteLabel} <span>{text.optional}</span>
        </label>
        <p className="nt-notice-why" id={whyId}>
          {text.websiteWhy}
        </p>
        <input
          aria-describedby={websiteUnusable ? `${whyId} ${invalidId}` : whyId}
          autoComplete="url"
          id={websiteId}
          inputMode="url"
          maxLength={300}
          onChange={(event) => setWebsite(event.target.value)}
          type="text"
          value={website}
        />
        {websiteUnusable ? (
          // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
          <p className="nt-notice-why" id={invalidId} role="status">
            {text.websiteInvalid}
          </p>
        ) : null}
      </div>
      <p className="nt-notice-why">{text.recordNote}</p>
      <div className="nt-notice-actions">
        <button
          className="primary-command"
          onClick={() => decide({ kind: 'agreed', notice: buildPublicNotice(locale, website) })}
          type="button"
        >
          {text.readAction}
        </button>
        <button
          aria-describedby={laterId}
          className="nt-notice-later"
          onClick={() => decide({ kind: 'not-yet' })}
          type="button"
        >
          {text.notYetAction}
        </button>
      </div>
      <p className="nt-notice-why" id={laterId}>
        {text.notYetNote}
      </p>
    </section>
  );
}
