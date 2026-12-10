// Implements: architecture/reference/components/dma-group-d-inference-build-pack.md §3 and §5 (kind admission and idempotency identity)
// Implements: adr/ADR-065-skill-inference-kind-and-tiered-fallback.md decision 2; adr/ADR-070-conversation-service-kind.md decision 3
// Constitutional basis: C-023, C-059, C-062, C-063
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.PromptLayers;

public sealed record SkillCompletionRequestBlock(
    Guid InvocationId,
    int StepNumber,
    string ToolRequestId,
    string SkillId,
    string SkillVersion,
    string Operation
);

public sealed record ConversationServiceRequestBlock(string Purpose, Guid TurnId);

public sealed class InferenceKindRefusedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

/// <summary>
/// Admits the two WC-212 generation kinds before any reservation. Both are off by default; a kind that is off, malformed or
/// carrying the wrong block is refused with a stable code and nothing is reserved. The idempotency identity is derived from the
/// binding (never supplied by the caller), and uses the same name-based UUID the AI Runtime derives, so the two sides agree.
/// </summary>
public static partial class InferenceKindAdmission
{
    public const string SkillCompletion = "SKILL_COMPLETION";
    public const string ConversationService = "CONVERSATION_SERVICE";
    public const string ProfessionalResponse = "PROFESSIONAL_RESPONSE";

    [GeneratedRegex("^tr_[a-z0-9]{1,32}$")]
    private static partial Regex ToolRequestIdPattern();

    [GeneratedRegex("^[A-Z][A-Z0-9_]{2,63}$")]
    private static partial Regex SkillIdPattern();

    public static bool SkillCompletionEnabled(IConfiguration configuration) =>
        string.Equals(
            configuration["SkillEngine:SkillCompletionEnabled"],
            "true",
            StringComparison.OrdinalIgnoreCase
        );

    public static bool ConversationLayerEnabled(IConfiguration configuration) =>
        string.Equals(
            configuration["SkillEngine:ConversationLayerEnabled"],
            "true",
            StringComparison.OrdinalIgnoreCase
        );

    public static Guid AdmitSkillCompletion(
        IConfiguration configuration,
        SkillCompletionRequestBlock? block,
        Guid? conversationId
    )
    {
        if (!SkillCompletionEnabled(configuration))
            throw new InferenceKindRefusedException("inference_kind_disabled");
        if (
            block is null
            || block.StepNumber is < 1 or > 12
            || !ToolRequestIdPattern().IsMatch(block.ToolRequestId)
            || !SkillIdPattern().IsMatch(block.SkillId)
            || string.IsNullOrWhiteSpace(block.SkillVersion)
            || string.IsNullOrWhiteSpace(block.Operation)
        )
            throw new InferenceKindRefusedException("inference_binding_invalid");
        return NameBased(
            $"waooaw:skill-completion:{block.InvocationId:D}:{block.StepNumber}:{block.ToolRequestId}"
        );
    }

    public static Guid AdmitConversationService(
        IConfiguration configuration,
        ConversationServiceRequestBlock? block,
        Guid? conversationId
    )
    {
        if (!ConversationLayerEnabled(configuration))
            throw new InferenceKindRefusedException("inference_kind_disabled");
        // A conversation service call belongs to a conversation turn: no conversation, no call (GD-R010).
        if (block is null || block.Purpose is not ("ROUTE" or "COMPOSE") || conversationId is null)
            throw new InferenceKindRefusedException("inference_binding_invalid");
        return NameBased(
            $"waooaw:conversation-service:{conversationId.Value:D}:{block.TurnId:D}:{block.Purpose}"
        );
    }

    /// <summary>RFC 4122 version 5 UUID in the URL namespace, equal to Python's <c>uuid5(NAMESPACE_URL, name)</c>.</summary>
    public static Guid NameBased(string name)
    {
        byte[] ns = Convert.FromHexString("6ba7b8119dad11d180b400c04fd430c8");
        var hash = SHA1.HashData([.. ns, .. Encoding.UTF8.GetBytes(name)]);
        var bytes = hash[..16];
        bytes[6] = (byte)((bytes[6] & 0x0F) | 0x50);
        bytes[8] = (byte)((bytes[8] & 0x3F) | 0x80);
        var hex = Convert.ToHexStringLower(bytes);
        return Guid.Parse($"{hex[..8]}-{hex[8..12]}-{hex[12..16]}-{hex[16..20]}-{hex[20..]}");
    }
}
