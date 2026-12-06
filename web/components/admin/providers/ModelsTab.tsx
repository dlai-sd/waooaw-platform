'use client';

// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-023, C-051, C-059, C-063
// The Founder's list of language models. A model names a provider already listed on this page (whose key is saved in Key
// Vault above), a version, an optional https endpoint, a cost level, and whether it is switched on or starts a Trial.
// Nothing on this tab is a secret and nothing here changes how a live chat is answered.

import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { StepUpCommand } from '@/components/admin/StepUpCommand';
import {
  COST_TIERS,
  modelCall,
  modelProblemText,
  type CostTier,
  type ModelInput,
  type ModelProblem,
  type ModelSummary,
} from '@/lib/model-admin-client';
import type { ProviderSummary } from '@/lib/provider-admin-client';
import { knownModelsFrom, MODEL_KINDS, type LiveModel, type ModelKind } from '@/lib/model-catalogue';
import { stepUpSignedInText, useResumeAfterStepUp } from '@/lib/step-up-resume';

type Draft = {
  providerId: string;
  displayName: string;
  version: string;
  endpointUrl: string;
  costTier: CostTier;
  guidance: string;
  enabled: boolean;
  trialDefault: boolean;
};

const emptyDraft = (providerId: string): Draft => ({
  providerId,
  displayName: '',
  version: '',
  endpointUrl: '',
  costTier: 'FREE',
  guidance: '',
  enabled: false,
  trialDefault: false,
});

export const modelsStepUpKey = 'models.tab';

// What a fresh sign-in interrupted: the form as the Founder filled it, or the model they were deleting. Choices only.
type PendingAction =
  | { kind: 'save'; editing: string | null; draft: Draft }
  | { kind: 'delete'; modelId: string; name: string };

const costTiers = COST_TIERS.map((entry) => entry.value) as string[];

function draftFrom(value: unknown): Draft | null {
  if (!value || typeof value !== 'object') return null;
  const source = value as Record<string, unknown>;
  const text = (key: string) => (typeof source[key] === 'string' ? (source[key] as string) : null);
  const providerId = text('providerId');
  const displayName = text('displayName');
  const version = text('version');
  const endpointUrl = text('endpointUrl');
  const guidance = text('guidance');
  const costTier = text('costTier');
  if (
    providerId === null ||
    displayName === null ||
    version === null ||
    endpointUrl === null ||
    guidance === null ||
    costTier === null ||
    !costTiers.includes(costTier)
  )
    return null;
  return {
    providerId,
    displayName,
    version,
    endpointUrl,
    guidance,
    costTier: costTier as CostTier,
    enabled: source.enabled === true,
    trialDefault: source.trialDefault === true,
  };
}

const tierLabel = (tier: CostTier) => COST_TIERS.find((entry) => entry.value === tier)?.label ?? tier;

