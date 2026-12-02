// Implements: work-contracts/WC-078-public-acquisition-experience-plan.md §Theme Rules
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

export const themeConfig = {
  brandBlue: '#1A66C2',
  brandGreen: '#3DAD35',
  brandOrange: '#F7941D',
  brandNavy: '#1E3352',
  // WC-193 (amendments A2, A3): used only on logged-out public surfaces.
  cta: { midnight: '#FF9F1C', light: '#B45F00' },
  sector: {
    marketing: { midnight: '#6AA8FF', light: '#1A66C2' },
    farming: { midnight: '#6CD55A', light: '#1B6B17' },
    learning: { midnight: '#2DD4BF', light: '#0F766E' },
    markets: { midnight: '#B79CFF', light: '#5B3FB0' },
  },
  radius: { compact: '4px', control: '8px' },
  duration: { fast: '150ms', normal: '250ms', deliberate: '400ms' },
} as const;
