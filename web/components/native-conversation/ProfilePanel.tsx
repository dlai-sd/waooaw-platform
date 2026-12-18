'use client';

// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { CheckCircle2, Lock, Radar } from 'lucide-react';
import { type CSSProperties, useState } from 'react';
import { fillCopy, type NativeCopy } from '@/lib/native-conversation/copy';
import type { Dimension, PackageFit, ProfileData, Signal } from '@/lib/native-conversation/panels';
import { formatPrice } from '@/lib/native-conversation/packages';

type Props = {
  copy: NativeCopy;
  locale: string;
  data: ProfileData;
  pointedId: string | null;
  onPoint: (targetId: string, label: string) => void;
};

const range = (low: number, high: number) => (low === high ? String(low) : `${low}–${high}`);

function Meter({ rating, estimate }: { rating: number; estimate: boolean }) {
  return (
    <span aria-hidden="true" className={`nt-mt${estimate ? ' est' : ''}`}>
      {[1, 2, 3, 4, 5].map((step) => (
        <i className={rating >= step ? 'on' : rating >= step - 0.5 ? 'maybe' : ''} key={step} />
      ))}
    </span>
  );
}

function SignalRow({ copy, signal, pressed, onPoint }: { copy: NativeCopy; signal: Signal; pressed: boolean; onPoint: Props['onPoint'] }) {
  return (
    <li>
      <button
        aria-pressed={pressed}
        className="nt-sig"
        onClick={() => onPoint(signal.signalId, signal.name)}
        type="button"
      >
        <span className="nt-sn">{signal.name}</span>
        <Meter estimate={signal.locked} rating={signal.rating} />
        <span className="nt-se">
          {signal.locked ? (
            <span className="nt-lockline">
              <Lock aria-hidden="true" size={14} />
              {signal.evidence}
            </span>
          ) : (
            signal.evidence
          )}
          {signal.locked && signal.estimate ? <em>{fillCopy(copy.signalUntil, { estimate: signal.estimate })}</em> : null}
          {signal.source ? <em>{signal.source}</em> : null}
          {signal.upside ? <em>{fillCopy(copy.signalUpside, { upside: signal.upside })}</em> : null}
        </span>
        <span className={`nt-md ${signal.inside ? 'in' : 'out'}`}>{signal.inside ? copy.signalInside : copy.signalOutside}</span>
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
  const outside = dimension.signals.filter((signal) => !signal.inside).length;
  const inside = dimension.signals.length - outside;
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
          <strong>{range(dimension.low, dimension.high)}</strong>
          <em>{dimension.word}</em>
        </span>
        <span className="nt-dsc">
          {fillCopy(copy.profileOutside, { n: outside })}
          {inside ? ` · ${fillCopy(copy.profileInside, { n: inside })}` : ''}
        </span>
        {dimension.leak ? <span className="nt-leak">{copy.profileLeak}</span> : null}
      </span>
    </button>
  );
}

function Package({ copy, locale, item }: { copy: NativeCopy; locale: string; item: PackageFit }) {
  return (
    <li className={`nt-pk${item.pick ? ' me' : ''}`}>
      <span className="nt-pn">
        {item.displayName}
        {item.pick ? <em>{copy.recOurPick}</em> : null}
      </span>
      {item.priceInclGstPaise !== null ? (
        <span className="nt-pp">
          {formatPrice(item.priceInclGstPaise, locale)} <small>{copy.recPerMonth}</small>
        </span>
      ) : null}
      {item.fitWord ? <span className="nt-pw">{item.fitWord}</span> : null}
    </li>
  );
}

// The business profile and the package recommendation. Dimensions, signals, ratings and packages are the declaration's;
// a signal that needs a connection shows its estimate in words, and no enquiry number is promised (R064).
export function ProfilePanel({ copy, locale, data, pointedId, onPoint }: Props) {
  const [selectedId, setSelectedId] = useState<string | null>(data.dimensions.find((item) => item.leak)?.dimId ?? null);
  const selected = data.dimensions.find((item) => item.dimId === selectedId) ?? null;
  const pick = data.packages.find((item) => item.pick);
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
        <section aria-live="polite" className="nt-drill" style={{ '--tint': `var(--color-puzzle-${selected.hueIndex})` } as CSSProperties}>
          <h2>
            {selected.name} <small>{selected.tool}</small>
          </h2>
          <ul className="nt-sigs">
            {selected.signals.map((signal) => (
              <SignalRow copy={copy} key={signal.signalId} onPoint={onPoint} pressed={pointedId === signal.signalId} signal={signal} />
            ))}
          </ul>
        </section>
      ) : null}
      <section aria-labelledby="nt-rec-h" className="nt-card-panel nt-rec">
        <h2 id="nt-rec-h">
          {copy.recTitle}
          {pick ? `: ${pick.displayName}` : ''}
        </h2>
        {data.summary ? <p className="nt-hint">{data.summary}</p> : null}
        {data.packages.length ? null : <p className="nt-hint">{copy.recEmpty}</p>}
        {data.packages.length ? (
          <ul className="nt-pks">
            {data.packages.map((item) => (
              <Package copy={copy} item={item} key={item.packageCode} locale={locale} />
            ))}
          </ul>
        ) : null}
        {pick?.why.length ? (
          <div className="nt-why-list">
            <h3>{fillCopy(copy.recWhy, { name: pick.displayName })}</h3>
            <ul>
              {pick.why.map((reason) => (
                <li key={reason}>
                  <CheckCircle2 aria-hidden="true" size={16} />
                  {reason}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
        <p className="nt-hint">{copy.recNote}</p>
      </section>
      <p className="nt-foot">{copy.profileFoot}</p>
    </>
  );
}
