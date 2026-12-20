// Implements: work-contracts/WC-221-ai-native-trial-recovery.md H-01 (the helpers the WC-221 steps judge by)
// Constitutional basis: C-059 (Implementation Traceability)
import assert from "node:assert/strict";
import { test } from "node:test";
import { DEVANAGARI, INTERNAL_CODE, SPECIAL_MESSAGES, devanagariShare, hueOf, isGreen, isWarm } from "../specs/support/measure.ts";

test("the special messages hold every character that broke a send", () => {
  const joined = SPECIAL_MESSAGES.join("\n");
  for (const character of ["+", "&", '"', "'", "<", ">", "\t"]) {
    assert.ok(joined.includes(character), `missing ${JSON.stringify(character)}`);
  }
  assert.ok(DEVANAGARI.test(SPECIAL_MESSAGES[6]) && DEVANAGARI.test(SPECIAL_MESSAGES[7]), "Hindi and Marathi");
  assert.ok(/\p{Extended_Pictographic}/u.test(joined), "an emoji");
});

test("an internal code is told from plain words", () => {
  for (const code of ["NO_ACCEPTED_SKILL", "STOPPED_EMERGENCY", "DIGITAL_MARKETING_LOCAL_SERVICE"]) {
    assert.ok(INTERNAL_CODE.test(`Reason: ${code}`), code);
  }
  assert.ok(!INTERNAL_CODE.test("Work is stopped. Nothing runs until you restart it."));
  assert.ok(!INTERNAL_CODE.test("WAOOAW | Hire expert AI professionals"));
});

test("the hue reader understands what a browser reports and names orange and green", () => {
  assert.ok(isWarm(hueOf("rgb(241, 214, 195)")));
  assert.ok(isWarm(hueOf("color(srgb 0.945 0.839 0.765)")));
  assert.ok(isGreen(hueOf("rgb(171, 204, 182)")));
  assert.ok(isGreen(hueOf("color(srgb 0.67 0.8 0.71)")));
  assert.equal(hueOf("rgb(240, 240, 240)"), undefined);
  assert.equal(hueOf("oklch(0.7 0.1 40)"), undefined);
});

test("the Devanagari share counts translated lines, brand words and symbols", () => {
  const share = devanagariShare(["बाजार", "आपले एजंट", "WAOOAW", "Find a professional", "12 / 14"].join("\n"));
  assert.equal(share.lines, 5);
  assert.equal(share.translated, 4);
  assert.equal(share.percent, 80);
});
