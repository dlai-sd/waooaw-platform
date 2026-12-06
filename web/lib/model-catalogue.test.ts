// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-049, C-059
import { MODEL_CATALOGUE, costTierForUsd, draftFromCatalogue, modelKindOf, modelsFor } from './model-catalogue';

describe('the model catalogue the Founder picks from', () => {
  it('fits every field of a model row, names its source and carries no secret', () => {
    for (const model of MODEL_CATALOGUE) {
      expect(model.displayName.length).toBeLessThanOrEqual(80);
      expect(model.id.length).toBeLessThanOrEqual(40);
      expect(model.guidance.length).toBeLessThanOrEqual(240);
      expect(model.endpointUrl).toMatch(/^https:\/\//);
      expect(model.endpointUrl.length).toBeLessThanOrEqual(500);
      expect(model.source).toMatch(/^https:\/\//);
      expect(model.checkedOn).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      expect(JSON.stringify(model)).not.toMatch(/api[_-]?key|secret|bearer|sk-/i);
    }
  });

  it('sets the cost level from the listed price by one rule, never by hand', () => {
    expect(costTierForUsd(0.5)).toBe('LOW');
    expect(costTierForUsd(3)).toBe('LOW');
    expect(costTierForUsd(10)).toBe('MEDIUM');
    expect(costTierForUsd(15)).toBe('MEDIUM');
    expect(costTierForUsd(20)).toBe('HIGH');
    expect(MODEL_CATALOGUE.filter((entry) => entry.costTier === 'FREE')).toEqual([]);
    for (const model of MODEL_CATALOGUE.filter((entry) => entry.currency === 'USD')) {
      expect(model.costTier).toBe(costTierForUsd(model.outputPerMillion));
      expect(model.guidance).toContain(`$${model.inputPerMillion} in, $${model.outputPerMillion} out`);
    }
  });

  it('groups models by what their id says they are for, and takes the rest as chat and writing', () => {
    const kinds = (ids: string[]) => ids.map(modelKindOf);

    expect(
      kinds(['gemini-2.5-flash', 'gemini-4-hydrogen', 'gemma-4', 'gpt-6-luna', 'claude-haiku-5-5', 'grok-4.3'])
    ).toEqual(Array(6).fill('TEXT'));
    expect(kinds(['gemini-3.1-flash-image', 'gemini-3-pro-image-preview', 'gpt-image-1'])).toEqual(
      Array(3).fill('IMAGE')
    );
    expect(
      kinds([
        'gemini-2.5-flash-preview-tts',
        'gemini-4-live',
        'gemini-4-live-translate',
        'gemini-2.5-flash-native-audio',
        'whisper-1',
      ])
    ).toEqual(Array(5).fill('VOICE'));
    expect(
      kinds(['antigravity-preview-05-2026', 'deep-research-preview-04-2026', 'gemini-2.5-computer-use-preview-10-2025'])
    ).toEqual(Array(3).fill('AGENT'));
    expect(kinds(['gemini-embedding-2', 'text-embedding-3'])).toEqual(['EMBEDDING', 'EMBEDDING']);
    expect(kinds(['veo-3', 'lyria-3'])).toEqual(['VIDEO', 'OTHER']);
  });

  it('keeps every reviewed model in the chat and writing group and notes a listed free tier without changing its level', () => {
    expect(MODEL_CATALOGUE.every((model) => modelKindOf(model.id) === 'TEXT')).toBe(true);
    const hydrogen = MODEL_CATALOGUE.find((model) => model.id === 'gemini-4-hydrogen');
    expect(hydrogen?.costTier).toBe('MEDIUM');
    expect(hydrogen?.guidance).toContain('limited free tier');
    expect(MODEL_CATALOGUE.find((model) => model.id === 'gemini-4-carbon')?.guidance).not.toContain('free tier');
  });

  it('offers Grok and the other providers, and puts the provider id in the Version field', () => {
    expect(modelsFor('xai').map((model) => model.id)).toEqual(['grok-4.3', 'grok-4.7']);
    expect(modelsFor('anthropic').length).toBeGreaterThan(0);
    expect(modelsFor('nobody')).toEqual([]);
    const filled = draftFromCatalogue(modelsFor('anthropic')[0]);
    expect(filled.version).toBe(modelsFor('anthropic')[0].id);
  });
});
