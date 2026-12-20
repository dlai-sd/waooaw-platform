// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §6 Slice 1 Journey (customer actions)
// Constitutional basis: C-059 (Implementation Traceability)
import type { Locator, Page } from "@playwright/test";
import type { SyntheticCustomer } from "../../lib/keycloak.ts";
import { totp } from "../../lib/totp.ts";

/** Signs in through the product's own entry and the real Keycloak form, including the OTP step-up when it is asked for. */
export async function signIn(page: Page, customer: SyntheticCustomer): Promise<void> {
  // The login page fetches its own CSRF token on load, and a token fetched while that is in flight can be rejected (the start
  // then answers HTTP 503 right after a sign-out); load, let it settle, and try again a bounded number of times.
  let authorizationUrl = "";
  for (let attempt = 0; attempt < 3 && !authorizationUrl.startsWith("http"); attempt += 1) {
    // A navigation still in flight from the sign-out can abort this one; wait for it to land and try again.
    const loaded = await page.goto("/login").then(
      () => true,
      () => false,
    );
    if (!loaded) {
      await page.waitForTimeout(1500);
      continue;
    }
    await settle(page);
    // The login page no longer offers an email or Keycloak button, and /api/auth/signin now redirects back to /login. A synthetic
    // customer therefore starts the same NextAuth Keycloak sign-in the page's own provider command starts (csrf, then POST), and
    // lands on the real Keycloak form.
    authorizationUrl = await page.evaluate(async () => {
      const csrf = (await (await fetch("/api/auth/csrf")).json()) as { csrfToken?: string };
      const response = await fetch("/api/auth/signin/keycloak", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ callbackUrl: "/home", waooawIntent: "LOGIN", csrfToken: csrf.csrfToken ?? "", json: "true" }),
      });
      const body = (await response.json().catch(() => null)) as { url?: string } | null;
      return body?.url ?? `HTTP ${response.status}`;
    });
    if (!authorizationUrl.startsWith("http")) {
      await page.waitForTimeout(1500 * (attempt + 1));
    }
  }
  if (!authorizationUrl.startsWith("http")) {
    throw new Error(`the sign-in could not be started (${authorizationUrl})`);
  }
  await page.goto(authorizationUrl);
  await page.locator("#username").fill(customer.username);
  await page.locator("#password").fill(customer.password);
  await page.locator("#kc-login").click();
  const asksForOtp = await page
    .locator("#otp")
    .waitFor({ state: "visible", timeout: 8000 })
    .then(() => true)
    .catch(() => false);
  if (asksForOtp) {
    await page.locator("#otp").fill(totp(customer.otpSecret, Date.now()));
    await page.locator("#kc-login").click();
  }
  try {
    await page.waitForURL((url) => !url.pathname.startsWith("/login") && !url.pathname.startsWith("/api/auth"), { timeout: 60_000, waitUntil: "commit" });
  } catch (error) {
    const seen = (await bodyText(page).catch(() => "")).replace(/\s+/g, " ").slice(0, 300);
    throw new Error(`sign-in did not leave ${new URL(page.url()).pathname}: ${seen}`, { cause: error });
  }
}

/** The customer's own fictitious number (+1555 range, as the walk uses); the platform answers a synthetic customer with its fixed test code and sends nothing. */
export function syntheticMobile(customer: SyntheticCustomer): string {
  const digits = customer.userId.replace(/[^0-9a-f]/gi, "").slice(0, 7);
  return `+1555${String(Number.parseInt(digits, 16) % 10_000_000).padStart(7, "0")}`;
}

/**
 * The number the WhatsApp journeys speak from for one run. The platform lets one verified number belong to one account only
 * (DUPLICATE_RESOLUTION_REQUIRED), and its records are never deleted, so a fixed number works for the first run and is refused
 * for every later one. The driver only posts signed messages and needs no real phone, so each run uses its customer A's own
 * fictitious number, which also means no real person is ever messaged. ACCEPTANCE_WHATSAPP_SANDBOX_MODE=fixed keeps the vault number.
 */
