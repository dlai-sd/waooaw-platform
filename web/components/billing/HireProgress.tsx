'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R003
// Constitutional basis: C-023, C-049, C-059

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import styles from './billing.module.css';

interface Props {
  state: string;
  agentName: string;
  skillsChosen: number;
  contractAccepted: boolean;
}

const COMPLETING = new Set(['CONTRACT_ACCEPTED_PENDING_PAYMENT', 'ACTIVATION_PENDING']);
const REFRESH_MILLISECONDS = 5000;
const REFRESH_LIMIT = 36;

/** After payment: what is happening and what is still needed, in plain words, never a blank page. */
export function HireProgress({ state, agentName, skillsChosen, contractAccepted }: Props) {
  const router = useRouter();
  const completing = COMPLETING.has(state);
  const [waited, setWaited] = useState(0);

  useEffect(() => {
    if (!completing) return;
    const timer = setInterval(() => {
      setWaited((count) => count + 1);
      router.refresh();
    }, REFRESH_MILLISECONDS);
    return () => clearInterval(timer);
  }, [completing, router]);

  const accepted = contractAccepted || completing;
  const slow = completing && waited >= REFRESH_LIMIT;
  const lead =
    state === 'ACTIVATION_PENDING'
      ? `We are completing your Hire. Your payment is received and ${agentName}'s workspace is being prepared. This usually takes about a minute, and this page updates by itself.`
      : state === 'CONTRACT_ACCEPTED_PENDING_PAYMENT'
        ? `We are completing your Hire. Your agreement is accepted and we are starting ${agentName}. If you have already paid, you do not need to pay again.`
        : `Your Hire of ${agentName} needs the steps below before it can start.`;
  return (
    <section aria-labelledby="hire-state-title" className={styles.card} data-hire-state={state}>
      <h2 id="hire-state-title">{completing ? 'We are completing your Hire' : `Setting up ${agentName}`}</h2>
      <output>{lead}</output>
      {slow ? (
        <p role="alert">
          This is taking longer than usual. Your payment is safe and you do not need to pay again. Please refresh this
          page in a few minutes.
        </p>
      ) : null}
      <h3>What is still needed</h3>
      <ol className={styles.notes}>
        <li data-done={skillsChosen > 0}>
          {skillsChosen > 0
            ? `Skills: you chose ${skillsChosen} ${skillsChosen === 1 ? 'skill' : 'skills'} for ${agentName}.`
            : `Skills: choose what ${agentName} should do for you.`}
        </li>
        <li data-done={accepted}>
          {accepted
            ? 'Employment agreement: accepted.'
            : 'Employment agreement: read it and accept it so we can start the work.'}
        </li>
        <li data-done={false}>
          Connections: when you are ready, <Link href="/connections">connect your Facebook Page</Link> so {agentName}{' '}
          can publish what you approve.
        </li>
      </ol>
    </section>
  );
}
