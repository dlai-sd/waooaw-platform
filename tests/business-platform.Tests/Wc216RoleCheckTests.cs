// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R049 (the R127 fix: the decider role is checked on approval, and one named delegate per client)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, FD-5, FD-22

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// Membership of a relationship is not authority to decide: only the client's owner or its one named delegate approves an item or
/// confirms its scope, on the Agent Operation path and on the employment decision commands, whatever the guard switch says.
/// </summary>
public sealed class Wc216RoleCheckTests
{
    [Theory]
    [InlineData("beneficiary")]
    [InlineData("steward")]
    [InlineData("system")]
    [InlineData("agent")]
    public async Task ApprovalNeedsTheOwnerOrDelegateRoleAndEveryOtherAudienceIsRefusedWithNothingApproved(
        string audience
    )
    {
        var harness = new Harness();
        var item = await harness.ProposeOneAsync(Harness.Content("c1"));

        var refused = await harness.RefusedAsync(() =>
            harness.Service.ApproveAsync(
                harness.Caller with
                {
                    Audience = audience,
                },
                item.ItemId,
                item.VersionNo,
                null,
                CancellationToken.None
            )
        );

        Assert.Equal(403, refused.Status);
        Assert.Equal(AgentOperationCodes.ActNotPermitted, refused.Code);
        Assert.False(
            (await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None))
                .Single()
                .IsApproved
        );
    }

    [Fact]
    public async Task TheOwnerAndTheNamedDelegateApproveAndAPersonlessCallerNeverDoes()
    {
        var harness = new Harness();
        var byOwner = await harness.ProposeOneAsync(Harness.Content("c1"));
        var byDelegate = await harness.ProposeOneAsync(Harness.Content("c2"));
        var delegateCaller = harness.Caller with { Audience = WorkbenchAudiences.Delegate };
        var systemCaller = harness.Caller with
        {
            Audience = WorkbenchAudiences.Delegate,
            ParticipantId = Guid.Empty,
        };

        var refused = await harness.RefusedAsync(() =>
            harness.Service.ApproveAsync(
                systemCaller,
                byOwner.ItemId,
                byOwner.VersionNo,
                null,
                CancellationToken.None
            )
        );
        var owner = await harness.Service.ApproveAsync(
            harness.Caller,
            byOwner.ItemId,
            byOwner.VersionNo,
            null,
            CancellationToken.None
        );
        var named = await harness.Service.ApproveAsync(
            delegateCaller,
            byDelegate.ItemId,
            byDelegate.VersionNo,
            null,
            CancellationToken.None
        );

        Assert.Equal(AgentOperationCodes.ActNotPermitted, refused.Code);
        Assert.True(owner.IsApproved);
        Assert.True(named.IsApproved);
    }

    [Fact]
    // covers M04-A10-03: a participant whose membership was revoked is blocked on both decisions like any non-member
    public async Task TheDecisionCommandsOfAMemberWhoIsNeitherOwnerNorDelegateAreBlockedAndTheOwnersAreRecorded()
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var relationships = new EmploymentRelationshipService(
            factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var tenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var owner = Guid.NewGuid();
        var delegateId = Guid.NewGuid();
        var evaluator = Guid.NewGuid();
        var outsider = Guid.NewGuid();
        var removedOwner = Guid.NewGuid();
        await SeedAsync(
            factory,
            tenant,
            relationship,
            (owner, RelationshipParticipantRole.Employer),
            (delegateId, RelationshipParticipantRole.RelationshipManager),
            (evaluator, RelationshipParticipantRole.Evaluator),
            (removedOwner, RelationshipParticipantRole.Employer)
        );
        await using (var db = factory.CreateDbContext())
        {
            (
                await db.RelationshipParticipants.SingleAsync(value =>
                    value.ParticipantId == removedOwner
                )
            ).Status = "REVOKED";
            await db.SaveChangesAsync();
        }
        var service = new ConversationalEmploymentService();
        var workspace = Workspace(tenant, relationship);
        service.RegisterWorkspace(workspace);
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
        var decisions = new RealWorkDecisionService(
            ledger,
            artifacts,
            new RecordingRelationshipConstitutionalGateway(),
            TimeProvider.System
        );
        var coordinator = new EmploymentCommandCoordinator(
            service,
            new CompletingOwners(),
            decisions,
            relationships
        );
        ArtifactView Propose(string goal) =>
            artifacts.Propose(
                tenant,
                relationship,
                new("CAMPAIGN_BRIEF", Json($$"""{"goal":"{{goal}}"}"""), "A plain summary.")
            );

        async Task<EmploymentCommandOutcome?> Run(Guid actor, string kind, ArtifactView artifact)
        {
            var command = Json(
                kind == "ACCEPT_ARTIFACT_VERSION"
                    ? $$"""
                    {"schemaVersion":"1.0","kind":"{{kind}}","subjectRef":"{{artifact.ArtifactId}}",
                     "expectedWorkspaceVersion":"workspace-1","expectedManifestVersion":"manifest-1",
                     "expectedArtifactId":"{{artifact.ArtifactId}}","expectedArtifactDigest":"{{artifact.Digest}}",
                     "acknowledgement":"I approve this exact version."}
                    """
                    : $$"""
                    {"schemaVersion":"1.0","kind":"{{kind}}","subjectRef":"{{artifact.ArtifactId}}",
                     "expectedWorkspaceVersion":"workspace-1","expectedManifestVersion":"manifest-1",
                     "expectedArtifactId":"{{artifact.ArtifactId}}","expectedArtifactDigest":"{{artifact.Digest}}",
                     "expectedDecisionSpaceVersion":1,
                     "acknowledgement":"This is within what the agent may do."}
                    """
            );
            var submission = service.Submit(tenant, relationship, actor, Guid.NewGuid(), command);
            await coordinator.CoordinateAsync(
                new EmploymentCommandCoordinationContext(
                    tenant,
                    relationship,
                    actor,
                    submission.Receipt.CommandId,
                    kind,
                    command,
                    workspace
                ),
                CancellationToken.None
            );
            return service.GetCommand(tenant, relationship, submission.Receipt.CommandId);
        }

        var forEvaluator = Propose("evaluator");
        var forOutsider = Propose("outsider");
        var forRemoved = Propose("removed");
        var forOwner = Propose("owner");
        var forDelegate = Propose("delegate");
        var byEvaluator = await Run(evaluator, "ACCEPT_ARTIFACT_VERSION", forEvaluator);
        var byOutsider = await Run(outsider, "ACCEPT_ARTIFACT_VERSION", forOutsider);
        var byRemoved = await Run(removedOwner, "ACCEPT_ARTIFACT_VERSION", forRemoved);
        var byOwner = await Run(owner, "ACCEPT_ARTIFACT_VERSION", forOwner);
        var byDelegate = await Run(delegateId, "ACCEPT_ARTIFACT_VERSION", forDelegate);
        var scopeByEvaluator = await Run(evaluator, "CONFIRM_SCOPE_BOUNDARY", forOwner);
        var scopeByRemoved = await Run(removedOwner, "CONFIRM_SCOPE_BOUNDARY", forOwner);
        var scopeByOwner = await Run(owner, "CONFIRM_SCOPE_BOUNDARY", forOwner);

        foreach (
            var blocked in new[]
            {
                byEvaluator,
                byOutsider,
                scopeByEvaluator,
                byRemoved,
                scopeByRemoved,
            }
        )
        {
            Assert.Equal("BLOCKED", blocked!.State);
            Assert.Contains("artifact-binding:REAL_WORK_ACT_NOT_PERMITTED", blocked.EvidenceRefs);
        }
        Assert.Equal("COMPLETED", byOwner!.State);
        Assert.Equal("COMPLETED", byDelegate!.State);
        Assert.Equal("COMPLETED", scopeByOwner!.State);
        Assert.Null(
            decisions
                .Check(tenant, relationship, forEvaluator.ArtifactId, forEvaluator.Digest)
                .Approval
        );
        Assert.Null(
            decisions
                .Check(tenant, relationship, forOutsider.ArtifactId, forOutsider.Digest)
                .Approval
        );
        Assert.Null(
            decisions.Check(tenant, relationship, forRemoved.ArtifactId, forRemoved.Digest).Approval
        );
        Assert.True(
            decisions.Check(tenant, relationship, forOwner.ArtifactId, forOwner.Digest).Executable
        );
    }

    [Fact]
    public async Task OnlyOneNamedDelegateHasStandingForAClientAndTwoActiveDelegatesNameNone()
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var relationships = new EmploymentRelationshipService(
            factory,
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var tenant = Guid.NewGuid();
        var named = Guid.NewGuid();
        var owner = Guid.NewGuid();
        var clientWithOne = Guid.NewGuid();
        var clientWithTwo = Guid.NewGuid();
        var second = Guid.NewGuid();
        await SeedAsync(
            factory,
            tenant,
            clientWithOne,
            (owner, RelationshipParticipantRole.Employer),
            (named, RelationshipParticipantRole.RelationshipManager)
        );
        await SeedAsync(
            factory,
            tenant,
            clientWithTwo,
            (owner, RelationshipParticipantRole.Employer),
            (named, RelationshipParticipantRole.RelationshipManager),
            (second, RelationshipParticipantRole.RelationshipManager)
        );

        Assert.Equal(
            RelationshipParticipantRole.RelationshipManager,
            await relationships.GetActiveRoleAsync(tenant, clientWithOne, named, default)
        );
        Assert.Equal(
            RelationshipParticipantRole.Employer,
            await relationships.GetActiveRoleAsync(tenant, clientWithTwo, owner, default)
        );
        Assert.Null(await relationships.GetActiveRoleAsync(tenant, clientWithTwo, named, default));
        Assert.Null(await relationships.GetActiveRoleAsync(tenant, clientWithTwo, second, default));
    }

    private static async Task SeedAsync(
        InMemoryEmploymentRelationshipFactory factory,
        Guid tenant,
        Guid relationship,
        params (Guid Participant, RelationshipParticipantRole Role)[] participants
    )
    {
        await using var db = factory.CreateDbContext();
        db.EmploymentRelationships.Add(
            new EmploymentRelationship
            {
                RelationshipId = relationship,
                TenantId = tenant,
                ProfessionalType = "DIGITAL_MARKETING_LOCAL_SERVICE",
                ProfessionalVersion = "1.0.0",
                AcquisitionMode = "HIRE",
                EvaluationIntentId = Guid.NewGuid(),
                InitiatingParticipantId = participants[0].Participant,
                State = EmploymentRelationshipState.Active,
                StateVersion = 1,
            }
        );
        foreach (var (participant, role) in participants)
            db.RelationshipParticipants.Add(
                new RelationshipParticipant
                {
                    TenantId = tenant,
                    RelationshipId = relationship,
                    ParticipantId = participant,
                    Role = role,
                    BoundEvidenceId = Guid.NewGuid(),
                }
            );
        await db.SaveChangesAsync();
    }

    private static JsonElement Json(string value)
    {
        using var document = JsonDocument.Parse(value);
        return document.RootElement.Clone();
    }

    private sealed class CompletingOwners : IEmploymentCommandOwnerGateway
    {
        public Task<EmploymentOwnerValidation> ValidateAsync(
            string owner,
            EmploymentCommandCoordinationContext context,
            CancellationToken cancellationToken
        ) =>
            Task.FromResult(
                new EmploymentOwnerValidation(
                    "COMPLETED",
                    $"{owner.ToLowerInvariant()}:{context.CommandId}",
                    "source-1",
                    $"evidence:{owner}:{context.CommandId}"
                )
            );
    }

    private static EmploymentWorkspaceSnapshot Workspace(Guid tenantId, Guid relationshipId)
    {
        var source = Json(
            """
            {
              "owner": "BP",
              "contractVersion": "1.0.0-candidate.2",
              "sourceVersion": "workspace-1",
              "state": "CURRENT",
              "observedAt": "2026-10-08T00:00:00Z"
            }
            """
        );
        var phases = new Dictionary<string, JsonElement>
        {
            ["INDUCTION"] = Phase("INDUCTION", source),
            ["PLANNING"] = Phase("PLANNING", source),
            ["OPERATIONS"] = Phase("OPERATIONS", source),
        };
        var readiness = JsonSerializer.SerializeToElement(
            new
            {
                induction = "READY",
                plan = "AGREED",
                operations = "ELIGIBLE",
                performance = "CURRENT",
                unmetConditions = Array.Empty<string>(),
                sources = new[] { source },
            }
        );
        var plan = JsonSerializer.SerializeToElement(
            new
            {
                planId = Guid.Parse("00000000-0000-0000-0000-000000000101"),
                planVersion = "plan-1",
                state = "AGREED",
                goalRef = "goal-1",
                outcomeLabel = "A bounded customer outcome",
                accountableOwner = "CUSTOMER",
                skillRefs = new[] { "skill-1" },
                milestones = Array.Empty<object>(),
                calendarCommitments = Array.Empty<object>(),
                source,
            }
        );
        var aggregate = JsonSerializer.SerializeToElement(
            new
            {
                schemaVersion = "1.0",
                protocolVersion = "1.0-candidate",
                relationshipId,
                workspaceVersion = "workspace-1",
                agentType = "neutral-professional",
                agentVersion = "1.0.0",
                manifestVersion = "manifest-1",
                readiness,
                phases = phases.Values,
                currentPlan = plan,
                operations = new
                {
                    mode = "ACTIVE_BOUNDED",
                    eligibility = "ELIGIBLE",
                    eligibleSkillRefs = new[] { "skill-1" },
                    lockedSkillRefs = Array.Empty<string>(),
                    permittedOperationClasses = new[] { "READ_ONLY" },
                    stopReachable = true,
                    commercialSource = source,
                },
                sources = new[] { source },
                limitations = Array.Empty<string>(),
                availableCommands = Array.Empty<object>(),
                authoritativeCursor = "cursor-1",
                producedAt = DateTimeOffset.Parse("2026-10-08T00:00:00Z"),
            }
        );
        return new EmploymentWorkspaceSnapshot(
            tenantId,
            relationshipId,
            "workspace-1",
            "manifest-1",
            aggregate,
            phases,
            readiness,
            new Dictionary<string, JsonElement> { ["plan-1"] = plan },
            "plan-1",
            1,
            "wbe-1"
        );
    }

    private static JsonElement Phase(string phase, JsonElement source) =>
        JsonSerializer.SerializeToElement(
            new
            {
                phase,
                status = phase == "OPERATIONS" ? "ACTIVE" : "READY",
                progress = new
                {
                    mandatoryTotal = 1,
                    mandatoryCompleted = 1,
                    optionalTotal = 0,
                    optionalCompleted = 0,
                    blockedCount = 0,
                    deferredCount = 0,
                },
                completedItems = Array.Empty<object>(),
                inProgressItems = Array.Empty<object>(),
                pendingItems = Array.Empty<object>(),
                blockers = Array.Empty<object>(),
                assumptions = Array.Empty<string>(),
                dependencies = Array.Empty<object>(),
                milestones = Array.Empty<object>(),
                calendarCommitments = Array.Empty<object>(),
                evidenceState = "CURRENT",
                sourceFreshness = DateTimeOffset.Parse("2026-10-08T00:00:00Z"),
                limitations = Array.Empty<string>(),
                availableCommands = Array.Empty<object>(),
                sources = new[] { source },
            }
        );
}
