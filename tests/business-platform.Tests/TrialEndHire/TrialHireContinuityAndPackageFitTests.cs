// Implements: work-contracts/WC-232-native-ai-customer-experience.md §5A (S04 induction continuity, S08 package suitability)
// Constitutional basis: C-001, C-059, C-101
// Written, not run per story; the consolidated qualification runs it. Covers WC232 S04/API05 and S08 read-only projections.

using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.TrialEndHire;

public sealed class TrialHireContinuityAndPackageFitTests
{
    private static readonly Guid Hire = Guid.Parse("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
    private static readonly Guid Trial = Guid.Parse("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb");
    private static readonly Guid TrialRelationship = Guid.Parse(
        "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
    );

    private sealed class FakeDeclarations : IStoredDeclarationReader
    {
        public Dictionary<Guid, List<StoredDeclarationRef>> ByRelationship { get; } = [];
        public int Calls { get; private set; }

        public Task<IReadOnlyList<StoredDeclarationRef>> LatestAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        )
        {
            Calls++;
            return Task.FromResult<IReadOnlyList<StoredDeclarationRef>>(
                tenantId == Kit.Tenant && ByRelationship.TryGetValue(relationshipId, out var items)
                    ? items.ToArray()
                    : []
            );
        }
    }

    private sealed class FakeHired(string? code, string? basis = null) : IHiredPackageSource
    {
        public Task<HiredPackage> CurrentAsync(
            CustomerBillingAccess access,
            Guid relationshipId,
            CancellationToken ct
        ) =>
            Task.FromResult(
                new HiredPackage(
                    code,
                    basis
                        ?? (
                            code is null
                                ? HiredPackageBases.NoneOnRecord
                                : HiredPackageBases.BillingCurrent
                        )
                )
            );
    }

    private static CustomerBillingAccess Access(Guid tenant) =>
        new(tenant, Guid.NewGuid(), "customer-subject", Guid.NewGuid().ToString("D"));

    private static JsonElement Recommendation(string pick) =>
        JsonDocument
            .Parse(
                $$"""
                {"recommendedCode":"{{pick}}","fits":[
                  {"packageCode":"STARTER","name":"Starter","fitWord":"TIGHT","fitText":"A tight fit"},
                  {"packageCode":"GROWTH","name":"Growth","fitWord":"GOOD","fitText":"A good fit"}],
                 "why":["Growth acts on Local search."]}
                """
            )
            .RootElement.Clone();

    private static (
        TrialHireContinuityService Service,
        MemoryHireLinks Links,
        MemoryCarryOver Carry,
        FakeDeclarations Declarations
    ) Rig(bool linked = true)
    {
        var links = new MemoryHireLinks();
        if (linked)
            links.Items.Add(
                new TrialHireLink(
                    Kit.Tenant,
                    Hire,
                    Trial,
                    TrialRelationship,
                    TrialHireLinkKinds.Conversion,
                    Kit.T0
                )
            );
        var carry = new MemoryCarryOver();
        carry.Items.Add((TrialRelationship, Hire, CarryOverKinds.Lesson, "lesson-1"));
        carry.Items.Add((TrialRelationship, Hire, CarryOverKinds.Fact, "city:OWNER_STATED:ev-1"));
        var declarations = new FakeDeclarations();
        declarations.ByRelationship[TrialRelationship] =
        [
            new StoredDeclarationRef("PROFILE", "out-profile", Kit.T0.AddDays(-3), null),
            new StoredDeclarationRef("PUZZLE", "out-puzzle", Kit.T0.AddDays(-5), null),
        ];
        return (
            new TrialHireContinuityService(links, carry, declarations),
            links,
            carry,
            declarations
        );
    }

