// Implements: architecture/reference/components/identity-boundary.md §5-§11;
//             architecture/reference/components/environment-readiness-and-data-continuity.md §6
// constitutional_basis: C-005, C-007, C-023, C-026, C-059

using System.Security.Cryptography;
using System.Text;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage;
using Microsoft.Extensions.Options;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

// ── HMAC options (injected; fails closed when key absent or too short) ────────

public sealed class IdentityHmacOptions
{
    public const int MinKeyLength = 32;
    public string Key { get; set; } = string.Empty;
    public string ActiveVersion { get; set; } = "v1";
    public Dictionary<string, string> ReadOnlyVersions { get; set; } = new(StringComparer.Ordinal);
}

// ── Dispatcher abstraction ────────────────────────────────────────────────────

public interface IIdentityVerificationDispatcher
{
    Task DispatchRegistrationMobileAsync(
        Guid registrationId,
        Guid challengeId,
        DateTimeOffset expiresAt,
        string destination,
        string code,
        CancellationToken ct
    ) => DispatchAsync(IdentityVerificationPurpose.Mobile, destination, code, ct);

    Task DispatchAsync(
        IdentityVerificationPurpose purpose,
        string destination,
        string code,
        CancellationToken ct
    );
}

/// Fail-closed stand-in; replaced by a concrete provider implementation when configured.
public sealed class UnconfiguredVerificationDispatcher : IIdentityVerificationDispatcher
{
    public Task DispatchAsync(
        IdentityVerificationPurpose purpose,
        string destination,
        string code,
        CancellationToken ct
    ) =>
        throw new InvalidOperationException(
            "No IIdentityVerificationDispatcher is configured. OTP delivery cannot proceed."
        );
}

public sealed class LocalIdentityVerificationDispatcher : IIdentityVerificationDispatcher
{
    public Task DispatchAsync(
        IdentityVerificationPurpose purpose,
        string destination,
        string code,
        CancellationToken ct
    ) => Task.CompletedTask;
}

// ── Additional result type ────────────────────────────────────────────────────

public sealed record IdentityMobileStatusResult(
    bool MobileVerified,
    string MaskedMobile,
    DateTimeOffset VerifiedAt
);

// ── Result types ─────────────────────────────────────────────────────────────

public sealed record IdentityCompletionResult(
    string Outcome,
    Guid AccountReference,
    string AssuranceLevel,
    string DefaultTarget
);

public sealed record IdentitySessionState(
    Guid AccountReference,
    bool EmailVerified,
    bool MobileVerified
);

public sealed record CustomerPortalProfileState(
    Guid AccountReference,
    string DisplayName,
    string OrganizationDisplayName,
    bool EmailVerified,
    bool MobileVerified,
    DateTimeOffset UpdatedAt
);

public sealed record CustomerPortalSettingsState(
    string Locale,
    string Theme,
    string TimestampVisibility,
    IReadOnlyList<string> ApprovalRequests,
    IReadOnlyList<string> MaturityReports,
    IReadOnlyList<string> MonthlyNarratives,
    IReadOnlyList<string> SelfGovernanceAlerts,
    DateTimeOffset UpdatedAt
);

public sealed record WorkspaceLayoutPreferenceState(
    int PreferenceVersion,
    string NavigationVisibility,
    string ProgressVisibility,
    int ConversationWidthPercent,
    bool ReduceMotion,
    DateTimeOffset UpdatedAt
);

public sealed class IdentityIdempotencyConflict(string idempotencyKey)
    : Exception(
        $"Idempotency-Key {idempotencyKey} was reused with a different canonical request hash."
    );

public sealed class IdentityActionDeniedException(string reason) : Exception(reason);

public sealed class IdentityPreferenceVersionConflictException()
    : Exception("The workspace layout preference version is stale.");

public sealed class IdentityResourceNotFoundException(string reason) : Exception(reason);

public sealed class IdentityChallengeExpiredException(string reason) : Exception(reason);

public sealed class IdentityVerificationRateLimitedException(DateTimeOffset retryAfter)
    : Exception("Verification requests are temporarily limited.")
{
    public DateTimeOffset RetryAfter { get; } = retryAfter;
}

public sealed class IdentityVerificationRequiredException(string reason) : Exception(reason);

public sealed class IdentityDuplicateResolutionRequiredException(string reason) : Exception(reason);

public sealed class IdentityDeliveryUnavailableException(string reason, string? cause = null)
    : Exception(reason)
{
    // Refusals raised before anything is handed to the provider; for these the customer can be told no code was sent.
    private static readonly HashSet<string> NotSentCauses = new(StringComparer.Ordinal)
    {
        "REGISTRATION_CHALLENGE_REQUIRED",
        "REGISTRATION_CHALLENGE_INVALID",
        "REGISTRATION_VERIFICATION_DENIED",
        "REGISTRATION_RECIPIENT_DENIED",
        "REGISTRATION_AUTHORITY_CHANGED",
        "REGISTRATION_PROVIDER_REJECTED",
        "PROVIDER_AUTHORITY_EXPIRED",
        "CONFIGURATION_MISSING",
        "CONFIGURATION_DENIED",
        "DEPENDENCY_UNAVAILABLE",
        "ACTIVATION_REQUIRED",
        "WINDOW_CLOSED",
        "AUTHORITY_DENIED",
    };

    // A fixed reason code (never a phone number, code or token) naming which check refused delivery.
    public string? Cause { get; } = cause;

    public bool NotSent =>
        Cause is not null
        && (
            NotSentCauses.Contains(Cause)
            || Cause.StartsWith("AUTHENTICATION_TEMPLATE_", StringComparison.Ordinal)
        );
}

public sealed class IdentityStepUpRequiredException(string reason, Guid intentId)
    : Exception(reason)
{
    public Guid IntentId { get; } = intentId;
}

public sealed partial class IdentityService : IWhatsAppAccountLinkConfirmation
{
    private readonly IDbContextFactory<IdentityDbContext> _dbFactory;
    private readonly string _activeHmacVersion;
    private readonly IReadOnlyDictionary<string, byte[]> _hmacKeys;
    private readonly IIdentityVerificationDispatcher _dispatcher;
    private readonly IIdentityConstitutionalGateway? _constitutionalGateway;
    private readonly AcceptanceSynthetic.ISyntheticVerificationCode? _syntheticVerificationCode;
    private readonly TimeProvider _clock;

    private const int Aal3FreshWindowMinutes = 5;
    private const int MaximumMobileVerificationAttempts = 5;
    private const string MobileVerificationDeniedReplay = "verification:denied";

    public IdentityService(
        IDbContextFactory<IdentityDbContext> dbFactory,
        IOptions<IdentityHmacOptions> hmacOptions,
        IIdentityVerificationDispatcher dispatcher,
        IIdentityConstitutionalGateway? constitutionalGateway = null,
        TimeProvider? clock = null,
        AcceptanceSynthetic.ISyntheticVerificationCode? syntheticVerificationCode = null
    )
    {
        _syntheticVerificationCode = syntheticVerificationCode;
        _dbFactory = dbFactory ?? throw new ArgumentNullException(nameof(dbFactory));
        _dispatcher = dispatcher ?? throw new ArgumentNullException(nameof(dispatcher));
        _constitutionalGateway = constitutionalGateway;
        _clock = clock ?? TimeProvider.System;
        var options = hmacOptions?.Value;
        var key = options?.Key;
        if (string.IsNullOrEmpty(key) || key.Length < IdentityHmacOptions.MinKeyLength)
            throw new InvalidOperationException(
                $"Identity:HmacKey is absent or too short; minimum {IdentityHmacOptions.MinKeyLength} characters required. "
                    + "IdentityService cannot be constructed without valid secret material."
            );
        if (
            string.IsNullOrWhiteSpace(options!.ActiveVersion)
            || options.ActiveVersion.Any(character =>
                !char.IsAsciiLetterOrDigit(character) && character is not '-' and not '_'
            )
        )
            throw new InvalidOperationException(
                "Identity:Hmac:ActiveVersion must be a stable alphanumeric version identifier."
            );
        if (
            options.ReadOnlyVersions.ContainsKey(options.ActiveVersion)
            || options.ReadOnlyVersions.Any(item =>
                string.IsNullOrWhiteSpace(item.Key)
                || item.Value.Length < IdentityHmacOptions.MinKeyLength
            )
        )
            throw new InvalidOperationException(
                "Identity:Hmac read-only versions must be distinct and contain valid secret material."
            );

        _activeHmacVersion = options.ActiveVersion;
        _hmacKeys = new Dictionary<string, byte[]>(
            options.ReadOnlyVersions.ToDictionary(
                item => item.Key,
                item => Encoding.UTF8.GetBytes(item.Value)
            ),
            StringComparer.Ordinal
        )
        {
            [_activeHmacVersion] = Encoding.UTF8.GetBytes(key),
        };
    }

    // ── Registration ────────────────────────────────────────────────────────

    public Task<(IdentityRegistrationRecord reg, bool isNew)> StartRegistrationAsync(
        VerifiedCustomerActor actor,
        Guid idempotencyKey,
        string canonicalHash,
        string languagePreference,
        CancellationToken ct
    ) =>
        MutateBrokerRegistrationAsync(
            actor,
            IdentityAuthenticationPath.Google,
            null,
            idempotencyKey,
            canonicalHash,
            "StartRegistration",
            languagePreference,
            true,
            null,
            null,
            null,
            null,
            ct
        );

    public Task<(IdentityRegistrationRecord reg, bool isNew)> StartRegistrationAsync(
        VerifiedCustomerActor actor,
        IdentityAuthenticationPath authenticationPath,
        Guid idempotencyKey,
        string canonicalHash,
        string languagePreference,
        bool emailVerified,
        string? maskedEmail,
        CancellationToken ct
    ) =>
        MutateBrokerRegistrationAsync(
            actor,
            authenticationPath,
            null,
            idempotencyKey,
            canonicalHash,
            "StartRegistration",
            languagePreference,
            emailVerified,
            maskedEmail,
            null,
            null,
            null,
            ct
        );

