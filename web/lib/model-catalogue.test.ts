// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
// Constitutional basis: C-049, C-059
import { MODEL_CATALOGUE, costTierForUsd, draftFromCatalogue, modelsFor } from './model-catalogue';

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
    expect(MODEL_CATALOGUE.filter((entry) => entry.costTier === 'FREE').map((entry) => entry.id)).toEqual([
      'gemini-4-hydrogen',
    ]);
    for (const model of MODEL_CATALOGUE.filter((entry) => entry.currency === 'USD' && entry.costTier !== 'FREE')) {
      expect(model.costTier).toBe(costTierForUsd(model.outputPerMillion));
      expect(model.guidance).toContain(`$${model.inputPerMillion} in, $${model.outputPerMillion} out`);
    }
  });

  it('offers Grok and the other providers, and puts the provider id in the Version field', () => {
    expect(modelsFor('xai').map((model) => model.id)).toEqual(['grok-4.3', 'grok-4.7']);
    expect(modelsFor('anthropic').length).toBeGreaterThan(0);
    expect(modelsFor('nobody')).toEqual([]);
    const filled = draftFromCatalogue(modelsFor('anthropic')[0]);
    expect(filled.version).toBe(modelsFor('anthropic')[0].id);
  });
});