export function sandboxNumberFor(customerA: SyntheticCustomer, env: Record<string, string | undefined> = process.env): string {
  const fixed = env.ACCEPTANCE_WHATSAPP_SANDBOX_MODE === "fixed" ? env.ACCEPTANCE_WHATSAPP_SANDBOX_RECIPIENT : undefined;
  return fixed && fixed !== "" ? fixed : syntheticMobile(customerA);
}

/**
 * Completes the product's own registration for a signed-in synthetic customer (profile, WhatsApp number with the test code,
 * confirm), so the Trial and Hire commands are offered. Nothing happens for a customer who is already registered.
 */
export async function completeRegistration(page: Page, customer: SyntheticCustomer, mobile?: string): Promise<void> {
  await page.goto("/register?returnTo=%2Fmarketplace", { waitUntil: "domcontentloaded" });
  const name = page.locator('input[autocomplete="name"]');
  const phone = page.locator('input[type="tel"]');
  const finish = page.getByRole("button", { name: /^register$/i });
  const first = await Promise.race([
    name.waitFor({ state: "visible", timeout: 20_000 }).then(() => "profile"),
    phone.waitFor({ state: "visible", timeout: 20_000 }).then(() => "phone"),
    finish.waitFor({ state: "visible", timeout: 20_000 }).then(() => "finish"),
    page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 20_000 }).then(() => "done"),
  ]).catch(() => "done");
  if (first === "done") {
    return;
  }
  if (first === "profile") {
    await name.fill("Synthetic Customer");
    await page.locator('input[autocomplete="organization"]').fill("Synthetic Test Clinic");
    // The website field now follows the business type and also sits in the form, so the type of business is found by its label.
    await page.getByLabel(/type of business/i).fill("Dental clinic");
    await page.getByRole("button", { name: /save and continue/i }).click();
    await phone.waitFor({ state: "visible", timeout: 30_000 });
  }
  if (await phone.isVisible()) {
    await phone.fill(mobile ?? syntheticMobile(customer));
    await page.getByRole("button", { name: /send whatsapp verification code/i }).click();
    const code = page.locator('input[name="code"]');
    await code.waitFor({ state: "visible", timeout: 30_000 });
    await code.fill("123456");
    await page.getByRole("button", { name: /verify code/i }).click();
    await finish.waitFor({ state: "visible", timeout: 30_000 });
  }
  await finish.click();
  try {
    await page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 60_000, waitUntil: "commit" });
  } catch (error) {
    const seen = (await bodyText(page).catch(() => "")).replace(/\s+/g, " ").slice(0, 300);
    throw new Error(`registration did not finish on ${new URL(page.url()).pathname}: ${seen}`, { cause: error });
  }
}

/**
 * WC-203: a person who has chosen nothing is offered a short first-visit welcome once, on the shared edit surface. A synthetic
 * customer skips it as a person would, so it never covers the screen a step reads or taps (on a phone it is a sheet over the
 * bottom menu). Nothing happens when it is not offered.
 */
export async function dismissWelcome(page: Page): Promise<void> {
  const skip = page.locator("dialog.edit-surface").getByRole("button", { name: /skip for now/i }).last();
  const offered = await skip.waitFor({ state: "visible", timeout: 6_000 }).then(
    () => true,
    () => false,
  );
  if (offered) {
    await skip.click();
    await page.waitForTimeout(1_500);
  }
}

export async function signOut(page: Page): Promise<void> {
  // Sign out lives behind the Account icon in the header (WC-197 shell); open it when the command is not already in view.
  const command = page.getByRole("button", { name: /sign out|log out/i }).first();
  if (!(await appears(command, 2000))) {
    await page.locator('summary[aria-label="Account"]').first().click();
  }
  await command.click();
  await page.waitForURL((url) => url.pathname === "/" || url.pathname.startsWith("/login"), { timeout: 30_000 });
  await settle(page);
}

export async function bodyText(page: Page): Promise<string> {
  return page.locator("body").innerText();
}

/** Waits for a control to appear. Playwright's isVisible answers at once and ignores a timeout, so a page still loading would read as absent. */
export async function appears(locator: Locator, timeout = 20_000): Promise<boolean> {
  return locator.waitFor({ state: "visible", timeout }).then(
    () => true,
    () => false,
  );
}

