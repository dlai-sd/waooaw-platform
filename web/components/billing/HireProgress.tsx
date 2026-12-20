'use client';

// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R003
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R005
// Constitutional basis: C-023, C-049, C-059
// Constitutional basis: C-059, C-063, C-101

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { fillPage, pageCopy } from '@/lib/page-i18n';
import styles from './billing.module.css';

interface Props {
  state: string;
  agentName: string;
  skillsChosen: number;
  contractAccepted: boolean;
  locale?: string;
}

const COMPLETING = new Set(['CONTRACT_ACCEPTED_PENDING_PAYMENT', 'ACTIVATION_PENDING']);
const REFRESH_MILLISECONDS = 5000;
const REFRESH_LIMIT = 36;

/** After payment: what is happening and what is still needed, in plain words, never a blank page. */
export function HireProgress({ state, agentName, skillsChosen, contractAccepted, locale }: Props) {
  const text = pageCopy(locale);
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
  const agent = { agent: agentName };
  const lead =
    state === 'ACTIVATION_PENDING'
      ? fillPage(text.hireLeadActivation, agent)
      : state === 'CONTRACT_ACCEPTED_PENDING_PAYMENT'
        ? fillPage(text.hireLeadAccepted, agent)
        : fillPage(text.hireLeadNeeds, agent);
  return (
    <section aria-labelledby="hire-state-title" className={styles.card} data-hire-state={state}>
      <h2 id="hire-state-title">{completing ? text.hireCompletingTitle : fillPage(text.hireSettingUp, agent)}</h2>
      <output>{lead}</output>
      {slow ? <p role="alert">{text.hireSlow}</p> : null}
      <h3>{text.hireStillNeeded}</h3>
      <ol className={styles.notes}>
        <li data-done={skillsChosen > 0}>
          {skillsChosen > 0
            ? fillPage(text.hireSkillsChosen, {
                agent: agentName,
                count: skillsChosen,
                skillWord: skillsChosen === 1 ? text.hireSkillOne : text.hireSkillMany,
              })
            : fillPage(text.hireSkillsChoose, agent)}
        </li>
        <li data-done={accepted}>{accepted ? text.hireAgreementAccepted : text.hireAgreementNeeded}</li>
        <li data-done={false}>
          {text.hireConnectionsLead} <Link href="/connections">{text.hireConnectionsLink}</Link>{' '}
          {fillPage(text.hireConnectionsTail, agent)}
        </li>
      </ol>
    </section>
  );
}
