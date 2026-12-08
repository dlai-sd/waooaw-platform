// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R001, WC200-R003, WC200-R004, WC200-R005, WC200-R006
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R001, WC201-R003, WC201-R004, WC201-R005
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001
// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R005
// Implements: architecture/reference/ux/customer-portal-skin-amendment.md A1, A2, A3, A4, A6, A7
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import type { ThemePreference } from './preferences';

export const skinIds = ['pulse', 'classic', 'sunrise'] as const;
export type SkinId = (typeof skinIds)[number];
export const defaultSkin: SkinId = 'pulse';

// Skin names are brand names and are not translated.
export const skinNames: Record<SkinId, string> = { pulse: 'Calm Pulse', classic: 'Classic', sunrise: 'Sunrise' };

export const skinCookieName = 'waooaw-skin';
export const paletteCookieName = 'waooaw-palette';
export const densityCookieName = 'waooaw-density';
export const motionCookieName = 'waooaw-motion';

// WC202: four personal layout choices. Each is a cosmetic cookie; the first option is the default.
export const layoutOptions = {
  dock: ['right', 'bottom'],
  edit: ['panel', 'modal', 'inline'],
  voice: ['both', 'agent', 'guide'],
  sections: ['tabs', 'steps'],
} as const;
export type LayoutName = keyof typeof layoutOptions;
export type Layout = { [Name in LayoutName]: (typeof layoutOptions)[Name][number] };
export const layoutNames = Object.keys(layoutOptions) as LayoutName[];
export const defaultLayout: Layout = { dock: 'right', edit: 'panel', voice: 'both', sections: 'tabs' };

export function layoutCookieName(name: LayoutName): string {
  return `waooaw-${name}`;
}

// A cookie is customer-controlled input: an unknown or missing value is the default.
export function resolveLayout(read: (cookie: string) => string | undefined): Layout {
  const layout: Layout = { ...defaultLayout };
  for (const name of layoutNames) {
    const found = layoutOptions[name].find((option) => option === read(layoutCookieName(name)));
    if (found) (layout as Record<LayoutName, string>)[name] = found;
  }
  return layout;
}

export const densities = ['comfortable', 'compact'] as const;
export type Density = (typeof densities)[number];

export const paletteTones = ['neutral', 'cool', 'warm', 'ink'] as const;
export const paletteCorners = ['sharp', 'soft', 'round'] as const;
export const paletteDepths = ['flat', 'rich'] as const;
export const palettePulses = ['on', 'off'] as const;

export type PaletteTone = (typeof paletteTones)[number];
export type PaletteCorners = (typeof paletteCorners)[number];
export type PaletteDepth = (typeof paletteDepths)[number];
export type PalettePulse = (typeof palettePulses)[number];

export interface Palette {
  accent?: string;
  tone?: PaletteTone;
  corners?: PaletteCorners;
  depth?: PaletteDepth;
  pulse?: PalettePulse;
}

export type AccentPreset = { id: string; value: string };

// The first three are the logo colours.
export const accentPresets: readonly AccentPreset[] = [
  { id: 'blue', value: '#1a66c2' },
  { id: 'green', value: '#3dad35' },
  { id: 'orange', value: '#f58b20' },
  { id: 'violet', value: '#7a5af0' },
  { id: 'teal', value: '#14a39a' },
  { id: 'rose', value: '#e0517a' },
];

export const skinPropertyNames = [
  '--skin-accent',
  '--skin-on-accent',
  '--skin-accent-ink',
  '--skin-wash',
  '--skin-bg',
  '--skin-panel',
  '--skin-panel-2',
  '--skin-line',
  '--skin-r-s',
  '--skin-r-m',
  '--skin-r-l',
  '--skin-tint',
  '--skin-glow',
  '--skin-elev',
  '--skin-pulse',
] as const;

type Surfaces = { bg: string; panel: string; panel2: string; line: string };

export const toneSurfaces: Record<ThemePreference, Record<PaletteTone, Surfaces>> = {
  dark: {
    neutral: { bg: '#0f1114', panel: '#16191d', panel2: '#1e2227', line: '#23282d' },
    cool: { bg: '#0e1621', panel: '#141f2c', panel2: '#1b2837', line: '#26364a' },
    warm: { bg: '#14110f', panel: '#1c1815', panel2: '#26211d', line: '#312a24' },
    ink: { bg: '#050607', panel: '#0c0e10', panel2: '#14171a', line: '#1c2024' },
  },
  light: {
    neutral: { bg: '#f5f5f6', panel: '#ffffff', panel2: '#efeff1', line: '#e4e5e8' },
    cool: { bg: '#f3f6fa', panel: '#ffffff', panel2: '#eef3f9', line: '#dbe4ee' },
    warm: { bg: '#faf6f1', panel: '#ffffff', panel2: '#f5eee6', line: '#e6dccf' },
    ink: { bg: '#fbfaf7', panel: '#fffefb', panel2: '#f4f1ea', line: '#e8e4da' },
  },
};

