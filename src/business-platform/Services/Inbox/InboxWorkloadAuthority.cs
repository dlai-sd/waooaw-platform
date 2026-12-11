// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5, §8 (signed workload calls, Professional Runtime the only caller)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-046

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Services.Inbox;

public sealed class InboxAuthorityDeniedException : Exception;

/// <summary>The one place the inbox routes learn which relationship a call is for. A body can never widen it.</summary>
public interface IInboxWorkloadAuthority
{
    Task<InboxScope> RequireAsync(
        HttpContext http,
        JsonElement body,
        string route,
        CancellationToken ct
    );
}

/// <summary>
/// Authenticates the Professional Runtime workload for the inbox routes (ADR-046: mTLS, route grant, signed envelope bound to the request
/// digest). The signed envelope names the tenant and relationship the runtime acts for; that pair is the scope of the call. The routes are
/// fixed paths and POST only, as the workload validator requires.
/// </summary>
public sealed class InboxWorkloadAuthority(InferenceWorkloadValidator validator)
    : IInboxWorkloadAuthority
{
    public const string ActorSource = "PR_RUNTIME";
    public const string ContactReadRoute = "/internal/v1/contacts/read";
    public const string MergeProposalRoute = "/internal/v1/contacts/merge-proposals";
    public const string HandoverRoute = "/internal/v1/threads/handover";
    public const string EraseRoute = "/internal/v1/contacts/erase";
    public const string ProposalRoute = "/internal/v1/inbox/proposals";

    public static string PurposeOf(string route) =>
        route switch
        {
            ContactReadRoute => "CONTACT_READ",
            MergeProposalRoute => "CONTACT_MERGE_PROPOSE",
            HandoverRoute => "THREAD_HANDOVER",
            EraseRoute => "CONTACT_ERASE",
            _ => "INBOX_PROPOSAL",
        };

    public static string OperationOf(string route) =>
        route switch
        {
            ContactReadRoute => "readContact",
            MergeProposalRoute => "proposeContactMerge",
            HandoverRoute => "handoverThread",
            EraseRoute => "eraseContact",
            _ => "applyInboxProposal",
        };

    public async Task<InboxScope> RequireAsync(
        HttpContext http,
        JsonElement body,
        string route,
        CancellationToken ct
    )
    {
        try
        {
            RuntimeEventStreamReader.ValidateUniqueProperties(body);
            var digest = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            );
            var envelope = await validator.RequirePlatformAsync(
                http,
                "professional-runtime",
                "business-platform",
                PurposeOf(route),
                route,
                OperationOf(route),
                digest,
                ct,
                ActorSource
            );
            if (
                !Guid.TryParse(envelope.TenantId, out var tenant)
                || !Guid.TryParse(envelope.RelationshipId, out var relationship)
                || tenant == Guid.Empty
                || relationship == Guid.Empty
            )
                throw new InboxAuthorityDeniedException();
            return new InboxScope(tenant, relationship);
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            throw new InboxAuthorityDeniedException();
        }
    }
}
