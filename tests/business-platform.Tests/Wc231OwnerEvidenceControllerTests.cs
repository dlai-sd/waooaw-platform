// Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R005, WC231-R006
// Constitutional basis: C-023, C-059, C-063

using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.BusinessPlatform.Services.Ledger;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc231OwnerEvidenceControllerTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly LedgerScope Scope = new(Tenant, Relationship);

    private static (LearningLedgerOwnerController Controller, InMemoryLedgerStore Ledger) Build(
        bool enabled,
        bool participant,
        bool signedIn = true
    )
    {
        var ledger = new InMemoryLedgerStore();
        var access = new Mock<IInboxOwnerAccess>();
        access
            .Setup(item =>
                item.IsActiveParticipantAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(participant);
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [LearningLedgerOwnerController.EnabledKey] = enabled ? "true" : "false",
                }
            )
            .Build();
        var context = new DefaultHttpContext();
        if (signedIn)
            context.Items[CustomerMembershipMiddleware.MembershipItem] =
                new CustomerWorkspaceMembership(Guid.NewGuid(), Tenant, Guid.NewGuid(), ["OWNER"]);
        var controller = new LearningLedgerOwnerController(
            configuration,
            access.Object,
            new LedgerEvidenceExport(ledger, new InMemoryContextFactStore(), TimeProvider.System),
            ledger
        )
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };
        return (controller, ledger);
    }

    private static LessonRecord Lesson(string id) =>
        new(id, "marketing.plan", "private lesson text", null, null, null, DateTimeOffset.UtcNow);

    [Fact]
    // covers CSA-A04-03
    public async Task TheRoutesAreOffUnlessEnabledAndAnyoneButAParticipantGetsNotFound()
    {
        var off = Build(enabled: false, participant: true);
        Assert.IsType<NotFoundObjectResult>(
            await off.Controller.ExportAsync(Relationship, default)
        );
        var stranger = Build(enabled: true, participant: false);
        Assert.IsType<NotFoundObjectResult>(
            await stranger.Controller.ExportAsync(Relationship, default)
        );
        Assert.IsType<NotFoundObjectResult>(
            await stranger.Controller.EraseLessonAsync(Relationship, "ls_x", default)
        );
        var anonymous = Build(enabled: true, participant: true, signedIn: false);
        Assert.IsType<NotFoundObjectResult>(
            await anonymous.Controller.ExportAsync(Relationship, default)
        );
    }

    [Fact]
    public async Task AParticipantExportsAndErasesOneLessonOfTheirOwnRelationshipOnly()
    {
        var (controller, ledger) = Build(enabled: true, participant: true);
        await ledger.AddLessonAsync(Scope, Lesson("ls_mine00000001"), default);
        var other = new LedgerScope(Tenant, Guid.NewGuid());
        await ledger.AddLessonAsync(other, Lesson("ls_other0000001"), default);

        var erased = Assert.IsType<OkObjectResult>(
            await controller.EraseLessonAsync(Relationship, "ls_mine00000001", default)
        );
        Assert.Contains("ERASED", erased.Value!.ToString());
        Assert.IsType<OkObjectResult>(
            await controller.EraseLessonAsync(Relationship, "ls_mine00000001", default)
        );
        Assert.IsType<NotFoundObjectResult>(
            await controller.EraseLessonAsync(Relationship, "ls_other0000001", default)
        );

        var exported = Assert.IsType<OkObjectResult>(
            await controller.ExportAsync(Relationship, default)
        );
        var bundle = Assert.IsType<LedgerEvidenceBundle>(exported.Value);
        var lesson = Assert.Single(bundle.Lessons);
        Assert.True(lesson.Erased);
        Assert.Equal(string.Empty, lesson.Text);
        Assert.False(Assert.Single(await ledger.LessonsForExportAsync(other, default)).Erased);
    }
}
