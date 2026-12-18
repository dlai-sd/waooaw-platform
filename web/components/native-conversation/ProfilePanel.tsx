'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R024, WC220-R060, WC220-R064)
// Constitutional basis: C-001, C-059, C-101

import { Check, CheckCircle2, Lock, Radar } from 'lucide-react';
import { type CSSProperties, useState } from 'react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import type { Dimension, ProfileData, Signal } from '@/lib/native-conversation/panels';
import { formatPrice, type CardPackage } from '@/lib/native-conversation/packages';
import type { PackageFit } from '@/lib/native-conversation/trial-outputs';
import { knowingMeter, likelihoodWord } from '@/lib/native-conversation/words';

type Props = {
  copy: NativeCopy;
  locale: string;
  data: ProfileData;
  // The packages the pricing source has on sale: names and prices come from here, never from the declaration (R064).
  packages?: readonly CardPackage[];
  pointedId: string | null;
  onPoint: (targetId: string, label: string) => void;
};

const range = (low: number, high: number) => (low === high ? String(low) : `${low}–${high}`);

// The five steps are the 0 to 5 scale: solid up to the low end of the range, lighter up to the high end.
function Meter({ low, high, estimate }: { low: number; high: number; estimate: boolean }) {
  return (
    <span aria-hidden="true" className={`nt-mt${estimate ? ' est' : ''}`}>
      {[1, 2, 3, 4, 5].map((step) => (
        <i className={!estimate && low >= step ? 'on' : !estimate && high >= step ? 'maybe' : ''} key={step} />
      ))}
    </span>
  );
}

const modeClass = { out: 'out', in: 'in', conn: 'in' } as const;

// The package fit is a word: the declaration's closed word in the reader's language, else the words it wrote. Never a number.
const fitOf = (copy: NativeCopy, item: PackageFit) =>
  item.fitWord ? likelihoodWord(copy, item.fitWord) : item.fitText;

function SignalRow({
  copy,
  signal,
  pressed,
  onPoint,
}: { copy: NativeCopy; signal: Signal; pressed: boolean; onPoint: () => void }) {
  const badge =
    signal.mode === 'in' ? copy.signalInside : signal.mode === 'conn' ? copy.signalConnected : copy.signalOutside;
  return (
    <li>
      <button aria-pressed={pressed} className="nt-sig" onClick={onPoint} type="button">
        <span className="nt-sn">{signal.name}</span>
        <Meter estimate={signal.locked} high={signal.high} low={signal.low} />
        <span className="nt-se">
          {signal.locked ? (
            <span className="nt-lockline">
              <Lock aria-hidden="true" size={14} />
              {signal.evidence}
            </span>
          ) : (
            signal.evidence
          )}
          {signal.locked && signal.estimate ? (
            <em>{fillCopy(copy.signalUntil, { estimate: signal.estimate })}</em>
          ) : null}
          {signal.source ? <em>{signal.source}</em> : null}
          {signal.upside ? <em>{fillCopy(copy.signalUpside, { upside: signal.upside })}</em> : null}
        </span>
        <span className={`nt-md ${modeClass[signal.mode]}`}>{badge}</span>
      </button>
    </li>
  );
}

function DimensionButton({
  copy,
  dimension,
  selected,
  pointed,
  onSelect,
}: {
  copy: NativeCopy;
  dimension: Dimension;
  selected: boolean;
  pointed: boolean;
  onSelect: (dimension: Dimension) => void;
}) {
  const style = { '--tint': `var(--color-puzzle-${dimension.hueIndex})` } as CSSProperties;
  return (
    <button
      aria-expanded={selected}
      aria-pressed={pointed}
      className={`nt-dim${selected ? ' sel' : ''}${dimension.leak ? ' leak' : ''}`}
      onClick={() => onSelect(dimension)}
      style={style}
      type="button"
    >
      <i className="nt-bdg">
        <Radar aria-hidden="true" size={30} />
      </i>
      <span className="nt-dt">
        <b>{dimension.name}</b>
        {dimension.tool ? <small>{dimension.tool}</small> : null}
        <span className="nt-rt">
          {dimension.rated ? (
            <>
              <strong>{range(dimension.low, dimension.high)}</strong>
              <em>{dimension.word}</em>
            </>
          ) : (
            <em>{copy.profileNotRead}</em>
          )}
        </span>
        <span className="nt-dsc">
          {fillCopy(copy.profileOutside, { n: dimension.outside })}
          {dimension.inside ? ` · ${fillCopy(copy.profileInside, { n: dimension.inside })}` : ''}
        </span>
        {dimension.leak ? <span className="nt-leak">{copy.profileLeak}</span> : null}
      </span>
    </button>
  );
}

