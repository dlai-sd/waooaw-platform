// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { cookies } from 'next/headers';
import { type Appearance, paletteCookieName, parsePalette, paletteStyle, resolveSkin, skinCookieName } from './skin';
import { resolveTheme } from './preferences';

export async function getRequestAppearance(): Promise<Appearance & { style: Record<string, string> }> {
  const store = await cookies();
  const skin = resolveSkin(store.get(skinCookieName)?.value);
  const palette = parsePalette(store.get(paletteCookieName)?.value);
  const theme = resolveTheme(store.get('waooaw-theme')?.value);
  return { skin, palette, theme, style: paletteStyle(palette, theme) };
}
