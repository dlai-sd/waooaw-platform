// covers M07-A02-01 (contrast guarantee for every palette accent)
// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R004, WC201-R005
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001
// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R005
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
  applyLayout,
  isValidAppearance,
  parseAppearance,
  readCookieLook,
  serializeAppearance,
  commitLayout,
  defaultLayout,
  layoutCookieName,
  layoutNames,
  layoutOptions,
  readLayout,
  resolveLayout,
  writeLayoutCookies,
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

describe('layout choices (WC202-R001)', () => {
  const clear = () => {
    for (const name of layoutNames) document.cookie = `${layoutCookieName(name)}=; Path=/; Max-Age=0`;
  };
  beforeEach(clear);

  it('defaults to the right dock, the side panel, agent and guide, and tabs', () => {
    expect(resolveLayout(() => undefined)).toEqual({ dock: 'right', edit: 'panel', voice: 'both', sections: 'tabs' });
    expect(defaultLayout.dock).toBe(layoutOptions.dock[0]);
  });

  it('accepts every listed option and nothing else, whatever the cookie holds', () => {
    for (const name of layoutNames) {
      for (const option of layoutOptions[name]) {
        expect(resolveLayout((cookie) => (cookie === layoutCookieName(name) ? option : undefined))[name]).toBe(option);
      }
      expect(resolveLayout((cookie) => (cookie === layoutCookieName(name) ? 'x;y' : undefined))[name]).toBe(
        defaultLayout[name]
      );
    }
  });

  it('marks the shell with every choice, filling the rest with defaults, and reads them back', () => {
    const element = document.createElement('div');
    applyLayout(element, { dock: 'bottom' });
    expect(element.dataset).toMatchObject({ dock: 'bottom', edit: 'panel', voice: 'both', sections: 'tabs' });
    applyAppearance(element, { skin: 'pulse', palette: {}, theme: 'dark', layout: { edit: 'modal', voice: 'agent' } });
    expect(readLayout(element)).toEqual({ dock: 'right', edit: 'modal', voice: 'agent', sections: 'tabs' });
  });

  it('stores a chosen value and stores nothing for the default', () => {
    writeLayoutCookies({ dock: 'bottom', edit: 'inline' });
    expect(document.cookie).toContain('waooaw-dock=bottom');
    expect(document.cookie).toContain('waooaw-edit=inline');
    writeLayoutCookies({ dock: 'right' });
    expect(document.cookie).not.toContain('waooaw-dock');
    writeAppearanceCookies({ skin: 'pulse', palette: {}, layout: { voice: 'guide' } });
    expect(document.cookie).toContain('waooaw-voice=guide');
  });

  it('commits a layout change to the shell, the cookie and every open panel', () => {
    const shell = document.createElement('div');
    shell.className = 'app-shell';
    shell.dataset.skin = 'pulse';
    document.body.append(shell);
    const heard: unknown[] = [];
    const listener = (event: Event) => heard.push((event as CustomEvent).detail);
    window.addEventListener('waooaw:appearance', listener);
    commitLayout({ dock: 'bottom' });
    commitLayout({ sections: 'steps' });
    window.removeEventListener('waooaw:appearance', listener);
    shell.remove();
    expect(shell.dataset).toMatchObject({ dock: 'bottom', sections: 'steps' });
    expect(heard).toEqual([
      { layout: { dock: 'bottom', edit: 'panel', voice: 'both', sections: 'tabs' } },
      { layout: { dock: 'bottom', edit: 'panel', voice: 'both', sections: 'steps' } },
    ]);
  });

  it('still commits when no signed-in shell is on the page', () => {
    commitLayout({ voice: 'guide' });
    expect(document.cookie).toContain('waooaw-voice=guide');
  });
});

describe('the appearance kept on the account (WC203-R005)', () => {
  const look = {
    skin: 'sunrise' as const,
    palette: {
      accent: '#ad994c',
      tone: 'ink' as const,
      corners: 'round' as const,
      depth: 'rich' as const,
      pulse: 'off' as const,
    },
    density: 'compact' as const,
    reduceMotion: true,
    layout: { dock: 'bottom' as const, edit: 'modal' as const, voice: 'guide' as const, sections: 'steps' as const },
    welcomed: true,
  };

  it('round-trips every choice through one compact string', () => {
    const text = serializeAppearance(look);
    expect(text).toContain('accent=%23ad994c');
    expect(isValidAppearance(text)).toBe(true);
    expect(parseAppearance(text)).toEqual(look);
  });

  it('leaves a default out, so a later change of default reaches everyone who never chose', () => {
    expect(serializeAppearance({ skin: 'pulse', layout: defaultLayout })).toBe('skin=pulse');
    expect(serializeAppearance({ skin: 'pulse', palette: {}, welcomed: false })).toBe('skin=pulse');
  });

  it('reads an empty or invalid string as no saved look', () => {
    expect(parseAppearance('')).toBeUndefined();
    expect(parseAppearance(undefined)).toBeUndefined();
    expect(parseAppearance('skin=neon')).toBeUndefined();
  });

  it('applies the same checks as the server', () => {
    expect(isValidAppearance('')).toBe(true);
    for (const bad of [
      'skin=neon',
      'skin=classic&skin=pulse',
      'colour=red',
      'skin=',
      '=x',
      'skin',
      'accent=%23ad994',
      'accent=%23ad99zz',
      'welcomed=2',
      'motion=on',
      'skin=classic&',
      new Array(600).join('a'),
    ]) {
      expect([bad, isValidAppearance(bad)]).toEqual([bad, false]);
    }
  });

  it('reads the browser cookies, and says whether the person ever chose anything', () => {
    expect(readCookieLook('theme=dark; other=1')).toMatchObject({ skin: 'pulse', chosen: false, welcomed: false });
    expect(readCookieLook('waooaw-skin=classic')).toMatchObject({ skin: 'classic', chosen: true });
    expect(readCookieLook('waooaw-dock=bottom; waooaw-motion=reduce')).toMatchObject({
      chosen: true,
      reduceMotion: true,
      layout: { dock: 'bottom' },
    });
    expect(readCookieLook('waooaw-palette=accent=%23ad994c&tone=ink').palette).toEqual({
      accent: '#ad994c',
      tone: 'ink',
    });
    expect(readCookieLook('waooaw-density=compact').chosen).toBe(true);
    expect(readCookieLook('waooaw-dock=right').chosen).toBe(false);
  });
});