/** What page script can reach: storage and cookies visible to JavaScript. A token here fails the claim. */
export async function scriptVisibleState(page: Page): Promise<string> {
  return page.evaluate(() => JSON.stringify({ local: { ...localStorage }, session: { ...sessionStorage }, cookie: document.cookie }));
}

export async function openProfessionalDisclosure(page: Page, name: RegExp): Promise<void> {
  await page.goto("/marketplace");
  // The offer's Trial and Hire commands are on its marketplace card, so the journey starts from the card. (The card's "Open
  // expanded disclosure" link needs its offer query to resolve; it is not needed to start a trial or a hire.)
  await page.locator("li").filter({ has: page.getByRole("heading", { name }) }).first().waitFor({ state: "visible", timeout: 30_000 });
  await settle(page);
}

/** Opens the offer's marketplace card and its Hire review, reloading once if the card has not shown its Hire command yet. */
export async function openHireReview(page: Page, name: RegExp): Promise<void> {
  const review = page.getByRole("button", { name: /review hire/i });
  for (let attempt = 1; attempt <= 2; attempt += 1) {
    await openProfessionalDisclosure(page, name);
    if (await appears(review.first(), 20_000)) {
      await review.first().click();
      return;
    }
  }
  const seen = (await bodyText(page)).replace(/\s+/gu, " ").slice(0, 300);
  throw new Error(`the offer's Hire command did not appear; the card showed: ${seen}`);
}

/** Waits for the page to be usable. The current web build keeps a connection open, so network idle may never come; it is only given a short window. */
export async function settle(page: Page): Promise<void> {
  await page.waitForLoadState("domcontentloaded");
  await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => undefined);
}

/** Saves the billing name and state a Hire needs before it can be paid; with the details already saved the form is not shown. */
export async function saveBillingDetails(page: Page): Promise<void> {
  const form = page.getByRole("form", { name: /billing details/i });
  if (!(await appears(form, 8000))) {
    return;
  }
  await form.getByLabel(/legal name/i).fill("Acceptance Test Customer");
  await form.getByLabel(/^state/i).selectOption({ index: 1 });
  await form.getByRole("button", { name: /save billing details/i }).click();
  await page.getByText(/billing details saved/i).waitFor({ timeout: 30_000 });
}

export async function acceptTerms(page: Page): Promise<void> {
  const checkbox = page.getByRole("checkbox").first();
  await checkbox.check();
}

export interface TrialHandoff {
  relationshipId: string;
  /** The raw Set-Cookie header of the confirmation, kept to check the one-use My Agents handoff cookie. */
  setCookie: string;
  /** WC222-R003: what the start showed and sent: the terms sentence, whether a separate permission screen appeared, and whether the consent record went with the start. */
  consent: { termsText: string; separateScreenShown: boolean; recordSent: boolean };
}

/** Every relationship id My Agents lists for this customer. */
export async function relationshipIdsOnMyAgents(page: Page): Promise<string[]> {
  await page.goto("/professionals/mine");
  await settle(page);
  const links = await page.locator('a[href^="/relationships/"]').evaluateAll((anchors) => anchors.map((anchor) => anchor.getAttribute("href") ?? ""));
  const ids = links.map((href) => /^\/relationships\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/iu.exec(href)?.[1]?.toLowerCase());
  return [...new Set(ids.filter((id): id is string => id !== undefined))];
}

/** The relationship id of a trial this customer already started (a re-run on the same customers), read from My Agents. */
export async function existingRelationshipId(page: Page): Promise<string | undefined> {
  await page.goto("/professionals/mine");
  await settle(page);
  const links = await page.locator('a[href^="/relationships/"]').evaluateAll((anchors) => anchors.map((anchor) => anchor.getAttribute("href") ?? ""));
  const found = links.map((href) => /^\/relationships\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/iu.exec(href)?.[1]).find((id) => id !== undefined);
  return found?.toLowerCase();
}

