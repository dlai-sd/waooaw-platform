import { readServerResponse } from '@/lib/server-failure';
import { withServerFailureBoundary, readRequestJson } from '@/lib/server-failure-boundary';
import { type NextRequest, NextResponse } from 'next/server';
import { accessTokenFromRequest } from '@/lib/server-auth';

const businessPlatformUrl = process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001';

async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const response = await fetch(
    `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/evaluation`,
    {
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: 'no-store',
    }
  );
  if (!response.ok) {
    const payload = await readServerResponse(
      response,
      'web.relationships.relationshipid.skill.decisions.response_invalid',
      { title: 'Accepted Skills are unavailable.' }
    );
    return NextResponse.json(payload, {
      status: response.status,
      headers: { 'Cache-Control': 'no-store' },
    });
  }
  const payload = (await response.json()) as {
    skills?: unknown;
    conversationSkills?: unknown;
    conversationSkillsReason?: unknown;
  };
  if (!Array.isArray(payload.skills)) {
    return NextResponse.json(
      { title: 'Accepted Skills are unavailable.' },
      { status: 503, headers: { 'Cache-Control': 'no-store' } }
    );
  }
  const skills = payload.skills.flatMap((value) => {
    if (!value || typeof value !== 'object') return [];
    const skill = value as Record<string, unknown>;
    return skill.status === 'ACCEPTED' && typeof skill.skillId === 'string' && typeof skill.skillVersion === 'string'
      ? [{ skillId: skill.skillId, skillVersion: skill.skillVersion }]
      : [];
  });
  // The union the composer may name: the customer's accepted skills plus the Trial defaults the server derived.
  const conversationSkills = Array.isArray(payload.conversationSkills)
    ? payload.conversationSkills.flatMap((value) => {
        if (!value || typeof value !== 'object') return [];
        const skill = value as Record<string, unknown>;
        return typeof skill.skillId === 'string' &&
          typeof skill.skillVersion === 'string' &&
          (skill.basis === 'CUSTOMER_ACCEPTED' || skill.basis === 'TRIAL_ADVISORY_DEFAULT')
          ? [{ skillId: skill.skillId, skillVersion: skill.skillVersion, basis: skill.basis }]
          : [];
      })
    : skills.map((skill) => ({ ...skill, basis: 'CUSTOMER_ACCEPTED' }));
  const conversationSkillsReason = conversationSkills.length
    ? null
    : typeof payload.conversationSkillsReason === 'string'
      ? payload.conversationSkillsReason
      : 'NO_ACCEPTED_SKILL';
  return NextResponse.json(
    { skills, conversationSkills, conversationSkillsReason },
    { headers: { 'Cache-Control': 'no-store' } }
  );
}

async function POSTHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });
  const { relationshipId } = await params;
  const body = (await readRequestJson(request)) as {
    idempotencyKey?: string;
    command?: unknown;
  };
  if (!body.idempotencyKey || !body.command)
    return NextResponse.json({ title: 'Skill decision is invalid.' }, { status: 400 });
  const response = await fetch(
    `${businessPlatformUrl}/api/v1/employment/relationships/${encodeURIComponent(relationshipId)}/workspace/commands`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${accessToken}`,
        'Content-Type': 'application/json',
        'Idempotency-Key': body.idempotencyKey,
      },
      body: JSON.stringify(body.command),
      cache: 'no-store',
    }
  );
  const payload = await readServerResponse(
    response,
    'web.relationships.relationshipid.skill.decisions.response_invalid',
    { title: 'Skill decision could not be recorded.' }
  );
  return NextResponse.json(payload, {
    status: response.status,
    headers: { 'Cache-Control': 'no-store' },
  });
}

export const GET = withServerFailureBoundary('web.relationships.relationshipid.skill.decisions.get_failed', GETHandler);
export const POST = withServerFailureBoundary(
  'web.relationships.relationshipid.skill.decisions.post_failed',
  POSTHandler
);
