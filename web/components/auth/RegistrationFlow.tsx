'use client';

// Implements: architecture/reference/ux/wc-034-implementation-decomposition.md §F2
// Implements: architecture/reference/ux/wc-105-authentication-flow-defect-remediation-plan.md AUTH-STATE-01, AUTH-COPY-01, AUTH-UI-06, AUTH-UI-08
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)

import { ArrowRight, CheckCircle2, LoaderCircle, Mail, Smartphone } from 'lucide-react';
import { signIn } from 'next-auth/react';
import { useRouter } from 'next/navigation';
import { type FormEvent, useEffect, useRef, useState } from 'react';
import '@/app/registration-dialog.css';
import { AuthBrand } from '@/components/auth/AuthBrand';
import { useAuthJourney } from '@/components/auth/AuthJourney';
import { RegistrationProgress } from '@/components/auth/RegistrationProgress';
import { identitySessionChangeKey } from '@/components/auth/SignOutCommand';
import type { IdentityRegistration, IdentityVerificationChallenge } from '@/lib/api/generated';
import type { IdentityMessages } from '@/lib/identity-messages';
import type { SupportedLocale } from '@/lib/preferences';
import { noticeLanguage, publicNoticeText } from '@/lib/public-notice';
import { checkOurWebsite, forgetOurWebsite, readOurWebsite, rememberOurWebsite } from '@/lib/registration-site';
import { registrationWhy } from '@/lib/registration-why-copy';

type Draft = {
  displayName: string;
  businessName: string;
  businessDomain: string;
};
type ProfileField = keyof Draft | 'website';
type FieldErrors = Partial<Record<ProfileField, true>>;
const profileFieldOrder: ProfileField[] = ['displayName', 'businessName', 'businessDomain', 'website'];
type Command = Record<string, string> & { action: string };
type ErrorKind =
  | ''
  | 'expired'
  | 'invalid-code'
  | 'rate-limited'
  | 'lost'
  | 'rejected'
  | 'restart'
  | 'step-up'
  | 'not-sent'
  | 'duplicate'
  | 'number-taken'
  | 'unavailable';
const draftKey = 'waooaw:identity:registration-draft';