    public Task<(IdentityRegistrationRecord reg, bool isNew)> UpdateProfileAsync(
        Guid registrationId,
        VerifiedCustomerActor actor,
        Guid idempotencyKey,
        string canonicalHash,
        string displayName,
        string businessName,
        string businessDomain,
        string languagePreference,
        CancellationToken ct
    ) =>
        MutateBrokerRegistrationAsync(
            actor,
            IdentityAuthenticationPath.Google,
            registrationId,
            idempotencyKey,
            canonicalHash,
            "UpdateProfile",
            languagePreference,
            true,
            null,
            displayName,
            businessName,
            businessDomain,
            ct
        );

    public Task<(IdentityRegistrationRecord reg, bool isNew)> UpdateProfileAsync(
        Guid registrationId,
        VerifiedCustomerActor actor,
        IdentityAuthenticationPath authenticationPath,
        Guid idempotencyKey,
        string canonicalHash,
        string displayName,
        string businessName,
        string businessDomain,
        string languagePreference,
        CancellationToken ct
    ) =>
        MutateBrokerRegistrationAsync(
            actor,
            authenticationPath,
            registrationId,
            idempotencyKey,
            canonicalHash,
            "UpdateProfile",
            languagePreference,
            true,
            null,
            displayName,
            businessName,
            businessDomain,
            ct
        );

