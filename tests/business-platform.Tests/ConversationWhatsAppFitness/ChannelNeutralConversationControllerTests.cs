using System.Security.Claims;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.Conversation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

public sealed class ChannelNeutralConversationControllerTests
{
    [Theory]
    [InlineData("participant")]
    [InlineData("channel")]
    [InlineData("conversation")]
    [InlineData("subject")]
    [InlineData("assurance")]
    [InlineData("auth-time")]
    public async Task HandoffRejectsEachIncompleteContinuityIdentity(string defect)
    {
        var context = await Wc120FitnessContext.CreateAsync();
        var controller = CreateController(context);
        var claims = controller
            .User.Claims.Where(value =>
                value.Type
                != (
                    defect switch
                    {
                        "participant" => "participant_id",
                        "channel" => "channel",
                        "conversation" => "conversation_id",
                        "subject" => "external_subject_hash",
                        "assurance" => "authentication_assurance",
                        "auth-time" => "auth_time",
                        _ => string.Empty,
                    }
                )
            )
            .ToList();
        if (defect == "participant")
            claims.Add(new Claim("sub", context.ParticipantId.ToString("D")));
        else if (defect == "subject")
            claims.Add(new Claim("external_subject_hash", "short"));
        else if (defect == "auth-time")
            claims.Add(new Claim("auth_time", "not-a-number"));
        controller.HttpContext.User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test"));

        var result = await controller.PrepareHandoffAsync(
            context.RelationshipId,
            new("WEB", "WHATSAPP", 0, "workspace-1", new string('a', 64)),
            CancellationToken.None
        );

        Assert.IsType<BadRequestObjectResult>(result);
    }

    [Theory]
    [InlineData("source")]
    [InlineData("target")]
    [InlineData("same-channel")]
    [InlineData("identity-channel")]
    [InlineData("sequence")]
    [InlineData("context")]
    [InlineData("digest")]
    public async Task HandoffRejectsEveryInvalidRequestBinding(string defect)
    {
        var context = await Wc120FitnessContext.CreateAsync();
        var controller = CreateController(context);
        var request = new HandoffPrepareRequestV1(
            defect == "source" ? "EMAIL" : "WEB",
            defect == "target" ? "EMAIL"
                : defect == "same-channel" ? "WEB"
                : "WHATSAPP",
            defect == "sequence" ? -1 : 0,
            defect == "context" ? " " : "workspace-1",
            defect == "digest" ? "bad" : new string('a', 64)
        );
        if (defect == "identity-channel")
        {
            var claims = controller
                .User.Claims.Where(value => value.Type != "channel")
                .Append(new Claim("channel", "MOBILE"));
            controller.HttpContext.User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test"));
        }

        var result = await controller.PrepareHandoffAsync(
            context.RelationshipId,
            request,
            CancellationToken.None
        );

        Assert.IsType<BadRequestObjectResult>(result);
    }