    [Fact]
    // covers S04 early-hire continuity M06-A15-01: the carried references and pieces of the trial reach the hire
    // covers M02-A05-02, R01-02, R01-03, J03-03, J04-03
    public async Task S04_a_trial_hire_returns_the_link_and_the_carried_references_with_provenance()
    {
        var (service, _, _, _) = Rig();

        var view = await service.ReadAsync(Kit.Tenant, Hire, default);

        Assert.True(view.TrialHire);
        Assert.Equal(TrialHireLinkKinds.Conversion, view.Link!.Kind);
        Assert.Equal(Kit.T0, view.Link.LinkedAt);
        Assert.Equal(new[] { "FACT", "LESSON" }, view.Carried.Select(item => item.Kind));
        Assert.All(view.Carried, item => Assert.Equal(Trial, item.SourceTrialId));
        Assert.Equal(new[] { "PROFILE", "PUZZLE" }, view.Pieces.Select(piece => piece.Kind));
        Assert.All(
            view.Pieces,
            piece => Assert.Equal(TrialRelationship, piece.SourceRelationshipId)
        );
    }

    [Fact]
    public async Task S04_a_hire_with_no_trial_is_empty_not_an_error_and_reads_nothing_else()
    {
        var (service, _, _, declarations) = Rig(linked: false);

        var view = await service.ReadAsync(Kit.Tenant, Hire, default);

        Assert.False(view.TrialHire);
        Assert.Null(view.Link);
        Assert.Empty(view.Carried);
        Assert.Empty(view.Pieces);
        Assert.Equal(0, declarations.Calls);
    }

    [Fact]
    public async Task S04_a_foreign_tenant_sees_no_link_no_carried_items_and_no_pieces()
    {
        var (service, _, _, _) = Rig();

        var view = await service.ReadAsync(Kit.OtherTenant, Hire, default);

        Assert.Equal(TrialHireContinuity.None, view);
    }

    [Fact]
    public async Task S04_a_replay_answers_the_same_and_changes_no_record()
    {
        var (service, links, carry, _) = Rig();
        var linksBefore = links.Items.ToArray();
        var carryBefore = carry.Items.ToArray();

        var first = await service.ReadAsync(Kit.Tenant, Hire, default);
        var second = await service.ReadAsync(Kit.Tenant, Hire, default);

        Assert.Equal(JsonSerializer.Serialize(first), JsonSerializer.Serialize(second));
        Assert.Equal(linksBefore, links.Items);
        Assert.Equal(carryBefore, carry.Items);
    }

    private static PackageFitService Fit(
        string? hiredCode,
        JsonElement? recommendation,
        bool onTrial = true,
        bool linked = true,
        string? basis = null,
        bool diagnosed = true
    )
    {
        var links = new MemoryHireLinks();
        if (linked)
            links.Items.Add(
                new TrialHireLink(
                    Kit.Tenant,
                    Hire,
                    Trial,
                    TrialRelationship,
                    TrialHireLinkKinds.Conversion,
                    Kit.T0
                )
            );
        var declarations = new FakeDeclarations();
        if (recommendation is { } found)
        {
            var stored = new List<StoredDeclarationRef>
            {
                new("PLAN", "out-plan", Kit.T0, found),
            };
            if (diagnosed)
                stored.Add(new("PROFILE", "out-profile", Kit.T0, null));
            declarations.ByRelationship[onTrial ? TrialRelationship : Hire] = stored;
        }
        return new PackageFitService(links, declarations, new FakeHired(hiredCode, basis));
    }

