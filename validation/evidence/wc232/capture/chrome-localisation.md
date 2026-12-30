# Chrome localisation audit (M07-A05-01, M07-A05-02)

Locales: en plus hi, mr, ta, te, kn, gu, bn, ml, pa, ur (eleven). Urdu is right-to-left: the page sets `dir="rtl"`, the shell uses logical properties (existing RTL tests in `wc232-binding-a.test.tsx`); the strings carry no direction.

**No regression:** existing chrome keeps its locale: `lib/i18n.ts`, page-i18n and the shell/guide/workbench dictionaries are untouched. The experience modules only gained overrides. `translated` stays false for the ten locales, so the fallback notice still shows (now itself localised) because narrative copy is English.

**Audited set: 52 keys per locale, 520 strings across ten locales** (`web/lib/experience/chrome-locales.ts`, test `chrome-locales.test.ts`):
- shell chrome and structured labels (35): skip links, regions, outcome controls, rights labels (stop, delegated autonomy, billing, data requests, evidence export, learning), the seven availability/status words, status label, stopped/denied/unavailable notices, empty/loading, fallback notice, unavailable-output labels, back link;
- shell `retry` (1);
- composer essentials (9): region, label, placeholder (ask/direct/collaborate), hint, send, sending, attach, mic, send again;
- tile and welcome labels (7): needed, optional, select, source, value, purpose, begin.

**Reused from existing dictionaries:** `retry` = `messages[locale].tryAgain` for all ten locales (asserted). Other wording is not identical to anything existing (the existing dictionaries have no skip-to-conversation, rights or availability wording), so it is new.

**AI-written, no human review** (Founder decision): all other strings, written in each locale's own script with the existing terminology (for example बिलिंग and डेटा in Hindi, தரவு in Tamil). They are marked AI-written in the file header comment. The test fails on any empty key, any key identical to English, or any key without locale script.

**Remainder, stays English behind the stated fallback notice:** 151 narrative keys across induction, acquisition, composer and shell copy (printed by the test as "narrative keys left in English per locale"): the welcome sentences, continuity, profile and package-fit text, status lines, composer notices. The creative, channels, proactive and learning copy modules are not enumerated by the audit and also stay English. Decision labels are not part of the experience copy modules and are not in the set. Jigsaw state words already exist in the native-conversation catalogue (en, hi, mr only) and were not changed.