    [Fact]
    public async Task CanonicalContextProfileContributionAndDataRightsUseSharedOwners()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "INDUCTION");
        var controller = CreateController(context);

        var canonical = Assert.IsType<OkObjectResult>(
            await controller.GetCanonicalConversationAsync(
                context.RelationshipId,
                cancellationToken: CancellationToken.None
            )
        );
        var contexts = Assert.IsType<OkObjectResult>(
            await controller.ListContextsAsync(context.RelationshipId, CancellationToken.None)
        );
        var profile = Assert.IsType<OkObjectResult>(
            await controller.GetProfileAsync(context.RelationshipId, CancellationToken.None)
        );
        Assert.Contains("CurrentSequence", JsonSerializer.Serialize(canonical.Value));
        Assert.Contains("ContextKey", JsonSerializer.Serialize(contexts.Value));
        Assert.Contains("ProfileVersion", JsonSerializer.Serialize(profile.Value));

        var contribution = new ConversationContributionRequestV1(
            "1.0",
            "TEXT",
            "continue",
            null,
            new RegisteredContextHintV1("INDUCTION", null),
            "workspace-1",
            null,
            new string('d', 64)
        );
        Assert.IsType<AcceptedResult>(
            await controller.SubmitContributionAsync(
                context.RelationshipId,
                contribution,
                CancellationToken.None
            )
        );
        Assert.IsType<OkObjectResult>(
            await controller.SubmitContributionAsync(
                context.RelationshipId,
                contribution,
                CancellationToken.None
            )
        );
        controller.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        Assert.IsType<ConflictObjectResult>(
            await controller.SubmitContributionAsync(
                context.RelationshipId,
                contribution with
                {
                    ContextVersion = "stale",
                },
                CancellationToken.None
            )
        );

        Guid executionId;
        Guid messageId;
        Guid observationId;
        long profileVersion;
        await using (var db = context.Conversations.CreateDbContext())
        {
            var message = db.Messages.OrderByDescending(value => value.Sequence).First();
            messageId = message.MessageId;
            var execution = new ConversationExecution
            {
                TenantId = context.TenantId,
                ConversationId = message.ConversationId,
                RelationshipId = context.RelationshipId,
                MessageId = messageId,
            };
            db.Executions.Add(execution);
            var observation = new ConversationContextObservation
            {
                Environment = context.Options.Environment,
                TenantId = context.TenantId,
                RelationshipId = context.RelationshipId,
                Owner = "CUSTOMER",
                SubjectType = "RELATIONSHIP",
                ObservationType = "PREFERENCE",
                SourceType = "CUSTOMER",
                SourceVersion = "profile:1",
                ValueJson = JsonSerializer.Serialize("original"),
                SourceReference = "test",
                SourceDigest = new string('a', 64),
                Revision = 1,
            };
            db.ContextObservations.Add(observation);
            await db.SaveChangesAsync();
            executionId = execution.ExecutionId;
            observationId = observation.ObservationId;
            profileVersion = db.ContextObservations.Max(value => value.Revision);
        }
        var operation = Assert.IsType<OkObjectResult>(
            await controller.GetOperationAsync(
                context.RelationshipId,
                executionId,
                CancellationToken.None
            )
        );
        var states = Assert.IsType<OkObjectResult>(
            await controller.GetMessageStatesAsync(
                context.RelationshipId,
                messageId,
                CancellationToken.None
            )
        );
        Assert.Contains("operationType", JsonSerializer.Serialize(operation.Value));
        Assert.Contains("Delivery", JsonSerializer.Serialize(states.Value));

        var correction = new ContextCorrectionRequestV1(
            observationId,
            "CORRECT",
            JsonSerializer.SerializeToElement("corrected"),
            "customer correction",
            profileVersion,
            new string('e', 64)
        );
        var correctionResult = Assert.IsType<AcceptedResult>(
            await controller.CorrectProfileAsync(
                context.RelationshipId,
                correction,
                CancellationToken.None
            )
        );
        Assert.Contains("ObservationId", JsonSerializer.Serialize(correctionResult.Value));

        controller.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        var dataRight = Assert.IsType<AcceptedResult>(
            await controller.RequestDataRightAsync(
                context.RelationshipId,
                new RequestConversationDataRightV1(
                    "EXPORT",
                    "CONVERSATION",
                    "auth-ref",
                    "customer request",
                    new string('f', 64)
                ),
                CancellationToken.None
            )
        );
        Assert.Contains("OperationId", JsonSerializer.Serialize(dataRight.Value));
        controller.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        Assert.IsAssignableFrom<ObjectResult>(
            await controller.RequestDataRightAsync(
                context.RelationshipId,
                new RequestConversationDataRightV1("INVALID", "INVALID", "", null, "bad"),
                CancellationToken.None
            )
        );

        var inaccessibleRelationship = Guid.NewGuid();
        Assert.IsAssignableFrom<ObjectResult>(
            await controller.GetCanonicalConversationAsync(inaccessibleRelationship)
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await controller.ListContextsAsync(inaccessibleRelationship, CancellationToken.None)
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await controller.GetProfileAsync(inaccessibleRelationship, CancellationToken.None)
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await controller.GetMessageStatesAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                CancellationToken.None
            )
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await controller.CorrectProfileAsync(
                context.RelationshipId,
                correction with
                {
                    CorrectionType = "INVALID",
                },
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task BoundaryRejectsMissingAuthorityDisabledFeatureAndInvalidRequests()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        var unauthorized = CreateController(context, authorized: false);
        var invalidContribution = InvalidContribution();

        var unauthorizedResults = new IActionResult[]
        {
            await unauthorized.GetCanonicalConversationAsync(context.RelationshipId),
            await unauthorized.GetOperationAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                CancellationToken.None
            ),
            await unauthorized.RequestCancellationAsync(
                context.RelationshipId,
                InvalidCancellation(),
                CancellationToken.None
            ),
            await unauthorized.SubmitCommandAsync(
                context.RelationshipId,
                JsonSerializer.SerializeToElement(new { kind = "UNKNOWN" }),
                CancellationToken.None
            ),
            await unauthorized.SubmitContributionAsync(
                context.RelationshipId,
                invalidContribution,
                CancellationToken.None
            ),
            await unauthorized.ListContextsAsync(context.RelationshipId, CancellationToken.None),
            await unauthorized.GetProfileAsync(context.RelationshipId, CancellationToken.None),
            await unauthorized.CorrectProfileAsync(
                context.RelationshipId,
                new ContextCorrectionRequestV1(Guid.NewGuid(), "INVALID", null, null, 0, "bad"),
                CancellationToken.None
            ),
            await unauthorized.PrepareHandoffAsync(
                context.RelationshipId,
                InvalidPrepare(),
                CancellationToken.None
            ),
            await unauthorized.ActivateHandoffAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                InvalidActivate(),
                CancellationToken.None
            ),
            await unauthorized.RevertHandoffAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                InvalidRevert(),
                CancellationToken.None
            ),
            await unauthorized.GetMessageStatesAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                CancellationToken.None
            ),
            await unauthorized.RequestDataRightAsync(
                context.RelationshipId,
                new RequestConversationDataRightV1("INVALID", "INVALID", "", null, "bad"),
                CancellationToken.None
            ),
        };
        Assert.All(unauthorizedResults, result => Assert.IsAssignableFrom<ObjectResult>(result));
        Assert.All(
            unauthorizedResults.Cast<ObjectResult>(),
            result => Assert.Contains("Code", JsonSerializer.Serialize(result.Value))
        );

        context.Options.Enabled = false;
        var disabled = CreateController(context);
        Assert.IsAssignableFrom<ObjectResult>(
            await disabled.GetCanonicalConversationAsync(context.RelationshipId)
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await disabled.GetOperationAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                CancellationToken.None
            )
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await disabled.SubmitContributionAsync(
                context.RelationshipId,
                invalidContribution,
                CancellationToken.None
            )
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await disabled.ListContextsAsync(context.RelationshipId, CancellationToken.None)
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await disabled.GetProfileAsync(context.RelationshipId, CancellationToken.None)
        );

        context.Options.Enabled = true;
        var invalid = CreateController(context);
        Assert.IsType<BadRequestObjectResult>(
            await invalid.RequestCancellationAsync(
                context.RelationshipId,
                InvalidCancellation(),
                CancellationToken.None
            )
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await invalid.SubmitCommandAsync(
                context.RelationshipId,
                JsonSerializer.SerializeToElement(new { kind = "UNKNOWN" }),
                CancellationToken.None
            )
        );
        Assert.IsType<BadRequestObjectResult>(
            await invalid.SubmitContributionAsync(
                context.RelationshipId,
                invalidContribution,
                CancellationToken.None
            )
        );
        Assert.IsType<BadRequestObjectResult>(
            await invalid.PrepareHandoffAsync(
                context.RelationshipId,
                InvalidPrepare(),
                CancellationToken.None
            )
        );
        Assert.IsAssignableFrom<ObjectResult>(
            await invalid.ActivateHandoffAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                InvalidActivate(),
                CancellationToken.None
            )
        );
        Assert.IsType<BadRequestObjectResult>(
            await invalid.RevertHandoffAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                InvalidRevert(),
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task CancellationAndCommandExposeAcceptedReplayAndOperationStates()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        Guid executionId;
        await using (var db = context.Conversations.CreateDbContext())
        {
            var message = db.Messages.Single();
            message.EvidenceRecordId = Guid.NewGuid();
            var execution = new ConversationExecution
            {
                TenantId = context.TenantId,
                ConversationId = message.ConversationId,
                RelationshipId = context.RelationshipId,
                MessageId = message.MessageId,
            };
            db.Executions.Add(execution);
            db.IdempotencyOutcomes.Add(
                new ConversationIdempotencyOutcome
                {
                    TenantId = context.TenantId,
                    RelationshipId = context.RelationshipId,
                    ActorParticipantId = context.ParticipantId,
                    OperationFamily = "SEND",
                    IdempotencyKey = Guid.NewGuid(),
                    RequestHash = new string('a', 64),
                    MessageId = message.MessageId,
                    ExecutionId = execution.ExecutionId,
                }
            );
            await db.SaveChangesAsync();
            executionId = execution.ExecutionId;
        }
        var controller = CreateController(context, coordinator: new CoordinatorStub());
        var cancellation = new CancellationRequestV1(
            executionId,
            "CUSTOMER_REQUEST",
            "workspace-1",
            new string('a', 64)
        );
        Assert.IsType<AcceptedResult>(
            await controller.RequestCancellationAsync(
                context.RelationshipId,
                cancellation,
                CancellationToken.None
            )
        );
        Assert.IsType<OkObjectResult>(
            await controller.RequestCancellationAsync(
                context.RelationshipId,
                cancellation,
                CancellationToken.None
            )
        );
        Assert.IsType<NotFoundObjectResult>(
            await controller.GetOperationAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                CancellationToken.None
            )
        );

        controller.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        var command = JsonSerializer.Deserialize<JsonElement>(
            """
            {
              "schemaVersion": "1.0",
              "kind": "CONFIRM_INDUCTION_ITEM",
              "subjectRef": "requirement-1",
              "expectedWorkspaceVersion": "workspace-1",
              "expectedManifestVersion": "manifest-1"
            }
            """
        );
        var commandAccepted = Assert.IsType<AcceptedResult>(
            await controller.SubmitCommandAsync(
                context.RelationshipId,
                command,
                CancellationToken.None
            )
        );
        Assert.IsType<OkObjectResult>(
            await controller.SubmitCommandAsync(
                context.RelationshipId,
                command,
                CancellationToken.None
            )
        );
        var commandId = Assert.IsType<Guid>(
            commandAccepted
                .Value!.GetType()
                .GetProperty("operationId")!
                .GetValue(commandAccepted.Value)
        );
        Assert.IsType<OkObjectResult>(
            await controller.GetOperationAsync(
                context.RelationshipId,
                commandId,
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task HandoffPrepareActivateAndMissingRevertPreserveContinuityBoundary()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        var sourceConversationId = Guid.NewGuid().ToString("D");
        await using (var db = context.Relationships.CreateDbContext())
        {
            db.ChannelBindings.Add(
                new ChannelBinding
                {
                    TenantId = context.TenantId,
                    RelationshipId = context.RelationshipId,
                    ParticipantId = context.ParticipantId,
                    ParticipantRole = "EMPLOYER",
                    Channel = "WEB",
                    ExternalSubjectHash = new string('a', 64),
                    ConversationId = sourceConversationId,
                    AssuranceLevel = "AAL3_FRESH",
                    Status = "ACTIVE",
                }
            );
            await db.SaveChangesAsync();
        }
        var continuity = new ChannelContinuityService(
            context.Relationships,
            new ConversationConstitutionalGatewayStub(),
            Options.Create(
                new ChannelContinuityOptions
                {
                    EnvelopeHmacKey = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32)),
                }
            )
        );
        var source = CreateController(
            context,
            continuity: continuity,
            conversationId: sourceConversationId
        );
        var prepare = Assert.IsType<ObjectResult>(
            await source.PrepareHandoffAsync(
                context.RelationshipId,
                new HandoffPrepareRequestV1(
                    "WEB",
                    "WHATSAPP",
                    1,
                    "workspace-1",
                    new string('b', 64)
                ),
                CancellationToken.None
            )
        );
        Assert.Equal(201, prepare.StatusCode);
        var receipt = Assert.IsType<HandoffReceiptV1>(prepare.Value);
        Assert.Contains("ExpiresAt", JsonSerializer.Serialize(receipt));
        string checkpointDigest;
        await using (var db = context.Relationships.CreateDbContext())
        {
            checkpointDigest = db
                .ContinuityCheckpoints.Single(value => value.CheckpointId == receipt.HandoffId)
                .ContinuityEnvelopeHash;
        }

        var target = CreateController(
            context,
            continuity: continuity,
            channel: "WHATSAPP",
            conversationId: Guid.NewGuid().ToString("D")
        );
        Assert.IsType<OkObjectResult>(
            await target.ActivateHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                new HandoffActivateRequestV1("auth-ref", checkpointDigest, new string('c', 64)),
                CancellationToken.None
            )
        );
        target.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        target.Request.Headers["X-Correlation-ID"] = Guid.NewGuid().ToString("D");
        Assert.IsType<NotFoundObjectResult>(
            await target.RevertHandoffAsync(
                context.RelationshipId,
                Guid.NewGuid(),
                new HandoffRevertRequestV1(
                    "WEB",
                    new string('d', 64),
                    "UNKNOWN",
                    "OUTCOME_UNKNOWN",
                    new string('e', 64)
                ),
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task PreparedHandoffRevertsOnceAndRejectsChangedSourceOrReplay()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        var conversationId = Guid.NewGuid().ToString("D");
        await using (var db = context.Relationships.CreateDbContext())
        {
            db.ChannelBindings.Add(
                new ChannelBinding
                {
                    TenantId = context.TenantId,
                    RelationshipId = context.RelationshipId,
                    ParticipantId = context.ParticipantId,
                    ParticipantRole = "EMPLOYER",
                    Channel = "WEB",
                    ExternalSubjectHash = new string('a', 64),
                    ConversationId = conversationId,
                    AssuranceLevel = "AAL3_FRESH",
                    Status = "ACTIVE",
                }
            );
            await db.SaveChangesAsync();
        }
        var evidence = new ConversationConstitutionalGatewayStub();
        var continuity = new ChannelContinuityService(
            context.Relationships,
            evidence,
            Options.Create(
                new ChannelContinuityOptions
                {
                    EnvelopeHmacKey = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32)),
                }
            )
        );
        var controller = CreateController(
            context,
            continuity: continuity,
            conversationId: conversationId
        );
        var prepare = Assert.IsType<ObjectResult>(
            await controller.PrepareHandoffAsync(
                context.RelationshipId,
                new("WEB", "WHATSAPP", 1, "workspace-1", new string('b', 64)),
                CancellationToken.None
            )
        );
        Assert.Equal(201, prepare.StatusCode);
        var receipt = Assert.IsType<HandoffReceiptV1>(prepare.Value);
        string digest;
        await using (var db = context.Relationships.CreateDbContext())
            digest = db.ContinuityCheckpoints.Single().ContinuityEnvelopeHash;
        controller.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        controller.Request.Headers["X-Correlation-ID"] = Guid.NewGuid().ToString("D");
        var revert = new HandoffRevertRequestV1(
            "WEB",
            digest,
            "PREPARED",
            "CUSTOMER_CANCELLED",
            new string('c', 64)
        );
        Assert.IsType<ConflictObjectResult>(
            await controller.RevertHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                revert with
                {
                    SourceChannel = "MOBILE",
                },
                CancellationToken.None
            )
        );
        Assert.IsType<ConflictObjectResult>(
            await controller.RevertHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                revert with
                {
                    CheckpointDigest = new string('d', 64),
                },
                CancellationToken.None
            )
        );
        Assert.IsType<ConflictObjectResult>(
            await controller.RevertHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                revert with
                {
                    ReasonCode = "OUTCOME_UNKNOWN",
                },
                CancellationToken.None
            )
        );
        var reverted = Assert.IsType<OkObjectResult>(
            await controller.RevertHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                revert,
                CancellationToken.None
            )
        );
        Assert.Equal("REVERTED", Assert.IsType<HandoffReceiptV1>(reverted.Value).State);
        var replay = Assert.IsType<OkObjectResult>(
            await controller.RevertHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                revert,
                CancellationToken.None
            )
        );
        Assert.Equal("REVERTED", Assert.IsType<HandoffReceiptV1>(replay.Value).State);
        Assert.Equal(2, evidence.CallCount);
        Assert.IsType<ConflictObjectResult>(
            await controller.RevertHandoffAsync(
                context.RelationshipId,
                receipt.HandoffId,
                revert with
                {
                    PayloadDigest = new string('e', 64),
                },
                CancellationToken.None
            )
        );
        await using var verify = context.Relationships.CreateDbContext();
        Assert.Equal("REVERTED", verify.ContinuityCheckpoints.Single().Status);
        Assert.Equal(
            "ACTIVE",
            verify.ChannelBindings.Single(value => value.Channel == "WEB").Status
        );
        Assert.Equal(
            "REVOKED",
            verify.ChannelBindings.Single(value => value.Channel == "WHATSAPP").Status
        );
    }

    // WC232-R005: the neutral route resolves the skill on the server, as WhatsApp does; the context key never names it.
    // covers R01-I06-01-b: the workspace-tab context key forces no journey stage on the customer
    [Fact]
    public async Task ContributionResolvesTheSkillOnTheServerAndIgnoresTheContextKey()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "skill-a");
        var controller = CreateController(context);

        var accepted = await controller.SubmitContributionAsync(
            context.RelationshipId,
            new ConversationContributionRequestV1(
                "1.0",
                "TEXT",
                "I want more enquiries",
                null,
                new RegisteredContextHintV1("INDUCTION", null),
                "workspace-1",
                null,
                new string('e', 64)
            ),
            CancellationToken.None
        );

        Assert.IsType<AcceptedResult>(accepted);
        await using var db = context.Conversations.CreateDbContext();
        var stored = db
            .Messages.Where(value => value.Actor == "CUSTOMER")
            .OrderByDescending(value => value.Sequence)
            .First();
        Assert.Equal("skill-a", stored.SkillId);
    }

    [Fact]
    public async Task ContributionWithoutAnAdmittedSkillAsksForSelectionAndStartsNoWork()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        var controller = CreateController(context);

        var result = await controller.SubmitContributionAsync(
            context.RelationshipId,
            new ConversationContributionRequestV1(
                "1.0",
                "TEXT",
                "I want more enquiries",
                null,
                new RegisteredContextHintV1("CONVERSATION", null),
                "workspace-1",
                null,
                new string('f', 64)
            ),
            CancellationToken.None
        );

        var conflict = Assert.IsType<ConflictObjectResult>(result);
        Assert.Contains("context_ambiguous", JsonSerializer.Serialize(conflict.Value));
    }

    [Fact]
    public async Task ContributionToAStoppedRelationshipIsLockedAndStartsNoExecution()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "skill-a");
        await using (var db = context.Conversations.CreateDbContext())
        {
            db.EmergencyStopLatches.Add(
                new RelationshipEmergencyStopLatch
                {
                    Environment = context.Options.Environment,
                    TenantId = context.TenantId,
                    RelationshipId = context.RelationshipId,
                    StoppedByParticipantId = context.ParticipantId,
                    CorrelationId = Guid.NewGuid(),
                    State = "LATCHED",
                    LatchedAt = DateTimeOffset.UtcNow,
                }
            );
            await db.SaveChangesAsync();
        }
        var controller = CreateController(context);

        var result = await controller.SubmitContributionAsync(
            context.RelationshipId,
            new ConversationContributionRequestV1(
                "1.0",
                "TEXT",
                "I want more enquiries",
                null,
                new RegisteredContextHintV1("INDUCTION", null),
                "workspace-1",
                null,
                new string('9', 64)
            ),
            CancellationToken.None
        );

        var locked = Assert.IsType<ObjectResult>(result);
        Assert.Equal(423, locked.StatusCode);
        var problem = Assert.IsType<CandidateConversationProblemV1>(locked.Value);
        Assert.Equal("stop_active", problem.Code);
        Assert.Equal(423, problem.Status);
        await using var verify = context.Conversations.CreateDbContext();
        Assert.Empty(verify.Executions);
    }

    // covers M07-A08-01: the selected locale reaches the stored content block and the dispatch; an unsupported one stays "und"
    [Theory]
    [InlineData("hi-IN", "hi-IN")]
    [InlineData("xx-IN", "und")]
    [InlineData(null, "und")]
    public async Task ContributionCarriesTheSelectedLocaleToTheMessageAndTheDispatch(
        string? header,
        string expected
    )
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "skill-a");
        var gateway = new ConversationExecutionGatewayStub();
        var controller = CreateController(context, gateway: gateway, locale: header);

        var result = await controller.SubmitContributionAsync(
            context.RelationshipId,
            Contribution(null, null),
            CancellationToken.None
        );

        Assert.IsType<AcceptedResult>(result);
        Assert.Equal(expected, gateway.LastLocale);
        await using var db = context.Conversations.CreateDbContext();
        var stored = db
            .Messages.Where(value => value.Actor == "CUSTOMER")
            .OrderByDescending(value => value.Sequence)
            .First();
        Assert.Contains($"\"language\":\"{expected}\"", stored.ContentJson);
    }

    private static ConversationContributionRequestV1 Contribution(
        string? subject,
        string? version
    ) =>
        new(
            "1.0",
            "TEXT",
            "Please change this",
            null,
            new RegisteredContextHintV1("REVIEW", subject),
            "workspace-1",
            version,
            new string('c', 64)
        );

    private static (RealWorkArtifactService Service, ArtifactView Artifact) ArtifactIn(
        Guid tenantId,
        Guid relationshipId,
        string goal
    )
    {
        var service = new RealWorkArtifactService(
            new InMemoryRealWorkLedger(),
            TimeProvider.System
        );
        var artifact = service.Propose(
            tenantId,
            relationshipId,
            new ArtifactProposal(
                "PLAN",
                JsonDocument.Parse($$"""{"goal":"{{goal}}"}""").RootElement.Clone(),
                "A plan"
            )
        );
        return (service, artifact);
    }

    // covers J05-02: a matching artifact version is verified and recorded in the message's interaction context
    [Fact]
    public async Task ContributionPointingAtTheCurrentArtifactVersionRecordsTheVerifiedSubject()
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "skill-a");
        var (artifacts, artifact) = ArtifactIn(context.TenantId, context.RelationshipId, "leads");
        var controller = CreateController(context, artifacts: artifacts);

        var result = await controller.SubmitContributionAsync(
            context.RelationshipId,
            Contribution(artifact.ArtifactId.ToString("D"), artifact.Version.ToString()),
            CancellationToken.None
        );

        Assert.IsType<AcceptedResult>(result);
        await using var db = context.Conversations.CreateDbContext();
        var stored = db
            .Messages.Where(value => value.Actor == "CUSTOMER")
            .OrderByDescending(value => value.Sequence)
            .First();
        Assert.Contains("\"subjectType\":\"ARTIFACT\"", stored.InteractionContextJson);
        Assert.Contains(artifact.ArtifactId.ToString("D"), stored.InteractionContextJson);
        Assert.Contains("SUBJECT_ARTIFACT", stored.InteractionContextJson);
    }

    // covers J05-02, J05-03: a stale or foreign subject is refused before any execution starts
    [Theory]
    [InlineData("stale")]
    [InlineData("foreign")]
    [InlineData("unknown")]
    public async Task ContributionPointingAtAStaleOrForeignSubjectIsRefusedBeforeAnyExecution(
        string defect
    )
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "skill-a");
        var (artifacts, artifact) = ArtifactIn(
            context.TenantId,
            defect == "foreign" ? Guid.NewGuid() : context.RelationshipId,
            "leads"
        );
        var gateway = new ConversationExecutionGatewayStub();
        var controller = CreateController(context, gateway: gateway, artifacts: artifacts);
        var subject = defect == "unknown" ? Guid.NewGuid() : artifact.ArtifactId;
        var version = defect == "stale" ? "9" : artifact.Version.ToString();

        var result = await controller.SubmitContributionAsync(
            context.RelationshipId,
            Contribution(subject.ToString("D"), version),
            CancellationToken.None
        );

        if (defect == "stale")
        {
            var conflict = Assert.IsType<ConflictObjectResult>(result);
            Assert.Contains("context_stale", JsonSerializer.Serialize(conflict.Value));
        }
        else
        {
            var missing = Assert.IsType<NotFoundObjectResult>(result);
            Assert.Contains("not_accessible", JsonSerializer.Serialize(missing.Value));
        }
        Assert.Equal(0, gateway.StartCount);
        await using var db = context.Conversations.CreateDbContext();
        Assert.Empty(db.Executions);
    }

    // covers J05-02: no pointed subject, or one that is not a server-held item, keeps the existing behaviour
    [Theory]
    [InlineData(null, null)]
    [InlineData("tile-12", "output-3")]
    public async Task ContributionWithoutAServerHeldSubjectBehavesAsBefore(
        string? subject,
        string? version
    )
    {
        var context = await Wc120FitnessContext.CreateAsync();
        await context.SeedConversationAsync(("WEB", "start"));
        await SeedAcceptedSkillAsync(context, "skill-a");
        var controller = CreateController(context);

        var result = await controller.SubmitContributionAsync(
            context.RelationshipId,
            Contribution(subject, version),
            CancellationToken.None
        );

        Assert.IsType<AcceptedResult>(result);
        await using var db = context.Conversations.CreateDbContext();
        var stored = db
            .Messages.Where(value => value.Actor == "CUSTOMER")
            .OrderByDescending(value => value.Sequence)
            .First();
        Assert.DoesNotContain("SUBJECT_", stored.InteractionContextJson);
    }

    private static async Task SeedAcceptedSkillAsync(Wc120FitnessContext context, string skillId)
    {
        await using var db = context.Relationships.CreateDbContext();
        db.RelationshipSkillConfigurations.Add(
            new RelationshipSkillConfiguration
            {
                TenantId = context.TenantId,
                RelationshipId = context.RelationshipId,
                SkillId = skillId,
                SkillVersion = "1.0",
                Status = "ACCEPTED",
                AuthorityState = "GRANTED",
            }
        );
        await db.SaveChangesAsync();
    }

    private static ChannelNeutralConversationController CreateController(
        Wc120FitnessContext context,
        bool authorized = true,
        IEmploymentCommandCoordinator? coordinator = null,
        ChannelContinuityService? continuity = null,
        string channel = "WEB",
        string? conversationId = null,
        ConversationExecutionGatewayStub? gateway = null,
        RealWorkArtifactService? artifacts = null,
        string? locale = null
    )
    {
        var conversation = new ConversationService(
            context.Conversations,
            context.Relationships,
            new ConversationConstitutionalGatewayStub(),
            gateway ?? new ConversationExecutionGatewayStub(),
            new OperationalMandateResolverStub(),
            new ConversationCursorCodec(
                Options.Create(
                    new ConversationCursorOptions
                    {
                        HmacKey = "wc120-controller-test-key-at-least-32-characters",
                    }
                )
            ),
            context.StopFence,
            context.Profiles,
            Options.Create(context.Options)
        );
        var controller = new ChannelNeutralConversationController(
            conversation,
            context.Profiles,
            null!,
            context.Employment,
            coordinator!,
            context.StopFence,
            continuity!,
            Options.Create(context.Options),
            context.Relationships,
            artifacts
        );
        var httpContext = new DefaultHttpContext();
        if (authorized)
        {
            httpContext.Items[TenantIsolationMiddleware.TenantIdItemKey] =
                context.TenantId.ToString("D");
            httpContext.User = new ClaimsPrincipal(
                new ClaimsIdentity(
                    new[]
                    {
                        new Claim("participant_id", context.ParticipantId.ToString("D")),
                        new Claim("authentication_assurance", "AAL3_FRESH"),
                        new Claim(
                            "auth_time",
                            DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString()
                        ),
                        new Claim("authentication_reference", "auth-ref"),
                        new Claim("channel", channel),
                        new Claim(
                            "conversation_id",
                            conversationId ?? Guid.NewGuid().ToString("D")
                        ),
                        new Claim("external_subject_hash", new string('a', 64)),
                    },
                    "test"
                )
            );
        }
        httpContext.Request.Headers["Idempotency-Key"] = Guid.NewGuid().ToString("D");
        httpContext.Request.Headers["X-Correlation-ID"] = Guid.NewGuid().ToString("D");
        if (locale is not null)
            httpContext.Request.Headers["X-Customer-Locale"] = locale;
        controller.ControllerContext = new ControllerContext { HttpContext = httpContext };
        return controller;
    }

    private static CancellationRequestV1 InvalidCancellation() =>
        new(Guid.NewGuid(), "", "", "bad");

    private static ConversationContributionRequestV1 InvalidContribution() =>
        new("0", "UNKNOWN", null, null, null, "", null, "bad");

    private static HandoffPrepareRequestV1 InvalidPrepare() => new("WEB", "WEB", -1, "", "bad");

    private static HandoffActivateRequestV1 InvalidActivate() => new("", "bad", "bad");

    private static HandoffRevertRequestV1 InvalidRevert() =>
        new("INVALID", "bad", "INVALID", "INVALID", "bad");

    private sealed class CoordinatorStub : IEmploymentCommandCoordinator
    {
        public Task CoordinateAsync(
            EmploymentCommandCoordinationContext context,
            CancellationToken cancellationToken
        ) => Task.CompletedTask;
    }
}
