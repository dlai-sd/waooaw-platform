// Implements: work-contracts/WC-221-ai-native-trial-recovery.md F-07
// Constitutional basis: C-059 (Implementation Traceability)

import { redirect } from 'next/navigation';

// Sales and Money are one page now; the old address keeps working.
export default function MoneyRedirectPage() {
  redirect('/admin/sales-and-money/money');
}
