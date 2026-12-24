// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003
// Constitutional basis: C-026, C-059, C-063

import identityFile from '@/config/expert-identity.json';
import { act, renderHook } from '@testing-library/react';
import {
  FAMILY_NAME,
  cleanExpertName,
  identityFor,
  loadExpert,
  resetExpertForTest,
  saveExpert,
  useExpert,
} from './expert';

const id = '77699132-98cf-4cb2-b53d-6a2e1f0c7f92';

describe('the declared expert identity, keyed by professional type', () => {
  it('resolves each declared type to its own identity', () => {
    for (const [type, declared] of Object.entries(identityFile.identities)) expect(identityFor(type)).toEqual(declared);
    expect(FAMILY_NAME).toBe(Object.values(identityFile.identities)[0].familyName);
  });

  it('refuses a type with no declared identity instead of answering another professional’s', () => {
    expect(() => identityFor('UNDECLARED_TYPE')).toThrow(/has not declared an expert identity/);
    expect(() => identityFor('toString')).toThrow(/has not declared/);
  });
});

function serve(answer: { ok: boolean; body?: unknown } | 'fail') {
  const fetcher = jest.fn(async (_url: string, init?: RequestInit) => {
    if (answer === 'fail') throw new Error('offline');
    return { ok: answer.ok, json: async () => answer.body, init };
  });
  global.fetch = fetcher as never;
  return fetcher;
}

describe('cleanExpertName', () => {
  it('trims, collapses spaces and accepts names of 2 to 24 allowed characters', () => {
    expect(cleanExpertName('  Dima   K ')).toBe('Dima K');
    expect(cleanExpertName("O'Neil-2")).toBe("O'Neil-2");
    expect(cleanExpertName('WOW-DMA')).toBe('WOW-DMA');
  });

  it('accepts a name written in an Indian script, whose vowel signs are combining marks', () => {
    expect(cleanExpertName('प्रिया')).toBe('प्रिया');
    expect(cleanExpertName('மித்ரா')).toBe('மித்ரா');
  });

  it('refuses a name that is too short or too long, or holds markup or symbols', () => {
    for (const bad of ['x', '', 'a'.repeat(25), '<b>Mitra</b>', '-Mitra', 'Mitra/x', 'Mi_tra'])
      expect(cleanExpertName(bad)).toBeNull();
  });
});

describe('the expert name store', () => {
  beforeEach(() => {
    window.localStorage.clear();
    resetExpertForTest();
  });

  it('starts with the family name, not yet chosen', () => {
    const { result } = renderHook(() => useExpert());
    expect(result.current).toEqual({ name: FAMILY_NAME, named: false });
  });

  it('shows the name kept with the hire', async () => {
    serve({ ok: true, body: { name: 'Mitra', isDefault: false } });
    const { result } = renderHook(() => useExpert());

    await act(async () => loadExpert(id));

    expect(result.current).toEqual({ name: 'Mitra', named: true });
  });

  it('treats the default the service answers as not yet chosen', async () => {
    serve({ ok: true, body: { name: FAMILY_NAME, isDefault: true } });
    const { result } = renderHook(() => useExpert());

    await act(async () => loadExpert(id));

    expect(result.current.named).toBe(false);
  });

  it('uses the browser copy when the service cannot be reached, and a failed save is silent', async () => {
    serve('fail');
    const { result } = renderHook(() => useExpert());

    let saved = true;
    await act(async () => {
      saved = await saveExpert(id, ' Spark ');
    });
    expect(saved).toBe(false);
    expect(result.current).toEqual({ name: 'Spark', named: true });

    resetExpertForTest();
    await act(async () => loadExpert(id));
    expect(result.current).toEqual({ name: 'Spark', named: true });
  });

  it('sends only the cleaned name and refuses an invalid one without calling the service', async () => {
    const fetcher = serve({ ok: true, body: {} });

    expect(await saveExpert(id, '<x>')).toBe(false);
    expect(fetcher).not.toHaveBeenCalled();
    expect(await saveExpert(id, '  Dima ')).toBe(true);
    expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toEqual({ name: 'Dima' });
  });
});
