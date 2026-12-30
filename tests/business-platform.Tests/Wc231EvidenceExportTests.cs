// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R005
// Constitutional basis: C-023, C-049, C-059, C-063
// Synthetic data only: the real ledger and context stores over a throwaway PostgreSQL with the real migrations.

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc231EvidenceExportTests(Wc231Database database) : IClassFixture<Wc231Database>
{
    private static readonly DateTimeOffset At = new(2026, 12, 1, 0, 0, 0, TimeSpan.Zero);
    private static readonly MatchIdentity Identity = new(
        "goal_a",
        1,
        "all customers",
        "wk_1",
        At,
        At.AddDays(7)
    );

    private PostgresLedgerStore Store() => new(database.App, lessonPayloadStore: true);

    private ImprovementLedgerService Service() =>
        new(
            Store(),
            new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
            new Wc213RecordingDenials(),
            TimeProvider.System,
            new LedgerOptions(StrictMatching: true)
        );

    private async Task<(string LessonId, string ReconciliationId)> Seed(
        LedgerScope scope,
        string text
    )
    {
        var ledger = Service();
        await ledger.RecordPredictionAsync(
            scope,
            new PredictionInput(
                "marketing.plan",
                "1.0.0",
                "ledger.prediction",
                "inv_1",
                "weekly_enquiries",
                10m,
                20m,
                "enquiries",
                "low",
                28,
                ["last month"],
                Identity
            ),
            "k1",
            default
        );
        var result = await ledger.RecordResultAsync(
            scope,
            new ResultInput(
                "ev1",
                1,
                "weekly_enquiries",
                25m,
                "enquiries",
                At.AddDays(7),
                "platform.observation",
                "wk_1",
                "ev_1",
                ResultDerivations.Independent,
                Identity
            ),
            default
        );
        var lesson = await ledger.RecordLessonAsync(
            scope,
            new LessonInput(
                "marketing.plan",
                text,
                "timing matters",
                "saves up",
                result.Reconciliation!.ReconciliationId,
                Identity with
                {
                    Metric = "weekly_enquiries",
                    Unit = "enquiries",
                }
            ),
            "lk1",
            default
        );
        await Store().RecordLearningConsentAsync(scope, "GRANTED", "owner", default);
        var facts = new PostgresContextFactStore(database.App);
        await facts.AppendAsync(
            scope.TenantId,
            scope.RelationshipId,
            new ContextFact(
                "business.name",
                "SAID",
                JsonSerializer.SerializeToElement("Asha Dental"),
                "ev_fact",
                At
            ),
            "OWNER_CHAT",
            At,
            default
        );
        return (lesson.LessonId, result.Reconciliation!.ReconciliationId);
    }

    private LedgerEvidenceExport Export() =>
        new(Store(), new PostgresContextFactStore(database.App), TimeProvider.System);

    [Fact]
    // covers CSA-A04-01
    public async Task TheExportHoldsEveryKindOfEvidenceOfOneRelationshipAndShowsErasedTextAsErased()
    {
        var scope = new LedgerScope(Guid.NewGuid(), Guid.NewGuid());
        var other = new LedgerScope(Guid.NewGuid(), Guid.NewGuid());
        var (lessonId, _) = await Seed(scope, "Reels at 7pm got more saves");
        await Seed(other, "another relationship's private lesson");
        await Store().EraseLessonAsync(scope, lessonId, "CUSTOMER_REQUEST", "owner", default);

        var bundle = await Export().ExportAsync(scope.TenantId, scope.RelationshipId, default);

        Assert.Equal(scope.RelationshipId, bundle.RelationshipId);
        var lesson = Assert.Single(bundle.Lessons);
        Assert.True(lesson.Erased);
        Assert.Equal(string.Empty, lesson.Text);
        Assert.Single(bundle.Predictions);
        Assert.Single(bundle.Results);
        Assert.Single(bundle.Reconciliations);
        Assert.Equal("GRANTED", Assert.Single(bundle.ConsentEvents).State);
        Assert.Equal("business.name", Assert.Single(bundle.MemoryFacts).Key);
        Assert.Empty(bundle.SupersessionHistory);
        Assert.DoesNotContain("another relationship", JsonSerializer.Serialize(bundle));
    }

    [Fact]
    // covers CSA-A05-04, CSA-A04-02
    public async Task AnErasedLessonsTextIsInNoServedLessonNorAnyProjectionOfTheExportAndNoCredentialIsExported()
    {
        var scope = new LedgerScope(Guid.NewGuid(), Guid.NewGuid());
        const string text = "Reels at 7pm got more saves";
        var (lessonId, _) = await Seed(scope, text);
        await Store().AddLessonApplicationsAsync(scope, [lessonId], "run-1:1", At, default);
        Assert.Contains(text, JsonSerializer.Serialize(await Store().LessonsAsync(scope, default)));
        await Store().EraseLessonAsync(scope, lessonId, "CUSTOMER_REQUEST", "owner", default);

        var bundle = await Export().ExportAsync(scope.TenantId, scope.RelationshipId, default);

        Assert.Empty(await Store().LessonsAsync(scope, default));
        Assert.Equal(lessonId, Assert.Single(bundle.LessonApplications).LessonId);
        var exported = JsonSerializer.Serialize(bundle);
        Assert.DoesNotContain(text, exported);
        Assert.Single(bundle.Reconciliations);
        Assert.Single(bundle.MemoryFacts);
        Assert.False(ContextCredentialScan.LooksLikeCredential(exported));
    }

    [Fact]
    public async Task TheExportCarriesTheSupersessionHistoryOfACorrectedFigure()
    {
        var scope = new LedgerScope(Guid.NewGuid(), Guid.NewGuid());
        var (_, reconciliationId) = await Seed(scope, "a lesson");
        var ledger = Service();
        var corrected = await ledger.RecordResultAsync(
            scope,
            new ResultInput(
                "ev2",
                2,
                "weekly_enquiries",
                15m,
                "enquiries",
                At.AddDays(7),
                "platform.observation",
                "wk_1",
                "ev_2",
                ResultDerivations.Independent,
                Identity
            ),
            default
        );
        await ledger.SupersedeReconciliationAsync(
            scope,
            scope.RelationshipId,
            reconciliationId,
            corrected.ResultId!,
            "figure corrected",
            new ComparisonApprover(scope.TenantId, scope.RelationshipId, "owner_1", "owner"),
            default
        );

        var bundle = await Export().ExportAsync(scope.TenantId, scope.RelationshipId, default);

        var link = Assert.Single(bundle.SupersessionHistory);
        Assert.Equal(reconciliationId, link.SupersedesReconciliationId);
        Assert.Equal("figure corrected", link.Reason);
    }
}
