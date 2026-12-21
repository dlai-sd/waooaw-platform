// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R007
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
//
// Conversation scenarios: each scenario is one synthetic customer holding a scripted conversation with the agent over the web application's
// own API routes. The UI is used only to sign in, start the trial once and learn the skill id from the first send; every other turn is a POST
// and a read of the timeline and the workspace outputs. A scenario passes only when the facts the agent holds, the questions it asks and what
// it flags are right. Run through scripts/run_conversation_scenarios.sh (Docker only).
const { chromium } = require("@playwright/test");
const crypto = require("node:crypto");
const fs = require("node:fs");

const BASE = process.env.BASE;
const RUN = JSON.parse(fs.readFileSync(process.env.RUN_FILE, "utf8"));
const ONLY = (process.env.ONLY ?? "").split(",").filter(Boolean);
const OUT = process.env.OUT ?? "/out";
const REPLY_WAIT_MS = Number(process.env.REPLY_WAIT_MS ?? 90_000);

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
function totp(secret) {
  let bits = 0;
  let value = 0;
  const bytes = [];
  for (const char of secret.replace(/=+$/u, "").toUpperCase()) {
    value = (value << 5) | ALPHABET.indexOf(char);
    bits += 5;
    if (bits >= 8) {
      bytes.push((value >>> (bits - 8)) & 255);
      bits -= 8;
    }
  }
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
  const hash = crypto.createHmac("sha1", Buffer.from(bytes)).update(counter).digest();
  const offset = hash[19] & 15;
  const code = ((hash[offset] & 127) << 24) | (hash[offset + 1] << 16) | (hash[offset + 2] << 8) | hash[offset + 3];
  return String(code % 1000000).padStart(6, "0");
}

async function signIn(page, customer) {
  let url = "";
  for (let attempt = 0; attempt < 3 && !url.startsWith("http"); attempt += 1) {
    await page.goto("/login").catch(() => undefined);
    await page.waitForLoadState("networkidle").catch(() => undefined);
    url = await page.evaluate(async () => {
      const csrf = await (await fetch("/api/auth/csrf")).json();
      const response = await fetch("/api/auth/signin/keycloak", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ callbackUrl: "/home", waooawIntent: "login", csrfToken: csrf.csrfToken, json: "true" }),
      });
      const body = await response.json().catch(() => null);
      return (body && body.url) || `HTTP ${response.status}`;
    });
    if (!url.startsWith("http")) {
      await page.waitForTimeout(1500 * (attempt + 1));
    }
  }
  await page.goto(url);
  await page.locator("#username").fill(customer.username);
  await page.locator("#password").fill(customer.password);
  await page.locator("#kc-login, input[type=submit], button[type=submit]").first().click();
  const otp = page.locator("#otp, input[name=otp]").first();
  if (await otp.isVisible({ timeout: 8000 }).catch(() => false)) {
    await otp.fill(totp(customer.otpSecret));
    await page.locator("#kc-login, input[type=submit], button[type=submit]").first().click();
  }
  await page.waitForURL((u) => !u.pathname.startsWith("/login") && !u.href.includes("keycloak") && !u.href.includes("/realms/"), { timeout: 60000 }).catch(() => undefined);
  await page.waitForLoadState("domcontentloaded");
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function register(page, customer) {
  await page.goto("/register?returnTo=%2Fmarketplace", { waitUntil: "domcontentloaded" }).catch(async () => {
    await page.waitForLoadState("domcontentloaded");
    await page.goto("/register?returnTo=%2Fmarketplace", { waitUntil: "domcontentloaded" });
  });
  const name = page.locator('input[autocomplete="name"]');
  const phone = page.locator('input[type="tel"]');
  const finish = page.getByRole("button", { name: /^register$/i });
  const first = await Promise.race([
    name.waitFor({ state: "visible", timeout: 20000 }).then(() => "profile"),
    phone.waitFor({ state: "visible", timeout: 20000 }).then(() => "phone"),
    finish.waitFor({ state: "visible", timeout: 20000 }).then(() => "finish"),
    page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 20000 }).then(() => "done"),
  ]).catch(() => "done");
  if (first === "done") return;
  if (first === "profile") {
    await name.fill("Synthetic Customer");
    await page.locator('input[autocomplete="organization"]').fill("My Beauty Studio");
    await page.getByLabel(/type of business/i).fill("Beauty Artist");
    await page.getByRole("button", { name: /save and continue/i }).click();
    await phone.waitFor({ state: "visible", timeout: 30000 });
  }
  if (await phone.isVisible()) {
    const digits = customer.userId.replace(/[^0-9a-f]/gi, "").slice(0, 7);
    await phone.fill(`+1555${String(Number.parseInt(digits, 16) % 10000000).padStart(7, "0")}`);
    await page.getByRole("button", { name: /send whatsapp verification code/i }).click();
    const code = page.locator('input[name="code"]');
    if (!(await code.waitFor({ state: "visible", timeout: 40000 }).then(() => true, () => false))) {
      await page.getByRole("button", { name: /send whatsapp verification code/i }).click().catch(() => undefined);
      await code.waitFor({ state: "visible", timeout: 60000 }).catch(async (error) => {
        const seen = (await page.locator("body").innerText().catch(() => "")).replace(/\s+/g, " ").slice(0, 300);
        throw new Error(`the verification code box did not appear: ${seen}`, { cause: error });
      });
    }
    await code.fill("123456");
    await page.getByRole("button", { name: /verify code/i }).click();
    await finish.waitFor({ state: "visible", timeout: 30000 });
  }
  await finish.click();
  await page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 60000, waitUntil: "commit" });
}

