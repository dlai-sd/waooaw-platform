'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09 (M04-A04, M04-A13, P03-A02, ADD-13, ADD-14)
// Constitutional basis: C-023, C-059, C-063

import { useState } from 'react';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';
import type { CreativeCopy } from '@/lib/experience/creative/copy';
import {
  compareVersions,
  isMotionFormat,
  mediaStates,
  postFacts,
  staleApprovalOf,
  type PostFacts,
} from '@/lib/experience/creative/model';

export function MediaPanel({ copy, facts }: { copy: CreativeCopy; facts: PostFacts }) {
  const states = mediaStates(facts);
  return (
    <section aria-label={copy.mediaTitle} className="xp-creative-media">
      <h4>{copy.mediaTitle}</h4>
      <ul className="workbench-plain-list">
        {states.map((state) =>
          state.kind === 'BRIEF_ONLY' ? (
            <li data-media="brief-only" key="brief">
              <strong>{copy.briefOnly}</strong>
              <p>{state.brief ?? copy.noImageBrief}</p>
            </li>
          ) : (
            <li data-media="preview-unavailable" key={state.assetRef}>
              <strong>{copy.previewUnavailable}</strong>
              <p>
                {copy.assetReference}: <code>{state.assetRef}</code> · {state.aiGenerated ? copy.aiMade : copy.notAiMade}
              </p>
            </li>
          )
        )}
      </ul>
      {isMotionFormat(facts.format) ? <p className="workbench-hint">{copy.motionUnavailable}</p> : null}
    </section>
  );
}

function VersionCompare({
  copy,
  chain,
}: {
  copy: CreativeCopy;
  chain: RealWorkArtifactItem[];
}) {
  const [index, setIndex] = useState(1);
  if (chain.length < 2) return null;
  const older = chain[Math.min(index, chain.length - 1)];
  const differences = compareVersions(older, chain[0]);
  return (
    <section aria-label={copy.compareTitle}>
      <h4>{copy.compareTitle}</h4>
      <ul className="workbench-plain-list">
        {chain.map((entry, position) => (
          <li key={entry.artifact.artifactId}>
            <button
              aria-pressed={position === index}
              className="secondary-link"
              disabled={position === 0}
              onClick={() => setIndex(position)}
              type="button"
            >
              {position === 0 ? copy.currentVersion : copy.priorVersion} {entry.artifact.version}
            </button>
          </li>
        ))}
      </ul>
      {staleApprovalOf(older, chain[0]) ? <p role="status">{copy.staleApproval}</p> : null}
      {differences.length === 0 ? (
        <p>{copy.noDifferences}</p>
      ) : (
        <dl>
          {differences.map((difference) => (
            <div key={difference.field}>
              <dt>{difference.field}</dt>
              <dd>
                {copy.before}: {difference.before}
              </dd>
              <dd>
                {copy.after}: {difference.after}
              </dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}

// The artifact as the owner reviews it: version, caption, media truth, limitations and review checks (ADD-14).
export function ArtifactView({
  copy,
  item,
  chain,
  caption,
}: {
  copy: CreativeCopy;
  item: RealWorkArtifactItem;
  chain: RealWorkArtifactItem[];
  caption: string | null;
}) {
  const { artifact } = item;
  const facts = postFacts(artifact.content);
  const limitations = [...new Set([...artifact.limitations, ...facts.limitations])];
  return (
    <article aria-label={copy.artifactTitle} className="workbench-card" data-status={artifact.status}>
      <h3>
        {copy.version} {artifact.version}
        {chain.length > 0 && chain[0].artifact.artifactId !== artifact.artifactId ? ` · ${copy.priorVersion}` : ''}
      </h3>
      <p>{artifact.plainLanguageSummary}</p>
      <p className="workbench-hint">
        {copy.digest}: <code>{artifact.digest.slice(0, 12)}</code>
        {facts.channel ? ` · ${copy.channel}: ${facts.channel}` : ''}
        {facts.format ? ` · ${copy.format}: ${facts.format}` : ''}
      </p>
      <h4>{copy.caption}</h4>
      <p>{caption ?? copy.noCaption}</p>
      {facts.hashtags.length > 0 ? (
        <p>
          {copy.hashtags}: {facts.hashtags.join(' ')}
        </p>
      ) : null}
      <MediaPanel copy={copy} facts={facts} />
      <h4>{copy.limitations}</h4>
      {limitations.length === 0 ? (
        <p>{copy.noLimitations}</p>
      ) : (
        <ul className="workbench-plain-list">
          {limitations.map((limitation) => (
            <li key={limitation}>{limitation}</li>
          ))}
        </ul>
      )}
      <h4>{copy.checks}</h4>
      {facts.reviewChecks.length === 0 ? (
        <p>{copy.noChecks}</p>
      ) : (
        <ul className="workbench-plain-list">
          {facts.reviewChecks.map((check) => (
            <li data-passed={check.passed} key={check.checkId}>
              <span aria-hidden="true">{check.passed ? '✓' : '✕'}</span> {check.checkId}:{' '}
              {check.passed ? copy.checkPassed : copy.checkFailed}
              {check.detail ? ` · ${check.detail}` : ''}
            </li>
          ))}
        </ul>
      )}
      {facts.evidence.length > 0 ? (
        <details>
          <summary>{copy.provenance}</summary>
          <ul className="workbench-plain-list">
            {facts.evidence.map((entry) => (
              <li key={entry.id}>
                {entry.id} · {entry.provenance.toLowerCase().replaceAll('_', ' ')}
                {entry.observedAt ? ` · ${entry.observedAt}` : ''}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      <VersionCompare chain={chain} copy={copy} />
    </article>
  );
}
