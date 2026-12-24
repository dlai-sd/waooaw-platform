// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-24
// Constitutional basis: C-059 (Implementation Traceability)
using FluentAssertions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Binding;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Binding;

public sealed class Wc225BindingPinsTests
{
    private const string Type = "DMA_TEST";
    private const string Version = "1.0.0";
    private static readonly string Hash = "sha256:" + new string('a', 64);

    private sealed class StoreWithLayers : IPromptLayerStore
    {
        public List<PromptLayer> Layers { get; } = [];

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

        public Task AddDraftAsync(PromptLayer layer, CancellationToken ct) => Task.CompletedTask;

        public Task MarkPublishedAsync(Guid layerId, CancellationToken ct) => Task.CompletedTask;

        public Task MarkRetiredAsync(Guid layerId, CancellationToken ct)
        {
            var index = Layers.FindIndex(l => l.LayerId == layerId);
            Layers[index] = Layers[index] with { Status = "RETIRED" };
            return Task.CompletedTask;
        }

        public Task<ReplayReport?> LatestReplayAsync(Guid layerId, CancellationToken ct) =>
            Task.FromResult<ReplayReport?>(null);

        public Task AddReplayAsync(Guid layerId, ReplayReport report, CancellationToken ct) =>
            Task.CompletedTask;

        public PromptLayer Publish(string layer, string name, int version) =>
            Add(
                new PromptLayer(
                    Guid.NewGuid(),
                    layer,
                    name,
                    version,
                    $"text {name}",
                    PromptLayerRules.Digest($"text {name}"),
                    "PUBLISHED",
                    "founder"
                )
            );

        private PromptLayer Add(PromptLayer value)
        {
            Layers.Add(value);
            return value;
        }
    }

    private sealed class FixedPins(params PinInput[] pins) : IHirePinSource
    {
        public Task<IReadOnlyList<PinInput>> CollectAsync(
            HirePinContext context,
            EmploymentRelationshipDbContext db,
            CancellationToken ct
        ) => Task.FromResult<IReadOnlyList<PinInput>>(pins);
    }

