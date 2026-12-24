// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.3
// Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R018
// Constitutional basis: C-049, C-059, C-063

using Npgsql;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.QualityThresholds;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.QualityThresholds;

public sealed class QualityThresholdStepUpRecordTests(Wc225ThresholdDatabase database)
    : IClassFixture<Wc225ThresholdDatabase>
{
    private static readonly ThresholdStepUp StepUp = new(
        "stepup-0123456789abcdef0123456789abcdef",
        ThresholdRig.Now.AddMinutes(-1)
    );

    private static async Task<int> StatusAsync(Task<Microsoft.AspNetCore.Mvc.IActionResult> call) =>
        ThresholdRig.StatusOf(await call);

    [Fact]
    public async Task wc225_qt_40_every_change_clear_and_acknowledgement_records_its_step_up_in_the_chained_event()
    {
        var rig = new ThresholdRig();
        var controller = rig.Founder();
        const string type = "alpha_professional";
        const string key = "scenario_pass_share";

        Assert.Equal(
            200,
            await StatusAsync(
                controller.SetAsync(type, key, null, ThresholdRig.Change(95), default)
            )
        );
        Assert.Equal(
            200,
            await StatusAsync(
                controller.SetAsync(
                    type,
                    key,
                    null,
                    ThresholdRig.Change(85, acknowledge: true),
                    default
                )
            )
        );
        Assert.Equal(
            200,
            await StatusAsync(
                controller.AcceptAsync(type, key, null, ThresholdRig.Reason(), default)
            )
        );
        Assert.Equal(
            200,
            await StatusAsync(
                controller.ClearAsync(type, key, null, ThresholdRig.Reason(), default)
            )
        );

        var events = await rig.Store.ListEventsAsync(default);
        Assert.Equal(4, events.Count);
        Assert.All(
            events,
            e =>
            {
                Assert.StartsWith("stepup-", e.StepUpRef);
                Assert.NotNull(e.StepUpAt);
            }
        );
        Assert.True(ThresholdChain.Verify(events));
        Assert.Contains(events, e => e.Loosening && e.LooseningAcknowledged);
    }

    [Fact]
    public async Task wc225_qt_41_a_change_without_a_fresh_step_up_is_refused_and_writes_nothing()
    {
        var rig = new ThresholdRig();

        var refused = await rig.Controller(PlatformRoles.Founder, stepUp: false)
            .SetAsync(
                "alpha_professional",
                "scenario_pass_share",
                null,
                ThresholdRig.Change(95),
                default
            );
        Assert.Equal(403, ThresholdRig.StatusOf(refused));
        Assert.Equal("step_up_required", ThresholdRig.CodeOf(refused));

        var set = await rig.Service.SetAsync(
            "f",
            "*",
            "scenario_pass_share",
            "*",
            95,
            "a reason",
            Guid.NewGuid(),
            false,
            null,
            default
        );
        var clear = await rig.Service.ClearAsync(
            "f",
            "*",
            "scenario_pass_share",
            "*",
            "a reason",
            Guid.NewGuid(),
            null,
            default
        );
        var accept = await rig.Service.AcceptAsync(
            "f",
            "*",
            "scenario_pass_share",
            "*",
            "a reason",
            Guid.NewGuid(),
            null,
            default
        );
        Assert.All(
            new[] { set, clear, accept },
            r => Assert.Equal(ThresholdSetStatus.StepUpRequired, r.Status)
        );
        Assert.Empty(await rig.Store.ListEventsAsync(default));
    }

    [Fact]
    public async Task wc225_qt_42_a_replay_writes_nothing_and_keeps_the_first_step_up_reference()
    {
        var rig = new ThresholdRig();
        var request = Guid.NewGuid();
        var first = await rig.Service.SetAsync(
            "f",
            "*",
            "scenario_pass_share",
            "*",
            95,
            "a reason",
            request,
            false,
            StepUp,
            default
        );
        var later = new ThresholdStepUp(
            "stepup-ffffffffffffffffffffffffffffffff",
            StepUp.At.AddSeconds(30)
        );
        var replay = await rig.Service.SetAsync(
            "f",
            "*",
            "scenario_pass_share",
            "*",
            95,
            "a reason",
            request,
            false,
            later,
            default
        );

        Assert.Equal(ThresholdSetStatus.Applied, first.Status);
        Assert.Equal(ThresholdSetStatus.Replayed, replay.Status);
        var events = await rig.Store.ListEventsAsync(default);
        Assert.Single(events);
        Assert.Equal(StepUp.Ref, events[0].StepUpRef);
    }

    private static ThresholdEvent Link(
        string previous,
        long version,
        decimal? old,
        decimal value,
        string? stepUpRef,
        DateTimeOffset? stepUpAt
    )
    {
        var id = Guid.NewGuid();
        var request = Guid.NewGuid();
        var line = ThresholdChain.EventLine(
            id,
            request,
            "*",
            "runs_per_scenario",
            "*",
            "SET",
            old,
            value,
            version,
            "founder-1",
            "tuning",
            false,
            stepUpRef,
            stepUpAt
        );
        return new ThresholdEvent(
            id,
            request,
            "*",
            "runs_per_scenario",
            "*",
            "SET",
            old,
            value,
            "tuning",
            "founder-1",
            false,
            false,
            version,
            previous,
            ThresholdChain.RowHash(previous, line),
            ThresholdRig.Now,
            stepUpRef,
            stepUpAt
        );
    }

    [Fact]
    public void wc225_qt_43_the_step_up_reference_is_inside_the_hash_and_older_events_keep_verifying()
    {
        var legacy = ThresholdChain.EventLine(
            Guid.Empty,
            Guid.Empty,
            "*",
            "runs_per_scenario",
            "*",
            "SET",
            5m,
            3m,
            1,
            "founder-1",
            "tuning",
            true
        );
        var v2 = ThresholdChain.EventLine(
            Guid.Empty,
            Guid.Empty,
            "*",
            "runs_per_scenario",
            "*",
            "SET",
            5m,
            3m,
            1,
            "founder-1",
            "tuning",
            true,
            "stepup-abc12345",
            StepUp.At
        );
        Assert.Equal($"{legacy}|stepup|stepup-abc12345|{StepUp.At.ToUnixTimeSeconds()}", v2);

        var old = Link(string.Empty, 1, null, 3m, null, null);
        var next = Link(old.RowHash, 2, 3m, 4m, StepUp.Ref, StepUp.At);
        Assert.True(ThresholdChain.Verify([old, next]));
        Assert.False(ThresholdChain.Verify([old, next with { StepUpRef = "stepup-altered0001" }]));
        Assert.False(ThresholdChain.Verify([old, next with { StepUpAt = StepUp.At.AddHours(1) }]));
        Assert.False(ThresholdChain.Verify([old, next with { StepUpRef = null, StepUpAt = null }]));
    }

    [Fact]
    public async Task wc225_qt_44_the_step_up_evidence_is_stored_chained_and_a_half_record_is_refused()
    {
        var store = new PostgresQualityThresholdStore(database.App);
        var change = new ThresholdChange(
            Guid.NewGuid(),
            "*",
            "gain_over_plain_prompt",
            "*",
            ThresholdActions.Set,
            0.7m,
            "the Founder tuned it",
            "founder-1",
            false,
            false,
            ThresholdRig.Now,
            StepUp.Ref,
            StepUp.At
        );
        var first = await store.ApplyAsync(change, default);
        var replay = await store.ApplyAsync(change, default);

        Assert.Equal(ThresholdApplyOutcome.Applied, first.Outcome);
        Assert.Equal(ThresholdApplyOutcome.Replayed, replay.Outcome);
        var events = await store.ListEventsAsync(default);
        var stored = events.Single(e => e.RequestId == change.RequestId);
        Assert.Equal(StepUp.Ref, stored.StepUpRef);
        Assert.Equal(StepUp.At.ToUnixTimeSeconds(), stored.StepUpAt!.Value.ToUnixTimeSeconds());
        Assert.True(ThresholdChain.Verify(events));

        await Assert.ThrowsAsync<PostgresException>(() =>
            database.ExecuteAsync(
                "INSERT INTO business.quality_threshold_events (request_id, professional_type_id, threshold_key, action, new_value, reason, "
                    + "changed_by, set_version, prev_hash, row_hash, stepup_ref) VALUES (gen_random_uuid(), '*', 'gain_over_plain_prompt', 'SET', 1, "
                    + $"'half record', 'founder-1', 9999, '', '{new string('a', 64)}', 'stepup-0123456789')"
            )
        );
    }
}
