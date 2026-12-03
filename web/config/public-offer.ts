// Implements: work-contracts/WC-193-public-home-page-midnight-template.md WC193-R007
// Constitutional basis: C-002 (Evidence Integrity), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

// The public price teaser. A teaser is not a quote: it names the professional, the starting amount and that GST is included.
export const publicOfferConfig = {
  professionalSlug: 'digital-marketing',
  fromAmountInr: 2000,
  period: 'month',
  gstIncluded: true,
} as const;

export function formatPublicOffer(
  offer: { fromAmountInr: number; period: string; gstIncluded: boolean } = publicOfferConfig
) {
  const amount = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(offer.fromAmountInr);
  return { amount: `From ${amount}`, detail: `/${offer.period}${offer.gstIncluded ? ' \u00b7 GST included' : ''}` };
}