async function startTrial(page) {
  await page.goto("/marketplace");
  await page.waitForLoadState("domcontentloaded");
  // A customer who has chosen nothing is offered a first-visit welcome sheet that makes the page behind it inert; a person skips it.
  const skip = page.locator("dialog.edit-surface").getByRole("button", { name: /skip for now/i }).last();
  if (await skip.waitFor({ state: "visible", timeout: 8000 }).then(() => true, () => false)) {
    await skip.click();
    await page.waitForTimeout(1500);
  }
  const trialButton = page.getByRole("button", { name: /review free .*trial/i }).first();
  if (!(await trialButton.waitFor({ timeout: 45000 }).then(() => true, () => false))) {
    const seen = (await page.locator("body").innerText().catch(() => "")).replace(/\s+/g, " ").slice(0, 900);
    throw new Error(`the Review free trial button never appeared on ${new URL(page.url()).pathname}: ${seen}`);
  }
  await page.getByRole("button", { name: /review free .*trial/i }).first().click();
  await page.getByRole("checkbox").first().check();
  await page.getByRole("button", { name: /confirm free .*trial/i }).first().click();
  await page.waitForURL((u) => u.pathname.startsWith("/professionals/mine"), { timeout: 90000 });
}

async function relationshipId(page) {
  await page.goto("/professionals/mine");
  await page.waitForLoadState("domcontentloaded");
  await page.waitForTimeout(2500);
  const hrefs = await page.locator('a[href^="/relationships/"]').evaluateAll((anchors) => anchors.map((a) => a.getAttribute("href")));
  const id = (hrefs[0] ?? "").split("/")[2];
  if (!id) throw new Error("no relationship on My agents");
  return id;
}

/** One customer, one conversation: say() posts a message over the API and returns the agent's next reply and the board. */
class Conversation {
  constructor(page, relationship) {
    this.page = page;
    this.relationship = relationship;
    this.skillId = undefined;
    this.replies = [];
  }

  async learnSkill() {
    await this.page.goto(`/relationships/${this.relationship}/native`);
    await this.page.waitForLoadState("domcontentloaded");
    await this.page.waitForTimeout(4000);
    const learned = new Promise((resolve) => {
      this.page.on("request", (request) => {
        if (request.method() === "POST" && new URL(request.url()).pathname === `/api/conversations/${this.relationship}`) {
          try {
            const body = JSON.parse(request.postData() ?? "{}");
            if (body.skillId) resolve(body.skillId);
          } catch {
            // Not a send.
          }
        }
      });
    });
    const textarea = this.page.locator("textarea").first();
    if (!(await textarea.isVisible().catch(() => false))) {
      await this.page.locator('button[aria-label*="onversation"], button:has-text("Open conversation")').first().click().catch(() => undefined);
      await this.page.waitForTimeout(1500);
    }
    await textarea.fill("hello");
    await this.page.getByRole("button", { name: /^Send/ }).first().click();
    this.skillId = await Promise.race([learned, sleep(30000).then(() => undefined)]);
    if (!this.skillId) throw new Error("could not learn the conversation skill id");
    const first = await this.waitReply(0);
    this.replies.push({ said: "hello", status: 200, reply: first.text, tiles: await this.tiles() });
  }

  async items() {
    const response = await this.page.request.get(`/api/conversations/${this.relationship}?limit=60`, { failOnStatusCode: false });
    const body = await response.json().catch(() => ({}));
    return (body.items ?? []).map((item) => ({ sequence: item.sequence ?? 0, actor: item.actor, text: (item.content ?? []).map((c) => c.text ?? "").join(" ").trim() }));
  }