const cornerRadii: Record<PaletteCorners, [string, string, string]> = {
  sharp: ['2px', '4px', '6px'],
  soft: ['10px', '16px', '22px'],
  round: ['16px', '26px', '34px'],
};

const hexColour = /^#[0-9a-f]{6}$/i;

export function resolveSkin(value: string | undefined): SkinId {
  return skinIds.find((candidate) => candidate === value) ?? defaultSkin;
}

// No cookie means the person has not chosen, so a screen's own suggestion applies.
export function resolveDensity(value: string | undefined): Density | undefined {
  return densities.find((candidate) => candidate === value);
}

export function resolveReduceMotion(value: string | undefined): boolean {
  return value === 'reduce';
}

function pick<T extends string>(allowed: readonly T[], value: unknown): T | undefined {
  return allowed.find((candidate) => candidate === value);
}

// The cookie is customer-controlled input, so every field is checked and anything unknown is dropped.
// It is a plain query string (accent=%23ad994c&tone=ink), which the parser reads without ever throwing.
export function parsePalette(raw: string | undefined): Palette {
  if (!raw) return {};
  const source = new URLSearchParams(raw);
  const palette: Palette = {};
  const accent = source.get('accent');
  if (accent && hexColour.test(accent)) palette.accent = accent.toLowerCase();
  const tone = pick(paletteTones, source.get('tone'));
  if (tone) palette.tone = tone;
  const corners = pick(paletteCorners, source.get('corners'));
  if (corners) palette.corners = corners;
  const depth = pick(paletteDepths, source.get('depth'));
  if (depth) palette.depth = depth;
  const pulse = pick(palettePulses, source.get('pulse'));
  if (pulse) palette.pulse = pulse;
  return palette;
}

export function serializePalette(palette: Palette): string {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(palette)) if (value) query.set(name, value);
  return query.toString();
}

function channels(colour: string): [number, number, number] {
  const hex = colour.replace('#', '');
  return [0, 2, 4].map((index) => Number.parseInt(hex.slice(index, index + 2), 16)) as [number, number, number];
}

function toHex(values: number[]): string {
  return `#${values
    .map((value) =>
      Math.max(0, Math.min(255, Math.round(value)))
        .toString(16)
        .padStart(2, '0')
    )
    .join('')}`;
}

function mix(from: string, to: string, amount: number): string {
  const a = channels(from);
  const b = channels(to);
  return toHex(a.map((value, index) => value + (b[index] - value) * amount));
}

