import { readServerResponse, logServerFailure, logServerInfo } from '@/lib/server-failure';
import { withServerFailureBoundary, readRequestJson, InvalidRequestJson } from '@/lib/server-failure-boundary';
// Implements: architecture/reference/ux/wc-034-implementation-decomposition.md §F2
// Constitutional basis: C-026 (Tenant Isolation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { type NextRequest, NextResponse } from 'next/server';
import { createIdentityApi } from '@/lib/api/identity';
import { ResponseError } from '@/lib/api/generated/runtime';
import { withJourneyTrace } from '@/lib/journey-telemetry';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { enforceAuthAbuse } from '@/lib/auth-abuse-limiter';

type CommandBody = Record<string, unknown> & { action?: unknown };

class InvalidRequestError extends Error {}

const approvedProblemCodes = new Set([
  'DUPLICATE_RESOLUTION_REQUIRED',
  'IDENTITY_ACTION_DENIED',
  'IDENTITY_CHALLENGE_EXPIRED',
  'IDENTITY_DEPENDENCY_UNAVAILABLE',
  'IDENTITY_DUPLICATE_RESOLUTION_REQUIRED',
  'IDENTITY_IDEMPOTENCY_CONFLICT',
  'IDENTITY_REQUEST_INVALID',
  'IDENTITY_RESOURCE_NOT_ACCESSIBLE',
  'IDENTITY_SESSION_REQUIRED',
  'IDENTITY_STEP_UP_REQUIRED',
  'IDENTITY_VERIFICATION_REQUIRED',
]);

async function safeRegistrationProblem(error: ResponseError) {
  const upstream = (await readServerResponse(
    error.response.clone(),
    'web.identity.registration.response_invalid',
    undefined
  )) as { code?: unknown; correlationId?: unknown } | undefined;
  const approved = typeof upstream?.code === 'string' && approvedProblemCodes.has(upstream.code);
  const code = approved ? (upstream.code as string) : 'IDENTITY_DEPENDENCY_UNAVAILABLE';
  const correlationId =
    typeof upstream?.correlationId === 'string' &&
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(upstream.correlationId)
      ? upstream.correlationId
      : undefined;
  const status =
    approved && [400, 401, 403, 404, 409, 410, 422, 429, 503].includes(error.response.status)
      ? error.response.status
      : 503;
  // Only a refusal raised before the provider was reached may say no code was sent; anything else stays unresolved.
  const notSent = approved && error.response.headers.get('x-delivery-state') === 'NOT_SENT';
  return {
    status,
    body: {
      code,
      title: 'Identity request could not be completed.',
      ...(correlationId ? { correlationId } : {}),
      ...(notSent ? { deliveryState: 'NOT_SENT' } : {}),
    },
  };
}

function requiredString(body: CommandBody, name: string): string {
  const value = body[name];
  if (typeof value !== 'string' || value.length === 0) throw new InvalidRequestError(`Invalid ${name}`);
  return value;
}

// A number or sign-in that already belongs to an account is an expected answer: one information line, no failure.
async function reportRegistrationFailure(stage: 'complete' | 'command', error: unknown) {
  const problem = error instanceof ResponseError ? await safeRegistrationProblem(error) : undefined;
  if (problem?.status === 409 && problem.body.code === 'DUPLICATE_RESOLUTION_REQUIRED') {
    logServerInfo('web.identity.registration.duplicate_resolution', { status: 409 });
  } else if (stage === 'complete') {
    logServerFailure('web.identity.registration.complete_failed', error);
  } else {
    logServerFailure('web.identity.registration.command_failed', error);
  }
  return problem;
}

