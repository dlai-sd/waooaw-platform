// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2, §7 T9-10, T9-12 (WC220-R061, WC220-R060)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AiNativeTrial;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AiNativeTrial;

public sealed class WorkspaceOutputsTests
{
    private const string Fallback = """[{"type":"TEXT","data":{"text":"2 of 12 pieces are in place."}}]""";

    private static string Puzzle(string outputId, string phase = "OPEN") =>
        $$"""{"outputId":"{{outputId}}","componentId":"induction.puzzle","componentKind":"PUZZLE","kindVersion":1,"data":{"phase":"{{phase}}","pieces":[]},"fallback":{{Fallback}}}""";

    private static ChannelCapabilities Capabilities(string header) =>
        ChannelCapabilities.Parse(header) ?? throw new InvalidOperationException("header rejected");

    private static ConversationOutputDeclaration Row(
        Guid tenantId,
        Guid relationshipId,
        string declaration,
        long sequence,
        DateTimeOffset declaredAt,
        string componentId = "induction.puzzle",
        string componentKind = "PUZZLE"
    ) =>
        new()
        {
            TenantId = tenantId,
            RelationshipId = relationshipId,
            ConversationId = Guid.NewGuid(),
            ExecutionId = Guid.NewGuid(),
            Sequence = sequence,
            OutputId = JsonDocument.Parse(declaration).RootElement.GetProperty("outputId").GetString()!,
            ComponentId = componentId,
            ComponentKind = componentKind,
            KindVersion = 1,
            DeclarationJson = declaration,
            FallbackJson = Fallback,
            DeclaredAt = declaredAt,
        };

    private static string Goals(string outputId, string stage) =>
        $$"""{"outputId":"{{outputId}}","componentId":"OUR_GOALS","componentKind":"GOALS","kindVersion":1,"state":"DRAFT","data":{"stage":"{{stage}}","goals":[{"goalId":"g_enquiries","locked":false}]},"fallback":{{Fallback}}}""";

    private static async Task<(WorkspaceOutputsService Service, ConversationFitnessDbFactory Store)> ServiceAsync(
        params ConversationOutputDeclaration[] rows
    )
    {
        var store = new ConversationFitnessDbFactory(Guid.NewGuid().ToString("N"));
        await using (var db = store.CreateDbContext())
        {
            db.OutputDeclarations.AddRange(rows);
            await db.SaveChangesAsync();
        }
        return (new WorkspaceOutputsService(store, TimeProvider.System), store);
    }

    [Theory]
    [InlineData("channel=WEB;blocks=TEXT:1;outputs=PUZZLE:1", true)]
    [InlineData("channel=WEB;blocks=TEXT:1", false)]
    [InlineData("channel=WEB", false)]
    public void OutputsAreNegotiatedOnlyWhenTheHeaderNamesThem(string header, bool supported) =>
        Assert.Equal(supported, Capabilities(header).SupportsOutput("PUZZLE", 1));

    [Theory]
    [InlineData("channel=WEB;outputs=puzzle:1")]
    [InlineData("channel=WEB;outputs=PUZZLE:0")]
    [InlineData("channel=WEB;outputs=PUZZLE")]
    public void MalformedOutputsAreRefused(string header) =>
        Assert.Null(ChannelCapabilities.Parse(header));

