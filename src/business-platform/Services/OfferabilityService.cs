// Implements: WC-065 WC065-03, FA-047
// constitutional_basis: C-002, C-023, C-059, C-089, C-091

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public enum OfferabilityDisposition
{
    Allow,
    Revise,
    Escalate,
    Block,
}

public sealed record OfferabilityInput(
    string OfferingId,
    string PolicyVersion,
    decimal PriceAmount,
    decimal DirectCostAmount,
    bool OwnerEvidenceCurrent,
    bool OwnerEvidenceConflicting,
    bool CustomerProtectionSatisfied,
    bool ConstitutionalFloorSatisfied,
    bool RequestsCalculatedRisk,
    IReadOnlyDictionary<string, string> OwnerVersions
);

public sealed record OfferabilityDecision(
    OfferabilityDisposition Disposition,
    decimal DirectContributionAmount,
    string PolicyVersion,
    IReadOnlyDictionary<string, string> OwnerVersions,
    IReadOnlyList<string> Reasons
)
{
    public bool IsEligible => Disposition == OfferabilityDisposition.Allow;
}

public sealed class OfferabilityService
{
    public OfferabilityDecision Evaluate(OfferabilityInput input)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(input.OfferingId);
        ArgumentException.ThrowIfNullOrWhiteSpace(input.PolicyVersion);

        var directContribution = input.PriceAmount - input.DirectCostAmount;
        var reasons = new List<string>();

        if (!input.ConstitutionalFloorSatisfied)
            reasons.Add("CONSTITUTIONAL_FLOOR_FAILED");
        if (!input.CustomerProtectionSatisfied)
            reasons.Add("CUSTOMER_PROTECTION_FAILED");
        if (!input.OwnerEvidenceCurrent)
            reasons.Add("OWNER_EVIDENCE_UNAVAILABLE_OR_STALE");
        if (input.OwnerEvidenceConflicting)
            reasons.Add("OWNER_EVIDENCE_CONFLICTING");
        if (
            input.OwnerVersions.Count == 0
            || input.OwnerVersions.Any(value => string.IsNullOrWhiteSpace(value.Value))
        )
            reasons.Add("OWNER_VERSION_MISSING");
        if (directContribution < 0)
            reasons.Add("NEGATIVE_DIRECT_CONTRIBUTION");
        if (input.RequestsCalculatedRisk)
            reasons.Add("CALCULATED_RISK_DISABLED");

        var disposition =
            reasons.Count == 0 ? OfferabilityDisposition.Allow
            : reasons.Contains("CONSTITUTIONAL_FLOOR_FAILED")
            || reasons.Contains("CUSTOMER_PROTECTION_FAILED")
                ? OfferabilityDisposition.Block
            : reasons.Contains("CALCULATED_RISK_DISABLED")
            || reasons.Contains("OWNER_EVIDENCE_CONFLICTING")
                ? OfferabilityDisposition.Escalate
            : OfferabilityDisposition.Revise;

        return new OfferabilityDecision(
            disposition,
            directContribution,
            input.PolicyVersion,
            new Dictionary<string, string>(input.OwnerVersions, StringComparer.Ordinal),
            reasons
        );
    }
}

public interface IOfferabilityGuard
{
    Task RequireEligibleAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );
}

public sealed class UnconfiguredOfferabilityGuard : IOfferabilityGuard
{
    public Task RequireEligibleAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    ) => throw new ActivationEligibilityException("Current offerability decision is unavailable.");
}