export function ModelsTab({ providers }: { providers: ProviderSummary[] }) {
  const llmProviders = providers.filter((provider) => provider.category === 'PLATFORM_LLM');
  const [models, setModels] = useState<ModelSummary[] | null>(null);
  const [draft, setDraft] = useState<Draft>(() => emptyDraft(llmProviders[0]?.id ?? ''));
  const [editing, setEditing] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<ModelProblem | null>(null);
  const [notice, setNotice] = useState('');
  const attempt = useRef<'save' | 'delete'>('save');
  const deleting = useRef<{ modelId: string; name: string } | null>(null);
  const messages = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    const result = await modelCall<ModelSummary[]>('GET', '');
    if (result.ok && Array.isArray(result.data)) {
      setModels(result.data);
      setProblem(null);
    } else if (!result.ok) {
      setProblem(result.problem);
      setModels((current) => current ?? []);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const set = <K extends keyof Draft>(key: K, value: Draft[K]) => setDraft((current) => ({ ...current, [key]: value }));

  const [choice, setChoice] = useState('');
  const [kind, setKind] = useState<ModelKind>('TEXT');
  const [live, setLive] = useState<{ models: LiveModel[] | null; note: string }>({ models: null, note: '' });
  const provider = llmProviders.find((entry) => entry.id === draft.providerId);
  const knownModels = knownModelsFrom(provider?.providerName, live.models);
  const kindModels = knownModels.filter((model) => model.kind === kind);
  const chosen = knownModels.find((model) => model.id === choice);

  // The provider's own current list is read with the key saved for it; without one the reviewed list is shown instead.
  useEffect(() => {
    if (!draft.providerId) return;
    let current = true;
    setLive({ models: null, note: '' });
    void modelCall<{ models: LiveModel[] }>('GET', `/provider-list/${draft.providerId}`).then((result) => {
      if (!current) return;
      if (result.ok && Array.isArray(result.data?.models)) {
        setLive({ models: result.data.models, note: '' });
      } else {
        const why = result.ok
          ? undefined
          : result.problem.code === 'MODEL_LIST_NO_CREDENTIAL'
            ? result.problem.detail
            : modelProblemText(result.problem);
        setLive({ models: null, note: `${why ?? 'The live list could not be read.'} Showing the reviewed list.` });
      }
    });
    return () => {
      current = false;
    };
  }, [draft.providerId]);

  // Choosing a known model fills the form; every filled value can still be changed before the model is added.
  function chooseKnown(id: string) {
    setChoice(id);
    const model = knownModels.find((entry) => entry.id === id);
    if (model) setDraft((current) => ({ ...current, ...model.fill }));
  }

  function edit(model: ModelSummary) {
    setEditing(model.modelId);
    setNotice('');
    setProblem(null);
    setDraft({
      providerId: model.providerId,
      displayName: model.displayName,
      version: model.version,
      endpointUrl: model.endpointUrl ?? '',
      costTier: model.costTier,
      guidance: model.guidance ?? '',
      enabled: model.enabled,
      trialDefault: model.trialDefault,
    });
  }

  // The message sits above the table while the buttons are far below it, so bring it into view.
  useEffect(() => {
    if (problem || notice) messages.current?.scrollIntoView?.({ block: 'center', behavior: 'smooth' });
  }, [problem, notice]);

  // A fresh sign-in reloads the page. The form (or the delete) comes back as it was; the Founder presses the button once more.
  useResumeAfterStepUp<PendingAction>(modelsStepUpKey, (pending) => {
    if (pending.kind === 'delete') {
      if (typeof pending.modelId !== 'string') return;
      setConfirmDelete(pending.modelId);
      setNotice(stepUpSignedInText(`Confirm delete ${pending.name}`));
      return;
    }
    const restored = draftFrom(pending.draft);
    if (!restored) return;
    const editingId = typeof pending.editing === 'string' ? pending.editing : null;
    setEditing(editingId);
    setDraft(restored);
    setNotice(stepUpSignedInText(editingId ? 'Save model' : 'Add model'));
  });

  function reset() {
    setEditing(null);
    setChoice('');
    setDraft(emptyDraft(llmProviders[0]?.id ?? ''));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    attempt.current = 'save';
    setBusy(true);
    setProblem(null);
    setNotice('');
    const body: ModelInput = {
      providerId: draft.providerId,
      displayName: draft.displayName,
      version: draft.version,
      endpointUrl: draft.endpointUrl,
      costTier: draft.costTier,
      guidance: draft.guidance,
      enabled: draft.enabled,
      trialDefault: draft.trialDefault,
    };
    const result = editing
      ? await modelCall<ModelSummary>('PATCH', `/${editing}`, body)
      : await modelCall<ModelSummary>('POST', '', body);
    setBusy(false);
    if (!result.ok) {
      setProblem(result.problem);
      return;
    }
    setNotice(editing ? `Saved ${draft.displayName}.` : `Added ${draft.displayName}.`);
    reset();
    await load();
  }

  async function remove(modelId: string) {
    attempt.current = 'delete';
    deleting.current = {
      modelId,
      name: models?.find((entry) => entry.modelId === modelId)?.displayName ?? 'this model',
    };
    setBusy(true);
    setProblem(null);
    setNotice('');
    const result = await modelCall<null>('DELETE', `/${modelId}`);
    setBusy(false);
    setConfirmDelete(null);
    if (!result.ok) {
      setProblem(result.problem);
      return;
    }
    setNotice('Deleted.');
    await load();
  }

  const tierHint = COST_TIERS.find((entry) => entry.value === draft.costTier)?.hint;

  return (
    <div className="workbench-stack">
      <p className="workbench-hint">
        List the models you want WAOOAW to offer. The key for each provider is saved on the Providers list, never here.
        Customers see only the models you switch on, with the cost level. Chat keeps its standard model until routing by
        this list is switched on.
      </p>
      <div ref={messages}>
        {problem ? (
          <div className="workbench-message workbench-message-error" role="alert">
            {modelProblemText(problem)}
            {problem.code === 'MODEL_STEP_UP_REQUIRED' ? (
              <StepUpCommand
                payload={
                  attempt.current === 'delete' && deleting.current
                    ? ({ kind: 'delete', ...deleting.current } satisfies PendingAction)
                    : ({ kind: 'save', editing, draft } satisfies PendingAction)
                }
                pendingKey={modelsStepUpKey}
              />
            ) : null}
          </div>
        ) : null}
        {notice ? (
          <output aria-live="polite" className="workbench-message">
            {notice}
          </output>
        ) : null}
      </div>
      {models === null ? (
        <p aria-busy="true">Loading…</p>
      ) : models.length === 0 ? (
        <p className="workbench-hint">No models yet. Add the first one below.</p>
      ) : (
        <table className="models-table">
          <caption className="visually-hidden">Models</caption>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col">Provider</th>
              <th scope="col">Cost level</th>
              <th scope="col">Status</th>
              <th scope="col">Actions</th>
            </tr>
          </thead>
          <tbody>
            {models.map((model) => (
              <tr key={model.modelId}>
                <th scope="row">
                  {model.displayName} <span className="workbench-hint">version {model.version}</span>
                </th>
                <td>{model.providerDisplayName ?? model.providerName}</td>
                <td>{tierLabel(model.costTier)}</td>
                <td>
                  {model.enabled ? 'On' : 'Off'}
                  {model.trialDefault ? ' · starts a Trial' : ''}
                </td>
                <td>
                  <button className="secondary-link" onClick={() => edit(model)} type="button">
                    Edit {model.displayName}
                  </button>{' '}
                  {confirmDelete === model.modelId ? (
                    <button
                      className="secondary-link"
                      disabled={busy}
                      onClick={() => void remove(model.modelId)}
                      type="button"
                    >
                      Confirm delete {model.displayName}
                    </button>
                  ) : (
                    <button className="secondary-link" onClick={() => setConfirmDelete(model.modelId)} type="button">
                      Delete {model.displayName}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <form className="models-form" onSubmit={(event) => void submit(event)}>
        <h2>{editing ? 'Edit model' : 'Add a model'}</h2>
        <label>
          Provider
          <select
            onChange={(event) => {
              set('providerId', event.target.value);
              setChoice('');
            }}
            required
            value={draft.providerId}
          >
            {llmProviders.map((provider) => (
              <option key={provider.id} value={provider.id}>
                {provider.displayName}
              </option>
            ))}
          </select>
        </label>
        {!editing && knownModels.length > 0 ? (
          <div className="models-field">
            <label>
              Kind of model
              <select
                onChange={(event) => {
                  setKind(event.target.value as ModelKind);
                  setChoice('');
                }}
                value={kind}
              >
                {MODEL_KINDS.map((entry) => (
                  <option key={entry.value} value={entry.value}>
                    {entry.label} ({knownModels.filter((model) => model.kind === entry.value).length})
                  </option>
                ))}
              </select>
            </label>
            <small className="workbench-hint">
              Grouped by what the model’s name says it is for. WAOOAW conversations use chat and writing models.
            </small>
          </div>
        ) : null}
        {!editing && knownModels.length > 0 ? (
          <div className="models-field">
            <label>
              Known model
              <select onChange={(event) => chooseKnown(event.target.value)} value={choice}>
                <option value="">I will type it myself</option>
                {kindModels.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.label}
                  </option>
                ))}
              </select>
            </label>
            <small className="workbench-hint">
              {chosen?.reviewed
                ? `Filled from the provider's published documentation (${chosen.reviewed.source}), read on ${chosen.reviewed.checkedOn}. Check it, change anything, then add.`
                : chosen
                  ? 'Name, version and address are filled from the provider’s live list. It lists no price, so set the cost level yourself.'
                  : live.models
                    ? `This is ${provider?.displayName ?? 'the provider'}’s own list, read just now. Pick one to fill the form; you can still change it.`
                    : live.note ||
                      'Pick one to fill the name, version, address, cost level and cost note. You can still change them.'}
            </small>
          </div>
        ) : null}
        <label>
          Name
          <input
            maxLength={80}
            onChange={(event) => set('displayName', event.target.value)}
            required
            value={draft.displayName}
          />
        </label>
        <label>
          Version
          <input
            maxLength={40}
            onChange={(event) => set('version', event.target.value)}
            required
            value={draft.version}
          />
        </label>
        <label>
          Endpoint address (optional, https)
          <input
            inputMode="url"
            maxLength={500}
            onChange={(event) => set('endpointUrl', event.target.value)}
            placeholder="https://"
            value={draft.endpointUrl}
          />
        </label>
        <div className="models-field">
          <label>
            Cost level
            <select onChange={(event) => set('costTier', event.target.value as CostTier)} value={draft.costTier}>
              {COST_TIERS.map((entry) => (
                <option key={entry.value} value={entry.value}>
                  {entry.label}
                </option>
              ))}
            </select>
          </label>
          <small className="workbench-hint">{tierHint}</small>
        </div>
        <label>
          Cost guidance shown to customers (optional)
          <input maxLength={240} onChange={(event) => set('guidance', event.target.value)} value={draft.guidance} />
        </label>
        <label className="models-check">
          <input checked={draft.enabled} onChange={(event) => set('enabled', event.target.checked)} type="checkbox" />
          Switched on (customers can see it)
        </label>
        <label className="models-check">
          <input
            checked={draft.trialDefault}
            onChange={(event) => set('trialDefault', event.target.checked)}
            type="checkbox"
          />
          Default for a free Trial (only one model can be)
        </label>
        <div className="command-row">
          <button className="primary-link" disabled={busy || llmProviders.length === 0} type="submit">
            {editing ? 'Save model' : 'Add model'}
          </button>
          {editing ? (
            <button className="secondary-link" onClick={reset} type="button">
              Cancel
            </button>
          ) : null}
        </div>
        {llmProviders.length === 0 ? (
          <p className="workbench-hint">Add a language model provider on the Providers list first.</p>
        ) : null}
      </form>
    </div>
  );
}
