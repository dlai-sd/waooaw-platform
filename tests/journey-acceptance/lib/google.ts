// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §7 W3 Provider (YouTube Data API, test channel)
// Constitutional basis: C-059 (Implementation Traceability), C-023 (Evidence First), C-063 (Data Minimisation)
import type { FetchLike } from "./razorpay.ts";

export class GoogleModeError extends Error {}

const API = "https://www.googleapis.com/youtube/v3";
const CHANNEL_ID = /^UC[0-9A-Za-z_-]{22}$/u;
const PLAYLIST_ID = /^[0-9A-Za-z_-]{10,64}$/u;
const VIDEO_ID = /^[0-9A-Za-z_-]{11}$/u;

export interface ChannelFacts {
  id: string;
  title: string;
  videoCount: number;
  uploadsPlaylist: string;
}

export interface VideoFacts {
  id: string;
  title: string;
  views: number | null;
  likes: number | null;
  comments: number | null;
}

/** A read with the harness's own public API key. The key is never part of a message, so a failure cannot leak it. */
async function read<T>(fetchImpl: FetchLike, apiKey: string, path: string): Promise<T> {
  const separator = path.includes("?") ? "&" : "?";
  const response = await fetchImpl(`${API}${path}${separator}key=${encodeURIComponent(apiKey)}`);
  if (!response.ok) {
    throw new GoogleModeError(`the YouTube Data API answered HTTP ${response.status} for ${path.split("?")[0]}`);
  }
  return JSON.parse(await response.text()) as T;
}

function count(value: unknown): number | null {
  const parsed = typeof value === "string" ? Number.parseInt(value, 10) : typeof value === "number" ? value : Number.NaN;
  return Number.isFinite(parsed) ? parsed : null;
}

/** The test channel as YouTube itself reports it (W3), found by its channel id; a channel that does not exist is undefined. */
export async function readChannel(fetchImpl: FetchLike, apiKey: string, channelId: string): Promise<ChannelFacts | undefined> {
  if (!CHANNEL_ID.test(channelId)) {
    throw new GoogleModeError("the configured test channel is not a YouTube channel id (it begins UC and has 24 characters)");
  }
  const body = await read<{
    items?: {
      id: string;
      snippet?: { title?: string };
      statistics?: { videoCount?: string };
      contentDetails?: { relatedPlaylists?: { uploads?: string } };
    }[];
  }>(fetchImpl, apiKey, `/channels?part=snippet,statistics,contentDetails&id=${channelId}`);
  const item = body.items?.[0];
  if (item === undefined) {
    return undefined;
  }
  return {
    id: item.id,
    title: item.snippet?.title ?? "",
    videoCount: count(item.statistics?.videoCount) ?? 0,
    uploadsPlaylist: item.contentDetails?.relatedPlaylists?.uploads ?? "",
  };
}

/** The newest public videos of the test channel with their public counts (W3). */
export async function readLatestVideos(fetchImpl: FetchLike, apiKey: string, uploadsPlaylist: string, limit = 10): Promise<VideoFacts[]> {
  if (!PLAYLIST_ID.test(uploadsPlaylist)) {
    throw new GoogleModeError("the uploads playlist identifier is not valid");
  }
  const listed = await read<{ items?: { contentDetails?: { videoId?: string } }[] }>(
    fetchImpl,
    apiKey,
    `/playlistItems?part=contentDetails&playlistId=${uploadsPlaylist}&maxResults=${Math.min(Math.max(limit, 1), 50)}`,
  );
  const ids = (listed.items ?? []).map((item) => item.contentDetails?.videoId ?? "").filter((id) => VIDEO_ID.test(id));
  if (ids.length === 0) {
    return [];
  }
  const detail = await read<{
    items?: { id: string; snippet?: { title?: string }; statistics?: { viewCount?: string; likeCount?: string; commentCount?: string } }[];
  }>(fetchImpl, apiKey, `/videos?part=snippet,statistics&id=${ids.join(",")}`);
  const byId = new Map((detail.items ?? []).map((item) => [item.id, item]));
  return ids.flatMap((id) => {
    const item = byId.get(id);
    return item === undefined
      ? []
      : [
          {
            id,
            title: item.snippet?.title ?? "",
            views: count(item.statistics?.viewCount),
            likes: count(item.statistics?.likeCount),
            comments: count(item.statistics?.commentCount),
          },
        ];
  });
}

/**
 * The saved Google session may only ever connect the configured test channel; any other channel stops the run, as the Meta
 * test-user check does for Meta (AD-006). The comparison is on the channel id the product recorded, never on a name.
 */
export function assertTestChannel(connectedChannelId: string | undefined, expectedChannelId: string): void {
  if (connectedChannelId === undefined || connectedChannelId !== expectedChannelId) {
    throw new GoogleModeError("the connected YouTube channel is not the configured test channel; refusing to continue");
  }
}

/** Compares what the product showed with what YouTube reports, by title, so a counter that moved a moment later cannot fail the claim. */
export function sameVideos(shownTitles: string[], provider: VideoFacts[]): boolean {
  const shown = [...shownTitles].sort();
  const actual = provider.map((video) => video.title).sort();
  return shown.length === actual.length && shown.every((title, index) => title === actual[index]);
}
