'use client';

// Implements: architecture/reference/ux/public-home-theme-amendment.md (A2, A10, A11); work-contracts/WC-193-public-home-page-midnight-template.md WC193-R001, R008
// Implements: architecture/reference/ux/constitutional-ux-vocabulary.md §6.1 (Login stays in the header on compact screens)
// Constitutional basis: C-059 (Implementation Traceability)

import { Menu, X } from 'lucide-react';
import Link from 'next/link';
import { useState } from 'react';
import type { Messages } from '@/lib/i18n';
import { publicChromeText } from '@/lib/public-home-content';
import { Brand } from './Brand';
import { ExperienceControls } from './ExperienceControls';
import { HeaderScrollState } from './HeaderScrollState';

export function PublicHeader({
  links,
  messages,
}: {
  links: readonly { href: string; label: string }[];
  messages: Messages;
}) {
  const [open, setOpen] = useState(false);
  return (
    <header className="pm-header">
      <HeaderScrollState />
      <div className="pm-wrap pm-header-row">
        <Brand />
        <div className="pm-menu" data-open={open} id="pm-menu">
          <nav aria-label={messages.publicNavigation}>
            {links.map((link) => (
              <a href={link.href} key={link.href} onClick={() => setOpen(false)}>
                {link.label}
              </a>
            ))}
          </nav>
          <ExperienceControls messages={messages} />
        </div>
        <div className="pm-header-actions">
          <Link className="pm-btn pm-btn-ghost" href="/login">
            {messages.login}
          </Link>
          <Link className="pm-btn pm-btn-cta" href="/register">
            {messages.register}
          </Link>
          <button
            aria-controls="pm-menu"
            aria-expanded={open}
            aria-label={open ? publicChromeText.closeMenu : publicChromeText.menu}
            className="pm-menu-button"
            onClick={() => setOpen((value) => !value)}
            type="button"
          >
            {open ? <X aria-hidden="true" size={24} /> : <Menu aria-hidden="true" size={24} />}
          </button>
        </div>
      </div>
    </header>
  );
}
