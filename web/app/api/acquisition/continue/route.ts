import { readServerResponse, logServerFailure } from '@/lib/server-failure';
import { withServerFailureBoundary, readRequestJson } from '@/lib/server-failure-boundary';
// Implements: WC-096 §4.3 Marketplace And Disclosure
// Constitutional basis: C-023 (Evidence First), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { persistAcquisitionIntent } from '@/lib/api/acquisition-intent';
import { continuationInit } from '@/lib/api/acquisition-notice';
import { ProfessionalsApi } from '@/lib/api/generated/apis/ProfessionalsApi';
import { Configuration, ResponseError } from '@/lib/api/generated/runtime';
import { getIdentitySession } from '@/lib/api/identity';
import { createMyAgentsSelection, myAgentsSelectionCookie } from '@/lib/api/my-agents-selection';
import { withJourneyTrace } from '@/lib/journey-telemetry';
import { readPublicNotice } from '@/lib/public-notice';
import { accessTokenFromRequest } from '@/lib/server-auth';
import { type NextRequest, NextResponse } from 'next/server';

type AcquisitionCommand = {
  professionalType?: string;
  professionalVersion?: string;
  intent?: string;
  disclosureRevision?: string;
  termsVersion?: string;
  idempotencyKey?: string;
  contractAcceptance?: string;
  publicNotice?: unknown;
};

const versionPattern = /^\d+\.\d+\.\d+$/;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const trialFailureTitle =
  "We couldn't start your trial just now. Your account and details are safe and nothing was charged. Please try again in a few minutes.";

// Internal step names and reasons stay in the log; the customer gets one plain sentence (WC179-R015).
function withTrialFailureTitle(payload: unknown) {
  const base = payload && typeof payload === 'object' ? (payload as Record<string, unknown>) : {};
  return { ...base, title: trialFailureTitle };
}

