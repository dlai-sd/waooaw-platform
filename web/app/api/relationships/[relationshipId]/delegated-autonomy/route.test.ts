/** @jest-environment node */

import { NextRequest } from "next/server";
import { accessTokenFromRequest } from "@/lib/server-auth";
import { GET, POST } from "./route";

jest.mock("@/lib/server-auth", () => ({ accessTokenFromRequest: jest.fn() }));

const originalFetch = global.fetch;
const id = "33333333-3333-4333-8333-333333333333";
const params = Promise.resolve({ relationshipId: id });
const request = (body?: unknown, method = "POST") =>
  new NextRequest(
    `http://localhost/api/relationships/${id}/delegated-autonomy`,
    {
      method,
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    },
  );

describe("delegated autonomy proxy", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(accessTokenFromRequest).mockResolvedValue("access-token");
  });
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("refuses anyone who is not signed in and any action outside the closed list", async () => {
    jest.mocked(accessTokenFromRequest).mockResolvedValueOnce(undefined);
    expect((await POST(request({ action: "PAUSE" }), { params })).status).toBe(
      401,
    );
    global.fetch = jest.fn();
    expect(
      (await POST(request({ action: "DELETE_EVERYTHING" }), { params })).status,
    ).toBe(400);
    expect(fetch).not.toHaveBeenCalled();
  });

  it("forwards only the action, with the customer token, and reads the status", async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({
          state: "PAUSED",
          revision: 2,
          allowed: ["RESUME"],
        }),
        text: async () =>
          '{"state":"PAUSED","revision":2,"allowed":["RESUME"]}',
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({
          state: "PAUSED",
          revision: 2,
          allowed: ["RESUME"],
        }),
        text: async () =>
          '{"state":"PAUSED","revision":2,"allowed":["RESUME"]}',
      });
    const changed = await POST(request({ action: "PAUSE", evil: "x" }), {
      params,
    });
    expect(changed.status).toBe(200);
    const [url, init] = jest.mocked(fetch).mock.calls[0];
    expect(String(url)).toContain(
      `/api/v1/employment/relationships/${id}/delegated-autonomy`,
    );
    expect(JSON.parse(String(init?.body))).toEqual({ action: "PAUSE" });
    expect((init?.headers as Record<string, string>).Authorization).toBe(
      "Bearer access-token",
    );
    expect((await GET(request(undefined, "GET"), { params })).status).toBe(200);
  });
});
