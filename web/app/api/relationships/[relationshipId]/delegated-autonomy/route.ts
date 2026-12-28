import { readServerResponse } from "@/lib/server-failure";
import {
  withServerFailureBoundary,
  readRequestJson,
} from "@/lib/server-failure-boundary";
import { type NextRequest, NextResponse } from "next/server";
import { accessTokenFromRequest } from "@/lib/server-auth";

const businessPlatformUrl =
  process.env.BUSINESS_PLATFORM_URL ?? "http://localhost:5001";
const actions = new Set(["GRANT", "PAUSE", "RESUME", "REVOKE"]);
const uuidPattern =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

type Params = { params: Promise<{ relationshipId: string }> };

function target(relationshipId: string) {
  return `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/delegated-autonomy`;
}

async function GETHandler(request: NextRequest, { params }: Params) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken)
    return NextResponse.json(
      { title: "Secure sign in is required." },
      { status: 401 },
    );
  const { relationshipId } = await params;
  if (!uuidPattern.test(relationshipId))
    return NextResponse.json({ title: "Request is invalid." }, { status: 400 });
  const response = await fetch(target(relationshipId), {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });
  const result = await readServerResponse(
    response,
    "web.relationships.relationshipid.delegated.autonomy.response_invalid",
    {
      title: "Delegated autonomy could not be read.",
    },
  );
  return NextResponse.json(result, {
    status: response.status,
    headers: { "Cache-Control": "no-store" },
  });
}

async function POSTHandler(request: NextRequest, { params }: Params) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken)
    return NextResponse.json(
      { title: "Secure sign in is required." },
      { status: 401 },
    );
  const { relationshipId } = await params;
  const parsed = await readRequestJson(request);
  const action =
    parsed && typeof parsed === "object" && !Array.isArray(parsed)
      ? (parsed as { action?: unknown }).action
      : null;
  if (
    !uuidPattern.test(relationshipId) ||
    typeof action !== "string" ||
    !actions.has(action)
  )
    return NextResponse.json({ title: "Request is invalid." }, { status: 400 });
  const response = await fetch(target(relationshipId), {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ action }),
    cache: "no-store",
  });
  const result = await readServerResponse(
    response,
    "web.relationships.relationshipid.delegated.autonomy.response_invalid",
    {
      title: "Delegated autonomy could not be changed.",
    },
  );
  return NextResponse.json(result, {
    status: response.status,
    headers: { "Cache-Control": "no-store" },
  });
}

export const GET = withServerFailureBoundary(
  "web.relationships.relationshipid.delegated.autonomy.get_failed",
  GETHandler,
);
export const POST = withServerFailureBoundary(
  "web.relationships.relationshipid.delegated.autonomy.post_failed",
  POSTHandler,
);