    private sealed class RecordingGateway : IRelationshipConstitutionalGateway
    {
        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) => Task.FromResult(Guid.NewGuid());
    }

    private static string ContentWithTools(string tool) =>
        $$"""{"skillManifest":[{"skillId":"skill.b","tools":["{{tool}}"]},{"skillId":"skill.a","tools":["read"]},{"skillId":"skill.c","tools":[]}]}""";

    private static async Task<(
        EmploymentRelationshipService Service,
        InMemoryEmploymentRelationshipFactory Factory,
        Guid Tenant,
        Guid Admission
    )> HireSetupAsync(IEmploymentPinWriter? writer, string content)
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var tenant = Guid.NewGuid();
        var admissionId = Guid.NewGuid();
        await using (var seed = factory.CreateDbContext())
        {
            seed.AgentAdmissions.Add(
                new AgentAdmission
                {
                    AdmissionId = admissionId,
                    TenantId = tenant,
                    ProfessionalTypeId = Type,
                    ProfessionalVersion = Version,
                    State = AgentAdmissionState.Active,
                    CurrentRevision = 1,
                }
            );
            seed.AgentAdmissionRevisions.Add(
                new AgentAdmissionRevision
                {
                    TenantId = tenant,
                    AdmissionId = admissionId,
                    Revision = 1,
                    AdmissionContentDigest = Hash,
                    AdmissionContentJson = content,
                }
            );
            await seed.SaveChangesAsync();
        }

        var service = new EmploymentRelationshipService(
            factory,
            new RecordingGateway(),
            NullLogger<EmploymentRelationshipService>.Instance,
            pinWriter: writer
        );
        return (service, factory, tenant, admissionId);
    }

    private static Task<AdmitRelationshipResult> HireAsync(
        EmploymentRelationshipService service,
        Guid tenant,
        Guid admission,
        string intent
    ) =>
        service.AdmitFromAcquisitionAsync(
            tenant,
            Guid.NewGuid(),
            Guid.NewGuid(),
            Type,
            admission,
            Version,
            Guid.NewGuid(),
            new RelationshipAcquisitionEvidence(
                Guid.NewGuid(),
                intent,
                "d1",
                "t1",
                Hash,
                DateTimeOffset.UtcNow
            ),
            CancellationToken.None
        );

    [Fact]
    public async Task Hire_Writes_The_Pins_That_Have_A_Source_In_The_Same_Save()
    {
        var source = new FixedPins(
            new PinInput(PinElements.PromptLayer, "house.rules@3", Hash),
            new PinInput(PinElements.ModelProfile, "model@1", Hash)
        );
        var (service, factory, tenant, admission) = await HireSetupAsync(
            new EmploymentPinWriter([source]),
            ContentWithTools("write")
        );

        var hired = await HireAsync(service, tenant, admission, "HIRE");

        await using var db = factory.CreateDbContext();
        var pins = await db.Set<EmploymentRelationshipPin>()
            .Where(p => p.RelationshipId == hired.Relationship.RelationshipId)
            .ToListAsync();
        pins.Select(p => p.Element)
            .Should()
            .BeEquivalentTo(
                PinElements.PromptLayer,
                PinElements.ModelProfile,
                PinElements.ToolRegistry
            );
        pins.Should().OnlyContain(p => p.Source == "HIRE" && p.TenantId == tenant);
        pins.Select(p => p.PinSetId).Distinct().Should().HaveCount(1);
        pins.Select(p => p.Element).Should().NotContain(PinElements.CostPolicy);
    }

    [Fact]
    public async Task An_Evaluation_Admission_Writes_No_Pins()
    {
        var (service, factory, tenant, admission) = await HireSetupAsync(
            new EmploymentPinWriter([
                new FixedPins(new PinInput(PinElements.ModelProfile, "m@1", Hash)),
            ]),
            ContentWithTools("write")
        );

        await HireAsync(service, tenant, admission, "TRIAL");

        await using var db = factory.CreateDbContext();
        (await db.Set<EmploymentRelationshipPin>().CountAsync()).Should().Be(0);
    }

    [Fact]
    public async Task A_Failing_Source_Contributes_No_Pin_And_The_Hire_Proceeds()
    {
        var (service, factory, tenant, admission) = await HireSetupAsync(
            new EmploymentPinWriter([
                new ThrowingPins(),
                new FixedPins(new PinInput(PinElements.ModelProfile, "m@1", Hash)),
            ]),
            ContentWithTools("write")
        );

        var hired = await HireAsync(service, tenant, admission, "HIRE");

        hired.Created.Should().BeTrue();
        await using var db = factory.CreateDbContext();
        (await db.Set<EmploymentRelationshipPin>().Select(p => p.Element).ToListAsync())
            .Should()
            .BeEquivalentTo(PinElements.ModelProfile, PinElements.ToolRegistry);
    }

    private sealed class ThrowingPins : IHirePinSource
    {
        public Task<IReadOnlyList<PinInput>> CollectAsync(
            HirePinContext context,
            EmploymentRelationshipDbContext db,
            CancellationToken ct
        ) => throw new InvalidOperationException("source unavailable");
    }

    [Fact]
    public void Tool_Registry_Digest_Is_Stable_Order_Independent_And_Absent_Without_Tools()
    {
        var first = EmploymentPinWriter.ToolRegistryPinOf(ContentWithTools("write"));
        var reordered = EmploymentPinWriter.ToolRegistryPinOf(
            """{"skillManifest":[{"skillId":"skill.a","tools":["read"]},{"skillId":"skill.b","tools":["write"]}]}"""
        );
        var changed = EmploymentPinWriter.ToolRegistryPinOf(ContentWithTools("delete"));

        first!.Digest.Should().Be(reordered!.Digest).And.NotBe(changed!.Digest);
        EmploymentPinWriter
            .ToolRegistryPinOf("""{"skillManifest":[{"skillId":"x","tools":[]}]}""")
            .Should()
            .BeNull();
        EmploymentPinWriter.ToolRegistryPinOf("{}").Should().BeNull();
    }

    private static HirePinContext ContextOf(Guid tenant, Guid? intent = null) =>
        new(tenant, Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid(), intent, Type, Version);

    [Fact]
    public async Task The_Platform_Source_Pins_Only_Published_Layers_The_Model_And_The_Context_Schema()
    {
        var store = new StoreWithLayers();
        store.Publish("L1", "house.rules", 2);
        store.Publish("L2", "tone.core", 1);
        store.Publish("L4", TrialModelPassService.LayerName, 1);
        var draft = store.Publish("L4", TrialModelPassService.ReaderLayerName, 1);
        store.Layers[store.Layers.IndexOf(draft)] = draft with { Status = "DRAFT" };
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        await using var db = factory.CreateDbContext();

        var pins = await new PlatformHirePinSource(store).CollectAsync(
            ContextOf(Guid.NewGuid()),
            db,
            default
        );

        pins.Where(p => p.Element == PinElements.PromptLayer)
            .Select(p => p.Ref)
            .Should()
            .BeEquivalentTo("house.rules@2", "tone.core@1", $"{TrialModelPassService.LayerName}@1");
        pins.Should()
            .ContainSingle(p =>
                p.Element == PinElements.ModelProfile
                && p.Ref == PlatformHirePinSource.ModelProfileId
            );
        pins.Should()
            .ContainSingle(p =>
                p.Element == PinElements.ContextSchema && p.Ref == ContextSchemaPin.Current()
            );
        (
            await new PlatformHirePinSource(new StoreWithLayers()).CollectAsync(
                ContextOf(Guid.NewGuid()),
                db,
                default
            )
        )
            .Select(p => p.Element)
            .Should()
            .BeEquivalentTo(PinElements.ModelProfile, PinElements.ContextSchema);
    }

    [Fact]
    public void The_Context_Schema_Pin_Names_The_Entry_Version_And_A_Digest_Of_The_Sorted_Kinds()
    {
        var expected = Convert.ToHexStringLower(
            System.Security.Cryptography.SHA256.HashData(
                System.Text.Encoding.UTF8.GetBytes(
                    string.Join(',', ContextKinds.All.Order(StringComparer.Ordinal))
                )
            )
        );

        ContextSchemaPin.Current().Should().Be($"ctx-v1:{expected}");
        ContextKinds.All.Should().Contain(ContextKinds.Workstreams);
    }

    [Fact]
    public async Task The_Cost_Policy_Is_The_Quote_Version_Locked_On_The_Acquisition_Intent_Or_Nothing()
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var tenant = Guid.NewGuid();
        var quoted = Guid.NewGuid();
        var unquoted = Guid.NewGuid();
        await using (var seed = factory.CreateDbContext())
        {
            seed.AcquisitionIntents.AddRange(
                new AcquisitionIntent
                {
                    AcquisitionIntentId = quoted,
                    TenantId = tenant,
                    QuoteVersion = "abc123",
                },
                new AcquisitionIntent { AcquisitionIntentId = unquoted, TenantId = tenant }
            );
            await seed.SaveChangesAsync();
        }

        await using var db = factory.CreateDbContext();
        var source = new AcquisitionQuoteCostPolicyPinSource();

        (await source.CollectAsync(ContextOf(tenant, quoted), db, default))
            .Should()
            .ContainSingle()
            .Which.Should()
            .Be(new PinInput(PinElements.CostPolicy, "hire-quote-v1:abc123", null));
        (await source.CollectAsync(ContextOf(tenant, unquoted), db, default)).Should().BeEmpty();
        (await source.CollectAsync(ContextOf(tenant), db, default)).Should().BeEmpty();
        (await source.CollectAsync(ContextOf(Guid.NewGuid(), quoted), db, default))
            .Should()
            .BeEmpty();
    }

    [Fact]
    public void Domain_Blocks_Use_Their_Own_Digest_Or_The_Canonical_Digest_Of_The_Block()
    {
        using var manifest = System.Text.Json.JsonDocument.Parse(
            $$$"""
            {"experience":{"domainBlocks":[
              {"blockId":"b.new","version":2,"digest":"{{{Hash}}}"},
              {"blockId":"b.old","version":1,"fallbackBlocks":[]},
              {"blockId":"","version":1},
              "not an object"
            ]}}
            """
        );

        var pins = ExperienceDomainBlockPinSource.DomainBlockPinsOf(manifest.RootElement);

        pins.Select(p => (p.Ref, p.Digest)).Should().Contain(("b.new@2", Hash)).And.HaveCount(2);
        var old = pins.Single(p => p.Ref == "b.old@1");
        old.Digest.Should().MatchRegex("^sha256:[0-9a-f]{64}$").And.NotBe(Hash);
        ExperienceDomainBlockPinSource
            .DomainBlockPinsOf(System.Text.Json.JsonDocument.Parse("{}").RootElement)
            .Should()
            .BeEmpty();
    }

    [Fact]
    public void Completeness_Is_One_Decision_And_The_Missing_Elements_Are_Named()
    {
        var set = Guid.NewGuid();
        var at = DateTimeOffset.UtcNow;
        PinRow Row(string element, string reference) =>
            new(set, element, reference, Hash, at, "HIRE");
        var all = new List<PinRow>
        {
            Row(PinElements.PromptLayer, "house.rules@1"),
            Row(PinElements.DomainBlock, "b.new@2"),
            Row(PinElements.ContextSchema, "ctx-v1:x"),
            Row(PinElements.ToolRegistry, "skillManifest.tools"),
            Row(PinElements.ModelProfile, "m@1"),
            Row(PinElements.CostPolicy, "hire-quote-v1:q"),
        };

        var full = VersionBindingAssembler.Assemble(Type, Version, Hash, Hash, "p1", all)!;
        var partial = VersionBindingAssembler.Assemble(
            Type,
            Version,
            Hash,
            Hash,
            "p1",
            all.Where(r => r.Element is not (PinElements.DomainBlock or PinElements.CostPolicy))
                .ToList()
        )!;
        var noAdmissionPolicy = full with { PolicyVersion = null };

        full.IsFull().Should().BeTrue();
        full.Missing.Should().BeEmpty();
        partial.IsFull().Should().BeFalse();
        partial.Missing.Should().BeEquivalentTo("domainBlockPins", "costPolicyVersion");
        noAdmissionPolicy.IsFull().Should().BeFalse();
        noAdmissionPolicy
            .MissingElements()
            .Should()
            .ContainSingle()
            .Which.Should()
            .Be("policyVersion");
        System.Text.Json.JsonSerializer.Serialize(full).Should().NotContain("IsFull");
    }

    [Fact]
    public void Dispatch_Reads_Admission_Only_Until_Pins_Exist_And_The_Newest_Set_Wins()
    {
        VersionBindingAssembler.Assemble(Type, Version, Hash, Hash, "p1", []).Should().BeNull();

        var hireSet = Guid.NewGuid();
        var upgradeSet = Guid.NewGuid();
        var at = DateTimeOffset.UtcNow;
        var rows = new List<PinRow>
        {
            new(hireSet, PinElements.PromptLayer, "house.rules@1", Hash, at, "HIRE"),
            new(hireSet, PinElements.ModelProfile, "m@1", Hash, at, "HIRE"),
            new(
                upgradeSet,
                PinElements.PromptLayer,
                "house.rules@2",
                Hash,
                at.AddDays(1),
                "UPGRADE"
            ),
        };

        var binding = VersionBindingAssembler.Assemble(Type, Version, Hash, Hash, "p1", rows)!;

        binding.PromptLayerPins.Should().ContainSingle().Which.Version.Should().Be("2");
        binding.ModelProfile!.Id.Should().Be("m@1");
        binding.Source.Should().Be("UPGRADE");
        binding.ToolRegistryDigest.Should().BeNull();
        binding.CostPolicyVersion.Should().BeNull();
        binding.IsFull().Should().BeFalse();
        binding
            .Missing.Should()
            .Contain(new[] { "toolRegistryDigest", "costPolicyVersion", "domainBlockPins" });
    }

    [Fact]
    public async Task A_Retired_Layer_Stays_Resolvable_And_Is_Served_Only_To_A_Pinned_Engagement()
    {
        var store = new StoreWithLayers();
        store.Publish("L1", "house.rules", 1);
        store.Publish("L2", "tone.core", 1);
        var l3 = store.Publish("L3", "domain.marketing", 1);
        store.Publish("L4", "skill.profiling", 1);
        await new PromptLayerService(store).RetireAsync(l3.LayerId, default);
        var composer = new PromptComposer(store);
        var pins = new PromptLayerPins(null, null, "domain.marketing@1", "skill.profiling@1");

        (await store.FindAsync("domain.marketing", 1, default))!.Status.Should().Be("RETIRED");
        (await composer.ComposeAsync(pins, default, servePinnedRetired: true))
            .PromptVersion.Should()
            .Contain("domain.marketing@1");
        var refused = () => composer.ComposeAsync(pins, default);
        (await refused.Should().ThrowAsync<PromptLayerException>())
            .Which.Code.Should()
            .Be(PromptLayerRules.Unknown);
    }

    private static string ContentDeclaring(string layer, int version) =>
        $$$"""{"skillManifest":[{"skillId":"skill.a","tools":["read"],"l3Layer":{"name":"{{{layer}}}","version":{{{version}}}}}]}""";

    [Fact]
    public async Task Hire_Pins_The_Published_L3_Layer_The_Skill_Manifest_Declares_With_Its_Digest()
    {
        var store = new StoreWithLayers();
        var published = store.Publish("L3", "synthetic.domain.l3", 2);
        var (service, factory, tenant, admission) = await HireSetupAsync(
            new EmploymentPinWriter([new AdmittedSkillLayerPinSource(store)]),
            ContentDeclaring("synthetic.domain.l3", 2)
        );

        var hired = await HireAsync(service, tenant, admission, "HIRE");

        await using var db = factory.CreateDbContext();
        var rows = await db.Set<EmploymentRelationshipPin>()
            .Where(p => p.RelationshipId == hired.Relationship.RelationshipId)
            .ToListAsync();
        var set = Guid.NewGuid();
        var at = DateTimeOffset.UtcNow;
        var pinned = rows.Where(p => p.Element == PinElements.PromptLayer).ToList();
        pinned.Should().ContainSingle().Which.Ref.Should().Be("synthetic.domain.l3@2");
        pinned[0].Digest.Should().Be(published.TextDigest);
        // With every other element sourced, the layer pin is what makes the binding FULL.
        PinRow Row(string element, string reference) =>
            new(set, element, reference, Hash, at, "HIRE");
        var others = new List<PinRow>
        {
            Row(PinElements.DomainBlock, "b.new@2"),
            Row(PinElements.ContextSchema, "ctx-v1:x"),
            Row(PinElements.ToolRegistry, "skillManifest.tools"),
            Row(PinElements.ModelProfile, "m@1"),
            Row(PinElements.CostPolicy, "hire-quote-v1:q"),
        };
        var withLayer = others
            .Append(new PinRow(set, PinElements.PromptLayer, pinned[0].Ref, pinned[0].Digest, at, "HIRE"))
            .ToList();

        VersionBindingAssembler
            .Assemble(Type, Version, Hash, Hash, "p1", others)!
            .Missing.Should()
            .Contain("promptLayerPins");
        var full = VersionBindingAssembler.Assemble(Type, Version, Hash, Hash, "p1", withLayer)!;
        full.Missing.Should().BeEmpty();
        full.PromptLayerPins.Should()
            .ContainSingle()
            .Which.Should()
            .Be(new PromptLayerPin("synthetic.domain.l3", "2", published.TextDigest));
    }

    [Fact]
    public async Task An_Unpublished_Missing_Or_Wrong_Layer_Adds_No_Pin_So_The_Binding_Stays_Admission_Only()
    {
        var store = new StoreWithLayers();
        var draft = store.Publish("L3", "synthetic.draft.l3", 1);
        store.Layers[store.Layers.IndexOf(draft)] = draft with { Status = "DRAFT" };
        var retired = store.Publish("L3", "synthetic.retired.l3", 1);
        store.Layers[store.Layers.IndexOf(retired)] = retired with { Status = "RETIRED" };
        store.Publish("L4", "synthetic.skill.l4", 1);
        var writer = new EmploymentPinWriter([new AdmittedSkillLayerPinSource(store)]);

        foreach (
            var content in new[]
            {
                ContentDeclaring("synthetic.draft.l3", 1),
                ContentDeclaring("synthetic.retired.l3", 1),
                ContentDeclaring("synthetic.absent.l3", 1),
                ContentDeclaring("synthetic.skill.l4", 1),
                ContentDeclaring("synthetic.domain.l3", 0),
                ContentWithTools("write"),
            }
        )
        {
            var (service, factory, tenant, admission) = await HireSetupAsync(writer, content);
            await HireAsync(service, tenant, admission, "HIRE");

            await using var db = factory.CreateDbContext();
            (await db.Set<EmploymentRelationshipPin>().Select(p => p.Element).ToListAsync())
                .Should()
                .BeEquivalentTo([PinElements.ToolRegistry], content);
        }
    }
}