function Package({
  copy,
  locale,
  item,
  pressed,
  onPoint,
}: { copy: NativeCopy; locale: string; item: PackageFit; pressed: boolean; onPoint: (fit: string) => void }) {
  const fit = fitOf(copy, item);
  return (
    <li className={`nt-pk${item.pick ? ' me' : ''}`}>
      <button
        aria-label={fillCopy(copy.pointPackage, { name: item.displayName, fit })}
        aria-pressed={pressed}
        className="nt-pkb"
        onClick={() => onPoint(fit)}
        type="button"
      >
        <span className="nt-pn">
          {item.displayName}
          {item.pick ? <em>{copy.recOurPick}</em> : null}
        </span>
        {item.priceInclGstPaise !== null ? (
          <span className="nt-pp">
            {formatPrice(item.priceInclGstPaise, locale)} <small>{copy.recPerMonth}</small>
          </span>
        ) : null}
        {fit ? <span className="nt-pw">{fit}</span> : null}
        {item.coverageText ? <span className="nt-pc2">{item.coverageText}</span> : null}
      </button>
      {item.why.length ? (
        <ul className="nt-pk-why">
          {item.why.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}
    </li>
  );
}

// The business profile and the package recommendation. Dimensions, signals, ratings and fit words are the PROFILE declaration's;
// a signal that needs a connection shows its estimate in words, and no enquiry number is promised (R064). Until the induction is
// approved and the goals are confirmed the declaration says what is missing, and nothing is scored.
export function ProfilePanel({ copy, locale, data, packages = [], pointedId, onPoint }: Props) {
  const [selectedId, setSelectedId] = useState<string | null>(data.dimensions.find((item) => item.leak)?.dimId ?? null);

  if (data.state === 'NOT_READY') {
    return (
      <section className="nt-card-panel nt-lockp">
        <span aria-hidden="true" className="nt-lk-ic">
          <Lock size={30} />
        </span>
        <h2>{copy.missingTitle}</h2>
        <p className="nt-hint">{data.intro || copy.missingLead}</p>
        <ul className="nt-req">
          {data.requirements.map((requirement) => (
            <li className={requirement.met ? 'ok' : ''} key={requirement.key}>
              {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a decorative glyph holder or SVG group that is not focusable */}
              <i aria-hidden="true">{requirement.met ? '✓' : ''}</i>
              {requirement.text}
              <span className="visually-hidden">{requirement.met ? copy.hintApproved : copy.hintNotStarted}</span>
            </li>
          ))}
        </ul>
        <p className="nt-hint">{copy.missingFoot}</p>
      </section>
    );
  }
  if (data.state === 'READY_TO_RUN') {
    return (
      <section className="nt-card-panel nt-lockp">
        <span aria-hidden="true" className="nt-lk-ic ok">
          <Check size={30} />
        </span>
        <h2>{copy.profileWaitingTitle}</h2>
        <p className="nt-hint">{data.intro || copy.profileWaitingBody}</p>
      </section>
    );
  }

  const selected = data.dimensions.find((item) => item.dimId === selectedId) ?? null;
  // The declaration says which package fits and in what words; the source says what it is called and what it costs.
  const fits = (data.recommendation?.packages ?? []).map((item): PackageFit => {
    const sold = packages.find((candidate) => candidate.packageCode === item.packageCode);
    return {
      ...item,
      displayName: sold?.displayName ?? item.displayName,
      priceInclGstPaise: sold?.priceInclGstPaise ?? null,
    };
  });
  const pick = fits.find((item) => item.pick);
  // The recommendation's own reasons stand in for the pick when the declaration gave none per package.
  const why = pick?.why.length ? [] : (data.recommendation?.why ?? []);
  const choose = (dimension: Dimension) => {
    setSelectedId(dimension.dimId);
    onPoint(dimension.dimId, `${dimension.name}: ${dimension.word}`);
  };
  return (
    <>
      <div className="nt-hero">
        <div className="nt-sphere">
          {data.level ? (
            <>
              <small>{copy.profileLevel}</small>
              <strong>{range(data.level.low, data.level.high)}</strong>
              <span>
                {fillCopy(copy.profileOf, { of: data.level.of })}
                {data.level.word ? ` · ${data.level.word}` : ''}
                {data.level.confidence ? ` · ${likelihoodWord(copy, data.level.confidence)}` : ''}
              </span>
            </>
          ) : null}
        </div>
        <div className="nt-dims">
          {data.dimensions.map((dimension) => (
            <DimensionButton
              copy={copy}
              dimension={dimension}
              key={dimension.dimId}
              onSelect={choose}
              pointed={pointedId === dimension.dimId}
              selected={selectedId === dimension.dimId}
            />
          ))}
        </div>
      </div>
      {data.leakText ? <p className="nt-leaktext">{data.leakText}</p> : null}
      {data.meters.knowing || data.meters.likely ? (
        <ul aria-label={copy.metersLabel} className="nt-meters">
          {data.meters.knowing
            ? (() => {
                const knowing = knowingMeter(copy, data.meters.knowing.raw, data.meters.knowing.word);
                return (
                  <li>
                    <span className="nt-ml">{copy.meterKnowingLabel}</span>
                    <span aria-hidden="true" className="nt-bar">
                      {[0, 1, 2, 3].map((step) => (
                        <i className={knowing.step !== null && knowing.step >= step ? 'on' : ''} key={step} />
                      ))}
                    </span>
                    <b>{knowing.word}</b>
                  </li>
                );
              })()
            : null}
          {data.meters.likely ? (
            <li>
              <span className="nt-ml">{copy.meterLikelyLabel}</span>
              <b>{likelihoodWord(copy, data.meters.likely)}</b>
            </li>
          ) : null}
        </ul>
      ) : null}
      <ul aria-label={copy.profileLegendLabel} className="nt-legend">
        <li>
          <i className="nt-k out" />
          {copy.profileOutsideLegend}
        </li>
        <li>
          <i className="nt-k in" />
          {copy.profileInsideLegend}
        </li>
      </ul>
      {selected ? (
        <section
          aria-live="polite"
          className="nt-drill"
          style={{ '--tint': `var(--color-puzzle-${selected.hueIndex})` } as CSSProperties}
        >
          <h2>
            {selected.name} <small>{selected.tool}</small>
          </h2>
          <ul className="nt-sigs">
            {selected.signals.map((signal) => (
              <SignalRow
                copy={copy}
                key={signal.signalId}
                onPoint={() => onPoint(selected.dimId, `${selected.name}: ${signal.name}`)}
                pressed={pointedId === selected.dimId}
                signal={signal}
              />
            ))}
          </ul>
        </section>
      ) : null}
      <section aria-labelledby="nt-rec-h" className="nt-card-panel nt-rec">
        <h2 id="nt-rec-h">
          {copy.recTitle}
          {pick ? `: ${pick.displayName}` : ''}
        </h2>
        {data.intro ? <p className="nt-hint">{data.intro}</p> : null}
        {data.recommendation?.tooSmallText ? <p className="nt-hint">{data.recommendation.tooSmallText}</p> : null}
        {fits.length ? null : <p className="nt-hint">{copy.recEmpty}</p>}
        {fits.length ? (
          <ul className="nt-pks">
            {fits.map((item) => (
              <Package
                copy={copy}
                item={item}
                key={item.packageCode}
                locale={locale}
                onPoint={(fit) =>
                  onPoint(`pk_${item.packageCode}`, fillCopy(copy.pointPackage, { name: item.displayName, fit }))
                }
                pressed={pointedId === `pk_${item.packageCode}`}
              />
            ))}
          </ul>
        ) : null}
        {pick && why.length ? (
          <div className="nt-why-list">
            <h3>{fillCopy(copy.recWhy, { name: pick.displayName })}</h3>
            <ul>
              {why.map((reason) => (
                <li key={reason}>
                  <CheckCircle2 aria-hidden="true" size={16} />
                  {reason}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
        <p className="nt-hint">{data.recommendation?.disclaimer || copy.recNote}</p>
        {data.benchmarkNote ? <p className="nt-hint nt-bench">{data.benchmarkNote}</p> : null}
        {data.calibrationText ? <p className="nt-hint">{data.calibrationText}</p> : null}
      </section>
      {data.limits.length || data.question ? (
        <section aria-labelledby="nt-lim-h" className="nt-card-panel nt-limits">
          <h2 id="nt-lim-h">{copy.limitsTitle}</h2>
          {data.limits.length ? (
            <ul>
              {data.limits.map((limit) => (
                <li key={limit}>{limit}</li>
              ))}
            </ul>
          ) : null}
          {data.question ? (
            <p className="nt-hint">{fillCopy(copy.limitsQuestion, { question: data.question })}</p>
          ) : null}
        </section>
      ) : null}
      <p className="nt-foot">{copy.profileFoot}</p>
    </>
  );
}