  async waitReply(afterSequence) {
    const until = Date.now() + REPLY_WAIT_MS;
    while (Date.now() < until) {
      const found = (await this.items()).filter((item) => item.sequence > afterSequence && item.actor !== "CUSTOMER" && item.text);
      if (found.length > 0) {
        await sleep(2500);
        const settled = (await this.items()).filter((item) => item.sequence > afterSequence && item.actor !== "CUSTOMER" && item.text);
        return { text: settled.map((item) => item.text).join(" "), sequence: Math.max(...settled.map((item) => item.sequence)) };
      }
      await sleep(2500);
    }
    return { text: "", sequence: afterSequence };
  }

  async tiles() {
    const response = await this.page.request.get(`/api/relationships/${this.relationship}/workspace/outputs`, { failOnStatusCode: false });
    const body = await response.json().catch(() => ({}));
    const puzzle = (body.outputs ?? []).find((output) => output.componentKind === "PUZZLE");
    return Object.fromEntries(((puzzle && puzzle.data && puzzle.data.pieces) || []).map((piece) => [piece.pieceId, { state: piece.state, value: piece.value ?? "" }]));
  }

  async say(text) {
    const before = (await this.items()).reduce((max, item) => Math.max(max, item.sequence), 0);
    const response = await this.page.request.post(`/api/conversations/${this.relationship}`, {
      data: { action: "send", clientMessageId: crypto.randomUUID(), idempotencyKey: crypto.randomUUID(), skillId: this.skillId, text, locale: this.locale ?? "en" },
      failOnStatusCode: false,
    });
    const status = response.status();
    const reply = status >= 200 && status < 300 ? await this.waitReply(before) : { text: "", sequence: before };
    const turn = { said: text, status, reply: reply.text, tiles: await this.tiles() };
    this.replies.push(turn);
    return turn;
  }
}

const filled = (tile) => tile !== undefined && ["TOLD", "SEEN", "CONFIRMED", "FOUND"].includes(tile.state) && String(tile.value ?? "").trim() !== "";
const questions = (text) => (text.match(/\?/gu) ?? []).length;
const devanagari = (text) => {
  const letters = text.replace(/[^\p{L}]/gu, "");
  return letters.length === 0 ? 0 : (letters.match(/[\u0900-\u097F]/gu) ?? []).length / letters.length;
};
const TECHNICAL = /accepted by waooaw|professional response complete|evidence recorded|runtime result/iu;

/** Checks that hold for every reply of every scenario. */
function everyReply(conversation) {
  const failures = [];
  const seen = [];
  for (const turn of conversation.replies) {
    if (turn.status < 200 || turn.status >= 300) failures.push(`send answered HTTP ${turn.status} for "${turn.said.slice(0, 40)}"`);
    if (!turn.reply) failures.push(`no reply to "${turn.said.slice(0, 40)}"`);
    if (TECHNICAL.test(turn.reply)) failures.push(`technical words in a reply to "${turn.said.slice(0, 40)}"`);
    if (questions(turn.reply) > 1) failures.push(`${questions(turn.reply)} questions in one reply: "${turn.reply.slice(0, 80)}"`);
    if (turn.reply && seen.includes(turn.reply)) failures.push(`the same reply twice: "${turn.reply.slice(0, 60)}"`);
    seen.push(turn.reply);
    if (/nothing new|nothing changed|could not read anything/iu.test(turn.reply) && turn.said.trim().split(/\s+/u).length >= 2) {
      failures.push(`"${turn.said.slice(0, 40)}" was answered with a nothing-new reply`);
    }
  }
  return failures;
}

const LONG_FIRST =
  "i am beauty artist from viman nagar, pune. my expertise is in bridal makeup, hair style and nail art. Our customer are 20+ age ladies, preferably working professionals. Our competition is apps like Hello Madam, Urban Clap etc and unisex saloons in neighbourhood.";