export function RegistrationFlow({
  locale,
  messages,
  returnTo = '/home',
}: {
  locale: SupportedLocale;
  messages: IdentityMessages;
  returnTo?: string;
}) {
  const router = useRouter();
  const journey = useAuthJourney();
  const [registration, setRegistration] = useState<IdentityRegistration>();
  const [challenge, setChallenge] = useState<IdentityVerificationChallenge>();
  const [whatsappNumber, setWhatsappNumber] = useState('');
  const [draft, setDraft] = useState<Draft>({
    displayName: '',
    businessName: '',
    businessDomain: '',
  });
  const [pending, setPending] = useState(true);
  // Our website, optional: kept in this browser session for the notice step and never sent with the registration.
  const [website, setWebsite] = useState('');
  const [error, setError] = useState<ErrorKind>('');
  const [changingNumber, setChangingNumber] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [editingProfile, setEditingProfile] = useState(false);
  const fieldRefs = useRef<Partial<Record<ProfileField, HTMLInputElement | null>>>({});
  const numberInput = useRef<HTMLInputElement>(null);
  const keys = useRef(new Map<string, string>());
  const activeRequest = useRef<AbortController>();

  async function command(commandBody: Command) {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    const timeout = setTimeout(() => controller.abort(), 20_000);
    setPending(true);
    setError('');
    const key = keys.current.get(commandBody.action) ?? crypto.randomUUID();
    keys.current.set(commandBody.action, key);
    try {
      const response = await fetch('/api/identity/registration', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...commandBody, idempotencyKey: key }),
        signal: controller.signal,
      });
      const body = await response.json();
      if (activeRequest.current !== controller) return;
      if (controller.signal.aborted) throw new Error();
      if (!response.ok) {
        const code = typeof body?.code === 'string' ? body.code : '';
        if (response.status >= 400 && response.status < 500) keys.current.delete(commandBody.action);
        if (response.status === 401 || code === 'IDENTITY_SESSION_REQUIRED') {
          setChallenge(undefined);
          setRegistration(undefined);
          setError('restart');
          return;
        }
        if (code === 'DUPLICATE_RESOLUTION_REQUIRED') {
          // Refused at the number step: no code was sent and the number can simply be changed.
          setError(commandBody.action === 'mobile-start' ? 'number-taken' : 'duplicate');
          return;
        }
        if (code === 'IDENTITY_RESOURCE_NOT_ACCESSIBLE') {
          setChallenge(undefined);
          setRegistration(undefined);
          setError('lost');
          return;
        }
        if (code === 'IDENTITY_CHALLENGE_EXPIRED') {
          setChallenge(undefined);
          setError('expired');
          return;
        }
        if (code === 'IDENTITY_STEP_UP_REQUIRED') {
          setError('step-up');
          return;
        }
        if (response.status === 429 && code === 'IDENTITY_RATE_LIMITED') {
          setError('rate-limited');
          return;
        }
        if (commandBody.action === 'mobile-confirm' && response.status === 403 && code === 'IDENTITY_ACTION_DENIED') {
          setError('invalid-code');
          return;
        }
        if (response.status === 403 || code === 'IDENTITY_ACTION_DENIED') {
          setError('rejected');
          return;
        }
        if (commandBody.action === 'mobile-start' && body?.deliveryState === 'NOT_SENT') {
          // Nothing reached WhatsApp, so a fresh request is safe and no earlier request needs to be resumed.
          keys.current.delete(commandBody.action);
          setError('not-sent');
          return;
        }
        throw new Error();
      }
      if ((commandBody.action === 'start' || commandBody.action === 'complete') && body?.handoffConfirmed === true) {
        keys.current.delete(commandBody.action);
        sessionStorage.removeItem(draftKey);
        router.replace(returnTo);
        router.refresh();
        return;
      }
      if (commandBody.action === 'complete') throw new Error();
      keys.current.delete(commandBody.action);
      if ('challengeId' in body) {
        setChallenge(body as IdentityVerificationChallenge);
        if (commandBody.action === 'mobile-start') setWhatsappNumber('');
      } else {
        setChallenge(undefined);
        setChangingNumber(false);
        setRegistration(body as IdentityRegistration);
      }
      return body;
    } catch {
      if (activeRequest.current === controller) setError('unavailable');
    } finally {
      clearTimeout(timeout);
      if (activeRequest.current === controller) {
        activeRequest.current = undefined;
        setPending(false);
      }
    }
  }

  useEffect(() => {
    function handleSessionChange(event: StorageEvent) {
      if (event.key !== identitySessionChangeKey || event.storageArea !== localStorage) return;
      activeRequest.current?.abort();
      activeRequest.current = undefined;
      sessionStorage.removeItem(draftKey);
      forgetOurWebsite();
      setChallenge(undefined);
      setRegistration(undefined);
      router.replace('/');
      router.refresh();
    }
    const saved = sessionStorage.getItem(draftKey);
    setWebsite(readOurWebsite());
    if (saved) {
      try {
        setDraft(JSON.parse(saved) as Draft);
      } catch {
        sessionStorage.removeItem(draftKey);
      }
    }
    window.addEventListener('storage', handleSessionChange);
    void command({ action: 'start', languagePreference: locale });
    return () => {
      window.removeEventListener('storage', handleSessionChange);
      activeRequest.current?.abort();
      activeRequest.current = undefined;
    };
    // Registration bootstrap is keyed only to locale; retries reuse the retained command key.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locale]);

  function clearFieldError(field: ProfileField) {
    setFieldErrors((current) => {
      if (!current[field]) return current;
      const rest = { ...current };
      delete rest[field];
      return rest;
    });
  }

  function updateDraft(field: keyof Draft, value: string) {
    const next = { ...draft, [field]: value };
    setDraft(next);
    sessionStorage.setItem(draftKey, JSON.stringify(next));
    clearFieldError(field);
  }

  function updateWebsite(value: string) {
    setWebsite(value);
    rememberOurWebsite(value);
    clearFieldError('website');
  }

  function checkWebsiteField() {
    if (!checkOurWebsite(website).valid) setFieldErrors((current) => ({ ...current, website: true }));
  }

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const checked = checkOurWebsite(website);
    const errors: FieldErrors = {};
    if (!draft.displayName.trim()) errors.displayName = true;
    if (!draft.businessName.trim()) errors.businessName = true;
    if (!draft.businessDomain.trim()) errors.businessDomain = true;
    if (!checked.valid) errors.website = true;
    setFieldErrors(errors);
    const firstInvalid = profileFieldOrder.find((field) => errors[field]);
    if (firstInvalid) {
      fieldRefs.current[firstInvalid]?.focus();
      return;
    }
    if (checked.value !== website) {
      setWebsite(checked.value);
      rememberOurWebsite(checked.value);
    }
    const saved = await registrationCommand('profile', { ...draft, languagePreference: locale });
    if (saved) setEditingProfile(false);
  }

  function registrationCommand(action: string, fields: Record<string, string> = {}) {
    if (!registration) return Promise.resolve(undefined);
    return command({
      action,
      registrationId: registration.registrationId,
      ...fields,
    });
  }

  function cancelRegistration() {
    activeRequest.current?.abort();
    activeRequest.current = undefined;
    keys.current.clear();
    sessionStorage.removeItem(draftKey);
    forgetOurWebsite();
    setChallenge(undefined);
    setRegistration(undefined);
    journey?.dismiss();
  }

  // Name the provider that verified the email only when it is one we know; a synthetic or other login names none.
  const providerName =
    registration?.providerLabel === 'facebook'
      ? 'Facebook'
      : registration?.providerLabel === 'google'
        ? 'Google'
        : undefined;
  const errorMessages: Record<ErrorKind, string> = {
    '': '',
    duplicate: messages.duplicateAccount,
    'number-taken': messages.whatsappNumberTaken,
    rejected: messages.signInRejected,
    'step-up': messages.freshSignInRequired,
    restart: messages.registrationLost,
    lost: messages.registrationLost,
    expired: messages.verificationExpired,
    'invalid-code': messages.verificationRejected,
    'rate-limited': messages.verificationRateLimited,
    'not-sent': messages.whatsappVerificationNotSent,
    unavailable: messages.unavailable,
  };
  const errorMessage = errorMessages[error];

  function changeNumber() {
    setChallenge(undefined);
    setWhatsappNumber('');
    setChangingNumber(true);
    setError('');
    numberInput.current?.focus();
  }

  function logInCommand() {
    return (
      <button
        className="primary-command"
        type="button"
        onClick={() => router.replace(`/login?returnTo=${encodeURIComponent(returnTo)}`)}
      >
        {messages.duplicateLogIn}
      </button>
    );
  }

  function emailVerificationForm() {
    if (!challenge)
      return (
        <form
          className="identity-form"
          onSubmit={(event) => {
            event.preventDefault();
            const form = new FormData(event.currentTarget);
            void registrationCommand('email-start', {
              email: String(form.get('email') ?? ''),
            });
          }}
        >
          <label>
            {messages.email}
            <input autoComplete="email" name="email" required type="email" />
          </label>
          <div className="registration-actions">
            <button className="primary-command" disabled={pending} type="submit">
              {messages.sendCode} <Mail aria-hidden="true" size={18} />
            </button>
          </div>
        </form>
      );
    return (
      <form
        className="identity-form"
        onSubmit={(event) => {
          event.preventDefault();
          const formElement = event.currentTarget;
          const form = new FormData(formElement);
          const code = String(form.get('code') ?? '');
          void registrationCommand('email-confirm', {
            challengeId: challenge.challengeId,
            code,
          }).finally(() => formElement.reset());
        }}
      >
        <p>
          {messages.verificationSent} <strong>{challenge.maskedDestination}</strong>.
        </p>
        <label>
          {messages.code}
          <input
            autoComplete="one-time-code"
            inputMode="numeric"
            maxLength={6}
            minLength={6}
            name="code"
            pattern="[0-9]{6}"
            required
          />
        </label>
        <div className="registration-actions">
          <button className="primary-command" disabled={pending} type="submit">
            {messages.verifyCode} <CheckCircle2 aria-hidden="true" size={18} />
          </button>
        </div>
      </form>
    );
  }

  function whatsappVerificationForm() {
    if (!challenge)
      return (
        <form
          className="identity-form"
          onSubmit={(event) => {
            event.preventDefault();
            void registrationCommand('mobile-start', {
              mobile: whatsappNumber,
            });
          }}
        >
          <label>
            {messages.whatsappNumber}
            <input
              autoComplete="tel"
              autoFocus={changingNumber}
              inputMode="tel"
              maxLength={16}
              name="whatsapp-number"
              pattern="\+[1-9][0-9]{7,14}"
              placeholder="+12345678900"
              ref={numberInput}
              required
              type="tel"
              value={whatsappNumber}
              onChange={(event) => setWhatsappNumber(event.target.value)}
            />
          </label>
          <p>{messages.whatsappRegistrationPrompt}</p>
          {error === 'unavailable' ? <p>{messages.whatsappDeliveryUnresolved}</p> : null}
          <div className="registration-actions">
            <button className="primary-command" disabled={pending} type="submit">
              {error === 'unavailable' ? messages.retry : messages.requestWhatsappCode}{' '}
              <Smartphone aria-hidden="true" size={18} />
            </button>
            {error === 'number-taken' ? (
              <button className="text-command" disabled={pending} onClick={changeNumber} type="button">
                {messages.changeWhatsappNumber}
              </button>
            ) : null}
            {error === 'unavailable' ? (
              <button
                className="text-command"
                disabled={pending}
                onClick={() => keys.current.delete('mobile-start')}
                type="submit"
              >
                {messages.requestNewWhatsappCode}
              </button>
            ) : null}
          </div>
        </form>
      );
    return (
      <form
        className="identity-form"
        onSubmit={(event) => {
          event.preventDefault();
          const formElement = event.currentTarget;
          const form = new FormData(formElement);
          const code = String(form.get('code') ?? '');
          void registrationCommand('mobile-confirm', {
            challengeId: challenge.challengeId,
            code,
          }).finally(() => formElement.reset());
        }}
      >
        <p>
          {messages.whatsappVerificationSent} <strong>{challenge.maskedDestination}</strong>.
        </p>
        <label>
          {messages.code}
          <input
            autoComplete="one-time-code"
            inputMode="numeric"
            maxLength={6}
            minLength={6}
            name="code"
            pattern="[0-9]{6}"
            required
          />
        </label>
        <div className="command-row registration-actions">
          <button className="text-command" disabled={pending} onClick={() => setChallenge(undefined)} type="button">
            {messages.changeWhatsappNumber}
          </button>
          <button className="primary-command" disabled={pending} type="submit">
            {messages.verifyCode} <CheckCircle2 aria-hidden="true" size={18} />
          </button>
        </div>
      </form>
    );
  }

  if (!registration)
    return (
      <>
        <AuthBrand subtitle={errorMessage || messages.resolvingDescription} title={messages.title} />
        <div aria-live="polite" className="identity-status">
          {pending ? (
            <>
              <LoaderCircle aria-hidden="true" className="spin" /> {messages.resolvingDescription}
            </>
          ) : error === 'step-up' ? (
            <button
              className="primary-command"
              type="button"
              onClick={() =>
                void signIn(
                  'keycloak-google',
                  {
                    callbackUrl: `/register?returnTo=${encodeURIComponent(returnTo)}`,
                  },
                  { max_age: '0', prompt: 'select_account' }
                )
              }
            >
              {messages.continueSecurely}
            </button>
          ) : error === 'duplicate' ? (
            logInCommand()
          ) : error === 'lost' ? (
            <button
              className="primary-command"
              type="button"
              onClick={() => void command({ action: 'start', languagePreference: locale })}
            >
              {messages.retry}
            </button>
          ) : error === 'rejected' || error === 'restart' ? (
            <button
              className="primary-command"
              type="button"
              onClick={() => router.replace(`/login?returnTo=${encodeURIComponent(returnTo)}`)}
            >
              {messages.restartSignIn}
            </button>
          ) : (
            <button
              className="primary-command"
              type="button"
              onClick={() => void command({ action: 'start', languagePreference: locale })}
            >
              {messages.retry}
            </button>
          )}
        </div>
      </>
    );

  const nextAction = registration.nextAction;
  // Editing the entered details from the review shows the profile step again; the server accepts a changed profile until registration completes.
  const action = editingProfile && nextAction === 'COMPLETE_REGISTRATION' ? 'COMPLETE_PROFILE' : nextAction;
  const why = registrationWhy(locale);
  const siteText = publicNoticeText(noticeLanguage(locale));
  const profile: IdentityRegistration['profile'] = registration.profile ?? {};
  const reviewed = {
    displayName: (draft.displayName ?? '').trim() || profile.displayName || '',
    businessName: (draft.businessName ?? '').trim() || profile.businessName || '',
    businessDomain: (draft.businessDomain ?? '').trim() || profile.businessDomain || '',
    website: checkOurWebsite(website).value,
  };
  const reviewRows: [string, string][] = [
    [messages.displayName, reviewed.displayName],
    [messages.businessName, reviewed.businessName],
    [messages.businessDomain, reviewed.businessDomain],
    [siteText.websiteLabel, reviewed.website],
    [messages.whatsappNumber, registration.maskedMobile ?? ''],
  ];
  const fieldMessage: Record<ProfileField, string> = {
    displayName: messages.nameRequired,
    businessName: messages.businessNameRequired,
    businessDomain: messages.businessDomainRequired,
    website: messages.websiteInvalid,
  };
  const describedBy = (field: ProfileField, whyId: string) =>
    fieldErrors[field] ? `${whyId} registration-error-${field}` : whyId;
  const fieldError = (field: ProfileField) =>
    fieldErrors[field] ? (
      <p className="registration-field-error" id={`registration-error-${field}`} role="alert">
        {fieldMessage[field]}
      </p>
    ) : null;
  return (
    <>
      <AuthBrand subtitle={messages.description} title={messages.title} />
      <div className="registration-flow">
        <RegistrationProgress action={action} pending={pending} />
        {error ? (
          <p className="identity-error" role="alert">
            {errorMessage}
          </p>
        ) : null}
        {error === 'duplicate' || error === 'number-taken' ? logInCommand() : null}
        <div className="registration-scroll">
          {registration.emailVerified && registration.maskedEmail ? (
            <div className="verified-registration-email">
              <label htmlFor="verified-registration-email">{messages.verifiedEmail}</label>
              <input id="verified-registration-email" readOnly type="text" value={registration.maskedEmail} />
              {providerName ? <span>{`${messages.verifiedBy} ${providerName}`}</span> : null}
            </div>
          ) : null}
          {action === 'COMPLETE_PROFILE' ? (
            <form className="identity-form" noValidate onSubmit={(event) => void saveProfile(event)}>
              <label>
                {messages.displayName}
                <input
                  aria-describedby={describedBy('displayName', 'registration-why-name')}
                  aria-invalid={fieldErrors.displayName ? true : undefined}
                  autoComplete="name"
                  autoFocus
                  maxLength={120}
                  onChange={(event) => updateDraft('displayName', event.target.value)}
                  ref={(node) => {
                    fieldRefs.current.displayName = node;
                  }}
                  required
                  value={draft.displayName}
                />
              </label>
              {fieldError('displayName')}
              <small className="nt-field-why" id="registration-why-name">
                {why.displayName}
              </small>
              <label>
                {messages.businessName}
                <input
                  aria-describedby={describedBy('businessName', 'registration-why-business')}
                  aria-invalid={fieldErrors.businessName ? true : undefined}
                  autoComplete="organization"
                  maxLength={160}
                  onChange={(event) => updateDraft('businessName', event.target.value)}
                  ref={(node) => {
                    fieldRefs.current.businessName = node;
                  }}
                  required
                  value={draft.businessName}
                />
              </label>
              {fieldError('businessName')}
              <small className="nt-field-why" id="registration-why-business">
                {why.businessName}
              </small>
              <label>
                {messages.businessDomain}
                <input
                  aria-describedby={describedBy('businessDomain', 'registration-why-domain')}
                  aria-invalid={fieldErrors.businessDomain ? true : undefined}
                  maxLength={100}
                  onChange={(event) => updateDraft('businessDomain', event.target.value)}
                  ref={(node) => {
                    fieldRefs.current.businessDomain = node;
                  }}
                  required
                  value={draft.businessDomain}
                />
              </label>
              {fieldError('businessDomain')}
              <small className="nt-field-why" id="registration-why-domain">
                {why.businessDomain}
              </small>
              <label>
                <span>
                  {siteText.websiteLabel} <span className="nt-field-optional">{siteText.optional}</span>
                </span>
                <input
                  aria-describedby={describedBy('website', 'registration-why-website')}
                  aria-invalid={fieldErrors.website ? true : undefined}
                  autoComplete="url"
                  inputMode="url"
                  maxLength={300}
                  onBlur={checkWebsiteField}
                  onChange={(event) => updateWebsite(event.target.value)}
                  ref={(node) => {
                    fieldRefs.current.website = node;
                  }}
                  type="text"
                  value={website}
                />
              </label>
              {fieldError('website')}
              <small className="nt-field-why" id="registration-why-website">
                {why.website}
              </small>
              <small className="nt-field-why">{why.foot}</small>
              <div className="registration-actions">
                {editingProfile ? (
                  <button
                    className="text-command"
                    disabled={pending}
                    onClick={() => {
                      setFieldErrors({});
                      setEditingProfile(false);
                    }}
                    type="button"
                  >
                    {messages.cancel}
                  </button>
                ) : null}
                <button className="primary-command" disabled={pending} type="submit">
                  {messages.saveProfile} <ArrowRight aria-hidden="true" size={18} />
                </button>
              </div>
            </form>
          ) : null}
          {action === 'VERIFY_EMAIL' ? emailVerificationForm() : null}
          {action === 'VERIFY_MOBILE' ? whatsappVerificationForm() : null}
          {action === 'COMPLETE_REGISTRATION' ? (
            registration.mobileVerified && !changingNumber ? (
              <div className="identity-choice registration-review">
                <Smartphone aria-hidden="true" size={28} />
                <p>{messages.whatsappVerified}</p>
                <section aria-labelledby="registration-review-title" className="registration-review-details">
                  <div className="registration-review-head">
                    <h2 id="registration-review-title">{messages.reviewTitle}</h2>
                    <button
                      className="text-command registration-review-edit"
                      disabled={pending}
                      onClick={() => setEditingProfile(true)}
                      type="button"
                    >
                      {messages.reviewEdit}
                    </button>
                  </div>
                  <dl>
                    {reviewRows
                      .filter(([, value]) => value)
                      .map(([label, value]) => (
                        <div key={label}>
                          <dt>{label}</dt>
                          <dd>{value}</dd>
                        </div>
                      ))}
                  </dl>
                </section>
                <div className="command-row registration-actions">
                  <button className="text-command" disabled={pending} onClick={cancelRegistration} type="button">
                    {messages.cancel}
                  </button>
                  {error === 'duplicate' ? (
                    <button className="text-command" disabled={pending} onClick={changeNumber} type="button">
                      {messages.changeWhatsappNumber}
                    </button>
                  ) : null}{' '}
                  <button
                    className="primary-command"
                    disabled={pending}
                    type="button"
                    onClick={() => void registrationCommand('complete')}
                  >
                    {messages.complete}
                  </button>
                </div>
              </div>
            ) : (
              whatsappVerificationForm()
            )
          ) : null}
          {action === 'RESOLVE_DUPLICATE' ? <output>{messages.duplicate}</output> : null}
          {action === 'CONTINUE_TO_DEFAULT_TARGET' || action === 'NONE' ? (
            <div className="command-row registration-actions">
              <button className="text-command" disabled={pending} onClick={cancelRegistration} type="button">
                {messages.cancel}
              </button>
              <button
                className="primary-command"
                disabled={pending}
                type="button"
                onClick={() => void registrationCommand('complete')}
              >
                {messages.complete}
              </button>
            </div>
          ) : null}
        </div>
        {pending ? (
          <span aria-live="polite" className="identity-pending">
            <LoaderCircle aria-hidden="true" className="spin" size={18} /> {messages.working}
          </span>
        ) : null}
      </div>
    </>
  );
}
