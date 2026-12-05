'use client';

// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R005
// Constitutional basis: C-048, C-049, C-051, C-059
// The customer's view of the models the Founder has switched on, with a plain cost level for each. The choice is a
// preference kept in the browser; chat keeps the platform's standard model until routing by this list is switched on,
// and the picker says so. A task is never run on a model below the quality it needs, whatever is chosen here.

import { Cpu } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

type PickerModel = {
  modelId: string;
  displayName: string;
  version: string;
  costTier: 'FREE' | 'LOW' | 'MEDIUM' | 'HIGH';
  guidance?: string | null;
  trialDefault?: boolean;
};

const TIER_WORDS: Record<PickerModel['costTier'], string> = {
  FREE: 'Free',
  LOW: 'Low cost',
  MEDIUM: 'Medium cost',
  HIGH: 'High cost',
};
const CHOICE_KEY = 'waooaw:model-choice';

export function ModelPicker() {
  const [models, setModels] = useState<PickerModel[]>([]);
  const [open, setOpen] = useState(false);
  const [choice, setChoice] = useState<string | null>(null);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setChoice(localStorage.getItem(CHOICE_KEY));
    let active = true;
    try {
      void fetch('/api/models', { cache: 'no-store' })
        .then(async (response) => (response.ok ? ((await response.json()) as unknown) : null))
        .then((body) => {
          const list = Array.isArray(body) ? body : ((body as { items?: unknown } | null)?.items ?? []);
          if (active && Array.isArray(list)) setModels(list as PickerModel[]);
        })
        .catch(() => undefined);
    } catch {
      // No model list is shown when it cannot be read; nothing else depends on it.
    }
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!open) return;
    const close = (event: Event) => {
      if (event instanceof KeyboardEvent ? event.key === 'Escape' : !root.current?.contains(event.target as Node))
        setOpen(false);
    };
    document.addEventListener('keydown', close);
    document.addEventListener('pointerdown', close);
    return () => {
      document.removeEventListener('keydown', close);
      document.removeEventListener('pointerdown', close);
    };
  }, [open]);

  if (models.length === 0) return null;
  const chosen = models.find((model) => model.modelId === choice) ?? models.find((model) => model.trialDefault);

  return (
    <div className="model-picker" ref={root}>
      <button
        aria-expanded={open}
        aria-haspopup="true"
        className="model-picker-button"
        onClick={() => setOpen((current) => !current)}
        type="button"
      >
        <Cpu aria-hidden="true" size={18} />
        <span>{chosen ? `${chosen.displayName} · ${TIER_WORDS[chosen.costTier]}` : 'Models'}</span>
      </button>
      {open ? (
        <div className="model-picker-menu">
          <ul aria-label="Models" className="model-picker-list">
            {models.map((model) => (
              <li key={model.modelId}>
                <button
                  aria-pressed={chosen?.modelId === model.modelId}
                  onClick={() => {
                    localStorage.setItem(CHOICE_KEY, model.modelId);
                    setChoice(model.modelId);
                    setOpen(false);
                  }}
                  type="button"
                >
                  <span>
                    {model.displayName} <small>version {model.version}</small>
                  </span>
                  <small>
                    {TIER_WORDS[model.costTier]}
                    {model.trialDefault ? ' · starts a Trial' : ''}
                    {model.guidance ? ` · ${model.guidance}` : ''}
                  </small>
                </button>
              </li>
            ))}
          </ul>
          <p className="model-picker-note">
            Chat uses the platform&apos;s standard model for now. Your choice is kept for when models are switched on,
            and a task is never run on a model below the quality it needs.
          </p>
        </div>
      ) : null}
    </div>
  );
}