async function registrationPost(request: NextRequest) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) {
    return NextResponse.json(
      {
        code: 'IDENTITY_SESSION_REQUIRED',
        title: 'Secure sign in is required.',
      },
      { status: 401 }
    );
  }

  try {
    const body = (await readRequestJson(request)) as CommandBody;
    const api = createIdentityApi(accessToken);
    const action = requiredString(body, 'action');
    const idempotencyKey = requiredString(body, 'idempotencyKey');
    if (action === 'email-start' || action === 'mobile-start') {
      const limited = await enforceAuthAbuse(request, 'RESEND');
      if (limited) return limited;
    }

    switch (action) {
      case 'start': {
        const init = {
          cache: 'no-store' as const,
          signal: AbortSignal.any([request.signal, AbortSignal.timeout(15_000)]),
        };
        try {
          const session = await api.getIdentitySession(init);
          if (
            init.signal.aborted ||
            typeof session?.accountReference !== 'string' ||
            !session.accountReference.trim() ||
            !(session.expiresAt instanceof Date) ||
            !(session.expiresAt.getTime() > Date.now())
          ) {
            throw new Error();
          }
          return NextResponse.json({ handoffConfirmed: true }, { headers: { 'Cache-Control': 'no-store' } });
        } catch (error) {
          const upstream =
            error instanceof ResponseError
              ? ((await readServerResponse(
                  error.response.clone(),
                  'web.identity.registration.response_invalid',
                  undefined
                )) as { code?: unknown } | undefined)
              : undefined;
          // A new person is expected to get 409 REGISTRATION_REQUIRED here; only other answers are failures.
          const registrationRequired =
            error instanceof ResponseError &&
            error.response.status === 409 &&
            upstream?.code === 'REGISTRATION_REQUIRED';
          registrationRequired
            ? logServerInfo('web.identity.registration.registration_required', { status: 409 })
            : logServerFailure('web.identity.registration.start_failed', error);
          if (init.signal.aborted || !registrationRequired) {
            if (error instanceof ResponseError) {
              const problem = await safeRegistrationProblem(error);
              return NextResponse.json(problem.body, {
                status: problem.status,
                headers: { 'Cache-Control': 'no-store' },
              });
            }
            return NextResponse.json(
              {
                code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
                title: 'Identity request could not be completed.',
              },
              {
                status: 503,
                headers: { 'Cache-Control': 'no-store' },
              }
            );
          }
        }
        return NextResponse.json(
          await api.startIdentityRegistration(
            {
              idempotencyKey,
              startIdentityRegistrationRequest: {
                languagePreference: requiredString(body, 'languagePreference'),
              },
            },
            init
          )
        );
      }
      case 'profile':
        return NextResponse.json(
          await api.updateIdentityRegistrationProfile({
            registrationId: requiredString(body, 'registrationId'),
            idempotencyKey,
            identityRegistrationProfileRequest: {
              displayName: requiredString(body, 'displayName'),
              businessName: requiredString(body, 'businessName'),
              businessDomain: requiredString(body, 'businessDomain'),
              languagePreference: requiredString(body, 'languagePreference'),
            },
          })
        );
      case 'email-start':
        return NextResponse.json(
          await api.startIdentityEmailVerification({
            registrationId: requiredString(body, 'registrationId'),
            idempotencyKey,
            startEmailVerificationRequest: {
              email: requiredString(body, 'email'),
            },
          })
        );
      case 'email-confirm':
        return NextResponse.json(
          await api.confirmIdentityEmailVerification({
            registrationId: requiredString(body, 'registrationId'),
            idempotencyKey,
            confirmIdentityVerificationRequest: {
              challengeId: requiredString(body, 'challengeId'),
              code: requiredString(body, 'code'),
            },
          })
        );
      case 'mobile-start':
        return NextResponse.json(
          await api.startIdentityMobileVerification({
            registrationId: requiredString(body, 'registrationId'),
            idempotencyKey,
            startMobileVerificationRequest: {
              mobile: requiredString(body, 'mobile'),
            },
          })
        );
      case 'mobile-confirm':
        return NextResponse.json(
          await api.confirmIdentityMobileVerification({
            registrationId: requiredString(body, 'registrationId'),
            idempotencyKey,
            confirmIdentityVerificationRequest: {
              challengeId: requiredString(body, 'challengeId'),
              code: requiredString(body, 'code'),
            },
          })
        );
      case 'complete': {
        const init = {
          cache: 'no-store' as const,
          signal: AbortSignal.any([request.signal, AbortSignal.timeout(15_000)]),
        };
        try {
          const completion = await api.completeIdentityRegistration(
            {
              registrationId: requiredString(body, 'registrationId'),
              idempotencyKey,
            },
            init
          );
          if (
            !completion ||
            !['ACCOUNT_CREATED', 'ACCOUNT_REUSED'].includes(completion.outcome) ||
            typeof completion.accountReference !== 'string' ||
            !completion.accountReference.trim()
          ) {
            throw new Error();
          }
          const session = await api.getIdentitySession(init);
          if (
            init.signal.aborted ||
            !session ||
            session.accountReference !== completion.accountReference ||
            !(session.expiresAt instanceof Date) ||
            !(session.expiresAt.getTime() > Date.now())
          ) {
            throw new Error();
          }
          return NextResponse.json({ handoffConfirmed: true }, { headers: { 'Cache-Control': 'no-store' } });
        } catch (error) {
          const problem = await reportRegistrationFailure('complete', error);
          if (problem) {
            return NextResponse.json(problem.body, {
              status: problem.status,
              headers: { 'Cache-Control': 'no-store' },
            });
          }
          return NextResponse.json(
            {
              code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
              title: 'Identity request could not be completed.',
            },
            {
              status: 503,
              headers: { 'Cache-Control': 'no-store' },
            }
          );
        }
      }
      default:
        return NextResponse.json(
          {
            code: 'IDENTITY_REQUEST_INVALID',
            title: 'Identity request is invalid.',
          },
          { status: 400 }
        );
    }
  } catch (error) {
    if (error instanceof InvalidRequestError || error instanceof InvalidRequestJson) {
      return NextResponse.json(
        {
          code: 'IDENTITY_REQUEST_INVALID',
          title: 'Identity request is invalid.',
        },
        { status: 400 }
      );
    }
    const problem = await reportRegistrationFailure('command', error);
    if (problem) {
      return NextResponse.json(problem.body, {
        status: problem.status,
        headers: { 'Cache-Control': 'no-store' },
      });
    }
    return NextResponse.json(
      {
        code: 'IDENTITY_DEPENDENCY_UNAVAILABLE',
        title: 'Identity request could not be completed.',
      },
      { status: 503, headers: { 'Cache-Control': 'no-store' } }
    );
  }
}

export const POST = withServerFailureBoundary('web.identity.registration.post_failed', (request: NextRequest) =>
  withJourneyTrace('identity.registration', () => registrationPost(request))
);
