// Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.8 (WC220-R036, WC220-R048)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063, C-065

import Link from 'next/link';
import { FounderPage } from '@/components/founder/page-template';
import { formatPaise } from '@/lib/api/founder';
import type { BoardState, EconomicsCut, Measure, TrialEconomics, TrialSwitch } from '@/lib/api/founder-trials';

// The switch that turns the board on, named in the Business Platform's own switch list.
const TRIAL_BOARD_SWITCH = 'trial_founder_board_enabled';

type Props = {
  state: BoardState;
  cohort: string | undefined;
  switches: readonly TrialSwitch[] | null;
};

const reasonText: Record<string, string> = {
  TOO_FEW_TO_READ: 'Too few to read',
  NO_HIRES_YET: 'No hires yet',
  COST_VIEW_UNAVAILABLE: 'The cost view is not available',
  CONTRIBUTION_NOT_READ: 'The monthly contribution of a hire is not read yet',
  NOT_AVAILABLE: 'Not available yet',
};
const unreadableText = (measure: Measure) => reasonText[measure.reason] ?? 'Not available yet';

// A measure the server could not read is said so in words and never shown as zero or as a stale number.
function money(measure: Measure) {
  return measure.readable && measure.paise !== null ? formatPaise(measure.paise) : unreadableText(measure);
}
function share(measure: Measure) {
  return measure.readable && measure.value !== null ? `${Math.round(measure.value * 100)}%` : unreadableText(measure);
}
function months(measure: Measure) {
  return measure.readable && measure.value !== null
    ? `${measure.value.toLocaleString('en-IN', { maximumFractionDigits: 1 })} months`
    : unreadableText(measure);
}

const label = (key: string) => (key === 'ALL' ? 'All domains' : key.replace(/_/g, ' '));

function Headline({ name, value, note }: { name: string; value: string; note?: string }) {
  return (
    <div className="ft-measure">
      <dt>{name}</dt>
      <dd>{value}</dd>
      {note ? <small>{note}</small> : null}
    </div>
  );
}

