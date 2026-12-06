// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009, R015
// Constitutional basis: C-048, C-059

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

public sealed class ChatFieldCaptureTests
{
    private static ConversationStoreDbContext Store() =>
        new(
            new DbContextOptionsBuilder<ConversationStoreDbContext>()
                .UseInMemoryDatabase(Guid.NewGuid().ToString())
                .Options
        );

    private static ConversationMessage Message(
        Guid conversation,
        long sequence,
        string actor,
        string text
    ) =>
        new()
        {
            ConversationId = conversation,
            Sequence = sequence,
            Actor = actor,
            ContentJson = JsonSerializer.Serialize(
                new[] { new ConversationTextBlockV1("1.0", "TEXT", text, "en-IN") }
            ),
        };

    [Fact]
    public async Task TheFieldAskedIsTheOneNamedByTheAgentsLatestReplyRightBeforeTheCustomersMessage()
    {
        await using var store = Store();
        var conversation = Guid.NewGuid();
        store.Messages.AddRange(
            Message(conversation, 1, "CUSTOMER", "hello"),
            Message(conversation, 2, "PROFESSIONAL", "Please tell me about your primary location."),
            Message(conversation, 3, "CUSTOMER", "Baner, Pune")
        );
        await store.SaveChangesAsync();

        var asked = await ChatFieldCapture.AskedFieldAsync(
            store,
            conversation,
            3,
            CancellationToken.None
        );

        Assert.Equal("location", asked?.FieldId);
    }

    [Fact]
    public async Task NothingIsAskedWhenTheLatestMessageBeforeIsNotTheAgentsQuestion()
    {
        await using var store = Store();
        var conversation = Guid.NewGuid();
        store.Messages.AddRange(
            Message(conversation, 1, "PROFESSIONAL", "Please tell me about your primary location."),
            Message(conversation, 2, "CUSTOMER", "Baner, Pune"),
            Message(conversation, 3, "CUSTOMER", "and one more thing"),
            Message(conversation, 4, "SYSTEM", "The agent could not prepare its first reply."),
            Message(conversation, 5, "CUSTOMER", "hi")
        );
        await store.SaveChangesAsync();

        Assert.Null(
            await ChatFieldCapture.AskedFieldAsync(store, conversation, 3, CancellationToken.None)
        );
        Assert.Null(
            await ChatFieldCapture.AskedFieldAsync(store, conversation, 5, CancellationToken.None)
        );
        Assert.Null(
            await ChatFieldCapture.AskedFieldAsync(store, conversation, 1, CancellationToken.None)
        );
    }
}
