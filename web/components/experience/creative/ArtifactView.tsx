'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09 (M04-A04, M04-A13, P03-A02, ADD-13, ADD-14)
// Constitutional basis: C-023, C-059, C-063

import { useEffect, useState } from 'react';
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

// A picture renders only from the authorised owner read (membership, tenant, artifact-bound digest checked server side);
// until that read succeeds, or when it is refused, the truthful "preview unavailable" stays. The object URL is local to this tab.
function OwnerPicture({
  copy,
  src,
  assetRef,
  aiGenerated,
}: {
  copy: CreativeCopy;
  src: string | null;
  assetRef: string;
  aiGenerated: boolean;
}) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  // A refused or failed read stays "unavailable" and offers a retry, which re-runs the same authorised read.
  useEffect(() => {
    if (!src) return;
    let live = true;
    let made: string | null = null;
    setFailed(false);
    void (async () => {
      try {
        const response = await fetch(src, { cache: 'no-store' });
        if (!response.ok || !(response.headers.get('content-type') ?? '').startsWith('image/')) {
          if (live) setFailed(true);
          return;
        }
        made = URL.createObjectURL(await response.blob());
        if (live) setUrl(made);
        else URL.revokeObjectURL(made);
      } catch {
        if (live) setFailed(true);
      }
    })();
    return () => {
      live = false;
      if (made) URL.revokeObjectURL(made);
    };
  }, [src, attempt]);
  return url ? (
    <li data-media="owner-preview" key={assetRef}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img alt={`${copy.assetReference}: ${assetRef}`} src={url} style={{ maxInlineSize: '100%' }} />
      <p>{aiGenerated ? copy.aiMade : copy.notAiMade}</p>
    </li>
  ) : (
    <li data-media="preview-unavailable" key={assetRef}>
      <strong>{copy.previewUnavailable}</strong>
      <p>
        {copy.assetReference}: <code>{assetRef}</code> · {aiGenerated ? copy.aiMade : copy.notAiMade}
      </p>
      {failed ? (
        <button onClick={() => setAttempt((count) => count + 1)} type="button">
          {copy.retry}
        </button>
      ) : null}
    </li>
  );
}

const mediaRoute = (relationshipId: string | undefined, artifactId: string | undefined, assetRef: string) =>
  relationshipId && artifactId
    ? `/api/relationships/${encodeURIComponent(relationshipId)}/real-work/artifacts/${encodeURIComponent(artifactId)}/media/${encodeURIComponent(assetRef)}`
    : null;

export function MediaPanel({
  copy,
  facts,
  relationshipId,
  artifactId,
}: {
  copy: CreativeCopy;
  facts: PostFacts;
  relationshipId?: string;
  artifactId?: string;
}) {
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
            <OwnerPicture
              aiGenerated={state.aiGenerated}
              assetRef={state.assetRef}
              copy={copy}
              key={state.assetRef}
              src={mediaRoute(relationshipId, artifactId, state.assetRef)}
            />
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
      {staleApprovalOf(older, chain[0]) ? <output>{copy.staleApproval}</output> : null}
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
  relationshipId,
}: {
  copy: CreativeCopy;
  item: RealWorkArtifactItem;
  chain: RealWorkArtifactItem[];
  caption: string | null;
  relationshipId?: string;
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
      <MediaPanel artifactId={artifact.artifactId} copy={copy} facts={facts} relationshipId={relationshipId} />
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
              <span aria-hidden="true">{check.passed ? '✓' : '✕'}</span> <bdi>{check.checkId}</bdi>:{' '}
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
                <bdi>{entry.id}</bdi> · {entry.provenance.toLowerCase().replaceAll('_', ' ')}
                {entry.observedAt ? (
                  <>
                    {' · '}
                    <bdi>{entry.observedAt}</bdi>
                  </>
                ) : null}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      <VersionCompare chain={chain} copy={copy} />
    </article>
  );
}
