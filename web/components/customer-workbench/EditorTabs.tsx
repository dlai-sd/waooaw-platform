'use client';

// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R018
// Constitutional basis: C-001, C-042, C-063

import { X } from 'lucide-react';
import { useState, type KeyboardEvent } from 'react';

export type EditorTab = { id: string; file: string; dirty: boolean };

// Open files as tabs: the file name, a mark when the text has unsaved changes, and a close button. Closing a file with
// unsaved changes asks first, in words, so nothing the customer typed is thrown away by a stray click.
export function EditorTabs({
  tabs,
  activeId,
  onSelect,
  onClose,
}: {
  tabs: EditorTab[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onClose: (id: string) => void;
}) {
  const [asking, setAsking] = useState<string | null>(null);
  if (tabs.length === 0) return null;
  const closing = tabs.find((tab) => tab.id === asking);

  function request(tab: EditorTab) {
    if (tab.dirty) setAsking(tab.id);
    else onClose(tab.id);
  }
  function onKeyDown(event: KeyboardEvent, index: number) {
    if (event.key === 'Delete') {
      event.preventDefault();
      request(tabs[index]);
      return;
    }
    const next =
      event.key === 'ArrowRight'
        ? Math.min(tabs.length - 1, index + 1)
        : event.key === 'ArrowLeft'
          ? Math.max(0, index - 1)
          : null;
    if (next === null) return;
    event.preventDefault();
    onSelect(tabs[next].id);
  }

  return (
    <div className="wb-tabs-wrap">
      <div aria-label="Open files" className="wb-tabs" role="tablist">
        {tabs.map((tab, index) => (
          <span className="wb-tab-item" data-active={tab.id === activeId ? 'true' : 'false'} key={tab.id}>
            <button
              aria-selected={tab.id === activeId}
              className="wb-tab"
              onClick={() => onSelect(tab.id)}
              onKeyDown={(event) => onKeyDown(event, index)}
              role="tab"
              tabIndex={tab.id === activeId ? 0 : -1}
              type="button"
            >
              {tab.file}
              {tab.dirty ? (
                <span className="wb-tab-dot" title="Unsaved changes">
                  {' '}
                  ●
                </span>
              ) : null}
              {tab.dirty ? <span className="wb-visually-hidden"> (unsaved changes)</span> : null}
            </button>
            <button
              aria-label={`Close ${tab.file}`}
              className="wb-tab-close"
              onClick={() => request(tab)}
              type="button"
            >
              <X aria-hidden="true" size={14} />
            </button>
          </span>
        ))}
      </div>
      {closing ? (
        <p className="wb-notice" role="alert">
          Close {closing.file} and lose your changes?{' '}
          <button
            className="wb-link"
            onClick={() => {
              setAsking(null);
              onClose(closing.id);
            }}
            type="button"
          >
            Close and lose changes
          </button>{' '}
          <button className="wb-link" onClick={() => setAsking(null)} type="button">
            Keep editing
          </button>
        </p>
      ) : null}
    </div>
  );
}
