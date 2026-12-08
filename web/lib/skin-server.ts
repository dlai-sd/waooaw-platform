// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R004, WC201-R005
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { cookies } from 'next/headers';
import {
  type Appearance,
  densityCookieName,
  motionCookieName,
  paletteCookieName,
  paletteStyle,
  parsePalette,
  resolveDensity,
  resolveReduceMotion,
  resolveSkin,
  skinCookieName,
  resolveLayout,
} from './skin';
import { resolveTheme } from './preferences';

export async function getRequestAppearance(): Promise<Appearance & { style: Record<string, string> }> {
  const store = await cookies();
  const skin = resolveSkin(store.get(skinCookieName)?.value);
  const palette = parsePalette(store.get(paletteCookieName)?.value);
  const theme = resolveTheme(store.get('waooaw-theme')?.value);
  const density = resolveDensity(store.get(densityCookieName)?.value);
  const reduceMotion = resolveReduceMotion(store.get(motionCookieName)?.value);
  const layout = resolveLayout((name) => store.get(name)?.value);
  return { skin, palette, theme, density, reduceMotion, layout, style: paletteStyle(palette, theme) };
}
