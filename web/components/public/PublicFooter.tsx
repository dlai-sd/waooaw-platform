// Implements: work-contracts/WC-078-public-acquisition-experience-plan.md §Approved Landing Composition (item 11)
// Implements: work-contracts/WC-193-public-home-page-midnight-template.md WC193-R001, R009
// Constitutional basis: C-059 (Implementation Traceability)

import { CookiePreferencesTrigger } from './CookiePreferencesTrigger';
import { siteConfig } from '@/config/site';

export function PublicFooter() {
  const legal = siteConfig.legalIdentity;
  return (
    <footer className="pm-footer">
      <div className="pm-wrap pm-footer-grid">
        <div className="pm-footer-brand">
          <strong>WAOOAW</strong>
          <p>Governed digital professionals. Visible scope. Reviewable work. Control remains yours.</p>
        </div>
        {siteConfig.footerGroups.map((group) => (
          <nav aria-label={group.label} key={group.label}>
            <strong>{group.label}</strong>
            {group.links.map((link) => (
              <a href={link.href} key={link.href}>
                {link.label}
              </a>
            ))}
            {group.label === 'Legal' ? <CookiePreferencesTrigger /> : null}
          </nav>
        ))}
        <div className="pm-footer-contact">
          <strong>Support</strong>
          <a href={`mailto:${siteConfig.contactEmail}`}>{siteConfig.contactEmail}</a>
          <small>{siteConfig.company}</small>
        </div>
      </div>
      <div className="pm-wrap pm-footer-bottom">
        <span>
          {'\u00a9'} {legal.copyrightYear} {siteConfig.company} {'\u00b7'} CIN: {legal.cin} {'\u00b7'}{' '}
          {legal.registeredLocality}
        </span>
        <span>Grievance Officer: {legal.grievanceOfficer}</span>
      </div>
    </footer>
  );
}
