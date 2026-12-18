import { withServerFailureBoundary, readRequestJson, InvalidRequestJson } from '@/lib/server-failure-boundary';
// Implements: architecture/reference/ux/wc-034-implementation-decomposition.md §F3 Conversation Core
// Constitutional basis: C-023 (Evidence First), C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { conversationProblem, createCanonicalConversationApi, createConversationApi } from '@/lib/api/conversation';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

type CommandBody = Record<string, unknown> & { action?: unknown };

class InvalidConversationRequest extends Error {}

function requiredString(body: CommandBody, name: string): string {
  const value = body[name];
  if (typeof value !== 'string' || value.length === 0) throw new InvalidConversationRequest();
  return value;
}

function optionalQuery(request: NextRequest, name: string): string | undefined {
  return request.nextUrl.searchParams.get(name) ?? undefined;
}

const pointIdPattern = /^[A-Za-z0-9_.-]{1,64}$/;
const activeTabs = ['INDUCT', 'GOALS', 'OPERATIONS'] as const;

// The tab the customer is on (WC220-R060), only when it is one of the three; anything else is ignored, never forwarded.
function activeTabOf(value: unknown): (typeof activeTabs)[number] | undefined {
  return activeTabs.find((tab) => tab === value);
}

// The piece id (the target) when both ids are plain identifiers, otherwise nothing: a malformed pointer is ignored, never forwarded.
function pointedPiece(value: unknown): string | undefined {
  if (typeof value !== 'object' || value === null) return undefined;
  const { outputId, targetId } = value as { outputId?: unknown; targetId?: unknown };
  if (typeof outputId !== 'string' || typeof targetId !== 'string') return undefined;
  return pointIdPattern.test(outputId) && pointIdPattern.test(targetId) ? targetId : undefined;
}

function sessionRequired() {
  return NextResponse.json(
    {
      code: 'CONVERSATION_SESSION_REQUIRED',
      title: 'Secure sign in is required.',
    },
    { status: 401 }
  );
}

async function GETHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return sessionRequired();
  const { relationshipId } = await params;

  const cursor = optionalQuery(request, 'cursor');
  const afterCursor = optionalQuery(request, 'afterCursor');
  if (cursor && afterCursor) {
    return NextResponse.json(
      {
        code: 'CONVERSATION_REQUEST_INVALID',
        title: 'Conversation request is invalid.',
      },
      { status: 400 }
    );
  }

  try {
    const messageExecutionId = optionalQuery(request, 'messageExecutionId');
    if (messageExecutionId) {
      return NextResponse.json(
        await createConversationApi(accessToken).getConversationMessageExecution({
          relationshipId,
          messageId: messageExecutionId,
        }),
        { headers: { 'Cache-Control': 'no-store' } }
      );
    }
    const requestedLimit = optionalQuery(request, 'limit');
    const limit = requestedLimit ? Number.parseInt(requestedLimit, 10) : undefined;
    if (limit !== undefined && (!Number.isInteger(limit) || limit < 1 || limit > 100)) {
      throw new InvalidConversationRequest();
    }
    // The composer reads timeline pages (items, authoritativeCursor). The canonical conversation is a different shape,
    // so it is returned only to a caller that asks for it by name (WC-182 D2).
    if (process.env.WC120_CONVERSATION_ENABLED === 'true' && optionalQuery(request, 'view') === 'canonical') {
      const requestedAfterSequence = optionalQuery(request, 'afterSequence');
      const afterSequence = requestedAfterSequence ? Number.parseInt(requestedAfterSequence, 10) : undefined;
      if (afterSequence !== undefined && (!Number.isInteger(afterSequence) || afterSequence < 0)) {
        throw new InvalidConversationRequest();
      }
      const conversation = await createCanonicalConversationApi(accessToken).getCanonicalConversation({
        relationshipId,
        afterSequence,
        pageSize: limit,
      });
      return NextResponse.json(conversation, {
        headers: { 'Cache-Control': 'no-store' },
      });
    }
    const page = await createConversationApi(accessToken).listConversationMessages({
      relationshipId,
      cursor,
      afterCursor,
      limit,
    });
    return NextResponse.json(page, {
      headers: { 'Cache-Control': 'no-store' },
    });
  } catch (error) {
    if (error instanceof InvalidConversationRequest) {
      return NextResponse.json(
        {
          code: 'CONVERSATION_REQUEST_INVALID',
          title: 'Conversation request is invalid.',
        },
        { status: 400 }
      );
    }
    const problem = await conversationProblem(error);
    return NextResponse.json(problem.body, {
      status: problem.status,
      headers: { 'Cache-Control': 'no-store' },
    });
  }
}

