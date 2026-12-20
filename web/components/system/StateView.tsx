// Implements: architecture/reference/ux/hybrid-application-shell.md §Interaction and Failure Semantics
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)
// Constitutional basis: C-059, C-063, C-101

import { AlertTriangle, ArrowLeft, Inbox, LoaderCircle } from 'lucide-react';
import type { ReactNode } from 'react';

type StateKind = 'empty' | 'error' | 'forbidden' | 'loading' | 'not-found';
type StateViewProps = {
  actionHref?: string;
  // The back arrow belongs to actions that return to an earlier place; "Try again" or "Browse Marketplace" must not show it.
  back?: boolean;
  correlationId?: string;
  description: ReactNode;
  reasonCode?: string;
  // The word before a support reference; pages pass it in the owner's language.
  referenceLabel?: string;
  title: string;
} & ({ actionLabel?: never; kind: 'loading' } | { actionLabel: string; kind: Exclude<StateKind, 'loading'> });

const icons = {
  empty: Inbox,
  error: AlertTriangle,
  forbidden: AlertTriangle,
  loading: LoaderCircle,
  'not-found': AlertTriangle,
};

export function StateView(props: StateViewProps) {
  const { actionHref = '/', description, kind, title } = props;
  const Icon = icons[kind];
  return (
    <section
      className="state-view"
      aria-live={kind === 'loading' ? 'polite' : undefined}
      data-reason-code={props.reasonCode}
    >
      <Icon aria-hidden="true" className={kind === 'loading' ? 'spin' : undefined} size={32} />
      <h1>{title}</h1>
      <p>{description}</p>
      {props.correlationId ? (
        <p>
          {props.referenceLabel ?? 'Reference'}: {props.correlationId}
        </p>
      ) : null}
      {kind === 'loading' ? null : (
        <a href={actionHref}>
          {props.back ? <ArrowLeft aria-hidden="true" size={18} /> : null} {props.actionLabel}
        </a>
      )}
    </section>
  );
}
