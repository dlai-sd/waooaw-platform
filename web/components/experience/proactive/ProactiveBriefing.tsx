// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S11 (M05-A01..A05, ADD-18, ADD-19, ADD-20)
// Constitutional basis: C-001, C-023, C-059

import type { ExperienceCopy } from '@/lib/experience/copy';
import { proactiveCopy, type ProactiveCopy } from '@/lib/experience/proactive/copy';
import {
  isFenced,
  presentProactive,
  type ProactiveContext,
  type ProactiveDelivery,
  type ProactiveItem,
} from '@/lib/experience/proactive/model';
import { StatusChip } from '../StatusChip';

function Item({ copy, item }: { copy: ProactiveCopy; item: ProactiveItem }) {
  return (
    <li data-attention={item.attentionClass} data-fenced={item.fenced} data-lifecycle={item.lifecycle}>
      <h4>{item.title}</h4>
      <p>
        {item.decisionPending ? (
          <>
            <strong>{copy.DECISION}</strong> ·{' '}
          </>
        ) : null}
        {copy.stateLabel}: <span>{copy[item.lifecycle]}</span>
        {item.fenced ? (
          <>
            {' '}
            · <strong>{copy.held}</strong>
          </>
        ) : null}
      </p>
      <p>{item.summary}</p>
      <p>
        {copy.evidence}: {item.evidenceRefs.join(', ')}
      </p>
      {item.notice ? (
        <p data-notice={item.notice.state}>
          {item.notice.state === 'ALERTED' ? (
            <>
              {copy.alerted} ({item.notice.readState === 'UNREAD' ? copy.alertUnread : copy.alertRead})
            </>
          ) : (
            copy.notAlerted
          )}
        </p>
      ) : null}
      {item.subjectRef ? (
        <p>
          {copy.subject}: <code>{item.subjectRef}</code>
        </p>
      ) : null}
    </li>
  );
}

// Mount in the RelationshipShell outcome slot. It renders server-concluded outcomes and no more: no inference, no
// scheduling, no notification of its own. With no delivery path it says so instead of showing an empty success.
export function ProactiveBriefing({
  context,
  delivery,
  experienceCopy,
}: {
  context: ProactiveContext;
  delivery: ProactiveDelivery;
  experienceCopy: ExperienceCopy;
}) {
  const copy = proactiveCopy;
  if (delivery.source === 'UNAVAILABLE')
    return (
      <section aria-labelledby="xp-proactive-title" className="xp-unavailable">
        <h3 id="xp-proactive-title">{copy.region}</h3>
        <StatusChip copy={experienceCopy} state="UNAVAILABLE_NO_ROUTE" />
        <p>
          <strong>{copy.unavailableTitle}</strong>
        </p>
        <p>{delivery.reason === 'ORIGIN_NOT_PROJECTED' ? copy.originNotProjectedBody : copy.unavailableBody}</p>
      </section>
    );
  const { attention, logs } = presentProactive(delivery.outcomes, context);
  return (
    <section aria-labelledby="xp-proactive-title">
      <h3 id="xp-proactive-title">{copy.region}</h3>
      <p>{copy.intro}</p>
      <p>{delivery.alertsChecked ? copy.alertsChecked : copy.noPush}</p>
      {isFenced(context) ? <output>{copy.fenceNotice}</output> : null}
      {attention.length === 0 ? (
        <p>{copy.empty}</p>
      ) : (
        <ul>
          {attention.map((item) => (
            <Item copy={copy} item={item} key={item.dedupeKey} />
          ))}
        </ul>
      )}
      {logs.length > 0 ? (
        <details>
          <summary>{copy.logsTitle}</summary>
          <ul>
            {logs.map((item) => (
              <Item copy={copy} item={item} key={item.dedupeKey} />
            ))}
          </ul>
        </details>
      ) : null}
    </section>
  );
}