    [Fact]
    public async Task R004_a_package_is_not_suggested_before_the_professional_diagnosis_exists()
    {
        var before = await Fit("STARTER", Recommendation("GROWTH"), diagnosed: false)
            .ReadAsync(Access(Kit.Tenant), Hire, default);
        var after = await Fit("STARTER", Recommendation("GROWTH"))
            .ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.NoRecommendation, before.State);
        Assert.Null(before.Recommendation);
        Assert.Equal("STARTER", before.HiredPackageCode);
        Assert.Equal(PackageFitStates.Differs, after.State);
    }

    [Fact]
    public async Task S08_an_unhired_owner_gets_the_producer_pick_and_nothing_computed()
    {
        var view = await Fit(null, Recommendation("GROWTH"), onTrial: false, linked: false)
            .ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.Recommended, view.State);
        Assert.Equal(
            "GROWTH",
            view.Recommendation!.Value.GetProperty("recommendedCode").GetString()
        );
        Assert.Equal("SELF", view.Source!.Relationship);
    }

    [Fact]
    public async Task S08_an_early_hire_on_the_pick_is_consistent_and_one_off_the_pick_differs_with_the_server_reasons()
    {
        var same = await Fit("GROWTH", Recommendation("GROWTH"))
            .ReadAsync(Access(Kit.Tenant), Hire, default);
        var differs = await Fit("STARTER", Recommendation("GROWTH"))
            .ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.Consistent, same.State);
        Assert.Equal(PackageFitStates.Differs, differs.State);
        Assert.Equal("STARTER", differs.HiredFit!.Value.GetProperty("packageCode").GetString());
        Assert.Equal("TRIAL", differs.Source!.Relationship);
        Assert.Equal(Trial, differs.Source.SourceTrialId);
        Assert.Equal(
            "Growth acts on Local search.",
            differs.Recommendation!.Value.GetProperty("why")[0].GetString()
        );
    }

    [Fact]
    public async Task S08_a_hired_package_the_producer_did_not_assess_and_a_missing_recommendation_are_truthful_states_not_a_pass()
    {
        var notAssessed = await Fit("UNKNOWN_PACK", Recommendation("GROWTH"))
            .ReadAsync(Access(Kit.Tenant), Hire, default);
        var none = await Fit("GROWTH", null).ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.NotAssessed, notAssessed.State);
        Assert.Equal(PackageFitStates.NoRecommendation, none.State);
        Assert.Null(none.Recommendation);
        Assert.Equal("GROWTH", none.HiredPackageCode);
    }

    [Fact]
    public async Task S08_a_foreign_tenant_gets_no_recommendation()
    {
        var view = await Fit("GROWTH", Recommendation("GROWTH"))
            .ReadAsync(Access(Kit.OtherTenant), Hire, default);

        Assert.Equal(PackageFitStates.NoRecommendation, view.State);
        Assert.Null(view.Source);
    }

    [Fact]
    public async Task S08_the_current_billing_plan_is_compared_not_the_package_quoted_at_hire()
    {
        // The hire was quoted STARTER; billing's current plan (after an upgrade) is GROWTH, which the fake source returns as the current code.
        var view = await Fit(
                "GROWTH",
                Recommendation("GROWTH"),
                basis: HiredPackageBases.BillingCurrent
            )
            .ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.Consistent, view.State);
        Assert.Equal("GROWTH", view.HiredPackageCode);
        Assert.Equal(HiredPackageBases.BillingCurrent, view.HiredPackageBasis);
    }

    [Fact]
    public async Task S08_a_billing_record_that_cannot_be_read_is_not_assessed_and_never_a_pass_or_the_quote()
    {
        var view = await Fit(null, Recommendation("GROWTH"), basis: HiredPackageBases.Unreadable)
            .ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.NotAssessed, view.State);
        Assert.Null(view.HiredPackageCode);
        Assert.Equal(HiredPackageBases.Unreadable, view.HiredPackageBasis);
    }

    [Fact]
    public async Task S08_before_billing_starts_the_quote_is_used_and_the_basis_says_so()
    {
        var view = await Fit(
                "STARTER",
                Recommendation("GROWTH"),
                basis: HiredPackageBases.QuotedBeforeBillingStarts
            )
            .ReadAsync(Access(Kit.Tenant), Hire, default);

        Assert.Equal(PackageFitStates.Differs, view.State);
        Assert.Equal(HiredPackageBases.QuotedBeforeBillingStarts, view.HiredPackageBasis);
    }
}