/**
 * The customer path to a free trial: disclosure, review, accept the terms, confirm. The product answers with the new
 * relationship and sends the customer to My Agents, so the relationship id comes from that answer, not from the address.
 */
export async function startTrial(page: Page, offer: RegExp): Promise<TrialHandoff> {
  await openProfessionalDisclosure(page, offer);
  await page.getByRole("button", { name: /review free .*trial/i }).click();
  const termsText = ((await page.locator("label").filter({ has: page.getByRole("checkbox") }).first().innerText().catch(() => "")) ?? "").replace(/\s+/gu, " ").trim();
  await acceptTerms(page);
  const confirmation = page.waitForResponse((response) => response.url().includes("/api/acquisition/continue") && response.request().method() === "POST", {
    timeout: 90_000,
  });
  await page.getByRole("button", { name: /confirm free .*trial/i }).click();
  const answer = await confirmation;
  // WC222-R003: reading public pages is agreed in the terms; no separate permission screen is shown, and the same consent record goes with the start.
  const separateScreenShown = (await page.getByRole("button", { name: /read our public pages|^not yet$/i }).count()) > 0;
  const recordSent = /"publicNotice"\s*:\s*\{/u.test(answer.request().postData() ?? "");
  const body = (await answer.json().catch(() => ({}))) as { relationshipId?: string };
  if (body.relationshipId === undefined) {
    throw new Error(`the trial confirmation did not return a relationship (HTTP ${answer.status()})`);
  }
  await page.waitForURL((url) => url.pathname.startsWith("/professionals/mine"), { timeout: 90_000, waitUntil: "commit" });
  return { relationshipId: body.relationshipId.toLowerCase(), setCookie: (await answer.allHeaders())["set-cookie"] ?? "", consent: { termsText, separateScreenShown, recordSent } };
}

/** Collects Razorpay order and checkout identifiers from the application's own JSON responses (never from the provider page). */
export function captureCheckoutIdentifiers(page: Page): { orderId?: string; relationshipId?: string; intentId?: string } {
  const captured: { orderId?: string; relationshipId?: string; intentId?: string } = {};
  page.on("response", async (response) => {
    if (!response.url().includes("/api/") || !(response.headers()["content-type"] ?? "").includes("json")) {
      return;
    }
    try {
      const body: unknown = await response.json();
      const text = JSON.stringify(body);
      captured.orderId ??= /"(?:razorpayOrderId|orderId|provider_order_reference)":"(order_[A-Za-z0-9_-]+)"/u.exec(text)?.[1];
      captured.intentId ??= /"checkoutIntentId":"([0-9a-f-]{36})"/iu.exec(text)?.[1];
      captured.relationshipId ??= /"relationshipId":"([0-9a-f-]{36})"/iu.exec(text)?.[1];
    } catch {
      // Not every JSON response is readable after navigation.
    }
  });
  return captured;
}

/** Pays in Razorpay's sandbox Checkout with the documented test card; `failure` takes the bank page's failure path. */
export async function payInSandboxCheckout(page: Page, outcome: "success" | "failure"): Promise<void> {
  const checkout = page.frameLocator("iframe.razorpay-checkout-frame");
  const card = checkout.getByText(/^cards?$/i).first();
  await card.waitFor({ state: "attached", timeout: 30_000 });
  // The checkout keeps animating, so Playwright's stability wait never settles; the option's own button is clicked in the page.
  await card
    .evaluate((element) => {
      const target = element.closest("button") ?? element.closest("[role='button'], [role='radio'], label, li") ?? element.parentElement ?? element;
      (target as HTMLElement).click();
    })
    .catch(async (error: unknown) => {
    const seen = await checkout.locator("body").innerText({ timeout: 5000 }).catch(() => "the checkout frame did not open");
    const markup = await card.evaluate((element) => element.parentElement?.outerHTML.slice(0, 500) ?? "", undefined, { timeout: 3000 }).catch(() => "no markup");
    throw new Error(`Razorpay Checkout did not offer the card option; it showed: ${seen.replace(/\s+/gu, " ").slice(0, 200)} | ${markup} | ${String(error).replace(/\s+/gu, " ").slice(0, 400)}`);
  });
  // Checkout asks for a mobile number before it opens the card form.
  const contact = checkout.locator("input[name='contact']");
  if (await appears(contact, 8000)) {
    await contact.click();
    await contact.pressSequentially("9123456780", { delay: 40 });
    await checkout.locator("button:visible").filter({ hasText: /^continue$/i }).last().click();
    await contact.waitFor({ state: "hidden", timeout: 15_000 }).catch(async () => {
      await page.screenshot({ path: `${process.env.ACCEPTANCE_OUT ?? "/out"}/checkout-contact.png` }).catch(() => undefined);
      throw new Error("Razorpay Checkout did not accept the mobile number for its contact details");
    });
  }
  const field = (pattern: string) => checkout.locator(`input[name*='${pattern}' i]:not([name='contact']), input[autocomplete='cc-${pattern}'], input[placeholder*='${pattern}' i], input[aria-label*='${pattern}' i]:not([name='contact'])`).first();
  try {
    await field("number").fill("5267 3181 8797 5449", { timeout: 20_000 });
    await field("exp").fill("12/30", { timeout: 10_000 });
    await field("cvv").fill("123", { timeout: 10_000 });
  } catch (error: unknown) {
    const inputs = await checkout.locator("input").evaluateAll((nodes) => nodes.map((node) => ["name", "id", "placeholder", "autocomplete", "aria-label"].map((attribute) => node.getAttribute(attribute) ?? "").join("/")), undefined).catch(() => []);
    const seen = await checkout.locator("body").innerText({ timeout: 3000 }).catch(() => "");
    await page.screenshot({ path: `${process.env.ACCEPTANCE_OUT ?? "/out"}/checkout-failure.png` }).catch(() => undefined);
    throw new Error(`Razorpay card form not found; inputs: ${inputs.join(" | ")}; showed: ${seen.replace(/\s+/gu, " ").slice(0, 250)} (${String(error).replace(/\s+/gu, " ").slice(0, 120)})`);
  }
  const pay = checkout.locator("button:visible").filter({ hasText: /^\s*(continue|proceed|pay\s*(now|₹.*))\s*$/i }).first();
  const choice = outcome === "success" ? /success/i : /failure/i;
  const popup = page.waitForEvent("popup", { timeout: 45_000 }).then((opened) => opened.getByRole("button", { name: choice }));
  const inFrame = checkout.getByRole("button", { name: choice }).waitFor({ state: "visible", timeout: 45_000 }).then(() => checkout.getByRole("button", { name: choice }));
  await pay.click({ timeout: 20_000 }).catch(async (error: unknown) => {
    const buttons = await checkout.locator("button").evaluateAll((nodes) => nodes.map((node) => (node.textContent ?? "").trim().slice(0, 40)));
    await page.screenshot({ path: `${process.env.ACCEPTANCE_OUT ?? "/out"}/checkout-pay.png` }).catch(() => undefined);
    throw new Error(`Razorpay Checkout offered no pay button; buttons: ${buttons.join(" | ")} (${String(error).replace(/\s+/gu, " ").slice(0, 100)})`);
  });
  // Checkout may offer to save the card; the test card is never saved.
  const later = checkout.getByRole("button", { name: /maybe later/i });
  if (await appears(later, 10_000)) {
    await later.click();
  }
  // The sandbox card asks for an OTP; its "Pay on bank's page" link opens the bank page with the Success and Failure choice.
  const bankPage = checkout.getByText(/pay on bank'?s page/i);
  if (await appears(bankPage, 15_000)) {
    await bankPage.click();
  }
  const bankChoice = await Promise.any([popup, inFrame]).catch(async () => {
    await page.screenshot({ path: `${process.env.ACCEPTANCE_OUT ?? "/out"}/checkout-bank.png` }).catch(() => undefined);
    const seen = await checkout.locator("body").innerText({ timeout: 3000 }).catch(() => "");
    throw new Error(`the sandbox bank page offered no ${outcome} choice; the checkout showed: ${seen.replace(/\s+/gu, " ").slice(0, 300)}`);
  });
  await bankChoice.click();
}