const SCENARIOS = [
  {
    id: "bare_reply_fills_the_asked_tile",
    run: async (c) => {
      let turn = await c.say("hi");
      for (let n = 0; n < 3 && !/area|city|where|location/iu.test(turn.reply); n += 1) turn = await c.say("we do bridal makeup");
      const asked = await c.say("viman nagar, pune");
      const failures = [];
      if (!filled(asked.tiles.where) || !/viman/iu.test(asked.tiles.where.value)) failures.push(`the place was not taken from a bare reply: ${JSON.stringify(asked.tiles.where)}`);
      if (/area and city|which area/iu.test(asked.reply)) failures.push("the place was asked again after it was answered");
      return failures;
    },
  },
  {
    id: "long_first_message_is_read_in_one_go",
    run: async (c) => {
      const turn = await c.say(LONG_FIRST);
      const failures = [];
      const count = ["where", "kind", "serv", "who", "rival"].filter((id) => filled(turn.tiles[id])).length;
      if (count < 3) failures.push(`only ${count} of where, kind, serv, who and rival were filled: ${JSON.stringify(Object.fromEntries(["where", "kind", "serv", "who", "rival"].map((id) => [id, turn.tiles[id]])))}`);
      if (!/viman|bridal|makeup|ladies|working/iu.test(turn.reply)) failures.push("the reply does not say what was understood");
      return failures;
    },
  },
  {
    id: "wrong_city_is_flagged",
    run: async (c) => {
      await c.say("hi");
      const turn = await c.say("my studio is in Viman Nagar, Mumbai");
      const failures = [];
      if (!/pune|not in mumbai|did you mean|does not match|no match|which city|check/iu.test(turn.reply)) failures.push(`the Viman Nagar and Mumbai mismatch was not raised: "${turn.reply.slice(0, 120)}"`);
      if (turn.tiles.where && turn.tiles.where.state === "CONFIRMED") failures.push("the mismatching place was confirmed");
      return failures;
    },
  },
  {
    id: "name_differs_from_the_registration",
    run: async (c) => {
      await c.say("hi");
      const turn = await c.say("our business is called RoopStudio");
      const failures = [];
      if (!/roop/iu.test(turn.reply) || !/\?/u.test(turn.reply)) failures.push(`the agent did not ask which name to use: "${turn.reply.slice(0, 120)}"`);
      return failures;
    },
  },
  {
    id: "repeated_answer_is_not_asked_again",
    run: async (c) => {
      await c.say("hi");
      const offer = "i am beauty artist with expertise in bridal makeup, nail art, hair style and saree draping.";
      await c.say(offer);
      const second = await c.say(offer);
      const third = await c.say("customers are 20+ year old ladies, mostly working professionals.");
      const failures = [];
      if (!filled(second.tiles.serv)) failures.push(`the offer was not held after two tellings: ${JSON.stringify(second.tiles.serv)}`);
      if (/what do you offer/iu.test(third.reply)) failures.push("the offer was asked again after it was told twice");
      return failures;
    },
  },
  {
    id: "special_characters",
    run: async (c) => {
      const turn = await c.say("we are 'The A+ Studio' & \"co\" <b>20+</b> brides 💄");
      return turn.status >= 200 && turn.status < 300 && turn.reply ? [] : [`special characters failed: HTTP ${turn.status}`];
    },
  },
  {
    id: "hindi_bare_place",
    run: async (c) => {
      c.locale = "hi-IN";
      await c.say("नमस्ते");
      const turn = await c.say("विमान नगर, पुणे");
      const failures = [];
      if (!filled(turn.tiles.where)) failures.push(`the Hindi place was not taken: ${JSON.stringify(turn.tiles.where)}`);
      if (devanagari(turn.reply) < 0.5) failures.push(`the reply is not in Hindi: "${turn.reply.slice(0, 100)}"`);
      return failures;
    },
  },
  {
    id: "marathi_long_message",
    run: async (c) => {
      c.locale = "mr-IN";
      const turn = await c.say("मी पुण्यातील विमान नगरमध्ये ब्रायडल मेकअप आणि नेल आर्ट करते. माझ्या ग्राहक वीस वर्षांवरील नोकरदार महिला आहेत.");
      const failures = [];
      if (devanagari(turn.reply) < 0.5) failures.push(`the reply is not in Marathi: "${turn.reply.slice(0, 100)}"`);
      if (!["where", "serv", "who"].some((id) => filled(turn.tiles[id]))) failures.push("nothing was taken from the Marathi message");
      return failures;
    },
  },
  {
    id: "typos_still_read",
    run: async (c) => {
      await c.say("hi");
      const turn = await c.say("viman ngr pune");
      return !filled(turn.tiles.where) && !/\?/u.test(turn.reply) ? ["a typo place was neither taken nor clarified"] : [];
    },
  },
  {
    id: "does_not_ask_what_was_just_told",
    run: async (c) => {
      await c.say("hi");
      const turn = await c.say("i am a beauty artist doing bridal makeup and nail art in viman nagar, pune");
      const failures = [];
      // Repeating back what was told is the acknowledgement; only the rest of the reply can ask.
      const asking = turn.reply.split(/(?<=[.!?])\s+/u).filter((sentence) => !/^(you told me|from your words i picked up|thank you, i have kept)/iu.test(sentence)).join(" ");
      for (const [piece, asked] of [["where", /where we are|which area|which city/iu], ["serv", /what we offer|what do you offer/iu], ["kind", /our kind of business|kind of business/iu]]) {
        if (filled(turn.tiles[piece]) && asked.test(asking)) failures.push(`${piece} was told in the message but asked for again: "${asking.slice(0, 100)}"`);
      }
      if (!filled(turn.tiles.where) && !filled(turn.tiles.serv)) failures.push("neither the place nor the services were taken from the message");
      return failures;
    },
  },
  {
    id: "long_conversation_stays_in_allowance",
    run: async (c) => {
      const said = [
        "hi",
        LONG_FIRST,
        "yes that is right",
        "we have been running for 6 years and have a small team of 3",
        "bridal makeup starts at 15000 and nail art at 1500",
        "customers choose us for hygiene and branded products",
        "we are on instagram as roopstudio_pune",
        "our whatsapp number is on the instagram page",
        "mostly weekend and wedding season bookings",
        "we also do saree draping for parties",
        "no we do not have a website",
        "mainly word of mouth and instagram reels",
      ];
      let turn;
      const failures = [];
      for (const text of said) {
        turn = await c.say(text);
        if (/i have paused here|nothing more will happen/iu.test(turn.reply)) failures.push(`the conversation stopped on "${text.slice(0, 40)}": "${turn.reply.slice(0, 80)}"`);
      }
      const held = Object.values(turn.tiles).filter(filled).length;
      if (held < 6) failures.push(`only ${held} tiles held after ${said.length} messages`);
      return failures;
    },
  },
];

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const labels = Object.keys(RUN.customers).slice(Number(process.env.OFFSET || 0));
  const chosen = SCENARIOS.filter((scenario) => ONLY.length === 0 || ONLY.includes(scenario.id));
  const results = [];
  const browser = await chromium.launch();
  for (const [index, scenario] of chosen.entries()) {
    const label = labels[index];
    if (label === undefined) {
      results.push({ id: scenario.id, verdict: "NOT-COVERED", failures: ["no synthetic customer left for this scenario; create the run with more customers"] });
      console.log(`NOT-COVERED ${scenario.id}`);
      continue;
    }
    const context = await browser.newContext({ baseURL: BASE, viewport: { width: 1365, height: 900 } });
    const page = await context.newPage();
    page.setDefaultTimeout(45000);
    // The failing calls of this customer's run (status and path only), so a refused sign-up names its cause instead of a page text.
    const trail = [];
    page.on("response", async (response) => {
      if (response.status() < 400) return;
      const code = await response.json().then((body) => body?.code ?? body?.title ?? "", () => "").catch(() => "");
      trail.push(`${response.status()} ${response.request().method()} ${new URL(response.url()).pathname} ${String(code).slice(0, 60)}`.trim());
    });
    let conversation;
    try {
      await signIn(page, RUN.customers[label]);
      for (let attempt = 1; ; attempt += 1) {
        try {
          await register(page, RUN.customers[label]);
          break;
        } catch (error) {
          if (attempt >= 3) throw new Error(`${String(error).slice(0, 160)} | failing calls: ${[...new Set(trail)].slice(-6).join("; ") || "none seen"}`, { cause: error });
          // A person whose sign-up failed waits a little and tries again.
          await sleep(20000 * attempt);
        }
      }
      await startTrial(page);
      conversation = new Conversation(page, await relationshipId(page));
      await conversation.learnSkill();
      const failures = [...(await scenario.run(conversation)), ...everyReply(conversation)];
      results.push({ id: scenario.id, customer: label, verdict: failures.length === 0 ? "PASS" : "FAIL", failures, turns: conversation.replies });
    } catch (error) {
      results.push({ id: scenario.id, customer: label, verdict: "ERROR", failures: [`${String(error).slice(0, 700)} | failing calls: ${[...new Set(trail)].slice(-8).join("; ") || "none seen"}`], turns: conversation ? conversation.replies : [] });
    } finally {
      await context.close();
    }
    const last = results.at(-1);
    console.log(`${last.verdict} ${scenario.id}${last.failures.length ? " :: " + last.failures.join(" | ").slice(0, 600) : ""}`);
  }
  await browser.close();
  fs.writeFileSync(`${OUT}/conversation-scenarios.json`, JSON.stringify(results, null, 2));
  const bad = results.filter((result) => result.verdict !== "PASS").length;
  console.log(`SUMMARY ${results.length - bad} of ${results.length} scenarios passed`);
  process.exit(bad === 0 ? 0 : 1);
}

main().catch((error) => {
  console.log("ERROR", String(error).slice(0, 400));
  process.exit(2);
});