async function POSTHandler(request: NextRequest, { params }: { params: Promise<{ relationshipId: string }> }) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return sessionRequired();
  const { relationshipId } = await params;

  try {
    const body = (await readRequestJson(request)) as CommandBody;
    const action = requiredString(body, 'action');
    const idempotencyKey = requiredString(body, 'idempotencyKey');
    const api = createConversationApi(accessToken);

    switch (action) {
      case 'reconcile': {
        if (!Number.isSafeInteger(body.expectedProjectionVersion) || Number(body.expectedProjectionVersion) < 0)
          throw new InvalidConversationRequest();
        return NextResponse.json(
          await api.reconcileConversationExecution({
            relationshipId,
            executionId: requiredString(body, 'executionId'),
            idempotencyKey,
            xCorrelationId: crypto.randomUUID(),
            reconcileConversationExecutionRequestV1: {
              schemaVersion: '1.0',
              expectedMessageId: requiredString(body, 'messageId'),
              expectedProjectionVersion: Number(body.expectedProjectionVersion),
            },
          }),
          { headers: { 'Cache-Control': 'no-store' } }
        );
      }
      case 'send': {
        const message = {
          relationshipId,
          idempotencyKey,
          sendConversationMessageRequestV1: {
            schemaVersion: '1.0' as const,
            clientMessageId: requiredString(body, 'clientMessageId'),
            skillId: requiredString(body, 'skillId'),
            content: [
              {
                schemaVersion: '1.0' as const,
                blockType: 'TEXT' as const,
                text: requiredString(body, 'text'),
              },
            ],
            locale: requiredString(body, 'locale'),
            expectedCursor: typeof body.expectedCursor === 'string' ? body.expectedCursor : undefined,
            pointedPieceId: pointedPiece(body.pointTarget),
            activeTab: activeTabOf(body.activeTab),
          },
        };
        // WC220-R013: the piece the customer pointed at rides in the message so the agent can route the answer to it.
        return NextResponse.json(await api.sendConversationMessage(message));
      }
      case 'retry':
        return NextResponse.json(
          await api.retryConversationMessage({
            relationshipId,
            messageId: requiredString(body, 'messageId'),
            idempotencyKey,
          })
        );
      case 'read':
        return NextResponse.json(
          await api.updateConversationReadPosition({
            relationshipId,
            idempotencyKey,
            updateConversationReadPositionRequestV1: {
              schemaVersion: '1.0',
              lastVisibleMessageId: requiredString(body, 'lastVisibleMessageId'),
              authoritativeCursor: requiredString(body, 'authoritativeCursor'),
            },
          })
        );
      case 'cancel':
        return NextResponse.json(
          await api.cancelConversationExecution({
            relationshipId,
            executionId: requiredString(body, 'executionId'),
            idempotencyKey,
          })
        );
      default:
        throw new InvalidConversationRequest();
    }
  } catch (error) {
    if (error instanceof InvalidConversationRequest || error instanceof InvalidRequestJson) {
      return NextResponse.json(
        {
          code: 'CONVERSATION_REQUEST_INVALID',
          title: 'Conversation request is invalid.',
        },
        { status: 400 }
      );
    }
    const problem = await conversationProblem(error);
    return NextResponse.json(problem.body, {
      status: problem.status,
      headers: { 'Cache-Control': 'no-store' },
    });
  }
}

export const GET = withServerFailureBoundary('web.conversations.relationshipid.get_failed', GETHandler);
export const POST = withServerFailureBoundary('web.conversations.relationshipid.post_failed', POSTHandler);