async function continueTrial(request: NextRequest) {
  const accessToken = await accessTokenFromRequest(request);
  if (!accessToken) return NextResponse.json({ title: 'Secure sign in is required.' }, { status: 401 });

  const body = (await readRequestJson(request)) as AcquisitionCommand;
  if (
    !body.professionalType ||
    !/^[A-Z][A-Z0-9_]{0,63}$/.test(body.professionalType) ||
    !body.professionalVersion ||
    !versionPattern.test(body.professionalVersion) ||
    body.intent !== 'trial' ||
    !body.disclosureRevision ||
    !versionPattern.test(body.disclosureRevision) ||
    !body.termsVersion ||
    !/^\d{4}-\d{2}-\d{2}$/.test(body.termsVersion) ||
    !body.idempotencyKey ||
    !uuidPattern.test(body.idempotencyKey) ||
    body.contractAcceptance !== 'ACCEPT_EMPLOYMENT_CONTRACT'
  ) {
    return NextResponse.json({ title: 'Acquisition continuation is invalid.' }, { status: 400 });
  }
  // WC220-R008: the public-observation notice the owner agreed to travels with the start; a notice that is not one is refused, and
  // none at all (the owner chose "Not yet") starts the trial with nothing public to read.
  const publicNotice =
    body.publicNotice === undefined || body.publicNotice === null ? null : readPublicNotice(body.publicNotice);
  if (body.publicNotice !== undefined && body.publicNotice !== null && !publicNotice) {
    return NextResponse.json({ title: 'Acquisition continuation is invalid.' }, { status: 400 });
  }

  const persisted = await persistAcquisitionIntent(accessToken, body.idempotencyKey, {
    professionalType: body.professionalType,
    professionalVersion: body.professionalVersion,
    intent: 'TRIAL',
    disclosureRevision: body.disclosureRevision,
    termsVersion: body.termsVersion,
    acceptance: body.contractAcceptance,
  });
  if (!persisted.ok) {
    const payload = await readServerResponse(persisted, 'web.acquisition.continue.response_invalid', {
      title: 'Acquisition intent could not be saved.',
    });
    return NextResponse.json(payload, {
      status: persisted.status,
      headers: { 'Cache-Control': 'no-store' },
    });
  }
  // WC220-R048: a start the daily ceiling or the pause holds back is queued, in order, with honest words. Nothing is created or spent,
  // so the page is told and nothing else runs; it asks again when the place is ready.
  if (persisted.status === 202) {
    const waiting = (await readServerResponse(persisted, 'web.acquisition.continue.response_invalid', null)) as {
      queuedAdmission?: unknown;
    } | null;
    return NextResponse.json(
      { queuedAdmission: waiting?.queuedAdmission ?? null },
      { status: 202, headers: { 'Cache-Control': 'no-store' } }
    );
  }

  const identity = await getIdentitySession(accessToken);
  if (identity.kind === 'registration-required') {
    return NextResponse.json(
      {
        code: 'REGISTRATION_REQUIRED',
        title: 'Complete registration before starting a professional.',
      },
      { status: 409, headers: { 'Cache-Control': 'no-store' } }
    );
  }
  if (identity.kind !== 'ready') {
    const status = identity.kind === 'unauthorized' || identity.kind === 'expired' ? 401 : 403;
    return NextResponse.json(
      {
        code: identity.kind === 'forbidden' ? identity.code : undefined,
        title: status === 401 ? 'Secure sign in is required.' : 'Acquisition is not permitted.',
      },
      { status, headers: { 'Cache-Control': 'no-store' } }
    );
  }

  const api = new ProfessionalsApi(
    new Configuration({
      basePath: process.env.BUSINESS_PLATFORM_URL ?? 'http://localhost:5001',
      accessToken,
    })
  );
  try {
    const result = await api.continueAcquisition(
      {
        idempotencyKey: body.idempotencyKey,
        xCorrelationID: body.idempotencyKey,
        continueAcquisitionRequest: {
          professionalType: body.professionalType,
          professionalVersion: body.professionalVersion,
          intent: body.intent.toUpperCase() as 'TRIAL' | 'HIRE',
          disclosureRevision: body.disclosureRevision,
          termsVersion: new Date(`${body.termsVersion}T00:00:00.000Z`),
          acceptance: body.contractAcceptance,
        },
      },
      continuationInit(publicNotice)
    );
    const response = NextResponse.json(
      { ...result, resumePath: '/professionals/mine' },
      { headers: { 'Cache-Control': 'no-store' } }
    );
    // The relationship and Trial already exist; the confirmation banner is optional, so its failure must not
    // turn a started Trial into an error (WC179-R022).
    try {
      const selection = await createMyAgentsSelection(accessToken, result.relationshipId, 'TRIAL_STARTED');
      response.cookies.set(myAgentsSelectionCookie, selection.handle, {
        expires: new Date(selection.expiresAt),
        httpOnly: true,
        path: '/professionals/mine',
        sameSite: 'strict',
        secure: true,
      });
    } catch (selectionError) {
      logServerFailure('web.acquisition.continue.selection_unavailable', selectionError);
    }
    return response;
  } catch (error) {
    logServerFailure('web.acquisition.continue.request_failed', error);
    if (error instanceof ResponseError) {
      const payload = await readServerResponse(error.response, 'web.acquisition.continue.response_invalid', {
        title: trialFailureTitle,
      });
      return NextResponse.json(error.response.status >= 500 ? withTrialFailureTitle(payload) : payload, {
        status: error.response.status,
        headers: { 'Cache-Control': 'no-store' },
      });
    }
    return NextResponse.json({ title: trialFailureTitle }, { status: 503, headers: { 'Cache-Control': 'no-store' } });
  }
}

export const POST = withServerFailureBoundary('web.acquisition.continue.post_failed', (request: NextRequest) =>
  withJourneyTrace('trial.continue', () => continueTrial(request))
);
