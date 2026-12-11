// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R002, WC217-R007, WC217-R009, WC217-R011, WC217-R014, WC217-R015, WC217-R016
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class PublicationAgentOperationTests
{
    private sealed class ScriptedPublication(Func<PublicationCommand, PublicationOutcome> respond)
        : IPublicationService
    {
        public bool Enabled { get; set; } = true;
        public List<PublicationCommand> Commands { get; } = [];

        public Task<PublicationOutcome> PublishInstagramAsync(
            PublicationCommand command,
            CancellationToken ct
        )
        {
            Commands.Add(command);
            return Task.FromResult(respond(command));
        }
    }

    private static PublicationOutcome Outcome(
        string state,
        string? code = null,
        string? words = null,
        string? rewrite = null
    ) =>
        new(
            new ExecutorReceipt(
                state,
                "c1",
                state == PublicationStates.Published ? "m1" : null,
                state == PublicationStates.Published ? Harness.Now : null,
                state == PublicationStates.Published ? new string('f', 64) : null,
                code
            ),
            PublicationItemStates.Of(state, code),
            words,
            rewrite
        );

    private static async Task<(
        Harness Harness,
        AgentOperationService Service,
        ScriptedPublication Publication,
        Guid ContentId,
        Guid SlotId
    )> ScheduledAsync(
        Func<PublicationCommand, PublicationOutcome> respond,
        string platform = "INSTAGRAM",
        bool enabled = true
    )
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        harness.Connections.Facts.Add(
            new ConnectionFacts(
                Guid.NewGuid(),
                "META_INSTAGRAM",
                "CONNECTED",
                "page-1",
                "Test page",
                ["instagram_basic", "instagram_content_publish"]
            )
        );
        await harness.Service.SetPublishAuthorityAsync(harness.Caller, true, default);
        var content = await harness.ApprovedContentAsync();
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            platform,
            new DateOnly(2026, 12, 5),
            null,
            default
        );
        var publication = new ScriptedPublication(respond) { Enabled = enabled };
        var service = new AgentOperationService(
            harness.Store,
            harness.Relationships,
            harness.Limits,
            harness.Connections,
            harness.Alerts,
            harness.Clock,
            requireProfileFirst: false,
            publication: publication
        );
        return (harness, service, publication, content.ItemId, slot.ItemId);
    }

    private static async Task<ItemView> SlotAsync(Harness harness) =>
        (await harness.Service.ListAsync(harness.Caller, "SLOT", default)).Single();

    [Fact]
    public async Task AnInstagramPostGoesThroughThePipelineAndTheItemBecomesPublishedWithTheReceipt()
    {
        var (harness, service, publication, contentId, slotId) = await ScheduledAsync(_ =>
            Outcome(PublicationStates.Published)
        );

        var published = await service.PublishAsync(harness.Caller, slotId, default);

        Assert.Equal("PUBLISHED", published.State);
        Assert.Equal("m1", published.Payload.GetProperty("providerPostId").GetString());
        Assert.Equal(
            new string('f', 64),
            published.Payload.GetProperty("receiptDigest").GetString()
        );
        var command = Assert.Single(publication.Commands);
        Assert.Equal(contentId, command.ContentItemId);
        Assert.Equal(slotId, command.SlotId);
        Assert.Equal("INSTAGRAM", command.PlatformId);
        Assert.Equal("page-1", command.AccountId);
        Assert.Equal("Happy festival from the clinic.", command.Caption);
        Assert.Empty(harness.Connections.Messages);
    }

    [Fact]
    public async Task AnExpiredConnectionLeavesTheItemApprovedAndWaitingAndAsksTheOwnerToReconnect()
    {
        var (harness, service, _, _, slotId) = await ScheduledAsync(_ =>
            Outcome(PublicationStates.Failed, PublicationCodes.CredentialExpired)
        );

        var refused = await Assert.ThrowsAsync<AgentOperationException>(() =>
            service.PublishAsync(harness.Caller, slotId, default)
        );

        Assert.Equal(AgentOperationCodes.NotConnected, refused.Code);
        Assert.Equal("SCHEDULED", (await SlotAsync(harness)).State);
        Assert.Contains("CONNECTION_NEEDS_REPAIR", harness.Alerts.Signals);
    }

    [Fact]
    public async Task AProviderContentRefusalFailsTheItemAndReturnsTheRewriteReason()
    {
        var (harness, service, _, _, slotId) = await ScheduledAsync(_ =>
            Outcome(
                PublicationStates.Failed,
                MetaPublishCodes.ContentRejected,
                rewrite: "The wording about results was not accepted."
            )
        );

        var refused = await Assert.ThrowsAsync<AgentOperationException>(() =>
            service.PublishAsync(harness.Caller, slotId, default)
        );

        Assert.Equal("OPERATION_PUBLISH_CONTENT_REJECTED", refused.Code);
        Assert.Equal("The wording about results was not accepted.", refused.Message);
        Assert.Equal("PUBLISH_FAILED", (await SlotAsync(harness)).State);
        Assert.Contains("PUBLISH_FAILED", harness.Alerts.Signals);
    }

    [Theory]
    [InlineData(
        PublicationStates.Reconciling,
        PublicationCodes.ProviderUnavailable,
        "OPERATION_PUBLISH_RECONCILING"
    )]
    [InlineData(
        PublicationStates.OutcomeUnknown,
        PublicationCodes.OutcomeUnknown,
        "OPERATION_PUBLISH_RECONCILING"
    )]
    [InlineData(
        PublicationStates.Blocked,
        PublicationCodes.NotApproved,
        AgentOperationCodes.NotApproved
    )]
    [InlineData(
        PublicationStates.Blocked,
        PublicationCodes.SandboxOnly,
        AgentOperationCodes.SandboxOnly
    )]
    [InlineData(
        PublicationStates.Blocked,
        PublicationCodes.PublishAuthorityMissing,
        AgentOperationCodes.PublishAuthorityMissing
    )]
    [InlineData(
        PublicationStates.Blocked,
        PublicationCodes.ScopeTargetChanged,
        AgentOperationCodes.ScopeTargetChanged
    )]
    [InlineData(
        PublicationStates.Stopped,
        PublicationCodes.KillSwitch,
        AgentOperationCodes.Stopped
    )]
    [InlineData(
        PublicationStates.Blocked,
        PublicationCodes.NeedsRepair,
        AgentOperationCodes.NotConnected
    )]
    [InlineData(
        PublicationStates.Blocked,
        "SCOPE_CONFIRMATION_MISSING",
        "OPERATION_PUBLISH_EVIDENCE_REFUSED"
    )]
    public async Task EveryOtherOutcomeLeavesTheItemScheduledAndRefusesWithItsOwnerCode(
        string state,
        string code,
        string expected
    )
    {
        var (harness, service, _, _, slotId) = await ScheduledAsync(_ => Outcome(state, code));

        var refused = await Assert.ThrowsAsync<AgentOperationException>(() =>
            service.PublishAsync(harness.Caller, slotId, default)
        );

        Assert.Equal(expected, refused.Code);
        Assert.Equal("SCHEDULED", (await SlotAsync(harness)).State);
    }

    [Fact]
    public async Task APostEditedAfterApprovalIsRefusedBeforeThePipelineIsAsked()
    {
        var (harness, service, publication, contentId, slotId) = await ScheduledAsync(_ =>
            Outcome(PublicationStates.Published)
        );
        var content = (
            await harness.Service.ListAsync(harness.Caller, "CONTENT", default)
        ).Single();
        await harness.Service.EditAsync(
            harness.Caller,
            contentId,
            new EditItemRequest(null, "A new line.", null, null, content.VersionNo),
            null,
            default
        );

        var refused = await Assert.ThrowsAsync<AgentOperationException>(() =>
            service.PublishAsync(harness.Caller, slotId, default)
        );

        Assert.Equal(AgentOperationCodes.NotApproved, refused.Code);
        Assert.Empty(publication.Commands);
    }

    [Fact]
    public async Task FacebookTextPublishingBehavesExactlyAsBeforeEvenWithThePipelineOn()
    {
        var (harness, service, publication, _, slotId) = await ScheduledAsync(
            _ => Outcome(PublicationStates.Published),
            platform: "FACEBOOK"
        );
        await service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                SandboxAccountIds = ["page-1"],
            },
            default
        );

        var published = await service.PublishAsync(harness.Caller, slotId, default);

        Assert.Equal("PUBLISHED", published.State);
        Assert.Empty(publication.Commands);
        Assert.Single(harness.Connections.Messages);
        Assert.Equal("post-1", published.Payload.GetProperty("providerPostId").GetString());
    }

    [Fact]
    public async Task WithThePublicationFlagOffAnInstagramSlotTakesTheOldPathUnchanged()
    {
        var (harness, service, publication, _, slotId) = await ScheduledAsync(
            _ => Outcome(PublicationStates.Published),
            enabled: false
        );

        var published = await service.PublishAsync(harness.Caller, slotId, default);

        Assert.Equal("PUBLISHED", published.State);
        Assert.Empty(publication.Commands);
        Assert.Single(harness.Connections.Messages);
    }

    [Fact]
    public async Task OnDemoWithTheTesterAppAndAFakeMediaHostAnApprovedScheduledPostIsOnePostWithAReceiptOnTheTimeline()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        harness.Connections.Facts.Add(
            new ConnectionFacts(
                PublicationKit.Connection,
                "META_INSTAGRAM",
                "CONNECTED",
                "page-1",
                "Tester page",
                ["instagram_basic", "instagram_content_publish"]
            )
        );
        await harness.Service.SetPublishAuthorityAsync(harness.Caller, true, default);
        var approved = await harness.ApprovedContentAsync();
        var stored = (
            await harness.Store.GetAsync(
                Harness.Tenant,
                Harness.Relationship,
                approved.ItemId,
                default
            )
        )!;
        var withPicture = stored with
        {
            Payload = JsonSerializer.SerializeToElement(
                new
                {
                    mediaKind = "IMAGE",
                    isAiGenerated = true,
                    assets = new[]
                    {
                        new
                        {
                            @ref = "asset-1",
                            digest = PublicationKit.AssetDigest,
                            contentType = "image/jpeg",
                            bytes = 500_000,
                            width = 1080,
                            height = 1350,
                        },
                    },
                }
            ),
            VersionNo = stored.VersionNo + 1,
            ApprovedVersionNo = stored.VersionNo + 1,
        };
        Assert.True(await harness.Store.UpdateAsync(withPicture, stored.VersionNo, default));
        var slot = await harness.Service.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            approved.ItemId,
            "INSTAGRAM",
            new DateOnly(2026, 12, 5),
            null,
            default
        );

        var rig = new PublicationRig();
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            withPicture.ApprovedVersionNo,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        rig.SandboxSettings.AccountIds = ["page-1"];
        var service = new AgentOperationService(
            harness.Store,
            harness.Relationships,
            harness.Limits,
            harness.Connections,
            harness.Alerts,
            harness.Clock,
            requireProfileFirst: false,
            publication: rig.Service
        );

        var published = await service.PublishAsync(harness.Caller, slot.ItemId, default);
        var again = await service.PublishAsync(harness.Caller, slot.ItemId, default);

        Assert.Equal("PUBLISHED", published.State);
        Assert.Equal("PUBLISHED", again.State);
        Assert.Equal("m1", published.Payload.GetProperty("providerPostId").GetString());
        Assert.Equal(1, rig.Meta.CreateCalls);
        Assert.Single(rig.Log, entry => entry == "provider.publish");
        Assert.Empty(harness.Connections.Messages);
        var onTimeline = Assert.Single(
            rig.Timeline.Entries,
            entry => entry.State == PublicationStates.Published
        );
        Assert.Equal("m1", onTimeline.PublicationRef);
        Assert.Equal(PublicationKit.Artifact, onTimeline.ArtifactId);
        Assert.Equal(
            ["guard", "policy", "cost", "connection", "sandbox", "scope", "authority", "stop"],
            rig.Log.Take(8)
        );
        Assert.Equal([ExecutorOperations.InstagramPostContent], rig.Guard.Operations);
    }
}
