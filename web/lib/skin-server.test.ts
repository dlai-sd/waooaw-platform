// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R004, WC201-R005
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R001
// Implements: work-contracts/WC-200-customer-portal-skins-and-palette.md WC200-R003, WC200-R004
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { getRequestAppearance } from './skin-server';
import { serializePalette } from './skin';

let jar: Record<string, string> = {};
jest.mock('next/headers', () => ({
  cookies: async () => ({ get: (name: string) => (name in jar ? { value: jar[name] } : undefined) }),
}));

describe('getRequestAppearance', () => {
  beforeEach(() => {
    jar = {};
  });

  it('gives Calm Pulse with no palette when the customer has chosen nothing', async () => {
    expect(await getRequestAppearance()).toEqual({
      skin: 'pulse',
      palette: {},
      theme: 'dark',
      density: undefined,
      reduceMotion: false,
      layout: { dock: 'right', edit: 'panel', voice: 'both', sections: 'tabs' },
      style: {},
    });
  });

  it('renders the stored skin and palette for the stored theme, so the first paint is already right', async () => {
    jar = {
      'waooaw-skin': 'sunrise',
      'waooaw-theme': 'light',
      'waooaw-palette': serializePalette({ accent: '#7a5af0', corners: 'round' }),
    };
    const appearance = await getRequestAppearance();
    expect(appearance.skin).toBe('sunrise');
    expect(appearance.theme).toBe('light');
    expect(appearance.style['--skin-accent']).toBe('#7a5af0');
    expect(appearance.style['--skin-r-l']).toBe('34px');
  });

  it('ignores a tampered cookie', async () => {
    jar = { 'waooaw-skin': 'x;color:red', 'waooaw-palette': 'accent=url(x)&tone=lava' };
    expect(await getRequestAppearance()).toMatchObject({ skin: 'pulse', palette: {}, style: {} });
  });

  it('reads the four layout choices and drops anything unknown (WC202-R001)', async () => {
    jar = { 'waooaw-dock': 'bottom', 'waooaw-edit': 'modal', 'waooaw-voice': 'guide', 'waooaw-sections': 'steps' };
    expect((await getRequestAppearance()).layout).toEqual({
      dock: 'bottom',
      edit: 'modal',
      voice: 'guide',
      sections: 'steps',
    });
    jar = { 'waooaw-dock': 'top', 'waooaw-edit': '<script>', 'waooaw-voice': '', 'waooaw-sections': 'tabs;x' };
    expect((await getRequestAppearance()).layout).toEqual({
      dock: 'right',
      edit: 'panel',
      voice: 'both',
      sections: 'tabs',
    });
  });

  it('reads the density and the personal reduce-motion choice', async () => {
    jar = { 'waooaw-density': 'compact', 'waooaw-motion': 'reduce' };
    expect(await getRequestAppearance()).toMatchObject({ density: 'compact', reduceMotion: true });
    jar = { 'waooaw-density': 'dense', 'waooaw-motion': 'maybe' };
    expect(await getRequestAppearance()).toMatchObject({ density: undefined, reduceMotion: false });
  });
});
