// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §7 W2 and W3 readers (WC-199 slice 7)
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)
import assert from "node:assert/strict";
import { test } from "node:test";
import { GoogleModeError, assertTestChannel, readChannel, readLatestVideos, sameVideos } from "../lib/google.ts";
import { scanText } from "../lib/guards.ts";
import { connectionFor } from "../lib/platform.ts";
import type { FetchLike } from "../lib/razorpay.ts";

const CHANNEL = `UC${"a".repeat(22)}`;

function answer(status: number, body: unknown): ReturnType<FetchLike> {
  return Promise.resolve({ ok: status < 300, status, text: async () => JSON.stringify(body) });
}

test("the test channel is read by id with the harness key, and the key never appears in an error", async () => {
  let seen = "";
  const fetchImpl: FetchLike = (url) => {
    seen = url;
    return answer(200, {
      items: [{ id: CHANNEL, snippet: { title: "Testing channel" }, statistics: { videoCount: "3" }, contentDetails: { relatedPlaylists: { uploads: "UUuploadsplaylist01" } } }],
    });
  };
  const channel = await readChannel(fetchImpl, "key-value", CHANNEL);
  assert.deepEqual(channel, { id: CHANNEL, title: "Testing channel", videoCount: 3, uploadsPlaylist: "UUuploadsplaylist01" });
  assert.match(seen, /^https:\/\/www\.googleapis\.com\/youtube\/v3\/channels\?part=snippet,statistics,contentDetails&id=UC/u);
  assert.equal(await readChannel(() => answer(200, { items: [] }), "key-value", CHANNEL), undefined);
  await assert.rejects(readChannel(() => answer(403, {}), "secret-key", CHANNEL), (error: Error) => error instanceof GoogleModeError && !error.message.includes("secret-key") && /HTTP 403/u.test(error.message));
  await assert.rejects(readChannel(() => answer(200, {}), "key-value", "../channels"), /not a YouTube channel id/u);
});

test("the latest videos come back with their public counts and a malformed playlist is refused", async () => {
  const calls: string[] = [];
  const fetchImpl: FetchLike = (url) => {
    calls.push(url);
    return url.includes("/playlistItems")
      ? answer(200, { items: [{ contentDetails: { videoId: "abcdefghijk" } }, { contentDetails: { videoId: "not valid" } }] })
      : answer(200, { items: [{ id: "abcdefghijk", snippet: { title: "First video" }, statistics: { viewCount: "7", likeCount: "2" } }] });
  };
  const videos = await readLatestVideos(fetchImpl, "key-value", "UUuploadsplaylist01", 10);
  assert.deepEqual(videos, [{ id: "abcdefghijk", title: "First video", views: 7, likes: 2, comments: null }]);
  assert.match(calls[1], /id=abcdefghijk$|id=abcdefghijk&/u);
  assert.deepEqual(await readLatestVideos(() => answer(200, { items: [] }), "key-value", "UUuploadsplaylist01"), []);
  await assert.rejects(readLatestVideos(() => answer(200, {}), "key-value", "../x"), /not valid/u);
});

test("only the configured test channel may stay connected", () => {
  assert.doesNotThrow(() => assertTestChannel(CHANNEL, CHANNEL));
  assert.throws(() => assertTestChannel(`UC${"b".repeat(22)}`, CHANNEL), GoogleModeError);
  assert.throws(() => assertTestChannel(undefined, CHANNEL), GoogleModeError);
});

test("shown titles match the provider by title, whatever the order and however the counts moved", () => {
  const provider = [
    { id: "a", title: "One", views: 1, likes: 0, comments: 0 },
    { id: "b", title: "Two", views: 9, likes: 3, comments: 1 },
  ];
  assert.equal(sameVideos(["Two", "One"], provider), true);
  assert.equal(sameVideos(["One"], provider), false);
  assert.equal(sameVideos(["One", "Three"], provider), false);
});

test("Google and LinkedIn-style credentials in a response are findings", () => {
  assert.deepEqual(scanText(`{"note":"ya29.${"a".repeat(30)}"}`), ["google-access-token"]);
  assert.deepEqual(scanText(`1//${"b".repeat(30)}`), ["google-refresh-token"]);
  assert.deepEqual(scanText(`AIza${"c".repeat(35)}`), ["google-api-key"]);
  assert.deepEqual(scanText(`GOCSPX-${"d".repeat(24)}`), ["google-client-secret"]);
  assert.deepEqual(scanText("the channel is 1//ok"), []);
});

test("a step reads the connection of its own platform, never the first one listed", () => {
  const listed = [
    { provider: "youtube", status: "CONNECTED", id: "y1" },
    { provider: "meta", status: "REVOKED", id: "m1" },
    { provider: "meta", status: "CONNECTED", id: "m2" },
  ];
  assert.equal(connectionFor(listed, "meta")?.id, "m2");
  assert.equal(connectionFor(listed, "youtube")?.id, "y1");
  assert.equal(connectionFor(listed.slice(0, 2), "meta"), undefined);
  assert.equal(connectionFor(listed.slice(0, 2), "meta", true)?.id, "m1");
  assert.equal(connectionFor({ not: "a list" }, "meta"), undefined);
});
