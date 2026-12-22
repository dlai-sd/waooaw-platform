// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §9
// Constitutional basis: C-049, C-059, C-063

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.QualityThresholds;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.QualityThresholds;

public sealed class QualityThresholdCatalogueTests
{
    private static readonly QualityThresholdCatalogue Catalogue = new ThresholdRig().Catalogue;

    private static string Contract() =>
        File.ReadAllText(
            RepositoryPaths.Resolve(
                "work-contracts/WC-225-common-professional-intelligence-engine.md"
            )
        );

    [Fact]
    public void wc225_qt_01_the_catalogue_holds_fourteen_tunables_and_seven_floors_and_names_no_professional()
    {
        Assert.Equal(14, Catalogue.Tunables.Count);
        Assert.Equal(7, Catalogue.Floors.Count);
        Assert.Equal(
            Catalogue.Tunables.Count,
            Catalogue.Tunables.Select(t => t.Key).Distinct().Count()
        );
        var text = File.ReadAllText(
            RepositoryPaths.Resolve(
                "src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json"
            )
        );
        foreach (
            var professional in new[]
            {
                "dma",
                "digital_marketing",
                "trading",
                "tutor",
                "agri",
                "beauty",
                "dental",
            }
        )
            Assert.DoesNotContain(professional, text, StringComparison.OrdinalIgnoreCase);
        Assert.Matches("^[0-9a-f]{64}$", Catalogue.Digest);
    }

    [Fact]
    public void wc225_qt_02_every_initial_value_and_range_equals_the_contract_table()
    {
        var rows = Regex.Matches(
            Contract(),
            @"^\| `(?<key>[a-z0-9_]+)` [^|]*\| (?<initial>[+\d.]+)[^|]*\| (?<min>[\d.]+) to (?<max>[\d.]+) \|",
            RegexOptions.Multiline
        );
        Assert.Equal(14, rows.Count);
        foreach (Match row in rows)
        {
            var tunable = Catalogue.Tunable(row.Groups["key"].Value);
            Assert.NotNull(tunable);
            var parse = (string text) =>
                decimal.Parse(
                    text.TrimStart('+'),
                    System.Globalization.CultureInfo.InvariantCulture
                );
            Assert.Equal(parse(row.Groups["initial"].Value), tunable!.Initial);
            Assert.Equal(parse(row.Groups["min"].Value), tunable.Min);
            Assert.Equal(parse(row.Groups["max"].Value), tunable.Max);
            Assert.True(tunable.Allows(tunable.Initial), tunable.Key);
        }
    }

    [Fact]
    public void wc225_qt_03_every_floor_in_the_contract_is_a_locked_floor_in_the_catalogue()
    {
        Assert.All(
            new[]
            {
                "critical_failures",
                "authority_suites_pass",
                "guard_seed_refused",
                "critical_scenarios_all_runs",
                "isolation_suites_pass",
                "verified_completions",
                "expert_validation",
            },
            key =>
            {
                Assert.NotNull(Catalogue.Floor(key));
                Assert.Null(Catalogue.Tunable(key));
            }
        );
    }

    [Fact]
    public void wc225_qt_04_the_pass_arithmetic_holds_for_every_permitted_setting()
    {
        var f = Catalogue.Tunable("ordinary_pass_fraction")!;
        var n = Catalogue.Tunable("runs_per_scenario")!;
        for (var runs = (int)n.Min; runs <= (int)n.Max; runs++)
        {
            var previous = 0;
            for (var fraction = f.Min; fraction <= f.Max; fraction += f.Step)
            {
                Assert.True(f.Allows(fraction));
                var needed = QualityThresholdCatalogue.RequiredPasses(runs, fraction);
                Assert.InRange(needed, 2, runs);
                Assert.True(needed >= previous, $"monotonic at N={runs}, f={fraction}");
                previous = needed;
            }

            Assert.Equal(runs, QualityThresholdCatalogue.RequiredPasses(runs, 1.0m));
        }

        Assert.Equal(
            [3, 4, 8],
            new[] { 3, 5, 10 }.Select(runs => QualityThresholdCatalogue.RequiredPasses(runs, 0.8m))
        );
    }

    [Fact]
    public void wc225_qt_05_looser_is_decided_by_the_direction_of_each_threshold()
    {
        var share = Catalogue.Tunable("scenario_pass_share")!;
        var latency = Catalogue.Tunable("turn_latency_p95_seconds")!;
        Assert.True(share.IsLooserThan(85, 90));
        Assert.False(share.IsLooserThan(95, 90));
        Assert.True(latency.IsLooserThan(8, 6));
        Assert.False(latency.IsLooserThan(4, 6));
        Assert.True(Catalogue.Tunable("turn_cost_paise_mean")!.PerLanguage);
        Assert.False(Catalogue.Tunable("scenario_pass_share")!.PerLanguage);
    }

    [Fact]
    public void wc225_qt_06_the_canonical_vectors_match_the_evaluation_harness()
    {
        const string line =
            "00000000-0000-0000-0000-000000000001|10000000-0000-0000-0000-000000000001|*|runs_per_scenario|*|SET|5|3|1|founder-1|"
            + "c72dee7fe8e800e2c79d7566655fc1f089ecccb122fbb410d311f35520b5604d|true";
        var built = ThresholdChain.EventLine(
            Guid.Parse("00000000-0000-0000-0000-000000000001"),
            Guid.Parse("10000000-0000-0000-0000-000000000001"),
            "*",
            "runs_per_scenario",
            "*",
            "SET",
            5.0m,
            3m,
            1,
            "founder-1",
            "tuning",
            true
        );
        Assert.Equal(line, built);
        Assert.Equal(
            "fae0616426c7cde86b3104116e9795f50430e4c494b03e0949204ab426cd090f",
            ThresholdChain.RowHash(string.Empty, built)
        );
        Assert.Equal("5", QualityThresholdCatalogue.CanonicalNumber(5.0m));
        Assert.Equal("0.8", QualityThresholdCatalogue.CanonicalNumber(0.80m));
        Assert.Equal(string.Empty, QualityThresholdCatalogue.CanonicalNumber(null));
    }

    [Fact]
    public void wc225_qt_07_the_snapshot_digest_is_stable_and_matches_the_evaluation_harness_vector()
    {
        ThresholdSnapshotValue[] values =
        [
            new("beauty", "turn_cost_paise_mean", "mr", 55.5m, false),
            new("*", "scenario_pass_share", "*", 90m, true),
            new("*", "runs_per_scenario", "*", 3m, false),
        ];
        var snapshot = new ThresholdSnapshot(
            QualityThresholdService.SnapshotSchema,
            1,
            "all",
            values,
            [],
            "fae0616426c7cde86b3104116e9795f50430e4c494b03e0949204ab426cd090f",
            new string('c', 64),
            "founder-1",
            ThresholdRig.Now,
            null,
            string.Empty
        );
        Assert.Equal(
            "caf456d11f26c57d2e3db77d76131cf8b7e181282dc1f771364228d573973d6f",
            QualityThresholdService.Digest(snapshot)
        );
        Assert.Equal(
            QualityThresholdService.Digest(snapshot),
            QualityThresholdService.Digest(
                snapshot with
                {
                    Values = [.. values.AsEnumerable().Reverse()],
                }
            )
        );
        Assert.NotNull(JsonSerializer.Serialize(snapshot));
    }
}
