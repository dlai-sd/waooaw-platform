'use client';

// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R004
// Implements: architecture/reference/ux/customer-portal-layout-choices-amendment.md M6
// Constitutional basis: C-001 (Human Override), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { X } from 'lucide-react';
import { useEffect, useId, useRef, type KeyboardEvent, type ReactNode } from 'react';
import { useLayoutChoice } from '@/components/shell/LayoutChoice';

const focusable =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled])';

// One place to edit a record. The markup is the same whatever the person chose; the stylesheet shows it as a side panel,
// a pop-up or in place below the list. Focus moves in, Escape closes, and focus returns to what opened it.
export function EditSurface({
  children,
  closeLabel = 'Close',
  onClose,
  title,
}: {
  children: ReactNode;
  closeLabel?: string;
  onClose: () => void;
  title: string;
}) {
  const { edit } = useLayoutChoice();
  const titleId = useId();
  const surface = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    heading.current?.focus();
    return () => {
      if (opener?.isConnected) opener.focus();
    };
  }, []);

  function onKeyDown(event: KeyboardEvent<HTMLDialogElement>) {
    if (event.key === 'Escape') {
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key !== 'Tab' || edit !== 'modal') return;
    const items = [...(surface.current?.querySelectorAll<HTMLElement>(focusable) ?? [])];
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (event.shiftKey && (document.activeElement === first || document.activeElement === heading.current)) {
      last.focus();
      event.preventDefault();
    } else if (!event.shiftKey && document.activeElement === last) {
      first.focus();
      event.preventDefault();
    }
  }

  return (
    <dialog
      aria-labelledby={titleId}
      aria-modal={edit === 'modal' ? true : undefined}
      className="edit-surface"
      data-edit={edit}
      onKeyDown={onKeyDown}
      open
      ref={surface}
    >
      <div className="edit-surface-head">
        <h2 className="edit-surface-title" id={titleId} ref={heading} tabIndex={-1}>
          {title}
        </h2>
        <button aria-label={closeLabel} className="icon-command" onClick={onClose} type="button">
          <X aria-hidden="true" size={18} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
