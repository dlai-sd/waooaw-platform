'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09, S10 (WC232-R009, WC232-R010)
// Constitutional basis: C-023, C-059, C-063

import { useCallback, useEffect, useState } from 'react';
import { monthRange, operationApi, type ItemView } from '@/lib/agent-operation';
import type { RealWorkSnapshot } from '@/lib/api/real-work-types';
import { creativeCopy, type CreativeCopy } from '@/lib/experience/creative/copy';
import {
  artifactFor,
  directionOf,
  eventsFor,
  executionClaim,
  groupForView,
  isBrief,
  isContent,
  placementOf,
  postFacts,
  versionChain,
  type CalendarMode,
} from '@/lib/experience/creative/model';
import { ArtifactView } from './ArtifactView';
import { DecisionPanel } from './DecisionPanel';
import { FeedbackForm } from './FeedbackForm';

export function CampaignBrief({ copy, brief }: { copy: CreativeCopy; brief: ItemView | null }) {
  if (brief === null)
    return (
      <section aria-label={copy.briefTitle}>
        <h3>{copy.briefTitle}</h3>
        <p>{copy.noBrief}</p>
      </section>
    );
  const direction = directionOf(brief);
  const rows: [string, string | null][] = [
    [copy.theme, direction.theme],
    [copy.palette, direction.palette.length > 0 ? direction.palette.join(', ') : null],
    [copy.narrative, direction.narrative],
    [copy.tone, direction.tone],
    [copy.objective, direction.objective],
  ];
  return (
    <section aria-label={copy.briefTitle}>
      <h3>{copy.briefTitle}</h3>
      <dl>
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value ?? copy.notSet}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function Entry({
  copy,
  item,
  selected,
  onSelect,
}: { copy: CreativeCopy; item: ItemView; selected: boolean; onSelect: (item: ItemView) => void }) {
  const placement = placementOf(item);
  const facts = postFacts(item.payload);
  return (
    <li data-kind={item.kind} data-placement={placement}>
      <button aria-pressed={selected} className="secondary-link" onClick={() => onSelect(item)} type="button">
        {copy.select}: {item.title}
      </button>
      {placement === 'SLOT' ? <span> · {copy.slot}</span> : null}
      {placement === 'TENTATIVE_HINT' ? <span> · {copy.tentative}</span> : null}
      {!isContent(item) ? <span> · {copy.notContent}</span> : null}
      {isContent(item) && facts.planOnly ? <span> · {copy.planOnlyChip}</span> : null}
    </li>
  );
}

// Month, week, platform and storyboard are four projections of the same records, so they cannot disagree.
export function CalendarProjection({
  copy,
  entries,
  mode,
  today,
  selectedId,
  onSelect,
}: {
  copy: CreativeCopy;
  entries: readonly ItemView[];
  mode: CalendarMode;
  today: string;
  selectedId: string | null;
  onSelect: (item: ItemView) => void;
}) {
  const groups = groupForView(entries, mode, today).filter((group) => group.items.length > 0);
  if (groups.length === 0) return <p>{copy.calendarEmpty}</p>;
  return (
    <div>
      {groups.map((group) => (
        <section key={group.key} aria-label={group.key || (mode === 'PLATFORMS' ? copy.noPlatform : copy.undated)}>
          {mode === 'STORYBOARD' ? null : (
            <h4>{group.key || (mode === 'PLATFORMS' ? copy.noPlatform : copy.undated)}</h4>
          )}
          <ol className={mode === 'STORYBOARD' ? 'xp-creative-storyboard' : undefined}>
            {group.items.map((item) => (
              <Entry
                copy={copy}
                item={item}
                key={item.itemId}
                onSelect={onSelect}
                selected={item.itemId === selectedId}
              />
            ))}
          </ol>
        </section>
      ))}
    </div>
  );
}

type Props = { relationshipId: string; locale?: string; today?: string; stopped?: boolean };

// Mount in the RelationshipShell `outcome` slot. It reads the existing calendar and real-work records, shows them
// truthfully, and routes every act through the existing real-work commands and conversation route.
export function CreativeWorkspace({
  relationshipId,
  locale = 'en',
  today = new Date().toISOString().slice(0, 10),
  stopped,
}: Props) {
  const { copy } = creativeCopy(locale);
  const [entries, setEntries] = useState<ItemView[] | null>(null);
  const [snapshot, setSnapshot] = useState<RealWorkSnapshot | null>(null);
  const [failed, setFailed] = useState(false);
  const [mode, setMode] = useState<CalendarMode>('MONTH');
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const load = useCallback(async () => {
    const range = monthRange(Number(today.slice(0, 4)), Number(today.slice(5, 7)));
    const [calendar, realWork] = await Promise.all([
      operationApi.calendar(relationshipId, range.from, range.to),
      fetch(`/api/relationships/${encodeURIComponent(relationshipId)}/real-work`, {
        cache: 'no-store',
        credentials: 'same-origin',
      })
        .then((response) => (response.ok ? (response.json() as Promise<RealWorkSnapshot>) : null))
        .catch(() => null),
    ]);
    setFailed(!calendar.ok && realWork === null);
    setEntries(calendar.ok ? calendar.data.entries : []);
    setSnapshot(realWork);
  }, [relationshipId, today]);

  useEffect(() => {
    void load();
  }, [load]);

  if (failed)
    return (
      <div role="alert">
        <p>{copy.failed}</p>
        <button className="secondary-link" onClick={() => void load()} type="button">
          {copy.retry}
        </button>
      </div>
    );
  if (entries === null) return <p aria-busy="true">{copy.loading}</p>;

  const artifacts = snapshot?.artifacts?.items ?? [];
  const selected = entries.find((entry) => entry.itemId === selectedId) ?? null;
  const linked = selected ? artifactFor(selected, artifacts) : null;
  const facts = postFacts(linked?.artifact.content ?? selected?.payload);
  const commandContext = snapshot?.artifacts?.commandContext ?? null;
  const modes: [CalendarMode, string][] = [
    ['MONTH', copy.viewMonth],
    ['WEEK', copy.viewWeek],
    ['PLATFORMS', copy.viewPlatforms],
    ['STORYBOARD', copy.viewStoryboard],
  ];
  return (
    <section aria-label={copy.title} className="xp-creative">
      <h2>{copy.title}</h2>
      <CampaignBrief brief={entries.find(isBrief) ?? null} copy={copy} />
      <section aria-label={copy.calendarTitle}>
        <h3>{copy.calendarTitle}</h3>
        <fieldset aria-label={copy.calendarTitle}>
          {modes.map(([name, label]) => (
            <button
              aria-pressed={mode === name}
              className="secondary-link"
              key={name}
              onClick={() => setMode(name)}
              type="button"
            >
              {label}
            </button>
          ))}
        </fieldset>
        <CalendarProjection
          copy={copy}
          entries={entries}
          mode={mode}
          onSelect={(item) => setSelectedId(item.itemId)}
          selectedId={selectedId}
          today={today}
        />
      </section>
      {selected === null ? null : linked === null ? (
        <output>{copy.noArtifact}</output>
      ) : (
        <>
          <ArtifactView
            caption={selected.body ?? null}
            chain={versionChain(linked, artifacts)}
            copy={copy}
            item={linked}
            relationshipId={relationshipId}
          />
          <FeedbackForm
            contextVersion={commandContext?.workspaceVersion ?? null}
            copy={copy}
            item={linked}
            relationshipId={relationshipId}
            stopped={stopped}
          />
          <DecisionPanel
            claim={executionClaim(linked, facts, eventsFor(linked, selected, snapshot?.timeline ?? null))}
            commandContext={commandContext}
            copy={copy}
            facts={facts}
            item={linked}
            onDecided={() => void load()}
            relationshipId={relationshipId}
            stopped={stopped}
          />
        </>
      )}
    </section>
  );
}
