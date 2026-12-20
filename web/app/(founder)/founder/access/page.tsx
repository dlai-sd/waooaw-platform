// Implements: work-contracts/WC-137-platform-access-and-environment-feature-settings.md WC137-R003, WC137-R004; work-contracts/WC-167-acceptance-demo-readiness.md WC167-R006
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-03
// Constitutional basis: C-009, C-023, C-059, C-063, C-065

import { AccessApprovals } from '@/components/admin/access/AccessApprovals';
import { FounderPage } from '@/components/founder/page-template';

export const dynamic = 'force-dynamic';

export default function FounderAccessPage() {
  return (
    <FounderPage
      className="providers-admin staff-access-page"
      intro="Approve or reject requests for staff roles and see who holds one. Every decision is recorded."
      title="Staff access"
    >
      <AccessApprovals />
    </FounderPage>
  );
}
