// Implements: work-contracts/WC-212-skill-engine.md WC212-R051, WC212-R059, WC212-R067
// constitutional_basis: C-023, C-059, C-062, C-063

using FluentAssertions;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class PromptLayerTests
{
    private sealed class FakeStore : IPromptLayerStore
    {
        public List<PromptLayer> Layers { get; } = [];
        public List<(Guid Id, ReplayReport Report)> Reports { get; } = [];

        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult(Layers.FirstOrDefault(l => l.Name == name && l.Version == version));

        public Task<PromptLayer?> FindByIdAsync(Guid layerId, CancellationToken ct) =>
            Task.FromResult(Layers.FirstOrDefault(l => l.LayerId == layerId));

        public Task<PromptLayer?> CurrentPublishedAsync(string layer, CancellationToken ct) =>
            Task.FromResult(Layers.LastOrDefault(l => l.Layer == layer && l.Status == "PUBLISHED"));

        public Task<int> NextVersionAsync(string name, CancellationToken ct) =>
            Task.FromResult(
                Layers.Where(l => l.Name == name).Select(l => l.Version).DefaultIfEmpty(0).Max() + 1
            );

        public Task AddDraftAsync(PromptLayer layer, CancellationToken ct)
        {
            Layers.Add(layer);
            return Task.CompletedTask;
        }

        public Task MarkPublishedAsync(Guid layerId, CancellationToken ct) =>
            Move(layerId, "PUBLISHED");

        public Task MarkRetiredAsync(Guid layerId, CancellationToken ct) =>
            Move(layerId, "RETIRED");

        public Task<ReplayReport?> LatestReplayAsync(Guid layerId, CancellationToken ct) =>
            Task.FromResult(
                Reports
                    .Where(r => r.Id == layerId)
                    .Select(r => (ReplayReport?)r.Report)
                    .LastOrDefault()
            );

        public Task AddReplayAsync(Guid layerId, ReplayReport report, CancellationToken ct)
        {
            Reports.Add((layerId, report));
            return Task.CompletedTask;
        }

        private Task Move(Guid id, string status)
        {
            var index = Layers.FindIndex(l => l.LayerId == id);
            Layers[index] = Layers[index] with { Status = status };
            return Task.CompletedTask;
        }
    }

    private static readonly ReplayReport Passed = new("sha256:" + new string('a', 64), true);

    private static async Task<(FakeStore Store, PromptLayerService Service)> SeededAsync()
    {
        var store = new FakeStore();
        var service = new PromptLayerService(store);
        foreach (
            var (layer, name) in new[]
            {
                ("L1", "house.rules"),
                ("L2", "tone.core"),
                ("L3", "domain.marketing"),
                ("L4", "skill.profiling"),
            }
        )
        {
            var draft = await service.DraftAsync(
                layer,
                name,
                $"text of {name}",
                "founder-1",
                default
            );
            await service.PublishAsync(draft.LayerId, Passed, default);
        }
        return (store, service);
    }

    [Fact]
    public async Task Compose_Joins_Pinned_Layers_And_Digest_Changes_With_Any_Version()
    {
        var (store, service) = await SeededAsync();
        var composer = new PromptComposer(store);
        var pins = new PromptLayerPins(null, null, "domain.marketing@1", "skill.profiling@1");

        var first = await composer.ComposeAsync(pins, default);
        first
            .PromptVersion.Should()
            .Be("house.rules@1,tone.core@1,domain.marketing@1,skill.profiling@1");

        var second = await service.DraftAsync(
            "L4",
            "skill.profiling",
            "text two",
            "founder-1",
            default
        );
        await service.PublishAsync(second.LayerId, Passed, default);
        var next = await composer.ComposeAsync(pins with { L4 = "skill.profiling@2" }, default);
        next.PromptDigest.Should().NotBe(first.PromptDigest);
        (await composer.ComposeAsync(pins, default)).PromptDigest.Should().Be(first.PromptDigest);
    }

    [Theory]
    [InlineData("domain.marketing@9")]
    [InlineData("domain.marketing")]
    [InlineData("skill.profiling@1")]
    public async Task Compose_Refuses_Unknown_Or_Wrong_Layer_Pins(string l3)
    {
        var (store, _) = await SeededAsync();
        var act = () =>
            new PromptComposer(store).ComposeAsync(
                new PromptLayerPins(null, null, l3, "skill.profiling@1"),
                default
            );
        (await act.Should().ThrowAsync<PromptLayerException>())
            .Which.Code.Should()
            .Be("prompt_version_unknown");
    }

    [Fact]
    public async Task Compose_Refuses_An_Echo_That_Differs_From_The_Layer_Business_Platform_Chose()
    {
        var (store, _) = await SeededAsync();
        var act = () =>
            new PromptComposer(store).ComposeAsync(
                new PromptLayerPins(
                    "house.rules@7",
                    null,
                    "domain.marketing@1",
                    "skill.profiling@1"
                ),
                default
            );
        (await act.Should().ThrowAsync<PromptLayerException>())
            .Which.Code.Should()
            .Be("prompt_version_unknown");
    }

    [Fact]
    public async Task A_Retired_Layer_Can_No_Longer_Be_Pinned()
    {
        var (store, service) = await SeededAsync();
        await service.RetireAsync(
            store.Layers.Single(l => l.Name == "skill.profiling").LayerId,
            default
        );
        var act = () =>
            new PromptComposer(store).ComposeAsync(
                new PromptLayerPins(null, null, "domain.marketing@1", "skill.profiling@1"),
                default
            );
        await act.Should().ThrowAsync<PromptLayerException>();
    }

    [Fact]
    public async Task Publish_Needs_A_Passing_Replay_Report_And_Moves_Nothing_Otherwise()
    {
        var store = new FakeStore();
        var service = new PromptLayerService(store);
        var draft = await service.DraftAsync(
            "L4",
            "conversation.route",
            "route text",
            "founder-1",
            default
        );

        var act = () =>
            service.PublishAsync(
                draft.LayerId,
                new ReplayReport("sha256:" + new string('b', 64), false),
                default
            );

        (await act.Should().ThrowAsync<PromptLayerException>())
            .Which.Code.Should()
            .Be("prompt_layer_replay_not_passed");
        store.Layers.Single().Status.Should().Be("DRAFT");
    }

    [Fact]
    public async Task Draft_Refuses_A_Credential_Looking_Text()
    {
        var service = new PromptLayerService(new FakeStore());
        var act = () =>
            service.DraftAsync(
                "L3",
                "domain.x",
                "use api_" + "key=" + "abcdef123456 for calls",
                "founder-1",
                default
            );
        (await act.Should().ThrowAsync<PromptLayerException>())
            .Which.Code.Should()
            .Be("prompt_layer_credential_refused");
    }

    [Fact]
    public async Task Conversation_Layers_Compose_By_Purpose_And_Pinned_Version()
    {
        var store = new FakeStore();
        var service = new PromptLayerService(store);
        foreach (
            var (layer, name) in new[]
            {
                ("L1", "house.rules"),
                ("L2", "tone.core"),
                ("L3", "domain.marketing"),
                ("L4", "conversation.route"),
            }
        )
            await service.PublishAsync(
                (await service.DraftAsync(layer, name, name, "f", default)).LayerId,
                Passed,
                default
            );

        var composed = await new PromptComposer(store).ComposeConversationAsync(
            "ROUTE",
            1,
            "domain.marketing@1",
            default
        );
        composed.PromptVersion.Should().EndWith("conversation.route@1");

        var act = () =>
            new PromptComposer(store).ComposeConversationAsync(
                "COMPOSE",
                1,
                "domain.marketing@1",
                default
            );
        await act.Should().ThrowAsync<PromptLayerException>();
    }

    private static IConfiguration Flags(bool skill, bool conversation) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["SkillEngine:SkillCompletionEnabled"] = skill ? "true" : "false",
                    ["SkillEngine:ConversationLayerEnabled"] = conversation ? "true" : "false",
                }
            )
            .Build();

    private static readonly Guid One = Guid.Parse("00000000-0000-0000-0000-000000000001");
    private static readonly Guid Two = Guid.Parse("00000000-0000-0000-0000-000000000002");

    [Fact]
    public void Kinds_Are_Refused_While_Their_Flag_Is_Off()
    {
        var skill = () =>
            InferenceKindAdmission.AdmitSkillCompletion(
                Flags(false, false),
                new(One, 2, "tr_ab12", "BRAND_PROFILING", "1.0.0", "enrichment"),
                null
            );
        var conversation = () =>
            InferenceKindAdmission.AdmitConversationService(
                Flags(false, false),
                new("ROUTE", Two),
                One
            );
        skill
            .Should()
            .Throw<InferenceKindRefusedException>()
            .Which.Code.Should()
            .Be("inference_kind_disabled");
        conversation
            .Should()
            .Throw<InferenceKindRefusedException>()
            .Which.Code.Should()
            .Be("inference_kind_disabled");
    }

    [Fact]
    public void Idempotency_Identity_Equals_The_Value_The_Ai_Runtime_Derives()
    {
        InferenceKindAdmission
            .AdmitConversationService(Flags(false, true), new("ROUTE", Two), One)
            .Should()
            .Be(Guid.Parse("60881a72-892f-5865-8860-12da6c48ebfd"));
        InferenceKindAdmission
            .AdmitSkillCompletion(
                Flags(true, false),
                new(One, 2, "tr_ab12", "BRAND_PROFILING", "1.0.0", "enrichment"),
                null
            )
            .Should()
            .Be(Guid.Parse("2dc55ed6-7d52-55f7-bc09-988a1282c690"));
    }

    [Fact]
    public void A_Conversation_Service_Call_Without_A_Conversation_Or_With_A_Bad_Purpose_Is_Refused()
    {
        var noConversation = () =>
            InferenceKindAdmission.AdmitConversationService(
                Flags(false, true),
                new("ROUTE", Two),
                null
            );
        var badPurpose = () =>
            InferenceKindAdmission.AdmitConversationService(
                Flags(false, true),
                new("SUMMARISE", Two),
                One
            );
        noConversation
            .Should()
            .Throw<InferenceKindRefusedException>()
            .Which.Code.Should()
            .Be("inference_binding_invalid");
        badPurpose.Should().Throw<InferenceKindRefusedException>();
    }

    [Fact]
    public void A_Skill_Completion_With_A_Malformed_Binding_Is_Refused()
    {
        var bad = () =>
            InferenceKindAdmission.AdmitSkillCompletion(
                Flags(true, false),
                new(One, 13, "tr_ab12", "BRAND_PROFILING", "1.0.0", "x"),
                null
            );
        var badId = () =>
            InferenceKindAdmission.AdmitSkillCompletion(
                Flags(true, false),
                new(One, 1, "TR AB", "BRAND_PROFILING", "1.0.0", "x"),
                null
            );
        bad.Should().Throw<InferenceKindRefusedException>();
        badId.Should().Throw<InferenceKindRefusedException>();
    }
}
