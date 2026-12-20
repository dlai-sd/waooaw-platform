// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
// Constitutional basis: C-001, C-059, C-101

import { watermarkKey } from './watermark';

describe('the watermark icon of a tile (WC-221 J-07)', () => {
  it.each([
    ['fb', 'Facebook', 'facebook'],
    ['ig', 'Instagram', 'instagram'],
    ['yt', 'YouTube', 'youtube'],
    ['google', 'Google page', 'google'],
    ['wa', 'WhatsApp number', 'whatsapp'],
    ['site', 'Website', 'website'],
    ['where', 'Where we are', 'place'],
    ['serv', 'What we offer', 'offer'],
    ['who', 'Who they are', 'people'],
    ['name', 'Name', 'name'],
    ['kind', 'Kind of business', 'kind'],
  ])('chooses the icon for %s from the tile and not from a business type', (pieceId, label, key) => {
    expect(watermarkKey({ pieceId, label })).toBe(key);
  });

  it('falls back to the label for an id it does not know, and to a neutral icon for the rest', () => {
    expect(watermarkKey({ pieceId: 'x1', label: 'Our Facebook page' })).toBe('facebook');
    expect(watermarkKey({ pieceId: 'x2', label: 'Opening hours' })).toBe('neutral');
    expect(watermarkKey({ pieceId: 'constructor', label: 'Anything' })).toBe('neutral');
  });
});
