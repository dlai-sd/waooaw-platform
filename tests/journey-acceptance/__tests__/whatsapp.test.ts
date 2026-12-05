// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R012, R014
// Constitutional basis: C-023, C-049, C-059
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import type { FetchLike } from "../lib/razorpay.ts";
import {
  WhatsAppDriverRefusal,
  awaitReplies,
  buildInbound,
  driverConfig,
  isMetaHost,
  readOutbound,
  seedPlan,
  sendInbound,
  sign,
  waitingItems,
} from "../lib/whatsapp.ts";

interface Call {
  url: string;
  method?: string;
  headers?: Record<string, string>;
  body?: string;
}

function recorder(status = 200, answer: unknown = {}): { fetchImpl: FetchLike; calls: Call[] } {
  const calls: Call[] = [];
  const fetchImpl: FetchLike = async (url, init) => {
    calls.push({ url, method: init?.method, headers: init?.headers, body: init?.body });
    return { ok: status >= 200 && status < 300, status, text: async () => JSON.stringify(answer) };
  };
  return { fetchImpl, calls };
}

const send = {
  callbackOrigin: "https://whatsapp-demo.example.test",
  secret: "wh-test",
  sandboxNumbers: ["+15550100001"],
  from: "+15550100001",
  messageId: "wamid.test-1",
  text: "PLAN",
  timestamp: 1_700_000_000,
  wabaId: "waba-test",
  phoneNumberId: "phone-test",
};

test("the signature is the sha256= HMAC of the raw body (RFC 4231 case 2)", () => {
  const expected = ["5bdcc146bf60754e6a042426089575c7", "5a003f089d2739839dec58b964ec3843"].join("");
  assert.equal(sign("what do ya want for nothing?", "Jefe"), `sha256=${expected}`);
  const body = buildInbound(send);
  assert.equal(sign(body, "wh-test"), `sha256=${createHmac("sha256", "wh-test").update(body).digest("hex")}`);
});

test("the inbound body is the Meta cloud-api envelope with digits-only sender and string timestamp", () => {
  const parsed = JSON.parse(buildInbound(send)) as {
    object: string;
    entry: Array<{ id: string; changes: Array<{ value: { metadata: { phone_number_id: string }; messages: Array<Record<string, unknown>> } }> }>;
  };
  assert.equal(parsed.object, "whatsapp_business_account");
  assert.equal(parsed.entry[0].id, "waba-test");
  assert.equal(parsed.entry[0].changes[0].value.metadata.phone_number_id, "phone-test");
  assert.deepEqual(parsed.entry[0].changes[0].value.messages, [
    { from: "15550100001", id: "wamid.test-1", timestamp: "1700000000", type: "text", text: { body: "PLAN" } },
  ]);
  assert.throws(() => buildInbound({ ...send, wabaId: undefined }, {}), WhatsAppDriverRefusal);
});

test("a sender that is not a registered sandbox number is refused before any request", async () => {
  const { fetchImpl, calls } = recorder();
  await assert.rejects(sendInbound(fetchImpl, { ...send, from: "+15550100002" }), /not a registered sandbox number/);
  await assert.rejects(sendInbound(fetchImpl, { ...send, sandboxNumbers: [] }), WhatsAppDriverRefusal);
  assert.equal(calls.length, 0);
});

test("a Meta host is refused before any request, and a look-alike platform host is not", async () => {
  const { fetchImpl, calls } = recorder();
  for (const origin of ["https://graph.facebook.com", "https://www.facebook.com", "https://api.whatsapp.com", "https://x.meta.com"]) {
    await assert.rejects(sendInbound(fetchImpl, { ...send, callbackOrigin: origin }), /never calls Meta/);
  }
  await assert.rejects(sendInbound(fetchImpl, { ...send, callbackOrigin: "not a url" }), WhatsAppDriverRefusal);
  assert.equal(calls.length, 0);
  assert.equal(isMetaHost("whatsapp-demo.example.test"), false);
  assert.equal(isMetaHost("notfacebook.com"), false);
});

test("the same message id delivered twice sends the identical signed body", async () => {
  const { fetchImpl, calls } = recorder();
  const first = await sendInbound(fetchImpl, send);
  const second = await sendInbound(fetchImpl, send);
  assert.equal(first.sent, second.sent);
  assert.equal(calls.length, 2);
  assert.equal(calls[0].body, calls[1].body);
  assert.equal(calls[0].headers?.["X-Hub-Signature-256"], calls[1].headers?.["X-Hub-Signature-256"]);
  assert.equal(calls[0].url, "https://whatsapp-demo.example.test/api/v1/channels/whatsapp/webhook");
  assert.equal(calls[0].method, "POST");
  assert.equal(calls[0].headers?.["X-Hub-Signature-256"], sign(first.sent, "wh-test"));
});

