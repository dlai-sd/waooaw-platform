// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R040
// Constitutional basis: C-023, C-026, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Messaging;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Messaging;

/// <summary>The one-reply rules over the real PostgreSQL intent store (the WC-217 migration, row security and all), not a fake.</summary>
public sealed class MessagingPostgresTests(Wc217PublicationDatabase database)
    : IClassFixture<Wc217PublicationDatabase>
{
    private MsgRig Rig() =>
        new(intents: new PostgresPublicationIntentStore(database.App, new MsgClock(MsgKit.Now)));

    [Fact]
    public async Task TheSameReplyTwiceIsOneSendAndOneIntentRowOnPostgres()
    {
        var rig = Rig();
        var item = MsgKit.DirectReply(thread: $"thread-{Guid.NewGuid():N}");

        var first = await rig.RunAsync(item);
        var second = await rig.RunAsync(item);

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(first.Receipt, second.Receipt);
        Assert.Equal(1, rig.Sends);
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.publication_intents WHERE idempotency_key = '{item.Request.IdempotencyKey}'"
            )
        );
        Assert.Equal(
            "PUBLISHED",
            await database.ExecuteAsync(
                $"SELECT state FROM business.publication_intents WHERE idempotency_key = '{item.Request.IdempotencyKey}'"
            )
        );
    }

    [Fact]
    public async Task ACommentGetsOneReplyOfOursEvenWhenAnotherDigestArrivesAndTheProviderHidesOurs()
    {
        var rig = Rig();
        var comment = $"comment-{Guid.NewGuid():N}";

        var first = await rig.RunAsync(MsgKit.CommentReply("First answer.", comment));
        rig.Meta.HideReplies = true;
        var second = await rig.RunAsync(
            MsgKit.CommentReply("Second answer.", comment, digest: new string('2', 64))
        );

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(MessagingCodes.CommentAlreadyReplied, second.Code);
        Assert.Equal(1, rig.Sends);
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.publication_intents WHERE idempotency_key = '{MessagingIdempotency.ClaimKey(ExecutorOperations.InstagramCommentReply, comment, 0)}' AND state = 'PUBLISHED'"
            )
        );
    }

    [Fact]
    public async Task AFailedReplyFreesTheCommentWithTheNextNumberedClaimOnPostgres()
    {
        var rig = Rig();
        var comment = $"comment-{Guid.NewGuid():N}";
        rig.Meta.Failures.Enqueue(
            new MessagingProviderRejectedException(MessagingCodes.ContentRejected)
        );

        var rejected = await rig.RunAsync(MsgKit.CommentReply("Rejected answer.", comment));
        var retried = await rig.RunAsync(
            MsgKit.CommentReply("A better answer.", comment, digest: new string('3', 64))
        );

        Assert.Equal(MessagingCodes.ContentRejected, rejected.Code);
        Assert.True(retried.Succeeded, retried.Code);
        Assert.Equal(
            "FAILED",
            await database.ExecuteAsync(
                $"SELECT state FROM business.publication_intents WHERE idempotency_key = '{MessagingIdempotency.ClaimKey(ExecutorOperations.InstagramCommentReply, comment, 0)}'"
            )
        );
        Assert.Equal(
            "PUBLISHED",
            await database.ExecuteAsync(
                $"SELECT state FROM business.publication_intents WHERE idempotency_key = '{MessagingIdempotency.ClaimKey(ExecutorOperations.InstagramCommentReply, comment, 1)}'"
            )
        );
    }

    [Fact]
    public async Task APrivateReplyIsOnePerCommentOnPostgresAndAPublicReplyIsAnotherClaim()
    {
        var rig = Rig();
        var comment = $"comment-{Guid.NewGuid():N}";

        var first = await rig.RunAsync(MsgKit.PrivateReply("Private answer.", comment));
        var second = await rig.RunAsync(
            MsgKit.PrivateReply("Another private answer.", comment, digest: new string('4', 64))
        );
        var publicReply = await rig.RunAsync(
            MsgKit.CommentReply("A public answer.", comment, digest: new string('5', 64))
        );

        Assert.True(first.Succeeded, first.Code);
        Assert.Equal(MessagingCodes.PrivateReplyAlreadySent, second.Code);
        Assert.True(publicReply.Succeeded, publicReply.Code);
        Assert.Equal(2, rig.Sends);
    }
}
