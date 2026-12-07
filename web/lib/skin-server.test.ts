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
    expect(await getRequestAppearance()).toEqual({ skin: 'pulse', palette: {}, theme: 'dark', style: {} });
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
});
