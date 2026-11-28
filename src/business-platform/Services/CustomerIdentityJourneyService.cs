// Implements: architecture/reference/product/wc085-identity-architecture-decision.md Current Implementable Contract
// constitutional_basis: C-023, C-026, C-059

using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;

namespace Waooaw.BusinessPlatform.Services;

public sealed class CustomerIdentityJourneyService(
    IdentityService identity,
    IDbContextFactory<IdentityDbContext> factory,
    VerifiedIdentityProofAdapter proofAdapter,
    IdentityProviderProjectionService providers,
    SyntheticTenantInheritance? syntheticTenants = null,
    ILogger<CustomerIdentityJourneyService>? logger = null
)
{
    public bool IsAvailable => proofAdapter.IsConfigured;

    public VerifiedCustomerActor ValidateActor(ClaimsPrincipal principal)
    {
        if (!proofAdapter.IsConfigured)
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        var actor = proofAdapter.ValidateActor(principal);
        if (!providers.IsAvailable(ProviderId(proofAdapter.AuthenticationPath(principal))))
            throw new CustomerWorkspaceException(CustomerWorkspaceError.DependencyUnavailable);
        return actor;
    }

    public async Task<(IdentityRegistrationRecord reg, bool isNew)> StartAsync(
        ClaimsPrincipal principal,
        Guid key,
        string language,
        CancellationToken ct
    )
    {
        ValidateActor(principal);
        var authenticationPath = proofAdapter.AuthenticationPath(principal);
        var verifiedEmail = proofAdapter.VerifiedEmail(principal);
        await RefuseLinkedProviderIdentityAsync(principal, verifiedEmail is not null, ct);
        return await identity.StartRegistrationAsync(
            proofAdapter.ValidateActor(principal, requireFresh: true),
            authenticationPath,
            key,
            CanonicalHash("StartRegistration", null, new { languagePreference = language }),
            language,
            verifiedEmail is not null,
            verifiedEmail is null ? null : IdentityService.MaskEmail(verifiedEmail),
            ct
        );
    }

    // Answers DUPLICATE_RESOLUTION_REQUIRED before the person fills in the form when the provider identity is
    // already linked. Any other trouble reading the proof is left for completion, which still decides.
    private async Task RefuseLinkedProviderIdentityAsync(
        ClaimsPrincipal principal,
        bool hasVerifiedEmail,
        CancellationToken ct
    )
    {
        if (!hasVerifiedEmail)
            return;
        try
        {
            var proof = await proofAdapter.ReadAsync(principal, ct);
            await Provisioning(proofAdapter.TrustFor(principal))
                .RefuseLinkedProviderIdentityAsync(proof, ct);
        }
        catch (CustomerWorkspaceException exception)
            when (exception.Error == CustomerWorkspaceError.RecoveryRequired)
        {
            throw;
        }
        catch (Exception exception) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning(
                "Registration start skipped the linked sign-in check reason={Reason}",
                exception.GetType().Name
            );
        }
    }

    public Task<IdentityRegistrationRecord> GetAsync(
        ClaimsPrincipal principal,
        Guid registrationId,
        CancellationToken ct
    ) => identity.GetRegistrationAsync(registrationId, ValidateActor(principal), ct);

    public Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartEmailVerificationAsync(
        ClaimsPrincipal principal,
        Guid registrationId,
        Guid key,
        string canonicalHash,
        string email,
        CancellationToken ct
    ) =>
        identity.StartEmailVerificationAsync(
            registrationId,
            ValidateActor(principal),
            key,
            canonicalHash,
            email,
            ct
        );

    public Task<(
        IdentityVerificationChallengeRecord challenge,
        bool isNew
    )> StartMobileVerificationAsync(
        ClaimsPrincipal principal,
        Guid registrationId,
        Guid key,
        string mobile,
        CancellationToken ct
    ) =>
        identity.StartMobileVerificationAsync(
            registrationId,
            ValidateActor(principal),
            key,
            CanonicalHash("StartMobileVerification", registrationId, new { mobile }),
            mobile,
            ct
        );

    public Task<(IdentityRegistrationRecord reg, bool isNew)> UpdateAsync(
        ClaimsPrincipal principal,
        Guid registrationId,
        Guid key,
        string displayName,
        string businessName,
        string businessDomain,
        string languagePreference,
        CancellationToken ct
    ) =>
        identity.UpdateProfileAsync(
            registrationId,
            ValidateActor(principal),
            proofAdapter.AuthenticationPath(principal),
            key,
            CanonicalHash(
                "UpdateProfile",
                registrationId,
                new
                {
                    displayName,
                    businessName,
                    businessDomain,
                    languagePreference,
                }
            ),
            displayName,
            businessName,
            businessDomain,
            languagePreference,
            ct
        );

    public async Task<CustomerWorkspaceCompletion> CompleteAsync(
        ClaimsPrincipal principal,
        Guid registrationId,
        Guid key,
        CancellationToken ct
    )
    {
        await GetAsync(principal, registrationId, ct);
        var proof = await proofAdapter.ReadAsync(principal, ct);
        return await Provisioning(proofAdapter.TrustFor(principal))
            .CompleteAsync(
                proof,
                registrationId,
                key,
                CanonicalHash("CompleteRegistration", registrationId, new { }),
                ct
            );
    }

    public Task<CustomerWorkspaceMembership> ResolveAsync(
        ClaimsPrincipal principal,
        Guid? selectedMembershipId,
        CancellationToken ct
    )
    {
        if (!proofAdapter.HasVerifiedEmail(principal))
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        return Provisioning(proofAdapter.TrustFor(principal))
            .ResolveAsync(ValidateActor(principal), selectedMembershipId, ct);
    }

    public Task<CustomerWorkspaceMembership> ResolveAsync(
        ClaimsPrincipal principal,
        CancellationToken ct
    ) => ResolveAsync(principal, null, ct);

    public Task<IReadOnlyList<CustomerWorkspaceMembershipProjection>> ListMembershipsAsync(
        ClaimsPrincipal principal,
        CancellationToken ct
    )
    {
        if (!proofAdapter.HasVerifiedEmail(principal))
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        return Provisioning(proofAdapter.TrustFor(principal))
            .ListAsync(ValidateActor(principal), ct);
    }

    public Task<CustomerWorkspaceMembership> ValidateMembershipSelectionAsync(
        ClaimsPrincipal principal,
        Guid membershipId,
        CancellationToken ct
    )
    {
        if (!proofAdapter.HasVerifiedEmail(principal))
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
        return Provisioning(proofAdapter.TrustFor(principal))
            .ValidateSelectionAsync(ValidateActor(principal), membershipId, ct);
    }

    private CustomerWorkspaceProvisioningService Provisioning(CustomerWorkspaceTrust trust) =>
        new(factory, trust, null, syntheticTenants);

    private static string ProviderId(IdentityAuthenticationPath authenticationPath) =>
        authenticationPath switch
        {
            IdentityAuthenticationPath.Google => "GOOGLE",
            IdentityAuthenticationPath.Meta => "FACEBOOK",
            IdentityAuthenticationPath.Apple => "APPLE",
            _ => throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED"),
        };

    public static string CanonicalHash(string operation, Guid? registrationId, object input) =>
        Convert
            .ToHexString(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(
                        JsonSerializer.Serialize(
                            new
                            {
                                operation,
                                registrationId = registrationId?.ToString("D"),
                                input,
                            }
                        )
                    )
                )
            )
            .ToLowerInvariant();
}
