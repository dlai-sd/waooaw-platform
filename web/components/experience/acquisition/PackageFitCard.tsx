'use client';

// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S08 (D05-01..03, M03-A05..A08, P02-A05, ADD-06, ADD-07, ADD-08); §5A decision 6
// Constitutional basis: C-001, C-059, C-063, C-101

import { fillCopy } from '@/lib/native-conversation/copy';
import { formatPrice } from '@/lib/native-conversation/packages';
import type { AcquisitionCopy } from '@/lib/experience/acquisition/copy';
import type { CapacityLine, FitEntry, FitView } from '@/lib/experience/acquisition/fit';
import './acquisition.css';

function Entry({ copy, entry, locale }: { copy: AcquisitionCopy; entry: FitEntry; locale: string }) {
  return (
    <div className="xa-entry">
      {entry.fitText ? <p>{entry.fitText}</p> : null}
      {entry.coverageText ? (
        <p>
          {copy.fitCoverage}: {entry.coverageText}
        </p>
      ) : null}
      {entry.priceInclGstPaise !== null ? (
        <p>
          {copy.fitPrice.split('{price}')[0]}
          <bdi>{formatPrice(entry.priceInclGstPaise, locale)}</bdi>
          {copy.fitPrice.split('{price}')[1]}
        </p>
      ) : null}
    </div>
  );
}

function Reasons({ copy, reasons }: { copy: AcquisitionCopy; reasons: string[] }) {
  return reasons.length ? (
    <>
      <h4>{copy.fitWhy}</h4>
      <ul>
        {reasons.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
    </>
  ) : null;
}

// The package-fit card. Every fit word, reason, name and price is the server's; the card only chooses which of them to show for
// the state the Business Platform reported. It never invites a smaller package, never changes a plan (a link to billing is the
// only way, and the owner chooses), and an unknown fit asks for evidence and claims nothing.
export function PackageFitCard({
  copy,
  fit,
  locale,
  billingHref = '/billing',
  capacity,
  disclaimer,
  onAskEvidence,
}: {
  copy: AcquisitionCopy;
  fit: FitView | null;
  locale: string;
  billingHref?: string;
  // The existing wallet read, as it is. Null or absent: no capacity is shown.
  capacity?: CapacityLine[] | null;
  // The producer's own disclaimer; without one the card says it is a suggestion, not a promise.
  disclaimer?: string;
  onAskEvidence?: () => void;
}) {
  const asQuoted = fit && 'asQuoted' in fit && fit.asQuoted;
  return (
    <section aria-labelledby="xa-fit-title" className="xa-fit" data-fit={fit?.kind ?? 'LOADING'}>
      <h2 id="xa-fit-title">{copy.fitTitle}</h2>
      {fit === null ? (
        <output>{copy.fitChecking}</output>
      ) : fit.kind === 'UNAVAILABLE' ? (
        <output>{copy.fitUnavailable}</output>
      ) : fit.kind === 'NOT_ASSESSED' ? (
        <output>{copy.fitNotAssessed}</output>
      ) : fit.kind === 'UNKNOWN' ? (
        <>
          <output>{copy.fitUnknown}</output>
          <p>{fit.question || copy.fitAskEvidence}</p>
          {onAskEvidence ? (
            <button onClick={onAskEvidence} type="button">
              {copy.fitAskButton}
            </button>
          ) : null}
        </>
      ) : fit.kind === 'PICK' ? (
        <>
          <p>{fillCopy(copy.fitPick, { name: fit.pick.name })}</p>
          <Entry copy={copy} entry={fit.pick} locale={locale} />
          {fit.tooSmallText ? <p>{fit.tooSmallText}</p> : null}
          <Reasons copy={copy} reasons={fit.reasons} />
          {fit.fromTrial ? <p className="xa-note">{copy.fitFromTrial}</p> : null}
        </>
      ) : fit.kind === 'VALIDATED' ? (
        <>
          <p>{fillCopy(copy.fitValidated, { name: fit.hired.name })}</p>
          <Entry copy={copy} entry={fit.hired} locale={locale} />
        </>
      ) : fit.kind === 'UPGRADE' ? (
        <>
          <p>{fillCopy(copy.fitUpgrade, { name: fit.pick.name })}</p>
          <Entry copy={copy} entry={fit.pick} locale={locale} />
          {fit.tooSmallText ? <p>{fit.tooSmallText}</p> : null}
          <Reasons copy={copy} reasons={fit.reasons} />
          {fit.hired ? (
            <>
              <p>{fillCopy(copy.fitHiredOwn, { name: fit.hired.name })}</p>
              <Entry copy={copy} entry={{ ...fit.hired, priceInclGstPaise: null }} locale={locale} />
            </>
          ) : null}
        </>
      ) : (
        <>
          <p>{fillCopy(copy.fitHiredOwn, { name: fit.hired.name })}</p>
          <Entry copy={copy} entry={{ ...fit.hired, priceInclGstPaise: null }} locale={locale} />
        </>
      )}
      {asQuoted ? <p className="xa-note">{copy.fitHiredAsQuoted}</p> : null}
      {capacity?.length ? (
        <section aria-label={copy.fitCapacity}>
          <h3>{copy.fitCapacity}</h3>
          <ul>
            {capacity.map((line) => (
              <li key={line.componentId}>
                {fillCopy(copy.fitCapacityLine, {
                  label: line.label,
                  remaining: line.remaining,
                  quantity: line.quantity,
                })}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <p className="xa-note">{disclaimer || copy.fitNoPromise}</p>
      <a href={billingHref}>{copy.fitOptions}</a>
    </section>
  );
}
