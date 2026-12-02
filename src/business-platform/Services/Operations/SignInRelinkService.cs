// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R001
// Constitutional basis: C-005, C-023, C-026, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Operations;

public enum SignInRelinkOutcome
{
    Relinked,
    AlreadyCurrent,
    NotEligible,
    NoNewSignIn,
    Ambiguous,
    NewSignInAlreadyBound,
    Restored,
    Unavailable,
}

public interface ISignInRelink
{
    Task<SignInRelinkOutcome> RelinkAsync(Guid registrationId, CancellationToken cancellationToken);
}

/// <summary>
/// The Founder's repair for a registered customer who is shown as a visitor because their Keycloak user was deleted and
/// created again, so the sign-in subject the platform bound is no longer the one Keycloak issues. The customer's Google
/// subject did not change: the platform asks Keycloak which user holds that federated link now, and when exactly one
/// enabled, email-verified user does, retires the old binding and binds the same login method and account to it
/// (identity.operator_relink_sign_in). When Keycloak holds the customer's ORIGINAL id again, the original binding is
/// turned back on instead (WC-192), which keeps the profile and settings the customer registered with. Nothing is changed
/// when the answer is not unambiguous.
/// </summary>
public sealed class SignInRelinkService(
    IDbContextFactory<IdentityDbContext> factory,
    IBrokerUserLookup keycloak,
    ILogger<SignInRelinkService> logger
) : ISignInRelink
{
    public async Task<SignInRelinkOutcome> RelinkAsync(
        Guid registrationId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await factory.CreateDbContextAsync(cancellationToken);
        var actor = (
            await db
                .Database.SqlQuery<ActorRow>(
                    $"""
                    SELECT actor_issuer AS "ActorIssuer", actor_subject AS "ActorSubject", state AS "State"
                    FROM identity.operator_relink_subject({registrationId})
                    """
                )
                .ToListAsync(cancellationToken)
        ).SingleOrDefault();
        if (actor is null || actor.State != "Completed" || actor.ActorIssuer is null)
            return SignInRelinkOutcome.NotEligible;

        var login = await ReadLoginMethodAsync(db, actor, cancellationToken);
        if (login is null)
            return SignInRelinkOutcome.NotEligible;

        BrokerUserLookup lookup;
        try
        {
            lookup = await keycloak.FindUsersByProviderSubjectAsync(
                login.BrokerAlias,
                login.ProviderSubject,
                cancellationToken
            );
        }
        catch (CustomerWorkspaceException)
        {
            return SignInRelinkOutcome.Unavailable;
        }
        if (lookup.ActorIssuer != actor.ActorIssuer)
            return SignInRelinkOutcome.NotEligible;
        var users = lookup
            .Users.Where(user => user.Enabled && user.EmailVerified && !user.ServiceAccount)
            .ToArray();
        if (users.Length == 0)
            return SignInRelinkOutcome.NoNewSignIn;
        if (users.Length > 1)
            return SignInRelinkOutcome.Ambiguous;
        var newSubject = users[0].UserId;
        if (string.IsNullOrWhiteSpace(newSubject))
            return SignInRelinkOutcome.Ambiguous;
        // Keycloak holds the customer's original id again (WC-192): an ACTIVE binding needs nothing; a RETIRED one is
        // turned back on. A different id can only be re-linked from an ACTIVE binding.
        if (newSubject == actor.ActorSubject && login.Status == "ACTIVE")
            return SignInRelinkOutcome.AlreadyCurrent;
        if (newSubject != actor.ActorSubject && login.Status != "ACTIVE")
            return SignInRelinkOutcome.NotEligible;

        var correlation = Guid.NewGuid();
        var outcome = await db
            .Database.SqlQuery<string>(
                $"""
                SELECT identity.operator_relink_sign_in({actor.ActorIssuer}, {actor.ActorSubject}, {newSubject},
                    {lookup.TrustConfigDigest}, {correlation}) AS "Value"
                """
            )
            .SingleAsync(cancellationToken);
        // The registration id and the correlation id only: no subject, email or number is written to the log.
        logger.LogInformation(
            "Sign-in re-link outcome={Outcome} registration={RegistrationId} correlation={CorrelationId}",
            outcome,
            registrationId,
            correlation
        );
        return outcome switch
        {
            "RELINKED" => SignInRelinkOutcome.Relinked,
            "RESTORED" => SignInRelinkOutcome.Restored,
            "ALREADY_CURRENT" => SignInRelinkOutcome.AlreadyCurrent,
            "NEW_SIGN_IN_ALREADY_BOUND" => SignInRelinkOutcome.NewSignInAlreadyBound,
            _ => SignInRelinkOutcome.NotEligible,
        };
    }

    // The application role sees a login method only through the binding of the actor named by the transaction settings.
    private static async Task<LoginRow?> ReadLoginMethodAsync(
        IdentityDbContext db,
        ActorRow actor,
        CancellationToken cancellationToken
    )
    {
        await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
        await db.Database.ExecuteSqlInterpolatedAsync(
            $"""
            SELECT pg_catalog.set_config('app.identity_issuer', {actor.ActorIssuer}, true),
                   pg_catalog.set_config('app.identity_subject', {actor.ActorSubject}, true)
            """,
            cancellationToken
        );
        var rows = await db
            .Database.SqlQuery<LoginRow>(
                $"""
                SELECT method.broker_alias AS "BrokerAlias", method.provider_subject AS "ProviderSubject",
                       binding.status AS "Status"
                FROM identity.actor_bindings AS binding
                JOIN identity.login_methods AS method
                    ON method.login_method_id = binding.login_method_id AND method.account_id = binding.account_id
                WHERE binding.actor_issuer = {actor.ActorIssuer} COLLATE "C"
                  AND binding.actor_subject = {actor.ActorSubject} COLLATE "C"
                """
            )
            .ToListAsync(cancellationToken);
        await transaction.RollbackAsync(cancellationToken);
        return rows.SingleOrDefault();
    }

    private sealed class ActorRow
    {
        public string? ActorIssuer { get; set; }
        public string ActorSubject { get; set; } = string.Empty;
        public string State { get; set; } = string.Empty;
    }

    private sealed class LoginRow
    {
        public string BrokerAlias { get; set; } = string.Empty;
        public string ProviderSubject { get; set; } = string.Empty;
        public string Status { get; set; } = string.Empty;
    }
}
