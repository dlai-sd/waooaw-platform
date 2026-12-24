// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md SD-24 (dispatch envelope: skills held by the Founder kill switch)
// Constitutional basis: C-059 (Implementation Traceability)

using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc225HeldSkillsTests
{
    private sealed class Switches(bool fails = false, params string[] held) : IKillSwitchStore
    {
        public Task AppendAsync(KillSwitchChange change, CancellationToken ct) =>
            Task.CompletedTask;

        public Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct) =>
            fails
                ? throw new InvalidOperationException("down")
                : Task.FromResult(held.Contains(skillId));
    }

    private static HeldSkillsReader Reader(IKillSwitchStore store, bool loopOn = true) =>
        new(
            new KillSwitchService(
                store,
                new UnconfiguredKillSwitchEvidence(),
                new Wc225Clock(Wc225Kit.Now)
            ),
            loopOn ? Wc225Kit.BothOn() : Wc225Kit.Config()
        );

    private static readonly OperationalMandateV1 Mandate = Wc225Kit.Mandate(
        Wc225Kit.TenantA,
        Wc225Kit.Rel1
    );

    private sealed class Candidates(Func<IReadOnlyList<HeldSkill>> list) : IHeldSkillCandidates
    {
        public Task<IReadOnlyList<HeldSkill>> ForAsync(
            OperationalMandateV1 mandate,
            CancellationToken ct
        ) => Task.FromResult(list());
    }

    private static HeldSkillsReader ReaderWith(
        IKillSwitchStore store,
        IHeldSkillCandidates candidates
    ) =>
        new(
            new KillSwitchService(
                store,
                new UnconfiguredKillSwitchEvidence(),
                new Wc225Clock(Wc225Kit.Now)
            ),
            Wc225Kit.BothOn(),
            candidates
        );

    [Fact]
    public async Task OfSeveralAdmittedSkillsOnlyTheHeldOneIsListed()
    {
        var admitted = new Candidates(() =>
            [new("SKILL_ONE", "1.0.0"), new("SKILL_TWO", "2.0.0"), new("SKILL_THREE", "1.1.0")]
        );

        var result = await ReaderWith(new Switches(false, "SKILL_TWO"), admitted)
            .ReadAsync(Mandate, default);

        Assert.Equal([new HeldSkill("SKILL_TWO", "2.0.0")], result.Skills);
    }

    [Fact]
    public async Task AnUnreadableAdmissionIsUnavailable()
    {
        var broken = new Candidates(() =>
            throw new InvalidOperationException("ADMISSION_UNREADABLE")
        );

        var result = await ReaderWith(new Switches(), broken).ReadAsync(Mandate, default);

        Assert.Null(result.Skills);
        Assert.True(result.Unavailable);
    }

    [Fact]
    public async Task MoreThanSixtyFourSkillsIsUnavailableNotTruncated()
    {
        var many = new Candidates(() =>
            Enumerable
                .Range(0, HeldSkillsReader.MaximumSkills)
                .Select(i => new HeldSkill($"SKILL_{i:D3}", "1.0.0"))
                .ToArray()
        );

        var result = await ReaderWith(new Switches(), many).ReadAsync(Mandate, default);

        Assert.Null(result.Skills);
        Assert.True(result.Unavailable);
    }

    [Fact]
    public void TheManifestOfAnAdmissionGivesItsSkillIdsAndVersions()
    {
        var skills = AdmittedSkillCandidates.Parse(
            """{"skillManifest":[{"skillId":"A_SKILL","skillVersion":"1.0.0"},{"skillId":"B_SKILL"}]}"""
        );

        Assert.Equal([new HeldSkill("A_SKILL", "1.0.0"), new HeldSkill("B_SKILL", null)], skills);
        Assert.Throws<InvalidOperationException>(() => AdmittedSkillCandidates.Parse("{}"));
    }

    [Fact]
    public async Task LoopSwitchOffSaysNothing()
    {
        var result = await Reader(new Switches(false, Mandate.SkillId), loopOn: false)
            .ReadAsync(Mandate, default);

        Assert.Null(result.Skills);
        Assert.False(result.Unavailable);
    }

    [Fact]
    public async Task AHeldSkillIsListedAndAFreeOneIsNot()
    {
        var held = await Reader(new Switches(false, Mandate.SkillId)).ReadAsync(Mandate, default);
        var free = await Reader(new Switches()).ReadAsync(Mandate, default);

        Assert.Equal([new HeldSkill(Mandate.SkillId, Mandate.SkillVersion)], held.Skills);
        Assert.Empty(free.Skills!);
    }

    [Fact]
    public async Task AReadFailureIsUnavailableAndNeverAnEmptyList()
    {
        var result = await Reader(new Switches(true)).ReadAsync(Mandate, default);

        Assert.Null(result.Skills);
        Assert.True(result.Unavailable);
    }
}