public sealed class PersistentOfferabilityGuard(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory
) : IOfferabilityGuard
{
    public async Task RequireEligibleAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var relationshipVersion =
            await db
                .EmploymentRelationships.AsNoTracking()
                .Where(value =>
                    value.TenantId == tenantId && value.RelationshipId == relationshipId
                )
                .Select(value => (int?)value.StateVersion)
                .SingleOrDefaultAsync(cancellationToken)
            ?? throw new ActivationEligibilityException("Relationship not found.");
        var decision = await db
            .OfferabilityDecisions.AsNoTracking()
            .Where(value => value.TenantId == tenantId && value.RelationshipId == relationshipId)
            .OrderByDescending(value => value.ProducedAt)
            .FirstOrDefaultAsync(cancellationToken);
        if (
            decision is null
            || decision.Disposition != "ALLOW"
            || decision.ExpiresAt <= DateTimeOffset.UtcNow
            || decision.RelationshipStateVersion != relationshipVersion
        )
            throw new ActivationEligibilityException(
                "Current eligible offerability decision is required."
            );

        var professionalType = await db
            .EmploymentRelationships.AsNoTracking()
            .Where(value => value.TenantId == tenantId && value.RelationshipId == relationshipId)
            .Select(value => value.ProfessionalType)
            .SingleAsync(cancellationToken);
        var admitted = await db
            .AgentAdmissions.AsNoTracking()
            .Where(value =>
                value.TenantId == tenantId
                && value.ProfessionalTypeId == professionalType
                && value.State == AgentAdmissionState.Active
            )
            .ToListAsync(cancellationToken);
        if (admitted.Count != 1)
            throw new ActivationEligibilityException(
                "Exactly one active admitted professional version is required."
            );

        var admission = admitted[0];
        var revision =
            await db
                .AgentAdmissionRevisions.AsNoTracking()
                .SingleOrDefaultAsync(
                    value =>
                        value.TenantId == tenantId
                        && value.AdmissionId == admission.AdmissionId
                        && value.Revision == admission.CurrentRevision,
                    cancellationToken
                )
            ?? throw new ActivationEligibilityException(
                "Current admission revision is unavailable."
            );
        using var document = JsonDocument.Parse(revision.AdmissionContentJson);
        var exemptSkills = document
            .RootElement.GetProperty("skillManifest")
            .EnumerateArray()
            .Where(value => value.TryGetProperty("nonGoalExemption", out _))
            .Select(value => value.GetProperty("skillId").GetString())
            .Where(value => value is not null)
            .ToHashSet(StringComparer.Ordinal);
        var configurations = await db
            .RelationshipSkillConfigurations.AsNoTracking()
            .Where(value => value.TenantId == tenantId && value.RelationshipId == relationshipId)
            .ToListAsync(cancellationToken);
        if (
            configurations.Count == 0
            || configurations.Any(value =>
                value.GoalId is null && !exemptSkills.Contains(value.SkillId)
            )
        )
            throw new ActivationEligibilityException(
                "Every activated skill requires a goal or admitted non-goal exemption."
            );
    }
}

/// <summary>
/// Paid activation needs a current offerability decision. Waiting for a person to create one for every Hire would
/// leave each paying customer stuck, so when there is none the platform evaluates it itself from the exact accepted
/// contract (the same checks, owner validation and evidence as the Founder's workbench) and then applies the same gate.
/// A refusal stays a refusal: only an ALLOW decision at the current relationship version lets activation continue.
/// </summary>
public sealed class SelfEvaluatingOfferabilityGuard(
    PersistentOfferabilityGuard gate,
    OfferabilityOrchestrationService orchestration,
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory
) : IOfferabilityGuard
{
    public async Task RequireEligibleAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            await gate.RequireEligibleAsync(tenantId, relationshipId, cancellationToken);
            return;
        }
        catch (ActivationEligibilityException exception)
            when (exception.Message.StartsWith("Current eligible", StringComparison.Ordinal))
        {
            // fall through: evaluate once, then apply the same gate
        }

        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var relationship = await db
            .EmploymentRelationships.AsNoTracking()
            .SingleAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                cancellationToken
            );
        var acceptance = await db
            .ContractAcceptances.AsNoTracking()
            .SingleAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ContractId == relationship.AcceptedContractId,
                cancellationToken
            );
        var contract = await db
            .EmploymentContractVersions.AsNoTracking()
            .SingleAsync(
                value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == relationshipId
                    && value.ContractId == acceptance.ContractId
                    && value.Version == acceptance.ContractVersion
                    && value.ContractHash == acceptance.ContractHash,
                cancellationToken
            );
        using var terms = System.Text.Json.JsonDocument.Parse(contract.PriceTaxSummaryJson);
        var price = terms.RootElement;
        var offering = price.GetProperty("offeringId").GetString();
        var tier = price.GetProperty("bundleTier").GetString();
        var gross = price.GetProperty("grossAmountInrPaise").GetInt64();
        if (string.IsNullOrWhiteSpace(offering) || string.IsNullOrWhiteSpace(tier))
            throw new ActivationEligibilityException(
                "Current eligible offerability decision is required."
            );

        // A stored decision is replayed for its key, so every attempt needs its own: a refusal or an unreachable owner
        // must not block a later retry. The attempt number is the count of decisions already made for this relationship.
        var attempt = await db
            .OfferabilityDecisions.AsNoTracking()
            .CountAsync(
                value => value.TenantId == tenantId && value.RelationshipId == relationshipId,
                cancellationToken
            );
        var key = new Guid(
            System.Security.Cryptography.SHA256.HashData(
                System.Text.Encoding.UTF8.GetBytes(
                    $"AUTO-OFFERABILITY:{tenantId:D}:{relationshipId:D}:{relationship.StateVersion}:{contract.ContractHash}:{attempt}"
                )
            )[..16]
        );
        await orchestration.EvaluateAsync(
            new OfferabilityEvaluationRequest(
                tenantId,
                relationshipId,
                relationship.StateVersion,
                relationship.InitiatingParticipantId,
                key,
                key,
                offering,
                relationship.ProfessionalType,
                tier,
                gross,
                "SYSTEM"
            ),
            cancellationToken
        );
        await gate.RequireEligibleAsync(tenantId, relationshipId, cancellationToken);
    }
}