function CutTable({ cuts }: { cuts: readonly EconomicsCut[] }) {
  return (
    <section aria-label="By domain" className="workbench-section">
      <h2>By domain</h2>
      {cuts.length === 0 ? (
        <p className="workbench-hint">Nothing to show yet.</p>
      ) : (
        <div className="ft-scroll">
          <table aria-label="By domain">
            <thead>
              <tr>
                <th scope="col">Domain</th>
                <th scope="col">Trials started</th>
                <th scope="col">Hires</th>
                <th scope="col">Acquisition cost per trial</th>
                <th scope="col">Trial to hire</th>
                <th scope="col">Cost per hire</th>
                <th scope="col">Payback</th>
              </tr>
            </thead>
            <tbody>
              {cuts.map((cut) => (
                <tr key={cut.key}>
                  <th scope="row">{label(cut.key)}</th>
                  <td>{cut.trials}</td>
                  <td>{cut.enoughToRead ? cut.hires : 'Too few to read'}</td>
                  <td>{money(cut.acquisitionCost)}</td>
                  <td>{share(cut.conversion)}</td>
                  <td>{money(cut.costPerHire)}</td>
                  <td>{months(cut.payback)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function Board({ data, switches }: { data: TrialEconomics; switches: readonly TrialSwitch[] | null }) {
  const { ceiling } = data;
  const used =
    ceiling.enabled && ceiling.ceilingPaise && ceiling.remainingTodayPaise !== null
      ? `${Math.round(((ceiling.ceilingPaise - ceiling.remainingTodayPaise) / ceiling.ceilingPaise) * 100)}% of the ceiling used today`
      : undefined;
  return (
    <>
      <section aria-labelledby="ft-head-h" className="workbench-section">
        <h2 id="ft-head-h">{data.cohortWeek ? `Trials started in ${data.cohortWeek}` : 'Trials started'}</h2>
        <dl className="ft-measures">
          <Headline name="Trials started" value={String(data.trialsStarted)} />
          <Headline
            name="Acquisition cost per trial"
            note="Mean, from what each trial settled"
            value={money(data.acquisitionCost)}
          />
          <Headline name="Cheapest trial" value={money(data.spreadMin)} />
          <Headline name="Dearest trial" value={money(data.spreadMax)} />
          <Headline name="Trial to hire" value={share(data.conversion)} />
          <Headline name="Cost per hire" value={money(data.costPerHire)} />
          <Headline name="Payback" value={months(data.payback)} />
        </dl>
        <p className="workbench-hint">
          {data.minimumToRead
            ? `A cut with fewer than ${data.minimumToRead} trials shows no percentage. `
            : 'A cut with too few trials shows no percentage. '}
          No figure on this page is typed by hand.
        </p>
        {data.costViewAvailable ? null : (
          // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
          <p className="workbench-hint" role="status">
            The cost view could not be read, so no cost is shown rather than a stale one.
          </p>
        )}
      </section>

      <section aria-labelledby="ft-tranche-h" className="workbench-section">
        <h2 id="ft-tranche-h">Spend by tranche</h2>
        {data.tranches.length === 0 ? (
          <p className="workbench-hint">No trial spend has settled yet.</p>
        ) : (
          <table aria-label="Spend by tranche">
            <thead>
              <tr>
                <th scope="col">Tranche</th>
                <th scope="col">Settled</th>
                <th scope="col">Trials</th>
              </tr>
            </thead>
            <tbody>
              {data.tranches.map((tranche) => (
                <tr key={tranche.tranche}>
                  <th scope="row">{tranche.tranche}</th>
                  <td>{formatPaise(tranche.settledPaise)}</td>
                  <td>{tranche.trials}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <CutTable cuts={data.byDomain} />

      <section aria-labelledby="ft-path-h" className="workbench-section">
        <h2 id="ft-path-h">By journey path</h2>
        {data.funnel.length === 0 ? (
          <p className="workbench-hint">No funnel step has been recorded yet.</p>
        ) : (
          <table aria-label="The funnel by journey path">
            <thead>
              <tr>
                <th scope="col">Step</th>
                <th scope="col">Event</th>
                <th scope="col">Path</th>
                <th scope="col">Count</th>
              </tr>
            </thead>
            <tbody>
              {data.funnel.map((row) => (
                <tr key={`${row.event}-${row.step}-${row.pathTag}`}>
                  <th scope="row">{row.step.replace(/_/g, ' ')}</th>
                  <td>{row.event.replace(/_/g, ' ')}</td>
                  <td>{row.pathTag ? row.pathTag.replace(/_/g, ' ') : 'Any'}</td>
                  <td>{row.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {data.pathCutNote ? <p className="workbench-hint">{data.pathCutNote}</p> : null}
      </section>

      <section aria-labelledby="ft-ceiling-h" className="workbench-section">
        <h2 id="ft-ceiling-h">The daily ceiling and its use</h2>
        {ceiling.enabled ? (
          <dl className="ft-measures">
            <Headline
              name="Daily ceiling"
              value={ceiling.ceilingPaise === null ? 'Not available yet' : formatPaise(ceiling.ceilingPaise)}
            />
            <Headline
              name="Left today"
              note={used}
              value={
                ceiling.remainingTodayPaise === null ? 'Not available yet' : formatPaise(ceiling.remainingTodayPaise)
              }
            />
            <Headline
              name="First slice of a trial"
              value={ceiling.firstSlicePaise === null ? 'Not available yet' : formatPaise(ceiling.firstSlicePaise)}
            />
            <Headline name="Starts waiting in the queue" value={String(ceiling.queued)} />
            <Headline name="Released, not begun" value={String(ceiling.releasedNotBegun)} />
            <Headline name="New trials" value={ceiling.paused ? 'Paused' : 'Admitting'} />
          </dl>
        ) : (
          <p className="workbench-hint">
            The daily ceiling is not switched on, so no start is held back by it.
            {ceiling.paused ? ' New trials are paused.' : ''}
          </p>
        )}
        <p className="workbench-hint">
          The trial grant and the daily ceiling are set on{' '}
          <Link className="secondary-link" href="/admin/pricing/grants">
            trial grants
          </Link>{' '}
          and{' '}
          <Link className="secondary-link" href="/admin/pricing/budgets">
            budgets
          </Link>
          . This page only shows them.
        </p>
      </section>

      <section aria-labelledby="ft-switch-h" className="workbench-section">
        <h2 id="ft-switch-h">The switches</h2>
        {switches === null ? (
          <p className="workbench-hint">The switches could not be read just now.</p>
        ) : switches.length === 0 ? (
          <p className="workbench-hint">No trial switch is listed yet.</p>
        ) : (
          <ul className="ft-switches">
            {switches.map((item) => (
              <li key={item.key}>
                <span>{item.title}</span>
                <strong>{item.on === null ? item.value : item.on ? 'On' : 'Off'}</strong>
              </li>
            ))}
          </ul>
        )}
        <p className="workbench-hint">
          Change a switch on{' '}
          <Link className="secondary-link" href="/founder/switches">
            feature switches
          </Link>
          , where every change needs a multi-factor sign-in.
        </p>
      </section>

      <section aria-labelledby="ft-pack-h" className="workbench-section">
        <h2 id="ft-pack-h">Domain packs</h2>
        {data.packHealth.length === 0 ? (
          <p className="workbench-hint">No domain pack health is read here yet.</p>
        ) : (
          <ul className="ft-switches">
            {data.packHealth.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

// The Founder's board of what a trial costs and what it brings back. It shows no agency money, credential, token, per-customer ad
// spend or customer text: the parser keeps only the fields drawn here (R036).
export function TrialEconomicsBoard({ state, cohort, switches }: Props) {
  return (
    <FounderPage
      className="founder-trials"
      intro="What each free trial costs, what it brings back as hires, and how the daily ceiling is being used."
      title="Trial economics"
    >
      <form className="ft-cohort" method="get">
        <label htmlFor="ft-cohort">Cohort week</label>
        <input defaultValue={cohort ?? ''} id="ft-cohort" name="cohort" pattern="\d{4}-W\d{2}" placeholder="2026-W52" />
        <button className="secondary-link" type="submit">
          Show
        </button>
      </form>
      {state.kind === 'ok' ? <Board data={state.data} switches={switches} /> : null}
      {state.kind === 'switch-off' ? (
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        <p className="workbench-hint" role="status">
          The trial economics board is switched off. Turn on{' '}
          <Link className="secondary-link" href={`/founder/switches?switch=${TRIAL_BOARD_SWITCH}`}>
            the trial board switch
          </Link>{' '}
          to see it; nothing is shown until then.
        </p>
      ) : null}
      {state.kind === 'not-available-yet' ? (
        // biome-ignore lint/a11y/useSemanticElements: a live region or group that keeps its existing paragraph or div markup and layout
        <p className="workbench-hint" role="status">
          The trial economics are not available yet. The Business Platform read model for this board is still to be
          switched on, so no figure is shown rather than a guess.
        </p>
      ) : null}
      {state.kind === 'error' ? (
        <p className="workbench-message workbench-message-error" role="alert">
          <strong>Error:</strong> The trial economics could not be read just now. Try again shortly.
        </p>
      ) : null}
    </FounderPage>
  );
}
