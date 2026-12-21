// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The free-text reader may obtain a pass for its own read-only layer, on the same terms as the planner and no wider.</summary>
public sealed class Wc222ReaderPassTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Parent = Guid.NewGuid();
    private static readonly Guid Reservation = Guid.NewGuid();
    private static readonly string ParentDigest = "sha256:" + new string('a', 64);

    private sealed class Clock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => new(2026, 12, 20, 9, 0, 0, TimeSpan.Zero);
    }

    private sealed class Parents : ITrialPassParents
    {
        public Task<TrialPassParent?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid mandateId,
            CancellationToken ct
        ) => Task.FromResult<TrialPassParent?>(new TrialPassParent(ParentMandate(), false));
    }

    /// <summary>Publishes exactly the layers named, each with a digest of its own.</summary>
    private sealed class Layers(params string[] published) : ITrialPassLayers
    {
        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult(
                published.Contains($"{name}@{version}")
                    ? new PromptLayer(
                        Guid.NewGuid(),
                        "L4",
                        name,
                        version,
                        "text",
                        "sha256:" + new string(name == "skill_trial_reader" ? 'e' : 'b', 64),
                        "PUBLISHED",
                        "founder"
                    )
                    : null
            );
    }

    private sealed class Proof(long held) : ITrialReservationProof
    {
        public Task<long?> HeldPaiseAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid reservationId,
            CancellationToken ct
        ) => Task.FromResult<long?>(reservationId == Reservation ? held : null);
    }

    private static JsonObject ParentMandate() =>
        new()
        {
            ["schemaVersion"] = "1.0",
            ["mandateId"] = Parent.ToString("D"),
            ["mandateDigest"] = ParentDigest,
            ["tenantId"] = Tenant.ToString("D"),
            ["relationshipId"] = Relationship.ToString("D"),
            ["relationshipLifecycle"] = "TRIAL_ACTIVE",
            ["engagementMode"] = "TRIAL",
            ["inputSchemaDigest"] = "sha256:" + new string('c', 64),
            ["outputSchemaDigest"] = "sha256:" + new string('d', 64),
            ["stopped"] = false,
            ["permittedActions"] = new JsonArray("conversation.advise"),
            ["exclusions"] = new JsonArray(),
            ["deadline"] = "2026-12-20T10:00:00Z",
        };

    private static TrialModelPassService Service(long maximum = 1000, params string[] published) =>
        new(
            () => new TrialModelPassOptions(true, true, maximum, TimeSpan.FromSeconds(120)),
            new Parents(),
            new Layers(
                published.Length == 0
                    ? new[] { "skill_trial_planner@1", "skill_trial_reader@1" }
                    : published
            ),
            new Proof(540),
            new InMemoryTrialModelPassStore(),
            new Clock()
        );

    private static TrialModelPassRequest Request(
        string layer,
        string turn = "reader:e1",
        long paise = 540
    ) =>
        new(
            Tenant,
            Relationship,
            Parent,
            ParentDigest,
            turn,
            Guid.NewGuid(),
            1,
            "tr_planner0",
            Reservation,
            paise,
            layer
        );

    [Fact]
    public async Task TheReaderLayerVersion2IsAcceptedForItsOwnPinAndAnyOtherVersionIsRefused()
    {
        var issued = await Service(
                1000,
                "skill_trial_planner@1",
                "skill_trial_reader@1",
                "skill_trial_reader@2"
            )
            .MintAsync(Request(TrialModelPassService.ReaderLayerPin2), default);

        Assert.Equal("2", issued.Mandate["promptVersion"]!.GetValue<string>());
        Assert.Equal(
            TrialModelPassService.ReaderLayerPin2,
            issued.Mandate["trialPass"]!["layer"]!.GetValue<string>()
        );
        var unknown = await Assert.ThrowsAsync<TrialModelPassException>(
            () => Service().MintAsync(Request("skill_trial_reader@3"), default)
        );
        Assert.Equal(TrialModelPassCodes.LayerUnknown, unknown.Code);
        // Version 2 not yet published (the database update has not run): no pass, so the rules read the words.
        await Assert.ThrowsAsync<TrialModelPassException>(
            () => Service().MintAsync(Request(TrialModelPassService.ReaderLayerPin2), default)
        );
    }

    [Fact]
    public async Task TheReaderPassNamesTheReadersLayerOnlyAndKeepsTheSameScopeAndCeiling()
    {
        var issued = await Service()
            .MintAsync(Request(TrialModelPassService.ReaderLayerPin), default);

        Assert.Equal(540, issued.CeilingPaise);
        var mandate = issued.Mandate;
        Assert.Equal(
            new[] { "llm.complete" },
            mandate["permittedActions"]!
                .AsArray()
                .Select(item => item!.GetValue<string>())
                .ToArray()
        );
        Assert.Equal("1", mandate["promptVersion"]!.GetValue<string>());
        var operation = mandate["conversationOperation"]!.AsObject();
        Assert.Equal("skill_trial_reader", operation["promptPolicy"]!["ref"]!.GetValue<string>());
        Assert.Equal(
            TrialModelPassService.ArtifactDigest("text"),
            operation["promptPolicy"]!["digest"]!.GetValue<string>()
        );
        Assert.Equal("skill_trial_reader@1", mandate["trialPass"]!["layer"]!.GetValue<string>());
        Assert.Equal(
            Reservation.ToString("D"),
            mandate["trialPass"]!["reservationId"]!.GetValue<string>()
        );
    }

    [Fact]
    public async Task ThePlannersPassStillNamesThePlannersLayerAndNoOtherLayerIsAccepted()
    {
        var planner = await Service().MintAsync(Request(TrialModelPassService.LayerPin), default);
        Assert.Equal(
            "skill_trial_planner",
            planner.Mandate["conversationOperation"]!["promptPolicy"]!["ref"]!.GetValue<string>()
        );

        foreach (
            var layer in new[]
            {
                "skill_trial_reader@2",
                "skill_trial_reader",
                "skill_other@1",
                "skill_trial_planner@2",
            }
        )
        {
            var error = await Assert.ThrowsAsync<TrialModelPassException>(() =>
                Service().MintAsync(Request(layer), default)
            );
            Assert.Equal(TrialModelPassCodes.LayerUnknown, error.Code);
        }
    }

    [Fact]
    public async Task AReaderPassIsRefusedUntilTheReadersLayerIsPublishedAndStillHasTheSameCeilingRules()
    {
        var unpublished = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(1000, "skill_trial_planner@1")
                .MintAsync(Request(TrialModelPassService.ReaderLayerPin), default)
        );
        Assert.Equal(TrialModelPassCodes.LayerUnknown, unpublished.Code);

        var tooHigh = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(100).MintAsync(Request(TrialModelPassService.ReaderLayerPin), default)
        );
        Assert.Equal(TrialModelPassCodes.CeilingTooHigh, tooHigh.Code);
    }

    [Fact]
    public async Task AReaderPassVerifiesOnceAndAPassWhoseLayerPinDisagreesWithItsPromptPolicyIsTampered()
    {
        var service = Service();
        var issued = await service.MintAsync(
            Request(TrialModelPassService.ReaderLayerPin),
            default
        );
        await service.VerifyAsync(
            Tenant,
            Relationship,
            issued.Mandate,
            100,
            consume: false,
            default
        );
        await service.VerifyAsync(
            Tenant,
            Relationship,
            issued.Mandate,
            540,
            consume: true,
            default
        );
        var replay = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            service.VerifyAsync(Tenant, Relationship, issued.Mandate, 100, consume: true, default)
        );
        Assert.Equal(TrialModelPassCodes.Replayed, replay.Code);

        // A pass that claims one layer while its prompt policy names the other (re-digested so only the scope check can refuse it).
        var other = Service();
        var forged = (
            await other.MintAsync(
                Request(TrialModelPassService.ReaderLayerPin, "reader:e2"),
                default
            )
        ).Mandate;
        forged["trialPass"]!["layer"] = TrialModelPassService.LayerPin;
        forged["mandateDigest"] = TrialModelPassService.DigestOf(forged);
        var refused = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            other.VerifyAsync(Tenant, Relationship, forged, 100, consume: false, default)
        );
        Assert.True(
            refused.Code is TrialModelPassCodes.Tampered or TrialModelPassCodes.ScopeMismatch
        );
    }
}
