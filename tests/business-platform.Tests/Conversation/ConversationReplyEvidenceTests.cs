// Implements: work-contracts/WC-191-professional-reply-evidence-recorded-by-the-constitutional-engine.md WC191-R001, R002, R005
// constitutional_basis: C-005, C-023, C-059, C-063
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class ConversationReplyEvidenceTests
{
    [Fact]
    public async Task AFinishedReplyIsRecordedOnceWithAFingerprintAndNoReplyText()
    {
        var f = await FixtureAsync();
        var work = new ReplyEvidenceWork(f.Reply, f.Tenant, f.Relationship, 1);

        Assert.Equal(ReplyEvidenceOutcome.Recorded, await f.Service.RecordAsync(work, default));

        var call = Assert.Single(f.Gateway.Calls);
        Assert.Equal("PROFESSIONAL_REPLY", call.ActionType);
        Assert.Equal(f.Reply, call.ActionInstanceId);
        Assert.Equal("DMA", call.ProfessionalType);
        Assert.Equal(f.Tenant, call.TenantId);
        Assert.DoesNotContain("The campaign plan is ready", call.Content);
        using var content = JsonDocument.Parse(call.Content);
        Assert.Equal(64, content.RootElement.GetProperty("content_sha256").GetString()!.Length);
        await using var db = f.Conversations.CreateDbContext();
        var reply = await db.Messages.SingleAsync(row => row.MessageId == f.Reply);
        Assert.Equal("RECORDED", reply.EvidenceState);
        Assert.Equal(f.Gateway.RecordId, reply.EvidenceRecordId);
        Assert.Equal(
            ReplyEvidenceOutcome.AlreadyRecorded,
            await f.Service.RecordAsync(work, default)
        );
        Assert.Single(f.Gateway.Calls);
    }

    [Fact]
    public async Task AnEngineOutageLeavesTheReplyUnchangedAndALaterRetryRecordsIt()
    {
        var f = await FixtureAsync();
        var work = new ReplyEvidenceWork(f.Reply, f.Tenant, f.Relationship, 1);
        f.Gateway.Fail = true;

        await Assert.ThrowsAsync<HttpRequestException>(() => f.Service.RecordAsync(work, default));

        await using (var db = f.Conversations.CreateDbContext())
        {
            var reply = await db.Messages.SingleAsync(row => row.MessageId == f.Reply);
            Assert.Equal("PENDING", reply.EvidenceState);
            Assert.Null(reply.EvidenceRecordId);
            Assert.Equal("COMPLETED", reply.ProcessingState);
        }
        f.Gateway.Fail = false;
        Assert.Equal(ReplyEvidenceOutcome.Recorded, await f.Service.RecordAsync(work, default));
    }

    [Theory]
    [InlineData("CUSTOMER", "COMPLETED")]
    [InlineData("PROFESSIONAL", "RUNNING")]
    [InlineData("PROFESSIONAL", "STOPPED")]
    public async Task OnlyAFinishedProfessionalReplyIsRecorded(string actor, string processingState)
    {
        var f = await FixtureAsync(actor, processingState);

        var outcome = await f.Service.RecordAsync(
            new ReplyEvidenceWork(f.Reply, f.Tenant, f.Relationship, 1),
            default
        );

        Assert.Equal(ReplyEvidenceOutcome.NotRecordable, outcome);
        Assert.Empty(f.Gateway.Calls);
    }

    [Fact]
    public async Task AnEntryForAnotherTenantNeverReadsTheMessage()
    {
        var f = await FixtureAsync();

        var outcome = await f.Service.RecordAsync(
            new ReplyEvidenceWork(f.Reply, Guid.NewGuid(), f.Relationship, 1),
            default
        );

        Assert.Equal(ReplyEvidenceOutcome.NotRecordable, outcome);
        Assert.Empty(f.Gateway.Calls);
    }

    private static async Task<Fixture> FixtureAsync(
        string actor = "PROFESSIONAL",
        string processingState = "COMPLETED"
    )
    {
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var reply = Guid.NewGuid();
        var conversations = new InMemoryConversationFactory($"reply-evidence-{Guid.NewGuid():N}");
        var relationships = new InMemoryEmploymentRelationshipFactory(
            $"reply-evidence-rel-{Guid.NewGuid():N}"
        );
        await using (var db = conversations.CreateDbContext())
        {
            db.Messages.Add(
                new()
                {
                    MessageId = reply,
                    Environment = "Demo",
                    TenantId = tenant,
                    ConversationId = Guid.NewGuid(),
                    RelationshipId = relationship,
                    Sequence = 2,
                    Actor = actor,
                    ContentJson = "[{\"text\":\"The campaign plan is ready\"}]",
                    ProcessingState = processingState,
                    EvidenceState = "PENDING",
                    CompletionReason = "COMPLETE",
                    CompletedAt = DateTimeOffset.UtcNow,
                }
            );
            await db.SaveChangesAsync();
        }
        await using (var db = relationships.CreateDbContext())
        {
            db.EmploymentRelationships.Add(
                new()
                {
                    TenantId = tenant,
                    RelationshipId = relationship,
                    State = EmploymentRelationshipState.Active,
                    ProfessionalType = "DMA",
                    InitiatingParticipantId = Guid.NewGuid(),
                }
            );
            await db.SaveChangesAsync();
        }
        var gateway = new RecordingReplyGateway();
        var service = new ConversationReplyEvidenceService(
            conversations,
            relationships,
            gateway,
            new WorkflowTenantScope(),
            NullLogger<ConversationReplyEvidenceService>.Instance
        );
        return new(tenant, relationship, reply, conversations, gateway, service);
    }

    private sealed record Fixture(
        Guid Tenant,
        Guid Relationship,
        Guid Reply,
        InMemoryConversationFactory Conversations,
        RecordingReplyGateway Gateway,
        ConversationReplyEvidenceService Service
    );

    private sealed class RecordingReplyGateway : IReplyEvidenceGateway
    {
        public Guid RecordId { get; } = Guid.NewGuid();
        public bool Fail { get; set; }
        public List<Call> Calls { get; } = [];

        public Task<Guid> RecordExecutedAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid actionInstanceId,
            object executedContent,
            CancellationToken cancellationToken
        )
        {
            if (Fail)
                throw new HttpRequestException("engine unavailable");
            Calls.Add(
                new(
                    tenantId,
                    professionalType,
                    actionType,
                    actionInstanceId,
                    JsonSerializer.Serialize(executedContent)
                )
            );
            return Task.FromResult(RecordId);
        }
    }

    private sealed record Call(
        Guid TenantId,
        string ProfessionalType,
        string ActionType,
        Guid ActionInstanceId,
        string Content
    );
}
