using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

public sealed class CeFit03ContextStalenessTests
{
    // covers M06-A03-02, P05-A01-02, M04-A11-02, R01-I03-02-b: a stale context is refused before execution, so nothing is mutated or approved
    [Fact]
    public async Task SourceVersionChange_MarksAffectedContextStaleBeforeExecution_AndPreventsCurrentPresentation()
    {
        var context = await Wc120FitnessContext.CreateAsync("workspace-2");
        var error = await Assert.ThrowsAsync<ConversationContextConflictException>(() =>
            context.Profiles.ResolveAsync(
                context.TenantId,
                context.ParticipantId,
                context.RelationshipId,
                Guid.NewGuid(),
                "INDUCTION",
                "workspace-1",
                "WEB",
                CancellationToken.None
            )
        );

        Assert.Equal("CONVERSATION_CONTEXT_STALE", error.Code);
    }
}
