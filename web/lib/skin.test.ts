// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R004, WC201-R005
// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004, WC200-R005
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import {
  accentColours,
  accentPresets,
  applyAppearance,
  contrastRatio,
  defaultSkin,
  densityCookieName,
  motionCookieName,
  resolveDensity,
  resolveReduceMotion,
  writeAppearanceCookies,
  paletteStyle,
  parsePalette,
  resolveSkin,
  serializePalette,
  skinPropertyNames,
  toneSurfaces,
  paletteTones,
  type Palette,
} from './skin';

// A fixed spread of custom colours, including very light, very dark and fully saturated ones.
const sampleColours = [
  '#000000',
  '#ffffff',
  '#ffff00',
  '#00ffff',
  '#ff0000',
  '#00ff00',
  '#0000ff',
  '#ad994c',
  '#f5d000',
  '#808080',
  '#123456',
  '#fedcba',
  '#7a5af0',
  '#e0517a',
];

describe('skin and palette cookies', () => {
  it('falls back to Calm Pulse for a missing or unknown skin', () => {
    expect(defaultSkin).toBe('pulse');
    expect(resolveSkin(undefined)).toBe('pulse');
    expect(resolveSkin('neon')).toBe('pulse');
    expect(resolveSkin('classic')).toBe('classic');
    expect(resolveSkin('sunrise')).toBe('sunrise');
  });

  it('round-trips a palette and drops everything it does not recognise', () => {
    const palette: Palette = { accent: '#7a5af0', tone: 'ink', corners: 'round', depth: 'rich', pulse: 'off' };
    expect(parsePalette(serializePalette(palette))).toEqual(palette);
    const hostile = new URLSearchParams({
      accent: 'red;background:url(//x)',
      tone: 'lava',
      corners: '3',
      extra: 'true',
      pulse: 'on',
    }).toString();
    expect(parsePalette(hostile)).toEqual({ pulse: 'on' });
    expect(parsePalette(undefined)).toEqual({});
    expect(parsePalette('%E0%A4%A&&=&tone')).toEqual({});
    expect(parsePalette('{"accent":"#ffffff"}')).toEqual({});
  });

  it('keeps an accent in lower case', () => {
    expect(parsePalette('accent=%23ABCDEF')).toEqual({ accent: '#abcdef' });
    expect(parsePalette('accent=#ABCDEF&tone=ink')).toEqual({ accent: '#abcdef', tone: 'ink' });
  });
});

describe('palette style', () => {
  it('sets only decorative skin tokens, never a status colour or a text colour', () => {
    const style = paletteStyle(
      { accent: '#f58b20', tone: 'warm', corners: 'sharp', depth: 'rich', pulse: 'on' },
      'dark'
    );
    for (const name of Object.keys(style)) expect(skinPropertyNames).toContain(name);
    expect(skinPropertyNames.filter((name) => /error|override|stop|green|orange|muted/.test(name))).toEqual([]);
  });

  it('writes nothing for an empty palette', () => {
    expect(paletteStyle({}, 'light')).toEqual({});
  });

  it('flat depth removes tint, glow and shadow; pulse off removes the animation', () => {
    const style = paletteStyle({ depth: 'flat', pulse: 'off' }, 'dark');
    expect(style).toMatchObject({
      '--skin-tint': '0%',
      '--skin-glow': '0',
      '--skin-elev': 'none',
      '--skin-pulse': 'none',
    });
  });

  it('applies and clears a palette on an element', () => {
    const element = document.createElement('div');
    applyAppearance(element, { skin: 'sunrise', palette: { accent: '#7a5af0', tone: 'cool' }, theme: 'dark' });
    expect(element.dataset.skin).toBe('sunrise');
    expect(element.style.getPropertyValue('--skin-accent')).not.toBe('');
    expect(element.style.getPropertyValue('--skin-panel')).toBe(toneSurfaces.dark.cool.panel);
    applyAppearance(element, { skin: 'classic', palette: {}, theme: 'dark' });
    expect(element.dataset.skin).toBe('classic');
    for (const name of skinPropertyNames) expect(element.style.getPropertyValue(name)).toBe('');
  });
});

describe('contrast guarantee for every palette accent (WC200-R005)', () => {
  const accents = [...accentPresets.map((preset) => preset.value), ...sampleColours];
  const themes = ['light', 'dark'] as const;

  it.each(themes.flatMap((theme) => paletteTones.map((tone) => [theme, tone] as const)))(
    'text, icon and fill colours stay readable on the %s %s surfaces',
    (theme, tone) => {
      const panel = toneSurfaces[theme][tone].panel;
      for (const accent of accents) {
        const { fill, ink, onFill } = accentColours(accent, theme, panel);
        expect(contrastRatio(ink, panel)).toBeGreaterThanOrEqual(4.5);
        expect(contrastRatio(onFill, fill)).toBeGreaterThanOrEqual(4.5);
      }
    }
  );

  it('keeps the chosen colour as the fill on light surfaces and only lightens it on dark surfaces', () => {
    expect(accentColours('#ad994c', 'light', '#ffffff').fill).toBe('#ad994c');
    const dark = accentColours('#1a66c2', 'dark', toneSurfaces.dark.cool.panel);
    expect(dark.fill).not.toBe('#1a66c2');
    expect(contrastRatio(dark.fill, toneSurfaces.dark.cool.panel)).toBeGreaterThanOrEqual(4.5);
  });
});

describe('density and motion choices (WC201-R004, WC201-R005)', () => {
  it('has no density until the person chooses, and ignores anything unknown', () => {
    expect(resolveDensity(undefined)).toBeUndefined();
    expect(resolveDensity('tight')).toBeUndefined();
    expect(resolveDensity('compact')).toBe('compact');
    expect(resolveDensity('comfortable')).toBe('comfortable');
  });

  it('reduces motion only for the exact stored value', () => {
    expect(resolveReduceMotion('reduce')).toBe(true);
    expect(resolveReduceMotion('on')).toBe(false);
    expect(resolveReduceMotion(undefined)).toBe(false);
  });

  it('marks and clears density and motion on an element', () => {
    const element = document.createElement('div');
    applyAppearance(element, { skin: 'pulse', palette: {}, theme: 'dark', density: 'compact', reduceMotion: true });
    expect(element.dataset.density).toBe('compact');
    expect(element.dataset.motionChoice).toBe('reduce');
    applyAppearance(element, { skin: 'pulse', palette: {}, theme: 'dark' });
    expect(element.dataset.density).toBeUndefined();
    expect(element.dataset.motionChoice).toBeUndefined();
  });

  it('writes the four cookies, and expires the two that are not chosen', () => {
    writeAppearanceCookies({ skin: 'classic', palette: { tone: 'ink' }, density: 'compact', reduceMotion: true });
    expect(document.cookie).toContain(`${densityCookieName}=compact`);
    expect(document.cookie).toContain(`${motionCookieName}=reduce`);
    writeAppearanceCookies({ skin: 'classic', palette: {} });
    expect(document.cookie).not.toContain(densityCookieName);
    expect(document.cookie).not.toContain(motionCookieName);
  });
});