function luminance(colour: string): number {
  const [r, g, b] = channels(colour).map((value) => {
    const unit = value / 255;
    return unit <= 0.03928 ? unit / 12.92 : ((unit + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(a: string, b: string): number {
  const first = luminance(a);
  const second = luminance(b);
  return (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05);
}

const nearBlack = '#0b0f14';

export function readableOn(colour: string): string {
  return contrastRatio(colour, '#ffffff') >= contrastRatio(colour, nearBlack) ? '#ffffff' : nearBlack;
}

// Text and icon colour for an accent. On dark surfaces the accent is lightened, on light surfaces its ink is darkened,
// until it reaches 4.5:1 against the panel. The chosen colour itself is kept for fills.
export function accentColours(accent: string, theme: ThemePreference, panel: string) {
  let fill = accent;
  let ink = accent;
  if (theme === 'dark') {
    for (let step = 0; step < 12 && contrastRatio(fill, panel) < 4.5; step += 1) fill = mix(fill, '#ffffff', 0.12);
    ink = fill;
  } else {
    for (let step = 0; step < 12 && contrastRatio(ink, panel) < 4.5; step += 1) ink = mix(ink, '#000000', 0.1);
  }
  return { fill, ink, onFill: readableOn(fill) };
}

const richElevation = '0 1px 0 rgb(255 255 255 / 5%) inset, 0 8px 24px var(--skin-scrim)';

// The custom properties a palette sets on the shell. Only decorative tokens appear here: no status colour,
// no text colour and nothing that Emergency Stop reads.
export function paletteStyle(palette: Palette, theme: ThemePreference): Record<string, string> {
  const style: Record<string, string> = {};
  const surfaces = palette.tone ? toneSurfaces[theme][palette.tone] : undefined;
  if (surfaces) {
    style['--skin-bg'] = surfaces.bg;
    style['--skin-panel'] = surfaces.panel;
    style['--skin-panel-2'] = surfaces.panel2;
    style['--skin-line'] = surfaces.line;
  }
  if (palette.accent) {
    const panel = surfaces?.panel ?? (theme === 'dark' ? toneSurfaces.dark.cool.panel : toneSurfaces.light.cool.panel);
    const { fill, ink, onFill } = accentColours(palette.accent, theme, panel);
    const [r, g, b] = channels(fill);
    style['--skin-accent'] = fill;
    style['--skin-accent-ink'] = ink;
    style['--skin-on-accent'] = onFill;
    style['--skin-wash'] = `rgb(${r} ${g} ${b} / ${theme === 'dark' ? 9 : 8}%)`;
  }
  if (palette.corners) {
    const [small, medium, large] = cornerRadii[palette.corners];
    style['--skin-r-s'] = small;
    style['--skin-r-m'] = medium;
    style['--skin-r-l'] = large;
  }
  if (palette.depth === 'flat') {
    style['--skin-tint'] = '0%';
    style['--skin-glow'] = '0';
    style['--skin-elev'] = 'none';
  }
  if (palette.depth === 'rich') {
    style['--skin-tint'] = '22%';
    style['--skin-glow'] = '1';
    style['--skin-elev'] = richElevation;
  }
  if (palette.pulse === 'off') style['--skin-pulse'] = 'none';
  if (palette.pulse === 'on') style['--skin-pulse'] = 'skin-pulse 2400ms ease-out infinite';
  return style;
}

export interface Appearance {
  skin: SkinId;
  palette: Palette;
  theme: ThemePreference;
  /** Undefined until the person chooses; a screen may then suggest one. */
  density?: Density;
  /** The person's own reduce-motion choice. The system and saved workspace settings apply on top of it. */
  reduceMotion?: boolean;
  layout?: Partial<Layout>;
}

export const appearanceEvent = 'waooaw:appearance';

export function applyLayout(element: HTMLElement, layout: Partial<Layout>) {
  const full = { ...defaultLayout, ...layout };
  for (const name of layoutNames) element.dataset[name] = full[name];
}

export function readLayout(element: HTMLElement): Layout {
  return resolveLayout((cookie) => element.dataset[cookie.replace('waooaw-', '')]);
}

// Used by the browser for live changes: the shell is updated in place, so nothing reloads.
export function applyAppearance(element: HTMLElement, appearance: Appearance) {
  element.dataset.skin = appearance.skin;
  if (appearance.layout) applyLayout(element, appearance.layout);
  if (appearance.density) element.dataset.density = appearance.density;
  else delete element.dataset.density;
  if (appearance.reduceMotion) element.dataset.motionChoice = 'reduce';
  else delete element.dataset.motionChoice;
  for (const name of skinPropertyNames) element.style.removeProperty(name);
  for (const [name, value] of Object.entries(paletteStyle(appearance.palette, appearance.theme))) {
    element.style.setProperty(name, value);
  }
}

export function writeAppearanceCookies(choice: {
  skin: SkinId;
  palette: Palette;
  density?: Density;
  reduceMotion?: boolean;
  layout?: Partial<Layout>;
}) {
  const attributes = '; Path=/; Max-Age=31536000; SameSite=Lax';
  const expired = '; Path=/; Max-Age=0; SameSite=Lax';
  document.cookie = `${skinCookieName}=${choice.skin}${attributes}`;
  document.cookie = `${paletteCookieName}=${serializePalette(choice.palette)}${attributes}`;
  document.cookie = choice.density
    ? `${densityCookieName}=${choice.density}${attributes}`
    : `${densityCookieName}=${expired}`;
  document.cookie = choice.reduceMotion ? `${motionCookieName}=reduce${attributes}` : `${motionCookieName}=${expired}`;
  if (choice.layout) writeLayoutCookies(choice.layout);
}

// The default is stored as no cookie, so a later change of default reaches everyone who never chose.
export function writeLayoutCookies(layout: Partial<Layout>) {
  for (const name of layoutNames) {
    const value = layout[name];
    if (value === undefined) continue;
    document.cookie =
      value === defaultLayout[name]
        ? `${layoutCookieName(name)}=; Path=/; Max-Age=0; SameSite=Lax`
        : `${layoutCookieName(name)}=${value}; Path=/; Max-Age=31536000; SameSite=Lax`;
  }
}

// Layout alone changes (a top-bar button): the shell is updated in place and every open panel is told.
export function commitLayout(change: Partial<Layout>) {
  const shell = document.querySelector<HTMLElement>('.app-shell[data-skin]');
  const next = { ...(shell ? readLayout(shell) : defaultLayout), ...change };
  if (shell) applyLayout(shell, next);
  writeLayoutCookies(next);
  window.dispatchEvent(new CustomEvent(appearanceEvent, { detail: { layout: next } }));
}

// ---- WC203: the same choices kept on the account, so they follow the person to another device ----

/** Everything a person chooses about how the portal looks. Theme and language are already account settings. */
export interface SavedLook {
  skin: SkinId;
  palette: Palette;
  density?: Density;
  reduceMotion?: boolean;
  layout: Layout;
  /** The first-visit welcome has been finished or skipped. */
  welcomed: boolean;
}

const maxAppearanceLength = 512;
const appearanceValues: Record<string, readonly string[] | 'colour'> = {
  skin: skinIds,
  accent: 'colour',
  tone: paletteTones,
  corners: paletteCorners,
  depth: paletteDepths,
  pulse: palettePulses,
  density: densities,
  motion: ['reduce'],
  dock: layoutOptions.dock,
  edit: layoutOptions.edit,
  voice: layoutOptions.voice,
  sections: layoutOptions.sections,
  welcomed: ['1'],
};

// The one compact string the account keeps. A default is left out, so a later change of default reaches everyone who never
// chose. It is built from the same names the cookies use.
export function serializeAppearance(look: Partial<SavedLook> & { skin: SkinId }): string {
  const query = new URLSearchParams();
  query.set('skin', look.skin);
  for (const [name, value] of Object.entries(look.palette ?? {})) if (value) query.set(name, value);
  if (look.density) query.set('density', look.density);
  if (look.reduceMotion) query.set('motion', 'reduce');
  for (const name of layoutNames) {
    const value = look.layout?.[name];
    if (value && value !== defaultLayout[name]) query.set(name, value);
  }
  if (look.welcomed) query.set('welcomed', '1');
  return query.toString();
}

// Mirrors the server's check: known names, known values, no repeats, a bounded length. Anything else is not a look.
export function isValidAppearance(raw: string): boolean {
  if (raw === '') return true;
  if (raw.length > maxAppearanceLength) return false;
  const seen = new Set<string>();
  for (const part of raw.split('&')) {
    const separator = part.indexOf('=');
    if (separator <= 0 || separator === part.length - 1) return false;
    const name = part.slice(0, separator);
    const value = part.slice(separator + 1);
    const allowed = appearanceValues[name];
    if (!allowed || seen.has(name)) return false;
    seen.add(name);
    const valid = allowed === 'colour' ? /^%23[0-9a-fA-F]{6}$/.test(value) : allowed.includes(value);
    if (!valid) return false;
  }
  return true;
}

// An empty string, or anything that is not a valid look, is no saved look.
export function parseAppearance(raw: string | undefined): SavedLook | undefined {
  if (!raw || !isValidAppearance(raw)) return undefined;
  const source = new URLSearchParams(raw);
  const layout = resolveLayout((cookie) => source.get(cookie.replace('waooaw-', '')) ?? undefined);
  return {
    skin: resolveSkin(source.get('skin') ?? undefined),
    palette: parsePalette(raw),
    density: resolveDensity(source.get('density') ?? undefined),
    reduceMotion: resolveReduceMotion(source.get('motion') === 'reduce' ? 'reduce' : undefined),
    layout,
    welcomed: source.get('welcomed') === '1',
  };
}

// The browser's own choices, read from its cookies. A cookie the person never set is the default.
export function readCookieLook(cookieText: string): SavedLook & { chosen: boolean } {
  const jar = new Map<string, string>();
  for (const part of cookieText.split('; ')) {
    const at = part.indexOf('=');
    if (at > 0) jar.set(part.slice(0, at), part.slice(at + 1));
  }
  const look: SavedLook = {
    skin: resolveSkin(jar.get(skinCookieName)),
    palette: parsePalette(jar.get(paletteCookieName)),
    density: resolveDensity(jar.get(densityCookieName)),
    reduceMotion: resolveReduceMotion(jar.get(motionCookieName)),
    layout: resolveLayout((name) => jar.get(name)),
    welcomed: false,
  };
  const chosen =
    jar.has(skinCookieName) ||
    Object.keys(look.palette).length > 0 ||
    look.density !== undefined ||
    look.reduceMotion === true ||
    layoutNames.some((name) => look.layout[name] !== defaultLayout[name]);
  return { ...look, chosen };
}
