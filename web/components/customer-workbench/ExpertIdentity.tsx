'use client';

// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003, WC205-R012
// Constitutional basis: C-042, C-059
// The professional's portrait, cut from the family picture (head, neck and collar), and the identity line that always shows
// the name the customer chose beside the profession, so a name never hides what the professional is.

import { AVATAR_PATH, useExpert } from '@/lib/workbench/expert';
import { useExperienceCopy } from '@/lib/workbench/experience-copy';

export function ExpertAvatar({ size = 40 }: { size?: number }) {
  const copy = useExperienceCopy();
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      alt={copy.avatarAlt}
      className="expert-avatar"
      height={size}
      src={AVATAR_PATH}
      style={{ inlineSize: size, blockSize: size }}
      width={size}
    />
  );
}

export function ExpertIdentity({ size = 40 }: { size?: number }) {
  const copy = useExperienceCopy();
  const { name } = useExpert();
  return (
    <div className="expert-identity">
      <ExpertAvatar size={size} />
      <div>
        <strong className="expert-name">{name}</strong>
        <small className="expert-profession">{copy.professionDefault}</small>
      </div>
    </div>
  );
}
