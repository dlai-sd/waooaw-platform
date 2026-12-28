// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.4 (WC229-R045)
// Constitutional basis: C-023, C-049, C-059, C-063
// The generic engine knows no channel: every channel below is a synthetic definition supplied as data. CS-P34-01 a supported format, count and caption length passes and dispatch
// proceeds only under the existing approval; CS-P34-02 each definition is bound to a family, a source, a version and a verification, and an unbound one fails the check;
// EM1-P3.4-3 an item that fails the preflight, or whose approval is for another version, is blocked with a closed code and the approval is not reused.

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229FormatRuleTests
{
    private static readonly DateOnly Today = new(2026, 12, 28);

    private static string Definition(
        string id = "def_alpha",
        string family = "FAMILY_ALPHA",
        string status = "VERIFIED",
        string verifiedBy = "\"platform-it-expert\"",
        string source =
            "{\"ref\": \"integration-docs/alpha\", \"version\": \"2026-12\", \"retrievedOn\": \"2026-12-20\"}",
        string expires = "\"2027-06-30\"",
        string constraints =
            "[{\"id\": \"c1\", \"path\": \"/caption\", \"kind\": \"maxLength\", \"value\": 20, \"code\": \"CAPTION_TOO_LONG\"}, {\"id\": \"c2\", \"path\": \"/assets\", \"kind\": \"maxItems\", \"value\": 2, \"code\": \"ASSET_COUNT_EXCEEDED\"}, {\"id\": \"c3\", \"path\": \"/assets\", \"kind\": \"allowedValues\", \"value\": [\"IMAGE\", \"VIDEO\"], \"code\": \"FORMAT_UNSUPPORTED\"}]"
    ) =>
        $$"""
            {"definitionId": "{{id}}", "constraintsVersion": "1", "applicability": {"family": "{{family}}", "description": "synthetic", "from": "2026-12-01"},
             "source": {{source}},
             "verification": {"status": "{{status}}", "verifiedBy": {{verifiedBy}}, "verifiedOn": "2026-12-21", "method": "read against the published documentation", "expiresOn": {{expires}}},
             "constraints": {{constraints}}}
            """;

    private static FormatConstraintLoad Load(params string[] definitions) =>
        FileFormatConstraintSource.Parse(
            $$"""{"schema": "waooaw.format-constraints/v1", "documentVersion": "1", "definitions": [{{string.Join(",", definitions)}}]}"""
        );

    private static JsonElement Rendering(
        string caption = "A short caption",
        params string[] assets
    ) =>
        JsonSerializer.SerializeToElement(
            new { caption, assets = assets.Length == 0 ? ["IMAGE"] : assets }
        );

    private static FormatEvaluation Check(
        FormatConstraintLoad load,
        JsonElement rendering,
        string family = "FAMILY_ALPHA"
    ) => FormatConstraintEngine.Evaluate(load, family, "op.create", rendering, Today);

    [Fact]
    public void ASupportedFormatCountAndCaptionLengthPassesUnderAVerifiedDefinition()
    {
        var verdict = Check(Load(Definition()), Rendering());
        Assert.True(verdict.Passed);
        Assert.Equal(["def_alpha"], verdict.Enforced);
        Assert.True(
            Check(Load(Definition()), Rendering(new string('a', 20), "IMAGE", "VIDEO")).Passed
        );
    }

    [Theory]
    [InlineData("A caption that is far too long for the limit", "IMAGE", "CAPTION_TOO_LONG")]
    [InlineData("ok", "IMAGE,IMAGE,IMAGE", "ASSET_COUNT_EXCEEDED")]
    [InlineData("ok", "DOCUMENT", "FORMAT_UNSUPPORTED")]
    public void AnItemThatBreaksAVerifiedConstraintIsBlockedWithTheDefinitionsOwnCodeBeforeAnyProviderCall(
        string caption,
        string assets,
        string code
    )
    {
        var verdict = Check(Load(Definition()), Rendering(caption, assets.Split(',')));
        Assert.False(verdict.Passed);
        Assert.Equal(code, verdict.Code);
    }

    [Fact]
    public void ANewChannelOrAChangedLimitIsOnlyAnotherDefinitionAndTheEngineIsUntouched()
    {
        var two = Load(
            Definition(),
            Definition(
                id: "def_beta",
                family: "FAMILY_BETA",
                constraints: "[{\"id\": \"c1\", \"path\": \"/caption\", \"kind\": \"maxLength\", \"value\": 5, \"code\": \"CAPTION_TOO_LONG\"}]"
            )
        );
        Assert.False(Check(two, Rendering("six chars"), "FAMILY_BETA").Passed);
        Assert.True(Check(two, Rendering("six chars"), "FAMILY_ALPHA").Passed);
        var relaxed = Load(
            Definition(
                constraints: "[{\"id\": \"c1\", \"path\": \"/caption\", \"kind\": \"maxLength\", \"value\": 200, \"code\": \"CAPTION_TOO_LONG\"}]"
            )
        );
        Assert.True(Check(relaxed, Rendering(new string('a', 100))).Passed);
        // A family no definition names is not constrained by this engine; the family's own checks, approval and admission stay as they are.
        Assert.True(Check(two, Rendering("anything at all"), "FAMILY_OTHER").Passed);
    }

    [Theory]
    [InlineData("UNVERIFIED", "\"platform-it-expert\"", "\"2027-06-30\"")]
    [InlineData("PENDING", "null", "\"2027-06-30\"")]
    [InlineData("VERIFIED", "null", "\"2027-06-30\"")]
    [InlineData("VERIFIED", "\"platform-it-expert\"", "\"2026-12-01\"")]
    public void AnUnverifiedIncompletelyVerifiedOrExpiredDefinitionIsNeverEnforcedAsOfficialAndIsDisclosed(
        string status,
        string by,
        string expires
    )
    {
        var verdict = Check(
            Load(Definition(status: status, verifiedBy: by, expires: expires)),
            Rendering(new string('a', 500), "DOCUMENT")
        );
        Assert.True(verdict.Passed);
        Assert.Empty(verdict.Enforced);
        Assert.Equal(["FORMAT_CONSTRAINTS_NOT_VERIFIED:def_alpha"], verdict.Disclosures);
    }

    [Fact]
    public void ASourceWithoutAReferenceOrAVersionIsNotVerification()
    {
        var noVersion = Definition(
            source: "{\"ref\": \"integration-docs/alpha\", \"version\": null, \"retrievedOn\": null}"
        );
        var noRef = Definition(
            source: "{\"ref\": \"\", \"version\": \"2026-12\", \"retrievedOn\": null}"
        );
        Assert.Empty(Check(Load(noVersion), Rendering(new string('a', 500))).Enforced);
        Assert.Empty(Check(Load(noRef), Rendering(new string('a', 500))).Enforced);
    }

    [Fact]
    public void AnUnreadableOrMalformedDefinitionFailsClosedAndNothingPassesOnARuleThatCannotBeRead()
    {
        Assert.Equal(
            FormatConstraintCodes.Invalid,
            Check(FileFormatConstraintSource.Parse("{ not json"), Rendering()).Code
        );
        Assert.Equal(
            FormatConstraintCodes.Invalid,
            Check(FileFormatConstraintSource.Parse(null), Rendering()).Code
        );
        Assert.Equal(
            FormatConstraintCodes.Invalid,
            Check(
                FileFormatConstraintSource.Parse("{\"schema\": \"other\", \"definitions\": []}"),
                Rendering()
            ).Code
        );
        var badKind = Definition(
            constraints: "[{\"id\": \"c1\", \"path\": \"/caption\", \"kind\": \"regex\", \"value\": 1, \"code\": \"CAPTION_TOO_LONG\"}]"
        );
        var badPath = Definition(
            constraints: "[{\"id\": \"c1\", \"path\": \"caption\", \"kind\": \"maxLength\", \"value\": 1, \"code\": \"CAPTION_TOO_LONG\"}]"
        );
        var badCode = Definition(
            constraints: "[{\"id\": \"c1\", \"path\": \"/caption\", \"kind\": \"maxLength\", \"value\": 1, \"code\": \"too long\"}]"
        );
        var unbound = Definition(source: "null");
        foreach (var broken in new[] { badKind, badPath, badCode, unbound })
        {
            var verdict = Check(Load(Definition(id: "def_fine"), broken), Rendering());
            Assert.False(verdict.Passed);
            Assert.Equal(FormatConstraintCodes.Invalid, verdict.Code); // one broken definition stops the whole document, including the fine one
        }
        // The shipped integration document is readable and every definition in it is well formed and carries its complete verification; nothing unverified is shipped as enforced.
        var shipped = FileFormatConstraintSource.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve(
                    "src/digital-marketing-agent/integration/business-platform/format-constraints/publication-format-constraints.v1.json"
                )
            )
        );
        Assert.False(shipped.Invalid);
        Assert.All(
            shipped.Document!.Definitions,
            definition =>
            {
                Assert.Null(FormatConstraintEngine.Defect(definition));
                Assert.Equal("VERIFIED", definition.Verification.Status);
                Assert.False(string.IsNullOrWhiteSpace(definition.Verification.VerifiedBy));
                Assert.False(string.IsNullOrWhiteSpace(definition.Source.Ref));
            }
        );
    }

    private sealed class PassingFamily : IFamilyPreflight
    {
        public string Family => "FAMILY_ALPHA";

        public Task<PreflightResult> CheckConnectionAsync(
            ExecutorRequest request,
            CancellationToken ct
        ) => Task.FromResult(PreflightResult.Pass);

        public Task<PreflightResult> CheckTargetAsync(
            ExecutorRequest request,
            CancellationToken ct
        ) => Task.FromResult(PreflightResult.Pass);
    }

    private sealed class Source(FormatConstraintLoad load) : IFormatConstraintSource
    {
        public FormatConstraintLoad Current => load;
    }

    private static ExecutorRequest Request(JsonElement rendering) =>
        new(
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid(),
            1,
            "FAMILY_ALPHA",
            "op.create",
            "TARGET",
            "target_ref",
            "digest",
            "key",
            "canonical",
            DateTimeOffset.UtcNow.AddMinutes(5),
            rendering
        );

    [Fact]
    public async Task TheDispatchTimeCheckRunsInTheExistingConnectionReadinessStepAndFamilyOutcomesAreUnchanged()
    {
        var families = new FamilyPreflights([new PassingFamily()]);
        var clock = new FixedClock(new DateTimeOffset(2026, 12, 28, 9, 0, 0, TimeSpan.Zero));
        var enforcing = new ConnectionReadinessCheck(
            families,
            new Source(Load(Definition())),
            clock
        );
        var refused = await enforcing.RunAsync(
            Request(Rendering(new string('a', 50))),
            new PreflightScratch(),
            default
        );
        Assert.Equal((false, "CAPTION_TOO_LONG"), (refused.Passed, refused.Code));
        Assert.True(
            (await enforcing.RunAsync(Request(Rendering()), new PreflightScratch(), default)).Passed
        );
        // Without a configured source the step is exactly the family's own; a family that is not configured still refuses.
        var plain = new ConnectionReadinessCheck(families);
        Assert.True(
            (
                await plain.RunAsync(
                    Request(Rendering(new string('a', 500))),
                    new PreflightScratch(),
                    default
                )
            ).Passed
        );
        var unknown = new ConnectionReadinessCheck(
            new FamilyPreflights([]),
            new Source(Load(Definition())),
            clock
        );
        Assert.Equal(
            PublicationCodes.NotConfigured,
            (await unknown.RunAsync(Request(Rendering()), new PreflightScratch(), default)).Code
        );
        var broken = new ConnectionReadinessCheck(
            families,
            new Source(FileFormatConstraintSource.Parse("{")),
            clock
        );
        Assert.Equal(
            FormatConstraintCodes.Invalid,
            (await broken.RunAsync(Request(Rendering()), new PreflightScratch(), default)).Code
        );
    }

    private sealed class FixedClock(DateTimeOffset now) : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => now;
    }
}
