// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-049, C-051, C-059, C-063
// The models the Founder can pick from instead of typing. Every figure below was read from the provider's own published
// documentation on the date shown, and each entry names that source, so nothing here is invented. The Founder can still change
// any filled value before saving, and nothing here holds a key or changes how a chat is answered.

import type { CostTier } from '@/lib/model-admin-client';

export type CatalogueModel = {
  /** The provider's own model id; it is what the Version field holds. */
  id: string;
  displayName: string;
  providerName: string;
  /** The provider's API address (a base address; https). */
  endpointUrl: string;
  currency: 'USD' | 'INR';
  /** Price per million tokens, as the provider lists it, for a standard short prompt. */
  inputPerMillion: number;
  outputPerMillion: number;
  costTier: CostTier;
  /** One line shown to customers, at most 240 characters. */
  guidance: string;
  source: string;
  checkedOn: string;
};

// Cost level by output price per million tokens, in US dollars: Low up to 3, Medium up to 15, High above. Free is for a free tier
// or a model the Founder hosts, which no provider price list states, so no catalogue entry is Free.
export function costTierForUsd(outputPerMillion: number): CostTier {
  if (outputPerMillion <= 3) return 'LOW';
  if (outputPerMillion <= 15) return 'MEDIUM';
  return 'HIGH';
}

const CHECKED = '2026-12-06';
const ANTHROPIC = 'https://platform.claude.com/docs/en/models/overview';
const OPENAI = 'https://developers.openai.com/api/docs/pricing';
const XAI = 'https://docs.grok.com/developers/models';
const GOOGLE = 'https://aistudio.google.com/docs/pricing';
const SARVAM = 'https://docs.sarvam.ai/api/getting-started/pricing';

const usd = (
  providerName: string,
  endpointUrl: string,
  source: string,
  id: string,
  displayName: string,
  inputPerMillion: number,
  outputPerMillion: number,
  note: string
): CatalogueModel => ({
  id,
  displayName,
  providerName,
  endpointUrl,
  currency: 'USD',
  inputPerMillion,
  outputPerMillion,
  costTier: costTierForUsd(outputPerMillion),
  guidance: `${note} Provider price: $${inputPerMillion} in, $${outputPerMillion} out per million tokens.`,
  source,
  checkedOn: CHECKED,
});