test("readOutbound asks the acceptance route for the tenant's recorded text under the run", async () => {
  const { fetchImpl, calls } = recorder(200, { messages: [{ sequence: 3, text: "Reply APPROVE 1 V1", recordedAt: "2026-12-03T10:00:00Z" }] });
  const read = await readOutbound(fetchImpl, { apiOrigin: "https://api.example.test", runId: "run-12345678", tenantId: "tenant-1", token: "tok", limit: 5 });
  assert.equal(calls[0].method, "GET");
  assert.equal(calls[0].url, "https://api.example.test/internal/v1/acceptance/runs/run-12345678/whatsapp-outbound?tenantId=tenant-1&limit=5");
  assert.equal(calls[0].headers?.Authorization, "Bearer tok");
  assert.deepEqual(read.messages.map((message) => message.sequence), [3]);
  const absent = await readOutbound(recorder(404).fetchImpl, { apiOrigin: "https://api.example.test", runId: "run-12345678", tenantId: "t", token: "tok" });
  assert.deepEqual(absent, { status: 404, messages: [] });
});

test("seedPlan posts the run's seed body and reports an absent route as its status", async () => {
  const request = { relationshipId: "r", labels: ["Dental clinic"], items: [] };
  const { fetchImpl, calls } = recorder(200, { tenantId: "t-1", labelsConfirmed: 1, itemsStored: 0, items: [] });
  const seeded = await seedPlan(fetchImpl, { apiOrigin: "https://api.example.test", runId: "run-12345678", token: "tok", request });
  assert.equal(calls[0].method, "POST");
  assert.equal(calls[0].url, "https://api.example.test/internal/v1/acceptance/runs/run-12345678/operation-seed");
  assert.deepEqual(JSON.parse(calls[0].body ?? "{}"), request);
  assert.equal(seeded.labelsConfirmed, 1);
  assert.equal(seeded.tenantId, "t-1");
  const absent = await seedPlan(recorder(404).fetchImpl, { apiOrigin: "https://api.example.test", runId: "run-12345678", token: "tok", request });
  assert.equal(absent.status, 404);
});

test("seedPlan reports the refusal code of a problem response", async () => {
  const refused = await seedPlan(recorder(409, { code: "ACCEPTANCE_SEED_REFUSED_OPERATION_GATE_BLOCKED" }).fetchImpl, {
    apiOrigin: "https://api.example.test",
    runId: "run-12345678",
    token: "tok",
    request: { relationshipId: "r", labels: [], items: [] },
  });
  assert.equal(refused.status, 409);
  assert.equal(refused.code, "ACCEPTANCE_SEED_REFUSED_OPERATION_GATE_BLOCKED");
});

test("replies are awaited until a newer one is recorded, and plan lines are read back", async () => {
  let reads = 0;
  const fresh = await awaitReplies(
    async () => {
      reads += 1;
      return reads < 3 ? [{ sequence: 1, text: "old", recordedAt: "" }] : [{ sequence: 1, text: "old", recordedAt: "" }, { sequence: 2, text: "new", recordedAt: "" }];
    },
    1,
    { delayMs: 0, sleep: async () => undefined },
  );
  assert.deepEqual(fresh.map((message) => message.text), ["new"]);
  assert.deepEqual(await awaitReplies(async () => [], 0, { attempts: 2, sleep: async () => undefined }), []);
  assert.deepEqual(waitingItems("You have 2 waiting:\n1. Theme (v2) - needs approval\n2. Post one (v1) - needs approval\nReply APPROVE 1 V2"), [
    { number: 1, title: "Theme", version: 2 },
    { number: 2, title: "Post one", version: 1 },
  ]);
});

test("driver configuration names what is missing and never defaults a secret", () => {
  const none = driverConfig({});
  assert.equal(none.config, undefined);
  assert.ok(none.missing.includes("ACCEPTANCE_WHATSAPP_WEBHOOK_SECRET"));
  const all = driverConfig({
    ACCEPTANCE_WHATSAPP_CALLBACK_ORIGIN: "https://whatsapp-demo.example.test",
    ACCEPTANCE_WHATSAPP_WEBHOOK_SECRET: "wh-test",
    ACCEPTANCE_WHATSAPP_SANDBOX_RECIPIENT: "+15550100001",
    ACCEPTANCE_WHATSAPP_WABA_ID: "waba-test",
    ACCEPTANCE_WHATSAPP_PHONE_NUMBER_ID: "phone-test",
  });
  assert.deepEqual(all.missing, []);
  assert.equal(all.config?.sandboxNumber, "+15550100001");
});
