// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4.3, §5.4 and §8 (signed workload calls, Professional Runtime the only caller)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R034
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.WorkloadIdentity;

namespace Waooaw.BusinessPlatform.Services.Context;

public sealed class MemoryAuthorityDeniedException : Exception;

/// <summary>
/// Authenticates the Professional Runtime workload for the memory reads (ADR-046: mTLS, route grant, signed envelope bound to the request
/// digest). The signed envelope names the tenant and relationship the runtime is acting for; that pair is the scope of the call.
/// </summary>
public sealed class MemoryWorkloadAuthority(InferenceWorkloadValidator validator)
{
    public const string ActorSource = "PR_RUNTIME";
    public const string ContextRoute = "/internal/v1/context/read";
    public const string LedgerContextRoute = "/internal/v1/ledger/context";
    public const string LedgerScoreRoute = "/internal/v1/ledger/score";
    public const string BenchmarkRoute = "/internal/v1/benchmarks/read";
    public const string KnowledgeRoute = "/internal/v1/knowledge/industry";
    public const string FiguresShownRoute = "/internal/v1/ledger/figures-shown";

    public static string PurposeOf(string route) =>
        route switch
        {
            ContextRoute => "CONTEXT_READ",
            KnowledgeRoute => "KNOWLEDGE_WRITE",
            FiguresShownRoute => "LEDGER_WRITE",
            _ => "LEDGER_READ",
        };

    public static string OperationOf(string route) =>
        route switch
        {
            ContextRoute => "readContext",
            LedgerContextRoute => "readLedgerContext",
            LedgerScoreRoute => "readLedgerScore",
            KnowledgeRoute => "writeIndustryKnowledge",
            FiguresShownRoute => "recordFiguresShown",
            _ => "readBenchmarks",
        };

    public async Task<ContextScope> RequireAsync(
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
                throw new MemoryAuthorityDeniedException();
            return new ContextScope(tenant, relationship);
        }
        catch (Exception error) when (error is InferenceWorkloadRejectedException or JsonException)
        {
            throw new MemoryAuthorityDeniedException();
        }
    }
}
