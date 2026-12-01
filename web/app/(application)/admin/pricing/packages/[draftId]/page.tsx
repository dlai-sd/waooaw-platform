// Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-05
// Constitutional basis: C-023, C-059, C-063, C-088

import { notFound } from 'next/navigation';
import { PackageWorkspace } from '@/components/admin/pricing/PackageWorkspace';
import { PricingPageFrame } from '@/components/admin/pricing/PricingPageFrame';
import type { PackageHireImpact } from '@/lib/api/founder';
import { founderRead } from '@/lib/api/founder-server';
import { loadCatalogue, loadVersion, requirePricingPage } from '@/lib/pricing-admin-pages';

type Props = {
  params: Promise<{ draftId: string }>;
  searchParams: Promise<{ tab?: string | string[]; authorize?: string | string[] }>;
};

export default async function PackageDraftPage({ params, searchParams }: Props) {
  const { draftId } = await params;
  const { tab, authorize } = await searchParams;
  const { accessToken, isFounder } = await requirePricingPage();
  const version = await loadVersion(accessToken, draftId);
  if (!version || version.kind !== 'PACKAGE') notFound();
  const catalogue = await loadCatalogue(accessToken, [version]);
  // Only the Founder can read whether a package is on sale; for anyone else the checklist says so.
  const impact =
    isFounder && version.state === 'EFFECTIVE'
      ? await founderRead<PackageHireImpact>(accessToken, `packages/${version.versionId}/hire-impact`)
      : null;
  return (
    <PricingPageFrame
      current="/admin/pricing/packages"
      intro={`${version.subjectKey}, version ${version.versionNo}, state ${version.state}.`}
      title="Package"
    >
      <PackageWorkspace
        catalogue={catalogue}
        initialTab={tab === 'review' || authorize === '1' ? 'review' : 'details'}
        isFounder={isFounder}
        onSale={impact?.ok ? impact.data.onSale : version.state === 'EFFECTIVE' ? null : false}
        openAuthorize={authorize === '1'}
        version={version}
      />
    </PricingPageFrame>
  );
}
