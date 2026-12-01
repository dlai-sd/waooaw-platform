'use client';

// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Constitutional basis: C-023, C-059, C-063, C-088

import { useState, type FormEvent } from 'react';
import {
  agentTypesOf,
  agentVersionsOf,
  limitText,
  packagesOf,
  refusalFor,
  tightestPackage,
  type CouponDiscount,
} from '@/lib/coupon-limits';
import { paiseFromInr, versionTag, type PricingVersion } from '@/lib/pricing-admin-client';
import type { CouponPackage } from '@/lib/pricing-admin-types';
import { buildBody, valuesFromBody, type FieldSpec, type FormSpec, type FormValues } from '@/lib/pricing-forms';
import { PricingMessage, usePricingCommand } from './usePricingCommand';

type Props = {
  spec: FormSpec;
  draft: PricingVersion | null;
  seedBody?: Record<string, unknown>;
  // Given for the coupon form: agent type and version are then chosen from the effective packages.
  couponPackages?: CouponPackage[] | null;
  onSaved: (version: PricingVersion) => void;
};

const editable = new Set(['DRAFT', 'SIMULATED']);

type LimitError = { field: 'percent' | 'amountPaise'; text: string };

// The discount typed so far; null while neither a percent nor an amount is usable.
function typedDiscount(values: FormValues): (CouponDiscount & { field: LimitError['field'] }) | null {
  const cap = values.capPaise?.trim() ? (paiseFromInr(values.capPaise) ?? undefined) : undefined;
  const percent = values.percent?.trim() ?? '';
  if (/^\d{1,12}$/.test(percent)) return { field: 'percent', percent: Number(percent), capPaise: cap };
  const amount = values.amountPaise?.trim() ? paiseFromInr(values.amountPaise) : null;
  return amount === null || amount === undefined ? null : { field: 'amountPaise', amountPaise: amount, capPaise: cap };
}

// Shared by the rate, policy, grant, budget and coupon editors; the package editor has its own table.
export function DraftForm({ spec, draft, seedBody, couponPackages, onSaved }: Props) {
  const target = draft !== null && editable.has(draft.state) ? draft : null;
  const [values, setValues] = useState<FormValues>(() => valuesFromBody(spec, (draft ?? { body: seedBody }).body));
  const [reason, setReason] = useState('');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const { busy, message, run, setMessage } = usePricingCommand();

  const fromPackages = spec.kind === 'COUPON' && couponPackages !== undefined;
  const packages = couponPackages ?? [];
  const fields: readonly FieldSpec[] = fromPackages
    ? spec.fields.map((field) => {
        if (field.name === 'agentType') return { ...field, type: 'select', options: agentTypesOf(packages) };
        if (field.name === 'agentVersion') {
          return { ...field, type: 'select', options: agentVersionsOf(packages, values.agentType ?? '') };
        }
        return field;
      })
    : spec.fields;
  const formSpec: FormSpec = { ...spec, fields };
  const chosen = fromPackages ? packagesOf(packages, values.agentType ?? '', values.agentVersion ?? '') : [];
  const tightest = tightestPackage(chosen);
  const typed = tightest === null ? null : typedDiscount(values);
  const refusal = typed === null ? null : refusalFor(chosen, typed);
  const limitError: LimitError | null =
    typed !== null && refusal !== null ? { field: typed.field, text: refusal } : null;

  async function save(event: FormEvent) {
    event.preventDefault();
    const built = buildBody(formSpec, values);
    const attention = { kind: 'error', text: 'Some fields need attention. They are marked below.' } as const;
    if (!built.ok) {
      setErrors(built.errors);
      setMessage(attention);
      return;
    }
    if (limitError !== null) {
      setErrors({ [limitError.field]: limitError.text });
      setMessage(attention);
      return;
    }
    setErrors({});
    const result = target
      ? await run<PricingVersion>(
          'PUT',
          `drafts/${target.versionId}`,
          {
            schemaVersion: '1.0',
            expectedVersion: versionTag(target),
            body: built.body,
            ...(reason ? { reason } : {}),
          },
          'Draft saved.'
        )
      : await run<PricingVersion>(
          'POST',
          'drafts',
          {
            schemaVersion: '1.0',
            kind: spec.kind,
            subjectKey: built.subjectKey,
            body: built.body,
            ...(reason ? { reason } : {}),
          },
          'Draft created.'
        );
    if (result.ok) onSaved(result.data);
  }

  return (
    <form
      aria-label={`${spec.title} draft`}
      className="workbench-form"
      noValidate
      onSubmit={(event) => void save(event)}
    >
      <h3>{target ? `Edit draft version ${target.versionNo}` : `New ${spec.title.toLowerCase()} draft`}</h3>
      {fromPackages && packages.length === 0 ? (
        <p className="workbench-message workbench-message-error" role="alert">
          {couponPackages === null
            ? 'The effective packages could not be loaded, so a coupon cannot be drafted now. Try again shortly.'
            : 'No package is effective yet, so there is nothing a coupon can discount.'}
        </p>
      ) : null}
      {fields.map((field) => {
        const id = `${spec.kind}-${field.name}`;
        const hintId = `${id}-limit`;
        const showsLimit = fromPackages && (field.name === 'percent' || field.name === 'amountPaise');
        const error = errors[field.name] ?? (limitError?.field === field.name ? limitError.text : undefined);
        const described = [error ? `${id}-error` : null, showsLimit ? hintId : null].filter(Boolean).join(' ');
        const shown = values[field.name] ?? '';
        const common = {
          id,
          'aria-invalid': error ? true : undefined,
          'aria-describedby': described || undefined,
          value: field.type === 'select' && field.options && !field.options.includes(shown) ? '' : shown,
        };
        const change = (value: string) =>
          setValues((current) => {
            const next = { ...current, [field.name]: value };
            if (fromPackages && field.name === 'agentType') {
              const versions = agentVersionsOf(packages, value);
              next.agentVersion =
                versions.length === 1 ? versions[0] : versions.includes(next.agentVersion) ? next.agentVersion : '';
            }
            return next;
          });
        return (
          <div key={field.name}>
            <label htmlFor={id}>
              {field.label}
              {field.optional ? ' (optional)' : ''}
            </label>
            {field.type === 'select' ? (
              <select {...common} onChange={(event) => change(event.target.value)}>
                <option value="">Choose</option>
                {field.options?.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            ) : (
              <input
                {...common}
                inputMode={
                  field.type === 'int' || field.type === 'number' || field.type === 'inr' ? 'decimal' : undefined
                }
                onChange={(event) => change(event.target.value)}
                type={field.type === 'datetime' ? 'datetime-local' : 'text'}
              />
            )}
            {showsLimit ? (
              <p className="workbench-hint" id={hintId}>
                {tightest === null
                  ? 'Choose an agent type and version to see the highest workable discount.'
                  : limitText(tightest, chosen.length)}
              </p>
            ) : null}
            {error ? (
              <p className="workbench-message workbench-message-error" id={`${id}-error`}>
                {error}
              </p>
            ) : null}
          </div>
        );
      })}
      <div>
        <label htmlFor={`${spec.kind}-reason`}>Reason for the change (optional)</label>
        <input
          id={`${spec.kind}-reason`}
          onChange={(event) => setReason(event.target.value)}
          type="text"
          value={reason}
        />
      </div>
      <button className="primary-command" disabled={busy} type="submit">
        {target ? 'Save draft' : 'Create draft'}
      </button>
      <PricingMessage message={message} />
    </form>
  );
}