    private async Task<(IdentityRegistrationRecord reg, bool isNew)> MutateBrokerRegistrationAsync(
        VerifiedCustomerActor actor,
        IdentityAuthenticationPath authenticationPath,
        Guid? registrationId,
        Guid idempotencyKey,
        string canonicalHash,
        string operation,
        string languagePreference,
        bool emailVerified,
        string? maskedEmail,
        string? displayName,
        string? businessName,
        string? businessDomain,
        CancellationToken ct
    )
    {
        if (idempotencyKey == Guid.Empty)
            throw new ArgumentException("An idempotency key is required.");
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        db.Database.SetCommandTimeout(15);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        await SetActorContextAsync(db, actor, ct);
        var lockIdentity = System.Text.Json.JsonSerializer.Serialize(
            new[] { actor.Issuer, actor.Subject }
        );
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"SELECT pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended({lockIdentity}, 0))",
            ct
        );
        var key = idempotencyKey.ToString("D");
        var replay = await db.IdempotencyLedger.SingleOrDefaultAsync(
            entry =>
                entry.ActorIssuer == actor.Issuer
                && entry.ActorSubject == actor.Subject
                && entry.OperationFamily == operation
                && entry.IdempotencyKey == key,
            ct
        );
        if (
            replay is not null
            && (
                replay.CanonicalHash != canonicalHash
                || registrationId.HasValue && replay.RegistrationId != registrationId
            )
        )
            throw new IdentityIdempotencyConflict(key);
        var targetId = registrationId ?? replay?.RegistrationId;
        IdentityRegistrationRecord registration;
        if (targetId.HasValue)
        {
            registration =
                (
                    await db
                        .Registrations.FromSqlInterpolated(
                            $"""
                            SELECT * FROM identity.registrations WHERE registration_id = {targetId.Value}
                                AND actor_issuer = {actor.Issuer} COLLATE "C" AND actor_subject = {actor.Subject} COLLATE "C" FOR UPDATE
                            """
                        )
                        .ToListAsync(ct)
                ).SingleOrDefault()
                ?? throw new IdentityResourceNotFoundException(
                    "Registration not found or not accessible."
                );
            if (
                registration.ExpiresAt < DateTimeOffset.UtcNow
                && registration.State != IdentityRegistrationState.Completed
            )
                throw new IdentityResourceNotFoundException(
                    "Registration not found or not accessible."
                );
        }
        else
        {
            registration = new IdentityRegistrationRecord
            {
                ActorIssuer = actor.Issuer,
                ActorSubject = actor.Subject,
                AuthenticationPath = authenticationPath,
                ProviderLabel = authenticationPath switch
                {
                    IdentityAuthenticationPath.Google => "google",
                    IdentityAuthenticationPath.Meta => "facebook",
                    IdentityAuthenticationPath.Apple => "apple",
                    _ => throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED"),
                },
                ProviderIssuer = actor.Issuer,
                EmailVerified = emailVerified,
                MaskedEmail = maskedEmail,
                LanguagePreference = languagePreference,
                State = emailVerified
                    ? IdentityRegistrationState.FederatedIdentityAccepted
                    : IdentityRegistrationState.EmailVerificationRequired,
            };
            db.Registrations.Add(registration);
        }
        if (replay is not null)
        {
            await transaction.CommitAsync(ct);
            return (registration, false);
        }
        if (registrationId.HasValue)
        {
            if (
                registration.State == IdentityRegistrationState.Completed
                || registration.AuthenticationPath != authenticationPath
                || authenticationPath
                    is not (
                        IdentityAuthenticationPath.Google
                        or IdentityAuthenticationPath.Meta
                        or IdentityAuthenticationPath.Apple
                    )
            )
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            registration.DisplayName = displayName;
            registration.BusinessName = businessName;
            registration.BusinessDomain = businessDomain;
            registration.LanguagePreference = languagePreference;
            registration.State = ComputeRegistrationState(registration);
            registration.UpdatedAt = DateTimeOffset.UtcNow;
        }
        db.IdempotencyLedger.Add(
            new IdentityIdempotencyEntry
            {
                ActorIssuer = actor.Issuer,
                ActorSubject = actor.Subject,
                RegistrationId = registration.RegistrationId,
                IdempotencyKey = key,
                OperationFamily = operation,
                CanonicalHash = canonicalHash,
                StatusCode = registrationId.HasValue ? 200 : 201,
                ResponseBody = registration.RegistrationId.ToString("D"),
            }
        );
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
        return (registration, !registrationId.HasValue);
    }

    public async Task<(IdentityRegistrationRecord reg, bool isNew)> StartRegistrationAsync(
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        string languagePreference,
        IdentityAuthenticationPath authPath,
        string? providerLabel,
        string? providerIssuer,
        bool emailVerifiedByClaim,
        string? maskedEmail,
        string? emailHmacKey,
        CancellationToken ct
    )
    {
        if (authPath == IdentityAuthenticationPath.WhatsApp)
            throw new IdentityActionDeniedException(
                "WhatsApp registration uses an internal adapter and is not accepted by browser endpoints."
            );

        await using var db = await _dbFactory.CreateDbContextAsync(ct);

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "StartRegistration",
            canonicalHash,
            ct
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());
        if (replay is not null)
        {
            var replayReg = await db.Registrations.FindAsync([Guid.Parse(replay)], ct);
            return (replayReg!, false);
        }

        var initialState = authPath switch
        {
            IdentityAuthenticationPath.Google => emailVerifiedByClaim
                ? IdentityRegistrationState.FederatedIdentityAccepted
                : IdentityRegistrationState.EmailVerificationRequired,
            IdentityAuthenticationPath.Credential =>
                IdentityRegistrationState.CredentialIdentityAccepted,
            _ => IdentityRegistrationState.Started,
        };

        var reg = new IdentityRegistrationRecord
        {
            ActorSubject = actorSubject,
            State = initialState,
            AuthenticationPath = authPath,
            ProviderLabel = providerLabel,
            ProviderIssuer = providerIssuer,
            EmailVerified = emailVerifiedByClaim,
            MaskedEmail = maskedEmail,
            EmailHmacKey = emailHmacKey,
            LanguagePreference = languagePreference,
        };

        db.Registrations.Add(reg);
        await db.SaveChangesAsync(ct);
        await RecordIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "StartRegistration",
            canonicalHash,
            201,
            reg.RegistrationId.ToString(),
            ct
        );

        return (reg, true);
    }

    public async Task<IdentityRegistrationRecord> GetRegistrationAsync(
        Guid registrationId,
        VerifiedCustomerActor actor,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        db.Database.SetCommandTimeout(15);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        await SetActorContextAsync(db, actor, ct);
        var registration =
            await db.Registrations.SingleOrDefaultAsync(
                record =>
                    record.RegistrationId == registrationId
                    && record.ActorIssuer == actor.Issuer
                    && record.ActorSubject == actor.Subject,
                ct
            )
            ?? throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );
        await transaction.CommitAsync(ct);
        return registration;
    }

    private static Task SetActorContextAsync(
        IdentityDbContext db,
        VerifiedCustomerActor actor,
        CancellationToken ct
    ) =>
        db.Database.ExecuteSqlInterpolatedAsync(
            $"""
            SELECT pg_catalog.set_config('app.identity_issuer', {actor.Issuer}, true),
                   pg_catalog.set_config('app.identity_subject', {actor.Subject}, true),
                   pg_catalog.set_config('app.tenant_id', '', true),
                   pg_catalog.set_config('app.current_tenant_id', '', true)
            """,
            ct
        );

    private static async Task<IDbContextTransaction?> BeginPortalContextAsync(
        IdentityDbContext db,
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        CancellationToken ct
    )
    {
        if (!db.Database.IsRelational())
            return null;
        var transaction = await db.Database.BeginTransactionAsync(ct);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"""
            SELECT pg_catalog.set_config('app.identity_issuer', {actorIssuer}, true),
                   pg_catalog.set_config('app.identity_subject', {actorSubject}, true),
                   pg_catalog.set_config('app.current_membership_id', {membership.MembershipId.ToString(
                "D"
            )}, true),
                   pg_catalog.set_config('app.tenant_id', {membership.TenantId.ToString(
                "D"
            )}, true),
                   pg_catalog.set_config('app.current_tenant_id', {membership.TenantId.ToString(
                "D"
            )}, true)
            """,
            ct
        );
        return transaction;
    }

    public async Task<IdentityRegistrationRecord> GetRegistrationAsync(
        Guid registrationId,
        string actorSubject,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        var reg = await db.Registrations.FindAsync([registrationId], ct);
        if (reg is null || reg.ActorSubject != actorSubject)
            throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );
        return reg;
    }

    public async Task<(IdentityRegistrationRecord reg, bool isNew)> UpdateProfileAsync(
        Guid registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        string displayName,
        string businessName,
        string businessDomain,
        string languagePreference,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);

        var reg = await db.Registrations.FindAsync([registrationId], ct);
        if (reg is null || reg.ActorSubject != actorSubject)
            throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "UpdateProfile",
            canonicalHash,
            ct
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());
        if (replay is not null)
            return (reg, false);

        reg.DisplayName = displayName;
        reg.BusinessName = businessName;
        reg.BusinessDomain = businessDomain;
        reg.LanguagePreference = languagePreference;
        reg.UpdatedAt = DateTimeOffset.UtcNow;
        reg.State = ComputeRegistrationState(reg);
        await db.SaveChangesAsync(ct);
        await RecordIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "UpdateProfile",
            canonicalHash,
            200,
            reg.RegistrationId.ToString(),
            ct
        );

        return (reg, false);
    }

    // ── Email Verification ───────────────────────────────────────────────────

    public Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartEmailVerificationAsync(
        Guid registrationId,
        VerifiedCustomerActor actor,
        Guid idempotencyKey,
        string canonicalHash,
        string email,
        CancellationToken ct
    ) =>
        StartEmailVerificationAsync(
            registrationId,
            actor.Subject,
            idempotencyKey,
            canonicalHash,
            email,
            ct,
            actor
        );

    public async Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartEmailVerificationAsync(
        Guid registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        string email,
        CancellationToken ct
    ) =>
        await StartEmailVerificationAsync(
            registrationId,
            actorSubject,
            idempotencyKey,
            canonicalHash,
            email,
            ct,
            null
        );

    private async Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartEmailVerificationAsync(
        Guid registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        string email,
        CancellationToken ct,
        VerifiedCustomerActor? actor
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = actor is null
            ? null
            : await db.Database.BeginTransactionAsync(ct);
        if (actor is not null)
            await SetActorContextAsync(db, actor, ct);

        var reg = await db.Registrations.FindAsync([registrationId], ct);
        if (
            reg is null
            || reg.ActorSubject != actorSubject
            || actor is not null && reg.ActorIssuer != actor.Issuer
            || reg.State == IdentityRegistrationState.Completed
        )
            throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "StartEmailVerification",
            canonicalHash,
            ct,
            actor?.Issuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());

        if (replay is not null)
        {
            var replayChallenge = await db.VerificationChallenges.FindAsync(
                [Guid.Parse(replay)],
                ct
            );
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            return (replayChallenge!, false);
        }

        // Generate cryptographically secure 6-digit OTP; raw code must never be persisted or logged
        var rawCode = RandomNumberGenerator.GetInt32(0, 1_000_000).ToString("D6");
        var codeHmac = ComputeHmac("otp", rawCode, _activeHmacVersion);

        var masked = MaskEmail(email);
        var emailHmac = ComputeHmac("email", email, _activeHmacVersion);

        var challenge = new IdentityVerificationChallengeRecord
        {
            RegistrationId = registrationId,
            ActorSubject = actorSubject,
            Purpose = IdentityVerificationPurpose.Email,
            CodeHmac = codeHmac,
            CodeHmacVersion = _activeHmacVersion,
            MaskedDestination = masked,
        };

        reg.EmailHmacKey = emailHmac;
        reg.EmailHmacVersion = _activeHmacVersion;
        reg.EmailHmacDomain = "email";
        reg.MaskedEmail = masked;
        reg.UpdatedAt = DateTimeOffset.UtcNow;

        db.VerificationChallenges.Add(challenge);
        await db.SaveChangesAsync(ct);
        try
        {
            await _dispatcher.DispatchAsync(IdentityVerificationPurpose.Email, email, rawCode, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            challenge.State = IdentityVerificationState.Expired;
            await db.SaveChangesAsync(ct);
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            throw new IdentityDeliveryUnavailableException("Verification delivery is unavailable.");
        }
        await RecordIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "StartEmailVerification",
            canonicalHash,
            202,
            challenge.ChallengeId.ToString(),
            ct,
            actor?.Issuer
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);

        return (challenge, true);
    }

    public async Task<(IdentityRegistrationRecord reg, bool isNew)> ConfirmEmailVerificationAsync(
        Guid registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        Guid challengeId,
        string code,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);

        var reg = await db.Registrations.FindAsync([registrationId], ct);
        if (reg is null || reg.ActorSubject != actorSubject)
            throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "ConfirmEmailVerification",
            canonicalHash,
            ct
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());
        if (replay is not null)
            return (reg, false);

        var challenge = await db.VerificationChallenges.FindAsync([challengeId], ct);
        if (
            challenge is null
            || challenge.ActorSubject != actorSubject
            || challenge.RegistrationId != registrationId
            || challenge.Purpose != IdentityVerificationPurpose.Email
        )
            throw new IdentityResourceNotFoundException("Challenge not found or not accessible.");

        if (challenge.State != IdentityVerificationState.Pending)
            throw new IdentityChallengeExpiredException("Challenge is no longer usable.");

        if (challenge.ExpiresAt < DateTimeOffset.UtcNow)
        {
            challenge.State = IdentityVerificationState.Expired;
            await db.SaveChangesAsync(ct);
            throw new IdentityChallengeExpiredException("Challenge has expired.");
        }

        // Constant-time HMAC comparison; wrong code returns privacy-safe denial without consuming
        if (!VerifyCode(code, challenge.CodeHmac, challenge.CodeHmacVersion))
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");

        challenge.State = IdentityVerificationState.Consumed;
        challenge.VerifiedAt = DateTimeOffset.UtcNow;
        reg.EmailVerified = true;
        reg.UpdatedAt = DateTimeOffset.UtcNow;
        reg.State = ComputeRegistrationState(reg);
        await db.SaveChangesAsync(ct);
        await RecordIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "ConfirmEmailVerification",
            canonicalHash,
            200,
            reg.RegistrationId.ToString(),
            ct
        );

        return (reg, false);
    }

    // ── Mobile Verification ──────────────────────────────────────────────────

    public Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartMobileVerificationAsync(
        Guid? registrationId,
        VerifiedCustomerActor actor,
        Guid idempotencyKey,
        string canonicalHash,
        string mobile,
        CancellationToken ct
    ) =>
        StartMobileVerificationAsync(
            registrationId,
            actor.Subject,
            idempotencyKey,
            canonicalHash,
            mobile,
            ct,
            actor
        );

    public async Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartMobileVerificationAsync(
        Guid? registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        string mobile,
        CancellationToken ct
    ) =>
        await StartMobileVerificationAsync(
            registrationId,
            actorSubject,
            idempotencyKey,
            canonicalHash,
            mobile,
            ct,
            null
        );

    private async Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartMobileVerificationAsync(
        Guid? registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        string mobile,
        CancellationToken ct,
        VerifiedCustomerActor? actor
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction =
            actor is null && !db.Database.IsRelational()
                ? null
                : await db.Database.BeginTransactionAsync(ct);
        if (actor is not null)
            await SetActorContextAsync(db, actor, ct);

        IdentityRegistrationRecord? reg = null;
        if (registrationId.HasValue)
        {
            reg = await FindRegistrationForMobileVerificationAsync(db, registrationId.Value, ct);
            if (
                reg is null
                || reg.ActorSubject != actorSubject
                || actor is not null && reg.ActorIssuer != actor.Issuer
                || reg.State
                    is IdentityRegistrationState.Completed
                        or IdentityRegistrationState.Cancelled
                        or IdentityRegistrationState.Expired
                || reg.ExpiresAt <= DateTimeOffset.UtcNow
            )
                throw new IdentityResourceNotFoundException(
                    "Registration not found or not accessible."
                );
        }

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "StartMobileVerification",
            canonicalHash,
            ct,
            actor?.Issuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());
        if (replay is not null)
        {
            var replayChallenge = await db.VerificationChallenges.FindAsync(
                [Guid.Parse(replay)],
                ct
            );
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            if (reg is not null && replayChallenge?.DeliveryState != "SUBMITTED")
                throw new IdentityDeliveryUnavailableException(
                    "Verification delivery is unresolved."
                );
            return (replayChallenge!, false);
        }

        if (reg is not null)
        {
            // Refused before any code is issued or sent, so a number another account owns costs nothing.
            if (await IsMobileOwnedByCompletedRegistrationAsync(db, mobile, ct))
                throw new IdentityDuplicateResolutionRequiredException(
                    "This WhatsApp number cannot be used for this registration."
                );
            var now = DateTimeOffset.UtcNow;
            var retryAfter = await db
                .VerificationChallenges.Where(value =>
                    value.RegistrationId == reg.RegistrationId
                    && value.Purpose == IdentityVerificationPurpose.Mobile
                    && value.ResendAfter > now
                )
                .Select(value => (DateTimeOffset?)value.ResendAfter)
                .MaxAsync(ct);
            if (retryAfter is { } nextRequest)
                throw new IdentityVerificationRateLimitedException(nextRequest);
        }

        // A synthetic test customer registers with a fixed test code and nothing is sent; everyone else gets a
        // cryptographically secure 6-digit OTP. The raw code is never persisted.
        var syntheticCode =
            reg is not null && actor is not null && _syntheticVerificationCode is not null
                ? await _syntheticVerificationCode.CodeForAsync(actor.Issuer, actor.Subject, ct)
                : null;
        var rawCode = syntheticCode ?? RandomNumberGenerator.GetInt32(0, 1_000_000).ToString("D6");
        var codeHmac = ComputeHmac("otp", rawCode, _activeHmacVersion);
        var masked = MaskMobile(mobile);

        var challenge = new IdentityVerificationChallengeRecord
        {
            RegistrationId = registrationId,
            ActorSubject = actorSubject,
            Purpose = IdentityVerificationPurpose.Mobile,
            CodeHmac = codeHmac,
            CodeHmacVersion = _activeHmacVersion,
            DestinationHmacKey = reg is null
                ? null
                : ComputeHmac("mobile", mobile, _activeHmacVersion),
            DestinationHmacVersion = reg is null ? null : _activeHmacVersion,
            DestinationHmacDomain = reg is null ? null : "mobile",
            DeliveryState = reg is null ? null : "DISPATCHING",
            MaskedDestination = masked,
        };

        db.VerificationChallenges.Add(challenge);
        await db.SaveChangesAsync(ct);
        if (reg is not null)
        {
            await RecordIdempotencyAsync(
                db,
                actorSubject,
                idempotencyKey,
                "StartMobileVerification",
                canonicalHash,
                202,
                challenge.ChallengeId.ToString(),
                ct,
                actor?.Issuer
            );
            if (transaction is not null)
            {
                await transaction.CommitAsync(ct);
                await transaction.DisposeAsync();
            }
        }
        try
        {
            if (syntheticCode is not null)
            {
                // Test customer: no message, no budget; the fixed test code is the proof.
            }
            else if (reg is not null)
            {
                await _dispatcher.DispatchRegistrationMobileAsync(
                    reg.RegistrationId,
                    challenge.ChallengeId,
                    challenge.ExpiresAt,
                    mobile,
                    rawCode,
                    ct
                );
            }
            else
                await _dispatcher.DispatchAsync(
                    IdentityVerificationPurpose.Mobile,
                    mobile,
                    rawCode,
                    ct
                );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            challenge.State = IdentityVerificationState.Expired;
            if (reg is not null)
            {
                challenge.DeliveryState = "UNAVAILABLE";
                await SaveRegistrationMobileDeliveryAsync(db, actor, ct);
            }
            else
            {
                await db.SaveChangesAsync(ct);
                if (transaction is not null)
                    await transaction.CommitAsync(ct);
            }
            throw new IdentityDeliveryUnavailableException(
                "Verification delivery is unavailable.",
                exception switch
                {
                    IdentityDeliveryUnavailableException delivery => delivery.Message,
                    WhatsAppCapabilityUnavailableException capability => capability.ReasonCode,
                    _ => $"DISPATCH_FAILED_{exception.GetType().Name}",
                }
            );
        }
        if (reg is not null)
        {
            challenge.DeliveryState = "SUBMITTED";
            await SaveRegistrationMobileDeliveryAsync(db, actor, ct);
            return (challenge, true);
        }
        await RecordIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "StartMobileVerification",
            canonicalHash,
            202,
            challenge.ChallengeId.ToString(),
            ct,
            actor?.Issuer
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);

        return (challenge, true);
    }

    // Asks the same question the unique index registrations_mobile_match_key_idx answers (a completed, verified
    // registration holding the number). Row security hides other people's registrations, so the relational path uses
    // the boolean-only definer function that WhatsApp recognition already relies on; nothing identifying is returned.
    private async Task<bool> IsMobileOwnedByCompletedRegistrationAsync(
        IdentityDbContext db,
        string mobile,
        CancellationToken ct
    )
    {
        var candidates = ComputeMatchCandidates("mobile", mobile);
        if (!db.Database.IsRelational())
        {
            var digests = candidates.Values.ToList();
            return await db.Registrations.AnyAsync(
                value =>
                    value.State == IdentityRegistrationState.Completed
                    && value.MobileVerified
                    && value.MobileHmacDomain == "mobile"
                    && value.MobileHmacKey != null
                    && digests.Contains(value.MobileHmacKey),
                ct
            );
        }
        var versions = candidates.Keys.ToArray();
        var keys = candidates.Values.ToArray();
        return await db
            .Database.SqlQueryRaw<bool>(
                "SELECT identity.has_verified_whatsapp_registration({0}, {1}) AS \"Value\"",
                versions,
                keys
            )
            .SingleAsync(ct);
    }

    private static async Task SaveRegistrationMobileDeliveryAsync(
        IdentityDbContext db,
        VerifiedCustomerActor? actor,
        CancellationToken ct
    )
    {
        await using var transaction = db.Database.IsRelational()
            ? await db.Database.BeginTransactionAsync(ct)
            : null;
        if (actor is not null)
            await SetActorContextAsync(db, actor, ct);
        await db.SaveChangesAsync(ct);
        if (transaction is not null)
            await transaction.CommitAsync(ct);
    }

    public async Task<(object result, bool isNew)> ConfirmMobileVerificationAsync(
        Guid? registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        Guid challengeId,
        string code,
        CancellationToken ct,
        VerifiedCustomerActor? actor = null
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction =
            actor is null && !db.Database.IsRelational()
                ? null
                : await db.Database.BeginTransactionAsync(ct);
        if (actor is not null)
            await SetActorContextAsync(db, actor, ct);

        var reg = registrationId.HasValue
            ? await FindRegistrationForMobileVerificationAsync(db, registrationId.Value, ct)
            : null;
        if (
            registrationId.HasValue
            && (
                reg is null
                || reg.ActorSubject != actorSubject
                || actor is not null && reg.ActorIssuer != actor.Issuer
            )
        )
            throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "ConfirmMobileVerification",
            canonicalHash,
            ct,
            actor?.Issuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());

        // Replay returns original outcome before any state validation
        if (replay is not null)
        {
            if (replay == MobileVerificationDeniedReplay)
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            if (registrationId.HasValue)
            {
                var replayReg = await db.Registrations.FindAsync([registrationId.Value], ct);
                if (transaction is not null)
                    await transaction.CommitAsync(ct);
                return (replayReg!, false);
            }
            var replayCh = await db.VerificationChallenges.FindAsync([challengeId], ct);
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            return (
                new IdentityMobileStatusResult(
                    true,
                    replayCh?.MaskedDestination ?? "***",
                    replayCh?.VerifiedAt ?? DateTimeOffset.UtcNow
                ),
                false
            );
        }

        var challenge = await db.VerificationChallenges.FindAsync([challengeId], ct);
        if (
            challenge is null
            || challenge.ActorSubject != actorSubject
            || challenge.Purpose != IdentityVerificationPurpose.Mobile
        )
            throw new IdentityResourceNotFoundException("Challenge not found or not accessible.");

        if (challenge.RegistrationId != registrationId)
            throw new IdentityResourceNotFoundException(
                "Challenge does not belong to this verification flow."
            );

        if (registrationId.HasValue)
        {
            if (
                reg!.State
                    is IdentityRegistrationState.Completed
                        or IdentityRegistrationState.Cancelled
                        or IdentityRegistrationState.Expired
                || reg.ExpiresAt <= DateTimeOffset.UtcNow
            )
                throw new IdentityResourceNotFoundException(
                    "Registration not found or not accessible."
                );

            if (
                challenge.DestinationHmacKey is null
                || challenge.DestinationHmacVersion is null
                || challenge.DestinationHmacDomain != "mobile"
                || challenge.DeliveryState != "SUBMITTED"
            )
                throw new IdentityChallengeExpiredException(
                    "Challenge is not bound to a verified destination."
                );
        }

        if (challenge.State != IdentityVerificationState.Pending)
            throw new IdentityChallengeExpiredException("Challenge is no longer usable.");

        if (challenge.ExpiresAt <= DateTimeOffset.UtcNow)
        {
            challenge.State = IdentityVerificationState.Expired;
            await db.SaveChangesAsync(ct);
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            throw new IdentityChallengeExpiredException("Challenge has expired.");
        }

        // The registration row lock serializes confirmation and failed-attempt accounting.
        if (!VerifyCode(code, challenge.CodeHmac, challenge.CodeHmacVersion))
        {
            if (reg is not null)
            {
                challenge.FailedAttempts = Math.Min(
                    challenge.FailedAttempts + 1,
                    MaximumMobileVerificationAttempts
                );
                if (challenge.FailedAttempts >= MaximumMobileVerificationAttempts)
                    challenge.State = IdentityVerificationState.Expired;
                await RecordIdempotencyAsync(
                    db,
                    actorSubject,
                    idempotencyKey,
                    "ConfirmMobileVerification",
                    canonicalHash,
                    403,
                    MobileVerificationDeniedReplay,
                    ct,
                    actor?.Issuer
                );
                if (transaction is not null)
                    await transaction.CommitAsync(ct);
            }
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        }

        var verifiedAt = DateTimeOffset.UtcNow;
        challenge.State = IdentityVerificationState.Consumed;
        challenge.VerifiedAt = verifiedAt;

        if (reg is not null)
        {
            reg.MobileVerified = true;
            reg.MobileHmacKey = challenge.DestinationHmacKey;
            reg.MobileHmacVersion = challenge.DestinationHmacVersion;
            reg.MobileHmacDomain = challenge.DestinationHmacDomain;
            reg.MaskedMobile = challenge.MaskedDestination;
            reg.UpdatedAt = DateTimeOffset.UtcNow;
            reg.State = ComputeRegistrationState(reg);

            var otherPendingChallenges = await db
                .VerificationChallenges.Where(c =>
                    c.RegistrationId == reg.RegistrationId
                    && c.Purpose == IdentityVerificationPurpose.Mobile
                    && c.State == IdentityVerificationState.Pending
                    && c.ChallengeId != challenge.ChallengeId
                )
                .ToListAsync(ct);
            foreach (var otherChallenge in otherPendingChallenges)
                otherChallenge.State = IdentityVerificationState.Expired;

            await db.SaveChangesAsync(ct);
            await RecordIdempotencyAsync(
                db,
                actorSubject,
                idempotencyKey,
                "ConfirmMobileVerification",
                canonicalHash,
                200,
                reg!.RegistrationId.ToString(),
                ct,
                actor?.Issuer
            );
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            return (reg!, false);
        }

        await db.SaveChangesAsync(ct);
        await RecordIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "ConfirmMobileVerification",
            canonicalHash,
            200,
            $"mobile:{challenge.MaskedDestination}",
            ct,
            actor?.Issuer
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);

        return (
            new IdentityMobileStatusResult(true, challenge.MaskedDestination, verifiedAt),
            true
        );
    }

    private static async Task<IdentityRegistrationRecord?> FindRegistrationForMobileVerificationAsync(
        IdentityDbContext db,
        Guid registrationId,
        CancellationToken ct
    ) =>
        db.Database.IsRelational()
            ? (
                await db
                    .Registrations.FromSqlInterpolated(
                        $"SELECT * FROM identity.registrations WHERE registration_id = {registrationId} FOR UPDATE"
                    )
                    .ToListAsync(ct)
            ).SingleOrDefault()
            : await db.Registrations.FindAsync([registrationId], ct);

    // ── Registration Completion ──────────────────────────────────────────────

    public async Task<(IdentityCompletionResult result, bool isNew)> CompleteRegistrationAsync(
        Guid registrationId,
        string actorSubject,
        Guid idempotencyKey,
        string canonicalHash,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);

        var reg = await db.Registrations.FindAsync([registrationId], ct);
        if (reg is null || reg.ActorSubject != actorSubject)
            throw new IdentityResourceNotFoundException(
                "Registration not found or not accessible."
            );

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actorSubject,
            idempotencyKey,
            "CompleteRegistration",
            canonicalHash,
            ct
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());

        if (replay is not null)
        {
            var parts = replay.Split(':');
            return (
                new IdentityCompletionResult(
                    parts[0],
                    Guid.Parse(parts[1]),
                    "AAL2_ACCOUNT",
                    "APPLICATION_HOME"
                ),
                false
            );
        }

        // Completion requires confirmed email
        if (!reg.EmailVerified)
            throw new IdentityVerificationRequiredException(
                "Email verification must be completed before registration can be finalized."
            );

        if (!reg.MobileVerified)
            throw new IdentityVerificationRequiredException(
                "WhatsApp number verification must be completed before registration can be finalized."
            );

        // Require minimum profile fields
        if (
            string.IsNullOrWhiteSpace(reg.DisplayName)
            || string.IsNullOrWhiteSpace(reg.BusinessName)
            || string.IsNullOrWhiteSpace(reg.BusinessDomain)
        )
            throw new IdentityVerificationRequiredException(
                "Minimum profile fields are required before registration can be finalized."
            );

        Guid? emailAccountId = null;
        if (reg.EmailHmacKey is not null)
            emailAccountId = await db
                .Registrations.Where(value =>
                    value.RegistrationId != registrationId
                    && value.State == IdentityRegistrationState.Completed
                    && value.AccountId != null
                    && value.EmailHmacDomain == reg.EmailHmacDomain
                    && value.EmailHmacVersion == reg.EmailHmacVersion
                    && value.EmailHmacKey == reg.EmailHmacKey
                )
                .Select(value => value.AccountId)
                .FirstOrDefaultAsync(ct);

        Guid? mobileAccountId = null;
        if (reg.MobileVerified && reg.MobileHmacKey is not null)
            mobileAccountId = await db
                .Registrations.Where(value =>
                    value.RegistrationId != registrationId
                    && value.State == IdentityRegistrationState.Completed
                    && value.AccountId != null
                    && value.MobileVerified
                    && value.MobileHmacDomain == reg.MobileHmacDomain
                    && value.MobileHmacVersion == reg.MobileHmacVersion
                    && value.MobileHmacKey == reg.MobileHmacKey
                )
                .Select(value => value.AccountId)
                .FirstOrDefaultAsync(ct);

        if (
            emailAccountId.HasValue != mobileAccountId.HasValue
            || emailAccountId.HasValue
                && mobileAccountId.HasValue
                && emailAccountId != mobileAccountId
        )
        {
            reg.State = IdentityRegistrationState.DuplicateResolutionRequired;
            reg.UpdatedAt = DateTimeOffset.UtcNow;
            await db.SaveChangesAsync(ct);
            throw new IdentityDuplicateResolutionRequiredException(
                "Verified identity claims require explicit duplicate resolution."
            );
        }

        var matchedAccountId = emailAccountId ?? mobileAccountId;
        var isNew = reg.State != IdentityRegistrationState.Completed;
        var accountId = reg.AccountId ?? matchedAccountId ?? Guid.NewGuid();
        var outcome =
            (reg.AccountId is not null || matchedAccountId is not null)
                ? "ACCOUNT_REUSED"
                : "ACCOUNT_CREATED";

        reg.AccountId = accountId;
        reg.State = IdentityRegistrationState.Completed;
        reg.UpdatedAt = DateTimeOffset.UtcNow;

        var result = new IdentityCompletionResult(
            outcome,
            accountId,
            "AAL2_ACCOUNT",
            "APPLICATION_HOME"
        );
        try
        {
            await RecordIdempotencyAsync(
                db,
                actorSubject,
                idempotencyKey,
                "CompleteRegistration",
                canonicalHash,
                200,
                $"{outcome}:{accountId}",
                ct
            );
        }
        catch (DbUpdateException exception) when (IsIdentityMatchKeyConflict(exception))
        {
            throw new IdentityDuplicateResolutionRequiredException(
                "Verified identity claims require explicit duplicate resolution."
            );
        }

        return (result, isNew);
    }

    private static bool IsIdentityMatchKeyConflict(DbUpdateException exception) =>
        exception.InnerException
            is PostgresException
            {
                SqlState: PostgresErrorCodes.UniqueViolation,
                ConstraintName: "registrations_email_match_key_idx"
                    or "registrations_mobile_match_key_idx",
            };

    public async Task<IdentitySessionState> GetSessionStateAsync(
        string actorSubject,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        var registration = await db
            .Registrations.Where(value =>
                value.ActorSubject == actorSubject
                && value.State == IdentityRegistrationState.Completed
                && value.AccountId != null
            )
            .OrderByDescending(value => value.UpdatedAt)
            .FirstOrDefaultAsync(ct);

        if (registration?.AccountId is null)
            throw new IdentityResourceNotFoundException("Completed account session not found.");

        var progressiveMobileVerified = await db.VerificationChallenges.AnyAsync(
            value =>
                value.ActorSubject == actorSubject
                && value.Purpose == IdentityVerificationPurpose.Mobile
                && value.VerifiedAt != null,
            ct
        );

        return new IdentitySessionState(
            registration.AccountId.Value,
            registration.EmailVerified,
            registration.MobileVerified || progressiveMobileVerified
        );
    }

    public async Task<CustomerPortalProfileState> GetCustomerProfileAsync(
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginPortalContextAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var tenantId = membership.TenantId;
        var registration = await GetPortalRegistrationAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var portalActorSubject = registration.ActorSubject;
        var preference = await db.CustomerPortalPreferences.SingleOrDefaultAsync(
            value => value.ActorSubject == portalActorSubject && value.TenantId == tenantId,
            ct
        );

        var result = new CustomerPortalProfileState(
            registration.AccountId!.Value,
            preference?.DisplayName ?? registration.DisplayName!,
            preference?.OrganizationDisplayName ?? registration.BusinessName!,
            registration.EmailVerified,
            registration.MobileVerified || await HasVerifiedMobileAsync(db, portalActorSubject, ct),
            preference?.UpdatedAt ?? registration.UpdatedAt
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return result;
    }

    public async Task<CustomerPortalProfileState> UpdateCustomerProfileAsync(
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        Guid idempotencyKey,
        string canonicalHash,
        string displayName,
        string organizationDisplayName,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginPortalContextAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var tenantId = membership.TenantId;
        var registration = await GetPortalRegistrationAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var portalActorSubject = registration.ActorSubject;
        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            portalActorSubject,
            idempotencyKey,
            $"UpdateCustomerProfile:{tenantId}",
            canonicalHash,
            ct,
            actorIssuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());

        var preference = await GetOrCreatePortalPreferenceAsync(
            db,
            portalActorSubject,
            tenantId,
            ct
        );
        if (replay is null)
        {
            preference.DisplayName = displayName;
            preference.OrganizationDisplayName = organizationDisplayName;
            preference.UpdatedAt = DateTimeOffset.UtcNow;
            await db.SaveChangesAsync(ct);
            await RecordIdempotencyAsync(
                db,
                portalActorSubject,
                idempotencyKey,
                $"UpdateCustomerProfile:{tenantId}",
                canonicalHash,
                200,
                preference.PreferenceId.ToString(),
                ct,
                actorIssuer
            );
        }

        var result = new CustomerPortalProfileState(
            registration.AccountId!.Value,
            preference.DisplayName ?? registration.DisplayName!,
            preference.OrganizationDisplayName ?? registration.BusinessName!,
            registration.EmailVerified,
            registration.MobileVerified || await HasVerifiedMobileAsync(db, portalActorSubject, ct),
            preference.UpdatedAt
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return result;
    }

    public async Task<CustomerPortalSettingsState> GetCustomerSettingsAsync(
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginPortalContextAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var tenantId = membership.TenantId;
        var registration = await GetPortalRegistrationAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var portalActorSubject = registration.ActorSubject;
        var preference = await db.CustomerPortalPreferences.SingleOrDefaultAsync(
            value => value.ActorSubject == portalActorSubject && value.TenantId == tenantId,
            ct
        );
        var result = ToSettings(
            preference,
            registration.LanguagePreference ?? "en",
            registration.UpdatedAt
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return result;
    }

    public async Task<WorkspaceLayoutPreferenceState> GetWorkspaceLayoutPreferencesAsync(
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginPortalContextAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var tenantId = membership.TenantId;
        var registration = await GetPortalRegistrationAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var preference = await GetOrCreatePortalPreferenceAsync(
            db,
            registration.ActorSubject,
            tenantId,
            ct
        );
        await db.SaveChangesAsync(ct);
        var result = ToWorkspaceLayout(preference);
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return result;
    }

    public async Task<WorkspaceLayoutPreferenceState> ReplaceWorkspaceLayoutPreferencesAsync(
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        Guid idempotencyKey,
        string canonicalHash,
        int expectedVersion,
        string navigationVisibility,
        string progressVisibility,
        int conversationWidthPercent,
        bool reduceMotion,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginPortalContextAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var tenantId = membership.TenantId;
        var registration = await GetPortalRegistrationAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var portalActorSubject = registration.ActorSubject;
        var operation = $"ReplaceWorkspaceLayout:{tenantId}";
        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            portalActorSubject,
            idempotencyKey,
            operation,
            canonicalHash,
            ct,
            actorIssuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());

        var preference = await GetOrCreatePortalPreferenceAsync(
            db,
            portalActorSubject,
            tenantId,
            ct
        );
        if (replay is null)
        {
            if (preference.WorkspaceLayoutVersion != expectedVersion)
                throw new IdentityPreferenceVersionConflictException();
            preference.NavigationVisibility = navigationVisibility;
            preference.ProgressVisibility = progressVisibility;
            preference.ConversationWidthPercent = conversationWidthPercent;
            preference.ReduceMotion = reduceMotion;
            preference.WorkspaceLayoutVersion += 1;
            preference.UpdatedAt = DateTimeOffset.UtcNow;
            db.IdempotencyLedger.Add(
                new IdentityIdempotencyEntry
                {
                    ActorIssuer = actorIssuer,
                    ActorSubject = portalActorSubject,
                    IdempotencyKey = idempotencyKey.ToString(),
                    OperationFamily = operation,
                    CanonicalHash = canonicalHash,
                    StatusCode = StatusCodes.Status200OK,
                    ResponseBody = preference.PreferenceId.ToString(),
                }
            );
            await db.SaveChangesAsync(ct);
        }
        var result = ToWorkspaceLayout(preference);
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return result;
    }

    public async Task<CustomerPortalSettingsState> UpdateCustomerSettingsAsync(
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        Guid idempotencyKey,
        string canonicalHash,
        string locale,
        string theme,
        string timestampVisibility,
        IReadOnlyList<string> approvalRequests,
        IReadOnlyList<string> maturityReports,
        IReadOnlyList<string> monthlyNarratives,
        IReadOnlyList<string> selfGovernanceAlerts,
        CancellationToken ct
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginPortalContextAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var tenantId = membership.TenantId;
        var registration = await GetPortalRegistrationAsync(
            db,
            actorIssuer,
            actorSubject,
            membership,
            ct
        );
        var portalActorSubject = registration.ActorSubject;
        var operation = $"UpdateCustomerSettings:{tenantId}";
        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            portalActorSubject,
            idempotencyKey,
            operation,
            canonicalHash,
            ct,
            actorIssuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());

        var preference = await GetOrCreatePortalPreferenceAsync(
            db,
            portalActorSubject,
            tenantId,
            ct
        );
        if (replay is null)
        {
            preference.Locale = locale;
            preference.Theme = theme;
            preference.TimestampVisibility = timestampVisibility;
            preference.ApprovalRequestChannels = SerializeChannels(approvalRequests);
            preference.MaturityReportChannels = SerializeChannels(maturityReports);
            preference.MonthlyNarrativeChannels = SerializeChannels(monthlyNarratives);
            preference.SelfGovernanceAlertChannels = SerializeChannels(selfGovernanceAlerts);
            preference.UpdatedAt = DateTimeOffset.UtcNow;
            await db.SaveChangesAsync(ct);
            await RecordIdempotencyAsync(
                db,
                portalActorSubject,
                idempotencyKey,
                operation,
                canonicalHash,
                200,
                preference.PreferenceId.ToString(),
                ct,
                actorIssuer
            );
        }
        var result = ToSettings(preference, locale, preference.UpdatedAt);
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return result;
    }

    private static async Task<IdentityRegistrationRecord> GetCompletedRegistrationAsync(
        IdentityDbContext db,
        string actorIssuer,
        string actorSubject,
        CancellationToken ct
    )
    {
        var issuerQualifiedSubject = $"{actorIssuer}\u001f{actorSubject}";
        var registration = await db
            .Registrations.Where(value =>
                (
                    (value.ActorIssuer == actorIssuer && value.ActorSubject == actorSubject)
                    || (
                        value.ProviderIssuer == actorIssuer
                        && value.ActorSubject == issuerQualifiedSubject
                    )
                    || (
                        (value.ActorIssuer == null || value.ActorIssuer == "")
                        && value.ProviderIssuer == null
                        && value.ActorSubject == actorSubject
                    )
                )
                && value.State == IdentityRegistrationState.Completed
                && value.AccountId != null
            )
            .OrderByDescending(value => value.UpdatedAt)
            .FirstOrDefaultAsync(ct);
        return registration
            ?? throw new IdentityResourceNotFoundException("Completed account not found.");
    }

    private static async Task<IdentityRegistrationRecord> GetPortalRegistrationAsync(
        IdentityDbContext db,
        string actorIssuer,
        string actorSubject,
        CustomerWorkspaceMembership membership,
        CancellationToken ct
    )
    {
        var registration = await GetCompletedRegistrationAsync(db, actorIssuer, actorSubject, ct);
        if (!db.Database.IsRelational())
            return registration;
        var hasActiveMembership =
            registration.AccountId == membership.AccountId
            && await db.Memberships.AnyAsync(
                value =>
                    value.MembershipId == membership.MembershipId
                    && value.AccountId == membership.AccountId
                    && value.TenantId == membership.TenantId
                    && value.Status == "ACTIVE",
                ct
            );
        return hasActiveMembership
            ? registration
            : throw new IdentityResourceNotFoundException("Active account membership not found.");
    }

    private static Task<bool> HasVerifiedMobileAsync(
        IdentityDbContext db,
        string actorSubject,
        CancellationToken ct
    ) =>
        db.VerificationChallenges.AnyAsync(
            value =>
                value.ActorSubject == actorSubject
                && value.Purpose == IdentityVerificationPurpose.Mobile
                && value.VerifiedAt != null,
            ct
        );

    private static async Task<CustomerPortalPreferenceRecord> GetOrCreatePortalPreferenceAsync(
        IdentityDbContext db,
        string actorSubject,
        Guid tenantId,
        CancellationToken ct
    )
    {
        if (db.Database.IsNpgsql())
        {
            var preferenceId = Guid.NewGuid();
            await db.Database.ExecuteSqlInterpolatedAsync(
                $"""
                INSERT INTO identity.customer_portal_preferences (preference_id, actor_subject, tenant_id)
                VALUES ({preferenceId}, {actorSubject}, {tenantId})
                ON CONFLICT (actor_subject, tenant_id) DO NOTHING
                """,
                ct
            );
            return await db
                .CustomerPortalPreferences.FromSqlInterpolated(
                    $"""
                    SELECT * FROM identity.customer_portal_preferences
                    WHERE actor_subject = {actorSubject} AND tenant_id = {tenantId}
                    FOR UPDATE
                    """
                )
                .SingleAsync(ct);
        }
        var preference = await db.CustomerPortalPreferences.SingleOrDefaultAsync(
            value => value.ActorSubject == actorSubject && value.TenantId == tenantId,
            ct
        );
        if (preference is not null)
            return preference;
        preference = new CustomerPortalPreferenceRecord
        {
            ActorSubject = actorSubject,
            TenantId = tenantId,
        };
        db.CustomerPortalPreferences.Add(preference);
        return preference;
    }

    private static string SerializeChannels(IReadOnlyList<string> channels) =>
        System.Text.Json.JsonSerializer.Serialize(channels);

    private static IReadOnlyList<string> DeserializeChannels(string channels) =>
        System.Text.Json.JsonSerializer.Deserialize<string[]>(channels) ?? [];

    private static CustomerPortalSettingsState ToSettings(
        CustomerPortalPreferenceRecord? preference,
        string defaultLocale,
        DateTimeOffset defaultUpdatedAt
    ) =>
        new(
            preference?.Locale ?? defaultLocale,
            preference?.Theme ?? "SYSTEM",
            preference?.TimestampVisibility ?? "RELATIVE",
            DeserializeChannels(preference?.ApprovalRequestChannels ?? "[\"IN_APP\"]"),
            DeserializeChannels(preference?.MaturityReportChannels ?? "[\"IN_APP\"]"),
            DeserializeChannels(preference?.MonthlyNarrativeChannels ?? "[\"IN_APP\"]"),
            DeserializeChannels(preference?.SelfGovernanceAlertChannels ?? "[\"IN_APP\"]"),
            preference?.UpdatedAt ?? defaultUpdatedAt
        );

    private static WorkspaceLayoutPreferenceState ToWorkspaceLayout(
        CustomerPortalPreferenceRecord preference
    ) =>
        new(
            preference.WorkspaceLayoutVersion,
            preference.NavigationVisibility,
            preference.ProgressVisibility,
            preference.ConversationWidthPercent,
            preference.ReduceMotion,
            preference.UpdatedAt
        );

    // ── Account Links (WhatsApp-to-web) ──────────────────────────────────────

    public async Task<(IdentityAccountLinkRecord link, bool isNew)> StartAccountLinkAsync(
        string actorSubject,
        Guid tenantId,
        Guid idempotencyKey,
        string canonicalHash,
        Guid verifiedMobileProofId,
        DateTimeOffset authTime,
        CancellationToken ct,
        VerifiedCustomerActor? actor = null,
        CustomerWorkspaceMembership? membership = null
    )
    {
        EnforceAal3Fresh(authTime);

        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginAccountLinkContextAsync(
            db,
            actor,
            membership,
            tenantId,
            ct
        );

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actor?.Subject ?? actorSubject,
            idempotencyKey,
            "StartAccountLink",
            canonicalHash,
            ct,
            actor?.Issuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());
        if (replay is not null)
        {
            var replayLink = await db.AccountLinks.FindAsync([Guid.Parse(replay)], ct);
            if (
                replayLink is null
                || !AccountLinkMatchesActor(replayLink, actorSubject, actor)
                || replayLink.TenantId != tenantId
            )
                throw new IdentityResourceNotFoundException("Link not found or not accessible.");
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            return (replayLink, false);
        }

        var proof = await RequireAccountLinkProofAsync(
            db,
            verifiedMobileProofId,
            actorSubject,
            actor,
            membership,
            ct
        );
        var startEvidenceId = await RequireConstitutionalEvidenceAsync(
            tenantId,
            idempotencyKey,
            "IDENTITY_ACCOUNT_LINK_START",
            new { verifiedMobileProofId = proof.ChallengeId },
            ct
        );
        if (startEvidenceId == Guid.Empty)
            throw new IdentityConstitutionalUnavailableException(
                "Account-link evidence is unavailable."
            );
        EnforceAal3Fresh(authTime);
        await RequireAccountLinkProofAsync(
            db,
            proof.ChallengeId,
            actorSubject,
            actor,
            membership,
            ct
        );

        var link = new IdentityAccountLinkRecord
        {
            ActorSubject = actor?.Subject ?? actorSubject,
            TenantId = tenantId,
            MaskedMobile = proof.MaskedDestination,
            VerifiedMobileProofId = proof.ChallengeId,
            StartEvidenceId = startEvidenceId,
        };

        db.AccountLinks.Add(link);
        await db.SaveChangesAsync(ct);
        await RecordIdempotencyAsync(
            db,
            actor?.Subject ?? actorSubject,
            idempotencyKey,
            "StartAccountLink",
            canonicalHash,
            201,
            link.LinkId.ToString(),
            ct,
            actor?.Issuer
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);

        return (link, true);
    }

    public Task<(IdentityAccountLinkRecord link, bool isNew)> ApproveAccountLinkAsync(
        Guid linkId,
        string actorSubject,
        Guid tenantId,
        Guid idempotencyKey,
        string canonicalHash,
        DateTimeOffset authTime,
        CancellationToken ct,
        VerifiedCustomerActor? actor = null,
        CustomerWorkspaceMembership? membership = null
    ) =>
        TransitionAccountLinkAsync(
            linkId,
            actorSubject,
            tenantId,
            idempotencyKey,
            canonicalHash,
            authTime,
            true,
            ct,
            actor,
            membership
        );

    public Task<(IdentityAccountLinkRecord link, bool isNew)> CancelAccountLinkAsync(
        Guid linkId,
        string actorSubject,
        Guid tenantId,
        Guid idempotencyKey,
        string canonicalHash,
        DateTimeOffset authTime,
        CancellationToken ct,
        VerifiedCustomerActor? actor = null,
        CustomerWorkspaceMembership? membership = null
    ) =>
        TransitionAccountLinkAsync(
            linkId,
            actorSubject,
            tenantId,
            idempotencyKey,
            canonicalHash,
            authTime,
            false,
            ct,
            actor,
            membership
        );

    private async Task<(IdentityAccountLinkRecord link, bool isNew)> TransitionAccountLinkAsync(
        Guid linkId,
        string actorSubject,
        Guid tenantId,
        Guid idempotencyKey,
        string canonicalHash,
        DateTimeOffset authTime,
        bool approve,
        CancellationToken ct,
        VerifiedCustomerActor? actor,
        CustomerWorkspaceMembership? membership
    )
    {
        EnforceAal3Fresh(authTime);
        var operation = approve ? "ApproveAccountLink" : "CancelAccountLink";

        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginAccountLinkContextAsync(
            db,
            actor,
            membership,
            tenantId,
            ct
        );

        var link = await FindAccountLinkForUpdateAsync(db, linkId, ct);
        if (
            link is null
            || !AccountLinkMatchesActor(link, actorSubject, actor)
            || link.TenantId != tenantId
        )
            throw new IdentityResourceNotFoundException("Link not found or not accessible.");

        var (replay, conflict) = await CheckIdempotencyAsync(
            db,
            actor?.Subject ?? actorSubject,
            idempotencyKey,
            operation,
            canonicalHash,
            ct,
            actor?.Issuer
        );
        if (conflict)
            throw new IdentityIdempotencyConflict(idempotencyKey.ToString());
        if (replay is not null)
        {
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            return (link, false);
        }

        if (
            link.State == IdentityAccountLinkState.Expired
            || (
                link.State
                is IdentityAccountLinkState.PendingPortalApproval
                    or IdentityAccountLinkState.PendingWhatsAppConfirmation
            )
                && link.ExpiresAt <= DateTimeOffset.UtcNow
        )
        {
            link.State = IdentityAccountLinkState.Expired;
            await db.SaveChangesAsync(ct);
            if (transaction is not null)
                await transaction.CommitAsync(ct);
            throw new IdentityChallengeExpiredException("Link challenge has expired.");
        }

        if (
            approve
                ? link.State != IdentityAccountLinkState.PendingPortalApproval
                : link.State
                    is not (
                        IdentityAccountLinkState.PendingPortalApproval
                        or IdentityAccountLinkState.PendingWhatsAppConfirmation
                    )
        )
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        if (approve)
            await RequireAccountLinkProofAsync(
                db,
                link.VerifiedMobileProofId,
                actorSubject,
                actor,
                membership,
                ct
            );
        var approvalEvidenceId = await RequireConstitutionalEvidenceAsync(
            tenantId,
            idempotencyKey,
            approve ? "IDENTITY_ACCOUNT_LINK_APPROVE" : "IDENTITY_ACCOUNT_LINK_CANCEL",
            new { linkId },
            ct
        );
        if (approvalEvidenceId == Guid.Empty)
            throw new IdentityConstitutionalUnavailableException(
                "Account-link evidence is unavailable."
            );
        EnforceAal3Fresh(authTime);
        if (approve)
            await RequireAccountLinkProofAsync(
                db,
                link.VerifiedMobileProofId,
                actorSubject,
                actor,
                membership,
                ct
            );
        else if (membership is not null)
            await RequireAccountLinkMembershipAsync(db, membership, ct);
        if (link.ExpiresAt <= DateTimeOffset.UtcNow)
            throw new IdentityChallengeExpiredException("Link challenge has expired.");

        link.State = approve
            ? IdentityAccountLinkState.PendingWhatsAppConfirmation
            : IdentityAccountLinkState.Cancelled;
        if (approve)
            link.ApprovalEvidenceId = approvalEvidenceId;
        else
            link.CancellationEvidenceId = approvalEvidenceId;
        link.UpdatedAt = DateTimeOffset.UtcNow;
        await db.SaveChangesAsync(ct);
        await RecordIdempotencyAsync(
            db,
            actor?.Subject ?? actorSubject,
            idempotencyKey,
            operation,
            canonicalHash,
            200,
            link.LinkId.ToString(),
            ct,
            actor?.Issuer
        );
        if (transaction is not null)
            await transaction.CommitAsync(ct);

        return (link, false);
    }

    public async Task<IdentityAccountLinkRecord> GetAccountLinkAsync(
        Guid linkId,
        string actorSubject,
        Guid tenantId,
        CancellationToken ct,
        VerifiedCustomerActor? actor = null,
        CustomerWorkspaceMembership? membership = null
    )
    {
        await using var db = await _dbFactory.CreateDbContextAsync(ct);
        await using var transaction = await BeginAccountLinkContextAsync(
            db,
            actor,
            membership,
            tenantId,
            ct
        );

        var link = await FindAccountLinkForUpdateAsync(db, linkId, ct);
        if (
            link is null
            || !AccountLinkMatchesActor(link, actorSubject, actor)
            || link.TenantId != tenantId
        )
            throw new IdentityResourceNotFoundException("Link not found or not accessible.");

        if (
            link.State
                is IdentityAccountLinkState.PendingPortalApproval
                    or IdentityAccountLinkState.PendingWhatsAppConfirmation
            && link.ExpiresAt <= DateTimeOffset.UtcNow
        )
        {
            link.State = IdentityAccountLinkState.Expired;
            link.UpdatedAt = DateTimeOffset.UtcNow;
            await db.SaveChangesAsync(ct);
        }
        if (transaction is not null)
            await transaction.CommitAsync(ct);
        return link;
    }

    private static bool AccountLinkMatchesActor(
        IdentityAccountLinkRecord link,
        string actorSubject,
        VerifiedCustomerActor? actor
    ) =>
        link.ActorSubject == (actor?.Subject ?? actorSubject)
        || (actor is not null && link.ActorSubject == $"{actor.Issuer}\u001f{actor.Subject}");

    private static async Task<IdentityAccountLinkRecord?> FindAccountLinkForUpdateAsync(
        IdentityDbContext db,
        Guid linkId,
        CancellationToken ct
    ) =>
        db.Database.IsRelational()
            ? (
                await db
                    .AccountLinks.FromSqlInterpolated(
                        $"SELECT * FROM identity.account_links WHERE link_id = {linkId} FOR UPDATE"
                    )
                    .ToListAsync(ct)
            ).SingleOrDefault()
            : await db.AccountLinks.FindAsync([linkId], ct);

    private static async Task<IDbContextTransaction?> BeginAccountLinkContextAsync(
        IdentityDbContext db,
        VerifiedCustomerActor? actor,
        CustomerWorkspaceMembership? membership,
        Guid tenantId,
        CancellationToken ct
    )
    {
        if (actor is null || membership is null)
        {
            if (db.Database.IsRelational())
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            return null;
        }
        if (membership.TenantId != tenantId || !membership.Roles.Contains("OWNER"))
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        var transaction = await BeginPortalContextAsync(
            db,
            actor.Issuer,
            actor.Subject,
            membership,
            ct
        );
        try
        {
            await RequireAccountLinkMembershipAsync(db, membership, ct);
            var registration = await GetPortalRegistrationAsync(
                db,
                actor.Issuer,
                actor.Subject,
                membership,
                ct
            );
            if (db.Database.IsRelational())
                await db
                    .Registrations.FromSqlInterpolated(
                        $"SELECT * FROM identity.registrations WHERE registration_id = {registration.RegistrationId} FOR UPDATE"
                    )
                    .ToListAsync(ct);
            return transaction;
        }
        catch
        {
            if (transaction is not null)
                await transaction.DisposeAsync();
            throw;
        }
    }

    private static async Task<IdentityVerificationChallengeRecord> RequireAccountLinkProofAsync(
        IdentityDbContext db,
        Guid proofId,
        string actorSubject,
        VerifiedCustomerActor? actor,
        CustomerWorkspaceMembership? membership,
        CancellationToken ct
    )
    {
        if (membership is not null)
            await RequireAccountLinkMembershipAsync(db, membership, ct);
        var registration =
            actor is not null && membership is not null
                ? await GetPortalRegistrationAsync(db, actor.Issuer, actor.Subject, membership, ct)
                : await GetCompletedRegistrationAsync(db, string.Empty, actorSubject, ct);
        var proof =
            proofId != Guid.Empty
                ? await db
                    .VerificationChallenges.AsNoTracking()
                    .SingleOrDefaultAsync(value => value.ChallengeId == proofId, ct)
                : await db
                    .VerificationChallenges.AsNoTracking()
                    .Where(value =>
                        value.RegistrationId == registration.RegistrationId
                        && value.ActorSubject == registration.ActorSubject
                        && value.Purpose == IdentityVerificationPurpose.Mobile
                        && value.State == IdentityVerificationState.Consumed
                        && value.VerifiedAt != null
                        && value.DeliveryState == "SUBMITTED"
                        && value.DestinationHmacDomain == registration.MobileHmacDomain
                        && value.DestinationHmacVersion == registration.MobileHmacVersion
                        && value.DestinationHmacKey == registration.MobileHmacKey
                    )
                    .OrderByDescending(value => value.VerifiedAt)
                    .FirstOrDefaultAsync(ct);
        if (
            proof is null
            || proof.ActorSubject != (actor?.Subject ?? actorSubject)
            || proof.Purpose != IdentityVerificationPurpose.Mobile
            || proof.State != IdentityVerificationState.Consumed
            || proof.VerifiedAt is null
            || proof.VerifiedAt > DateTimeOffset.UtcNow
            || proof.DeliveryState != "SUBMITTED"
            || proof.RegistrationId is null
            || proof.DestinationHmacDomain != "mobile"
            || string.IsNullOrEmpty(proof.DestinationHmacKey)
            || string.IsNullOrEmpty(proof.DestinationHmacVersion)
        )
            throw new IdentityResourceNotFoundException("Verified mobile proof not accessible.");
        if (
            registration.RegistrationId != proof.RegistrationId
            || !registration.MobileVerified
            || registration.MobileHmacDomain != proof.DestinationHmacDomain
            || registration.MobileHmacVersion != proof.DestinationHmacVersion
            || registration.MobileHmacKey != proof.DestinationHmacKey
        )
            throw new IdentityResourceNotFoundException("Verified mobile proof not accessible.");
        return proof;
    }

    private static async Task RequireAccountLinkMembershipAsync(
        IdentityDbContext db,
        CustomerWorkspaceMembership membership,
        CancellationToken ct
    )
    {
        if (!db.Database.IsRelational())
            return;
        var current = await db
            .Database.SqlQuery<bool>(
                $"""
                SELECT EXISTS (
                    SELECT 1 FROM identity.resolve_customer_membership() AS membership
                    WHERE membership.account_id = {membership.AccountId}
                      AND membership.tenant_id = {membership.TenantId}
                      AND membership.membership_id = {membership.MembershipId}
                      AND 'OWNER' = ANY(membership.roles)
                ) AS "Value"
                """
            )
            .SingleAsync(ct);
        if (!current)
            throw new IdentityResourceNotFoundException("Active account membership not found.");
    }

    // ── Helpers ──────────────────────────────────────────────────────────────

    private Task<Guid> RequireConstitutionalEvidenceAsync(
        Guid tenantId,
        Guid actionInstanceId,
        string actionType,
        object actionParameters,
        CancellationToken ct
    ) =>
        (
            _constitutionalGateway
            ?? throw new InvalidOperationException(
                "Identity constitutional evidence is unavailable."
            )
        ).AuthorizeAndRecordAsync(tenantId, actionInstanceId, actionType, actionParameters, ct);

    private static void EnforceAal3Fresh(DateTimeOffset authTime)
    {
        if ((DateTimeOffset.UtcNow - authTime).TotalMinutes > Aal3FreshWindowMinutes)
            throw new IdentityStepUpRequiredException(
                "A freshly authenticated session is required for this action.",
                Guid.NewGuid()
            );
    }

    private static IdentityRegistrationState ComputeRegistrationState(
        IdentityRegistrationRecord reg
    )
    {
        if (reg.State == IdentityRegistrationState.Completed)
            return reg.State;
        if (!reg.EmailVerified)
            return IdentityRegistrationState.EmailVerificationRequired;

        var hasMinProfile =
            !string.IsNullOrWhiteSpace(reg.DisplayName)
            && !string.IsNullOrWhiteSpace(reg.BusinessName)
            && !string.IsNullOrWhiteSpace(reg.BusinessDomain);
        if (!hasMinProfile)
            return IdentityRegistrationState.ProfileCompletionRequired;

        if (!reg.MobileVerified)
            return IdentityRegistrationState.MobileVerificationRequired;

        return IdentityRegistrationState.ReadyToComplete;
    }

    public static string MaskEmail(string email)
    {
        var at = email.IndexOf('@');
        if (at <= 1)
            return "***@***";
        return $"{email[0]}***{email[at..]}";
    }

    public static string MaskMobile(string mobile)
    {
        if (mobile.Length < 5)
            return "***";
        return mobile[..^4].Replace(mobile[1..^4], "***") + mobile[^4..];
    }

    public IReadOnlyDictionary<string, string> ComputeMatchCandidates(string domain, string value)
    {
        if (domain is not ("email" or "mobile"))
            throw new ArgumentOutOfRangeException(
                nameof(domain),
                "Identity match domain must be email or mobile."
            );
        return _hmacKeys.Keys.ToDictionary(
            version => version,
            version => ComputeHmac(domain, value, version),
            StringComparer.Ordinal
        );
    }

    private byte[] ComputeHmacBytes(string domain, string value, string version)
    {
        if (!_hmacKeys.TryGetValue(version, out var masterKey))
            throw new InvalidOperationException("Identity HMAC version is unavailable.");
        using var keyDerivation = new HMACSHA256(masterKey);
        var domainKey = keyDerivation.ComputeHash(
            Encoding.UTF8.GetBytes($"waooaw:identity:{domain}:{version}")
        );
        using var hmac = new HMACSHA256(domainKey);
        return hmac.ComputeHash(Encoding.UTF8.GetBytes(value.ToLowerInvariant().Trim()))[..16];
    }

    private string ComputeHmac(string domain, string value, string version) =>
        Convert.ToHexString(ComputeHmacBytes(domain, value, version)).ToLowerInvariant();

    private bool VerifyCode(string submittedCode, string storedHex, string version)
    {
        byte[] submitted;
        try
        {
            submitted = ComputeHmacBytes("otp", submittedCode, version);
        }
        catch (InvalidOperationException)
        {
            return false;
        }
        byte[] stored;
        try
        {
            stored = Convert.FromHexString(storedHex);
        }
        catch (FormatException)
        {
            return false;
        }
        return stored.Length == submitted.Length
            && CryptographicOperations.FixedTimeEquals(submitted, stored);
    }

    private static async Task<(string? replayRef, bool conflict)> CheckIdempotencyAsync(
        IdentityDbContext db,
        string actorSubject,
        Guid idempotencyKey,
        string operationFamily,
        string canonicalHash,
        CancellationToken ct,
        string? actorIssuer = null
    )
    {
        var key = idempotencyKey.ToString();
        var existing = await db.IdempotencyLedger.FirstOrDefaultAsync(
            e =>
                e.ActorSubject == actorSubject
                && (actorIssuer == null || e.ActorIssuer == actorIssuer)
                && e.IdempotencyKey == key
                && e.OperationFamily == operationFamily,
            ct
        );

        if (existing is null)
            return (null, false);
        if (existing.CanonicalHash != canonicalHash)
            return (null, true); // conflict
        return (existing.ResponseBody, false); // replay
    }

    private static async Task RecordIdempotencyAsync(
        IdentityDbContext db,
        string actorSubject,
        Guid idempotencyKey,
        string operationFamily,
        string canonicalHash,
        int statusCode,
        string? responseRef,
        CancellationToken ct,
        string? actorIssuer = null
    )
    {
        db.IdempotencyLedger.Add(
            new IdentityIdempotencyEntry
            {
                ActorIssuer = actorIssuer,
                ActorSubject = actorSubject,
                IdempotencyKey = idempotencyKey.ToString(),
                OperationFamily = operationFamily,
                CanonicalHash = canonicalHash,
                StatusCode = statusCode,
                ResponseBody = responseRef,
            }
        );
        await db.SaveChangesAsync(ct);
    }
}
