'use client';

// Implements: work-contracts/WC-148-founder-provider-credential-registry-screen.md WC148-R006
// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-023, C-059, C-063, C-083

import { useCallback, useEffect, useRef, useState } from 'react';
import { Breadcrumb } from '@/components/admin/master-detail/Breadcrumb';
import { providerCall } from '@/lib/provider-admin-call';
import { fallbackProvidersFrom, problemText, type ProviderSummary } from '@/lib/provider-admin-client';
import { findPendingStepUp } from '@/lib/step-up-resume';
import { AddProviderForm } from './AddProviderForm';
import { ModelsTab, modelsStepUpKey } from './ModelsTab';
import { ProviderList } from './ProviderList';
import { ProviderPanel } from './ProviderPanel';

type Props = { initialProviders: ProviderSummary[] };

// Screens that remember an interrupted action for one provider before the step-up sign-in.
const resumablePrefixes = ['providers.panel.', 'providers.answer.', 'providers.rollback.'];

// The list of providers, then one provider on its own page; the list is not shown beside it.
export function ProvidersWorkspace({ initialProviders }: Props) {
  const [providers, setProviders] = useState(initialProviders);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [userSelected, setUserSelected] = useState(false);
  const [refreshError, setRefreshError] = useState<string | null>(null);
  const [tab, setTab] = useState<'providers' | 'models'>('providers');
  const reopened = useRef(false);

  // After the step-up sign-in the page reloads on the list; reopen the provider whose action was interrupted.
  useEffect(() => {
    if (reopened.current) return;
    reopened.current = true;
    if (findPendingStepUp(modelsStepUpKey)) {
      setTab('models');
      return;
    }
    for (const prefix of resumablePrefixes) {
      const providerId = findPendingStepUp<{ providerId?: unknown } | null>(prefix)?.payload?.providerId;
      if (typeof providerId === 'string' && providers.some((provider) => provider.id === providerId)) {
        setSelectedId(providerId);
        return;
      }
    }
  }, [providers]);

  const refresh = useCallback(async () => {
    const result = await providerCall<ProviderSummary[]>('GET', '');
    if (result.ok && Array.isArray(result.data)) {
      setProviders(result.data);
      setRefreshError(null);
    } else {
      setRefreshError(
        `The provider list could not be refreshed. ${result.ok ? '' : problemText(result.problem)} Reload the page to see the latest status.`
      );
    }
  }, []);

  const selected = providers.find((provider) => provider.id === selectedId) ?? null;
  const errorNote = refreshError ? (
    <p className="workbench-message workbench-message-error" role="alert">
      {refreshError}
    </p>
  ) : null;

  if (selected) {
    return (
      <div className="workbench-stack">
        <Breadcrumb
          trail={[{ label: 'Providers', onSelect: () => setSelectedId(null) }, { label: selected.displayName }]}
        />
        {errorNote}
        <ProviderPanel
          focusOnMount={userSelected}
          fallbackCandidates={fallbackProvidersFrom(providers, selected.id)}
          key={selected.id}
          onChanged={() => void refresh()}
          provider={selected}
        />
      </div>
    );
  }

  return (
    <div className="workbench-stack">
      <div aria-label="Providers sections" className="providers-tabs" role="tablist">
        {(['providers', 'models'] as const).map((entry) => (
          <button
            aria-selected={tab === entry}
            className="providers-tab"
            key={entry}
            onClick={() => setTab(entry)}
            role="tab"
            type="button"
          >
            {entry === 'providers' ? 'Providers' : 'Models'}
          </button>
        ))}
      </div>
      {tab === 'models' ? <ModelsTab providers={providers} /> : null}
      {tab === 'providers' ? (
        <>
          {errorNote}
          <p className="workbench-hint">
            {providers.length === 0
              ? 'No providers are registered yet. Add one to get started.'
              : 'Select a provider to test and save its value, or to roll back to an earlier version.'}
          </p>
          <ProviderList
            onSelect={(id) => {
              setSelectedId(id);
              setUserSelected(true);
            }}
            providers={providers}
            selectedId={selectedId}
          />
          <AddProviderForm
            onCreated={(provider) => {
              setProviders((current) => [...current.filter((entry) => entry.id !== provider.id), provider]);
              setSelectedId(provider.id);
              setUserSelected(true);
            }}
          />
        </>
      ) : null}
    </div>
  );
}
