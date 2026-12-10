// Implements: work-contracts/WC-212-skill-engine.md WC212-R051 (publish) and the Founder-only kill switch story
// constitutional_basis: C-023, C-059, C-063

using System.Security.Claims;
using System.Text.Json;
using FluentAssertions;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class WC212AdminControllerTests
{
    private sealed class Store : IKillSwitchStore
    {
        public List<KillSwitchChange> Changes { get; } = [];

        public Task AppendAsync(KillSwitchChange change, CancellationToken ct)
        {
            Changes.Add(change);
            return Task.CompletedTask;
        }

        public Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct) =>
            Task.FromResult(
                Changes
                    .LastOrDefault(c =>
                        c.SkillId == skillId
                        && (c.RelationshipId is null || c.RelationshipId == relationshipId)
                    )
                    ?.Held
                    ?? false
            );
    }

    private sealed class Evidence(bool available = true) : IKillSwitchEvidence
    {
        public List<(string Subject, string Skill, bool Held)> Recorded { get; } = [];

        public Task<Guid> RecordAsync(
            string subject,
            string skillId,
            Guid? relationshipId,
            bool held,
            string reason,
            CancellationToken ct
        )
        {
            if (!available)
                throw new KillSwitchEvidenceUnavailableException();
            Recorded.Add((subject, skillId, held));
            return Task.FromResult(Guid.Parse("00000000-0000-0000-0000-0000000000e1"));
        }
    }

    private static HttpContext Http(string? role, bool stepUp)
    {
        var claims = new List<Claim> { new("participant_id", "founder-1") };
        if (role is not null)
            claims.Add(new("participant_role", role));
        if (stepUp)
        {
            claims.Add(new("amr", "mfa"));
            claims.Add(new("acr", "2"));
            claims.Add(
                new(
                    "auth_time",
                    DateTimeOffset.UtcNow.AddMinutes(-1).ToUnixTimeSeconds().ToString()
                )
            );
        }
        return new DefaultHttpContext
        {
            User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test")),
        };
    }

    private static (
        SkillKillSwitchAdminController Controller,
        Store Store,
        Evidence Evidence
    ) KillSwitch(string? role, bool stepUp, bool evidence = true)
    {
        var store = new Store();
        var recorded = new Evidence(evidence);
        var service = new KillSwitchService(store, recorded, TimeProvider.System);
        var controller = new SkillKillSwitchAdminController(
            service,
            NullLogger<SkillKillSwitchAdminController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = Http(role, stepUp) },
        };
        return (controller, store, recorded);
    }

    private static int StatusOf(IActionResult result) =>
        result switch
        {
            ContentResult content => content.StatusCode!.Value,
            StatusCodeResult code => code.StatusCode,
            ObjectResult value => value.StatusCode ?? 200,
            _ => 200,
        };

    private static readonly SetKillSwitchRequest Request = new(
        "CUSTOMER_PROFILING",
        null,
        true,
        "pause while we check"
    );

    [Fact]
    public async Task OnlyTheFounderWithAFreshStepUpCanToggleAndEveryToggleRecordsEvidenceFirst()
    {
        var (nonFounder, noStore, _) = KillSwitch("staff", true);
        StatusOf(await nonFounder.SetAsync(Request, default)).Should().Be(403);
        var (noStepUp, _, _) = KillSwitch(PlatformRoles.Founder, false);
        var refused = await noStepUp.SetAsync(Request, default);
        JsonDocument
            .Parse(((ContentResult)refused).Content!)
            .RootElement.GetProperty("code")
            .GetString()
            .Should()
            .Be("KILL_SWITCH_STEP_UP_REQUIRED");
        noStore.Changes.Should().BeEmpty();

        var (founder, store, evidence) = KillSwitch(PlatformRoles.Founder, true);
        StatusOf(await founder.SetAsync(Request, default)).Should().Be(200);
        evidence
            .Recorded.Should()
            .ContainSingle()
            .Which.Should()
            .Be(("founder-1", "CUSTOMER_PROFILING", true));
        store
            .Changes.Should()
            .ContainSingle()
            .Which.EvidenceId.Should()
            .Be(Guid.Parse("00000000-0000-0000-0000-0000000000e1"));
    }

    [Fact]
    public async Task WithoutEvidenceTheSwitchDoesNotChange()
    {
        var (founder, store, _) = KillSwitch(PlatformRoles.Founder, true, evidence: false);
        StatusOf(await founder.SetAsync(Request, default)).Should().Be(503);
        store.Changes.Should().BeEmpty();
    }

    [Fact]
    public async Task AnInvalidSkillIdOrAShortReasonIsRefusedAndTheStateIsReadBack()
    {
        var (founder, store, _) = KillSwitch(PlatformRoles.Founder, true);
        StatusOf(await founder.SetAsync(Request with { SkillId = "not valid" }, default))
            .Should()
            .Be(400);
        StatusOf(await founder.SetAsync(Request with { Reason = "x" }, default)).Should().Be(400);
        store.Changes.Should().BeEmpty();
        await founder.SetAsync(Request, default);
        var read = await founder.GetAsync("CUSTOMER_PROFILING", Guid.NewGuid(), default);
        JsonSerializer.Serialize(((OkObjectResult)read).Value).Should().Contain("\"held\":true");
    }

    private sealed class Layers : IPromptLayerStore
    {
        public List<PromptLayer> Items { get; } = [];

        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult(Items.FirstOrDefault(l => l.Name == name && l.Version == version));

        public Task<PromptLayer?> FindByIdAsync(Guid layerId, CancellationToken ct) =>
            Task.FromResult(Items.FirstOrDefault(l => l.LayerId == layerId));

        public Task<PromptLayer?> CurrentPublishedAsync(string layer, CancellationToken ct) =>
            Task.FromResult(Items.LastOrDefault(l => l.Layer == layer && l.Status == "PUBLISHED"));

        public Task<int> NextVersionAsync(string name, CancellationToken ct) =>
            Task.FromResult(Items.Count(l => l.Name == name) + 1);

        public Task AddDraftAsync(PromptLayer layer, CancellationToken ct)
        {
            Items.Add(layer);
            return Task.CompletedTask;
        }

        public Task MarkPublishedAsync(Guid layerId, CancellationToken ct) =>
            Move(layerId, "PUBLISHED");

        public Task MarkRetiredAsync(Guid layerId, CancellationToken ct) =>
            Move(layerId, "RETIRED");

        public Task<ReplayReport?> LatestReplayAsync(Guid layerId, CancellationToken ct) =>
            Task.FromResult<ReplayReport?>(null);

        public Task AddReplayAsync(Guid layerId, ReplayReport report, CancellationToken ct) =>
            Task.CompletedTask;

        private Task Move(Guid id, string status)
        {
            var i = Items.FindIndex(l => l.LayerId == id);
            Items[i] = Items[i] with { Status = status };
            return Task.CompletedTask;
        }
    }

    private static (PromptLayerAdminController Controller, Layers Layers) Prompts(
        string? role,
        bool stepUp
    )
    {
        var layers = new Layers();
        return (
            new PromptLayerAdminController(new PromptLayerService(layers), layers)
            {
                ControllerContext = new ControllerContext { HttpContext = Http(role, stepUp) },
            },
            layers
        );
    }

    [Fact]
    public async Task PromptLayersAreFounderOnlyAndPublishNeedsAPassingReplay()
    {
        var (other, _) = Prompts("staff", true);
        StatusOf(await other.DraftAsync(new("L4", "skill.profiling", "text"), default))
            .Should()
            .Be(403);
        var (founder, layers) = Prompts(PlatformRoles.Founder, true);
        StatusOf(await founder.DraftAsync(new("L9", "skill.profiling", "text"), default))
            .Should()
            .Be(400);
        StatusOf(
                await founder.DraftAsync(
                    new("L4", "skill.profiling", "api_" + "key=" + "abcdef123456"),
                    default
                )
            )
            .Should()
            .Be(422);
        var created = await founder.DraftAsync(new("L4", "skill.profiling", "text"), default);
        StatusOf(created).Should().Be(201);
        var id = layers.Items.Single().LayerId;
        StatusOf(
                await founder.PublishAsync(id, new("sha256:" + new string('a', 64), false), default)
            )
            .Should()
            .Be(422);
        layers.Items.Single().Status.Should().Be("DRAFT");
        StatusOf(
                await founder.PublishAsync(id, new("sha256:" + new string('a', 64), true), default)
            )
            .Should()
            .Be(200);
        StatusOf(
                await founder.PublishAsync(id, new("sha256:" + new string('a', 64), true), default)
            )
            .Should()
            .Be(409);
        StatusOf(await founder.RetireAsync(id, default)).Should().Be(204);
        layers.Items.Single().Status.Should().Be("RETIRED");
        StatusOf(await founder.GetAsync("skill.profiling", 1, default)).Should().Be(200);
        StatusOf(await founder.GetAsync("skill.profiling", 9, default)).Should().Be(404);
    }
}
