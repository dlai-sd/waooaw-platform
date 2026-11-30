// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011
// Constitutional basis: C-023, C-049, C-059, C-063, C-088

import Link from 'next/link';
import { notFound } from 'next/navigation';
import { FounderPageFrame } from '@/components/admin/money/FounderPageFrame';
import { SaleDetail } from '@/components/admin/sales/SaleDetail';
import type { HireDetail } from '@/lib/api/founder';
import { founderRead, requireFounderPage } from '@/lib/api/founder-server';

type Props = { params: Promise<{ relationshipId: string }> };

export default async function SalePage({ params }: Props) {
  const { relationshipId } = await params;
  const { accessToken } = await requireFounderPage();
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(relationshipId)) notFound();
  const detail = await founderRead<HireDetail>(accessToken, `sales/${relationshipId}`);
  if (!detail.ok && detail.status === 404) notFound();
  return (
    <FounderPageFrame current="/admin/sales" intro="One hire, its invoices and its events." title="Hire">
      <p>
        <Link className="secondary-link" href="/admin/sales">
          Back to all hires
        </Link>
      </p>
      {detail.ok ? (
        <SaleDetail detail={detail.data} />
      ) : (
        <p className="workbench-message workbench-message-error" role="alert">
          <strong>Error:</strong> The billing service could not be reached, so this hire cannot be shown. Try again
          shortly.
        </p>
      )}
    </FounderPageFrame>
  );
}