    [Fact]
    public async Task ACapableClientGetsTheDeclarationAndAnOlderOneIsReplaced()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var now = DateTimeOffset.UtcNow;
        var (service, _) = await ServiceAsync(
            Row(tenantId, relationshipId, Puzzle("out_old"), 1, now.AddMinutes(-2)),
            Row(tenantId, relationshipId, Puzzle("out_new"), 1, now.AddMinutes(-1))
        );

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;outputs=PUZZLE:1"),
            CancellationToken.None
        );

        var output = Assert.Single(view.Outputs);
        Assert.Equal("out_new", output.GetProperty("outputId").GetString());
        Assert.Empty(view.Fallback);
    }

    [Fact]
    public async Task AClientWithoutTheCapabilityGetsTheFallbackBlocksInstead()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var (service, _) = await ServiceAsync(
            Row(tenantId, relationshipId, Puzzle("out_1"), 1, DateTimeOffset.UtcNow)
        );

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;blocks=TEXT:1"),
            CancellationToken.None
        );

        Assert.Empty(view.Outputs);
        Assert.Equal("TEXT", Assert.Single(view.Fallback).GetProperty("type").GetString());
    }

    [Fact]
    public async Task OtherTenantsAndRelationshipsAreNeverRead()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var (service, _) = await ServiceAsync(
            Row(Guid.NewGuid(), relationshipId, Puzzle("out_other_tenant"), 1, DateTimeOffset.UtcNow),
            Row(tenantId, Guid.NewGuid(), Puzzle("out_other_relationship"), 1, DateTimeOffset.UtcNow)
        );

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;outputs=PUZZLE:1"),
            CancellationToken.None
        );

        Assert.Empty(view.Outputs);
        Assert.Empty(view.Fallback);
    }

    [Fact]
    public async Task WithNoDeliveredStateTheTabsAreOpenOpenLocked()
    {
        var (service, _) = await ServiceAsync();

        var view = await service.ReadAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            Capabilities("channel=WEB;outputs=PUZZLE:1"),
            CancellationToken.None
        );

        Assert.Equal(new WorkspaceTabFacts("OPEN", "OPEN", "LOCKED"), view.Tabs);
        Assert.Equal(view.Tabs, service.Closed().Tabs);
    }

    [Fact]
    public async Task ADonePuzzleApprovesTheInductionButOperationsStayLockedUntilGoalsAreConfirmed()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var (service, _) = await ServiceAsync(
            Row(tenantId, relationshipId, Puzzle("out_done", "DONE"), 1, DateTimeOffset.UtcNow)
        );

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;outputs=PUZZLE:1"),
            CancellationToken.None
        );

        Assert.Equal(new WorkspaceTabFacts("APPROVED", "OPEN", "LOCKED"), view.Tabs);
    }

    [Fact]
    public async Task AConfirmedGoalsDeclarationConfirmsTheGoalsTabAndOpensOperationsWithoutAVerifiedDecision()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var (service, _) = await ServiceAsync(
            Row(tenantId, relationshipId, Puzzle("out_done", "DONE"), 1, DateTimeOffset.UtcNow),
            Row(tenantId, relationshipId, Goals("out_goals", "CONFIRMED"), 2, DateTimeOffset.UtcNow, "OUR_GOALS", "GOALS")
        );

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;outputs=PUZZLE:1,GOALS:1"),
            CancellationToken.None
        );

        Assert.Equal(new WorkspaceTabFacts("APPROVED", "CONFIRMED", "READY"), view.Tabs);
        Assert.Contains(view.Outputs, output => output.GetProperty("componentKind").GetString() == "GOALS");
    }

    [Fact]
    public async Task ProposedGoalsDoNotConfirmTheGoalsTabAndAClientWithoutTheCapabilityGetsTheFallback()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var (service, _) = await ServiceAsync(
            Row(tenantId, relationshipId, Puzzle("out_done", "DONE"), 1, DateTimeOffset.UtcNow),
            Row(tenantId, relationshipId, Goals("out_goals", "PROPOSED"), 2, DateTimeOffset.UtcNow, "OUR_GOALS", "GOALS")
        );

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;outputs=PUZZLE:1"),
            CancellationToken.None
        );

        Assert.Equal(new WorkspaceTabFacts("APPROVED", "OPEN", "LOCKED"), view.Tabs);
        Assert.DoesNotContain(view.Outputs, output => output.GetProperty("componentKind").GetString() == "GOALS");
        Assert.Equal("TEXT", Assert.Single(view.Fallback).GetProperty("type").GetString());
    }

    [Fact]
    public void OperationsOpenOnlyWhenTheInductionIsApprovedAndTheGoalsAreConfirmed()
    {
        Assert.Equal("LOCKED", WorkspaceTabFacts.Of(true, false).Operations);
        Assert.Equal("LOCKED", WorkspaceTabFacts.Of(false, true).Operations);
        Assert.Equal(new WorkspaceTabFacts("APPROVED", "CONFIRMED", "READY"), WorkspaceTabFacts.Of(true, true));
    }

    [Theory]
    [InlineData("fee", true)]
    [InlineData("Fee.1-b_2", true)]
    [InlineData("", false)]
    [InlineData("has space", false)]
    [InlineData("a/b", false)]
    public void APointedPieceIdIsABoundedPlainId(string id, bool valid) =>
        Assert.Equal(valid, ConversationInputContract.IsPieceId(id));

    [Fact]
    public void APointedPieceIdLongerThanSixtyFourCharactersIsRefused() =>
        Assert.False(ConversationInputContract.IsPieceId(new string('a', 65)));

    [Fact]
    public void TheActiveTabStaysOutOfTheRequestHashWhenAbsentAndIsSerialisedWhenSent()
    {
        var request = new SendConversationMessageRequestV1(
            "1.0",
            Guid.NewGuid(),
            "SKILL",
            [new("1.0", "TEXT", "hello")],
            "en"
        );
        var web = new JsonSerializerOptions(JsonSerializerDefaults.Web);

        Assert.DoesNotContain("activeTab", JsonSerializer.Serialize(request, web), StringComparison.OrdinalIgnoreCase);
        Assert.Contains("\"activeTab\":\"GOALS\"", JsonSerializer.Serialize(request with { ActiveTab = "GOALS" }, web));
    }

    [Fact]
    public async Task TheLatestDeclarationOfEveryComponentIsReadEvenWhenOneComponentDeclaresOften()
    {
        var tenantId = Guid.NewGuid();
        var relationshipId = Guid.NewGuid();
        var start = DateTimeOffset.UtcNow.AddMinutes(-120);
        var rows = new List<ConversationOutputDeclaration>
        {
            Row(tenantId, relationshipId, Goals("out_goals", "PROPOSED"), 1, start, "OUR_GOALS", "GOALS"),
            Row(tenantId, relationshipId, Declaration("out_profile", "OUR_BUSINESS_PROFILE", "PROFILE", "WAITING_ON_YOU", """{"state":"NOT_READY"}"""), 2, start.AddSeconds(1), "OUR_BUSINESS_PROFILE", "PROFILE"),
            Row(tenantId, relationshipId, Declaration("out_plan", "OUR_90_DAYS", "PLAN", "DRAFT", """{"locked":false}"""), 3, start.AddSeconds(2), "OUR_90_DAYS", "PLAN"),
            Row(tenantId, relationshipId, Declaration("out_preview", "OUR_FIRST_WEEK", "PREVIEW", "PREVIEW", """{"published":false,"consumesUnit":false}"""), 4, start.AddSeconds(3), "OUR_FIRST_WEEK", "PREVIEW"),
        };
        for (var turn = 0; turn < 80; turn++)
            rows.Add(Row(tenantId, relationshipId, Puzzle($"out_puzzle_{turn}"), 10 + turn, start.AddSeconds(10 + turn), "OUR_BUSINESS_PUZZLE"));
        var (service, _) = await ServiceAsync([.. rows]);

        var view = await service.ReadAsync(
            tenantId,
            relationshipId,
            Capabilities("channel=WEB;outputs=PUZZLE:1,GOALS:1,PROFILE:1,PLAN:1,PREVIEW:1"),
            CancellationToken.None
        );

        Assert.Equal(
            ["GOALS", "PROFILE", "PLAN", "PREVIEW", "PUZZLE"],
            view.Outputs.Select(output => output.GetProperty("componentKind").GetString()!).ToArray()
        );
        Assert.Equal("out_puzzle_79", view.Outputs[^1].GetProperty("outputId").GetString());
    }

    [Fact]
    public void ThePointerRowIsDeclaredAsDependingOnItsMessageSoTheMessageIsAlwaysSavedFirst()
    {
        // The database holds a foreign key from the pointer row to the message row. If the model does not declare it, the two rows saved
        // together can be written in the wrong order and the send fails with a 23503 foreign key violation (seen live on Demo, 2026-12-19).
        using var db = new ConversationFitnessDbFactory(Guid.NewGuid().ToString("N")).CreateDbContext();
        var pointer = db.Model.FindEntityType(typeof(ConversationMessagePointer))!;

        var foreignKey = Assert.Single(pointer.GetForeignKeys());

        Assert.Equal(typeof(ConversationMessage), foreignKey.PrincipalEntityType.ClrType);
        Assert.Equal(
            [nameof(ConversationMessagePointer.MessageId)],
            foreignKey.Properties.Select(property => property.Name)
        );
    }

    [Fact]
    public void WithNoEmploymentServiceTheInductionIsNotApproved() =>
        Assert.False(WorkspaceOutputsService.InductionIsReady(null, Guid.NewGuid(), Guid.NewGuid()));

    private static string Declaration(string outputId, string componentId, string kind, string state, string data) =>
        $$"""{"outputId":"{{outputId}}","componentId":"{{componentId}}","componentKind":"{{kind}}","kindVersion":1,"state":"{{state}}","data":{{data}},"fallback":{{Fallback}}}""";

    [Fact]
    public void ThePointedPieceStaysOutOfTheRequestHashWhenAbsent()
    {
        var request = new SendConversationMessageRequestV1(
            "1.0",
            Guid.NewGuid(),
            "SKILL",
            [new("1.0", "TEXT", "hello")],
            "en"
        );

        Assert.DoesNotContain(
            "pointedPieceId",
            JsonSerializer.Serialize(request, new JsonSerializerOptions(JsonSerializerDefaults.Web)),
            StringComparison.OrdinalIgnoreCase
        );
        Assert.Contains(
            "pointedPieceId",
            JsonSerializer.Serialize(
                request with
                {
                    PointedPieceId = "fee",
                },
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
    }

    private static async Task<(RelationshipWorkspaceOutputsController Controller, Guid TenantId, Guid ParticipantId, Guid RelationshipId)> ControllerAsync(
        bool switchOn,
        string? capabilities = "channel=WEB;outputs=PUZZLE:1"
    )
    {
        var relationships = new EmploymentRelationshipService(
            new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N")),
            new RecordingRelationshipConstitutionalGateway(),
            NullLogger<EmploymentRelationshipService>.Instance
        );
        var tenantId = Guid.NewGuid();
        var participantId = Guid.NewGuid();
        var admitted = await relationships.AdmitAsync(
            tenantId,
            participantId,
            Guid.NewGuid(),
            "NEUTRAL",
            Guid.NewGuid(),
            CancellationToken.None
        );
        var relationshipId = admitted.Relationship.RelationshipId;
        var (service, _) = await ServiceAsync(
            Row(tenantId, relationshipId, Puzzle("out_1"), 1, DateTimeOffset.UtcNow)
        );
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                switchOn ? new Dictionary<string, string?> { ["AiNativeTrial:UiEnabled"] = "true" } : []
            )
            .Build();
        var http = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                new ClaimsIdentity(
                    [
                        new Claim("participant_id", participantId.ToString()),
                        new Claim("correlation_id", Guid.NewGuid().ToString()),
                    ],
                    "Test"
                )
            ),
        };
        http.Items[TenantIsolationMiddleware.TenantIdItemKey] = tenantId.ToString();
        if (capabilities is not null)
            http.Request.Headers[ChannelCapabilities.HeaderName] = capabilities;
        var controller = new RelationshipWorkspaceOutputsController(relationships, service, configuration)
        {
            ControllerContext = new ControllerContext { HttpContext = http },
        };
        return (controller, tenantId, participantId, relationshipId);
    }

    private static JsonElement Body(IActionResult result) =>
        JsonSerializer.SerializeToElement(Assert.IsType<OkObjectResult>(result).Value);

    [Fact]
    public async Task WithTheSwitchOffTheRouteAnswersClosedAndNothingIsDrawn()
    {
        var (controller, _, _, relationshipId) = await ControllerAsync(switchOn: false);

        var body = Body(await controller.GetOutputsAsync(relationshipId, CancellationToken.None));

        Assert.False(body.GetProperty("switchOn").GetBoolean());
        Assert.Equal(0, body.GetProperty("outputs").GetArrayLength());
        Assert.Equal("OPEN", body.GetProperty("tabs").GetProperty("induct").GetString());
        Assert.Equal("OPEN", body.GetProperty("tabs").GetProperty("goals").GetString());
        Assert.Equal("LOCKED", body.GetProperty("tabs").GetProperty("operations").GetString());
    }

    [Fact]
    public async Task WithTheSwitchOnTheRouteReturnsOutputsTabsAndTheTime()
    {
        var (controller, _, _, relationshipId) = await ControllerAsync(switchOn: true);

        var body = Body(await controller.GetOutputsAsync(relationshipId, CancellationToken.None));

        Assert.True(body.GetProperty("switchOn").GetBoolean());
        Assert.Equal(
            "PUZZLE",
            body.GetProperty("outputs")[0].GetProperty("componentKind").GetString()
        );
        Assert.Equal("LOCKED", body.GetProperty("tabs").GetProperty("operations").GetString());
        Assert.True(body.TryGetProperty("asOf", out _));
        Assert.Equal(JsonValueKind.Null, body.GetProperty("sources").ValueKind);
        Assert.Equal(JsonValueKind.Null, body.GetProperty("offerConnection").ValueKind);
        Assert.Equal("no-store", controller.Response.Headers.CacheControl.ToString());
    }

    [Fact]
    public async Task ARelationshipTheCallerDoesNotBelongToIsNotAccessible()
    {
        var (controller, _, _, _) = await ControllerAsync(switchOn: true);

        var result = await controller.GetOutputsAsync(Guid.NewGuid(), CancellationToken.None);

        Assert.Equal(404, Assert.IsType<ObjectResult>(result).StatusCode);
    }

    [Fact]
    public async Task ABrokenCapabilityHeaderIsRefused()
    {
        var (controller, _, _, relationshipId) = await ControllerAsync(
            switchOn: true,
            "channel=WEB;outputs=puzzle:1"
        );

        var result = await controller.GetOutputsAsync(relationshipId, CancellationToken.None);

        Assert.Equal(400, Assert.IsType<ObjectResult>(result).StatusCode);
    }
}