export const MODEL_CATALOGUE: CatalogueModel[] = [
  usd(
    'anthropic',
    'https://api.anthropic.com/v1',
    ANTHROPIC,
    'claude-haiku-5-5',
    'Claude Haiku 5.5',
    0.1,
    0.5,
    'Fastest; for high-volume, quick tasks.'
  ),
  usd(
    'anthropic',
    'https://api.anthropic.com/v1',
    ANTHROPIC,
    'claude-sonnet-5-5',
    'Claude Sonnet 5.5',
    2,
    10,
    'Speed and quality together; a good default.'
  ),
  usd(
    'anthropic',
    'https://api.anthropic.com/v1',
    ANTHROPIC,
    'claude-opus-5-5',
    'Claude Opus 5.5',
    4,
    20,
    'For long, demanding work.'
  ),
  usd(
    'anthropic',
    'https://api.anthropic.com/v1',
    ANTHROPIC,
    'claude-fable-5-2',
    'Claude Fable 5.2',
    8,
    40,
    'Strongest reasoning; for the hardest work.'
  ),
  usd(
    'openai',
    'https://api.openai.com/v1',
    OPENAI,
    'gpt-6-luna',
    'GPT-6 Luna',
    0.1,
    0.5,
    'Lowest cost; for simple, quick tasks.'
  ),
  usd(
    'openai',
    'https://api.openai.com/v1',
    OPENAI,
    'gpt-6.1-terra',
    'GPT-6.1 Terra',
    1,
    5,
    'Balanced cost and quality.'
  ),
  usd('openai', 'https://api.openai.com/v1', OPENAI, 'gpt-6.2-sol', 'GPT-6.2 Sol', 2, 10, 'Strong all-round model.'),
  usd(
    'openai',
    'https://api.openai.com/v1',
    OPENAI,
    'gpt-6.2-astra',
    'GPT-6.2 Astra',
    8,
    40,
    'Top quality; for the hardest work.'
  ),
  usd('xai', 'https://api.x.ai/v1', XAI, 'grok-4.3', 'Grok 4.3', 1.25, 2.5, 'Low cost with a long context.'),
  usd('xai', 'https://api.x.ai/v1', XAI, 'grok-4.7', 'Grok 4.7', 2, 6, "The provider's most capable Grok model."),
  usd(
    'google',
    'https://generativelanguage.googleapis.com/v1beta',
    GOOGLE,
    'gemini-4-carbon',
    'Gemini 4 Carbon',
    4,
    20,
    'Strongest Gemini reasoning; paid tier only.'
  ),
  {
    // The one entry with a provider-published free tier: free of charge with limited rates, and Google may use free-tier content.
    ...usd(
      'google',
      'https://generativelanguage.googleapis.com/v1beta',
      GOOGLE,
      'gemini-4-hydrogen',
      'Gemini 4 Hydrogen',
      1.5,
      7.5,
      'Free tier with limited rates; Google may use free-tier content to improve its products.'
    ),
    costTier: 'FREE',
    guidance:
      'Free tier with rate limits; Google may use free-tier content to improve its products. Paid: $1.5 in, $7.5 out per million tokens.',
  },
  {
    id: 'sarvam-105b',
    displayName: 'Sarvam 105B',
    providerName: 'sarvam',
    endpointUrl: 'https://api.sarvam.ai',
    currency: 'INR',
    inputPerMillion: 10,
    outputPerMillion: 25,
    costTier: 'LOW',
    guidance:
      'Indian-language model. Provider price: ₹10 in, ₹25 out per million tokens (introductory pricing, to end of 2026).',
    source: SARVAM,
    checkedOn: CHECKED,
  },
];

export const modelsFor = (providerName: string | undefined): CatalogueModel[] =>
  MODEL_CATALOGUE.filter((model) => model.providerName === providerName);

/** What choosing a catalogue entry puts in the form: the Founder reads it, may change it, and then adds the model. */
export const draftFromCatalogue = (model: CatalogueModel) => ({
  displayName: model.displayName,
  version: model.id,
  endpointUrl: model.endpointUrl,
  costTier: model.costTier,
  guidance: model.guidance,
});

/** A model the provider itself lists right now (its id and, where it gives one, its name). */
export type LiveModel = { id: string; displayName: string | null };

export type KnownModel = {
  id: string;
  label: string;
  /** Present only when a reviewed entry with a published price matches this model id. */
  reviewed?: CatalogueModel;
  fill: Partial<ReturnType<typeof draftFromCatalogue>>;
};

// With a live list the provider decides which models exist; a reviewed entry adds the price and cost level for the same id.
// A live model with no reviewed entry fills name, version and address only, because a model list carries no price.
export function knownModelsFrom(providerName: string | undefined, live: LiveModel[] | null): KnownModel[] {
  const reviewed = modelsFor(providerName);
  if (live === null)
    return reviewed.map((model) => ({
      id: model.id,
      label: `${model.displayName} (${model.id})`,
      reviewed: model,
      fill: draftFromCatalogue(model),
    }));
  const endpointUrl = reviewed[0]?.endpointUrl;
  return live.map((entry) => {
    const match = reviewed.find((model) => model.id === entry.id);
    return {
      id: entry.id,
      label: `${match?.displayName ?? entry.displayName ?? entry.id} (${entry.id})`,
      reviewed: match,
      fill: match
        ? draftFromCatalogue(match)
        : {
            displayName: (entry.displayName ?? entry.id).slice(0, 80),
            version: entry.id,
            guidance: '',
            ...(endpointUrl ? { endpointUrl } : {}),
          },
    };
  });
}
