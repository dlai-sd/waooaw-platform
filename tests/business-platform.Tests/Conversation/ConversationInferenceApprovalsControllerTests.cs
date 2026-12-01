// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1, D9
// Constitutional basis: C-023, C-059, C-063, C-088
using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class ConversationInferenceApprovalsControllerTests
{
    private static ConversationInferenceApprovalsController Controller(
        string? role,
        bool stepUp,
        out Mock<IDbContextFactory<EmploymentRelationshipDbContext>> factory
    )
    {
        factory = new Mock<IDbContextFactory<EmploymentRelationshipDbContext>>(MockBehavior.Strict);
        var claims = new List<Claim> { new("sub", "user-1") };
        if (role is not null)
            claims.Add(new("role", role));
        if (stepUp)
        {
            claims.Add(new("auth_time", DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString()));
            claims.Add(new("acr", "2"));
            claims.Add(new("amr", "otp"));
        }
        return new(
            new ConversationInferenceBindingApprovalService(factory.Object, TimeProvider.System),
            TimeProvider.System,
            NullLogger<ConversationInferenceApprovalsController>.Instance
        )
        {
            ControllerContext = new()
            {
                HttpContext = new DefaultHttpContext
                {
                    User = new ClaimsPrincipal(new ClaimsIdentity(claims, "Test")),
                },
            },
        };
    }

    private static ConversationInferenceApprovalRequest Request() =>
        new(
            "CUSTOMER_PROFILING",
            "sarvam",
            "sarvam-105b",
            "MID",
            "IN",
            ["en"],
            1000,
            3000,
            DateTimeOffset.UtcNow.AddDays(1),
            new InferencePromptArtifactV1("prompt", "RAW_SYSTEM_CANONICAL_HISTORY_V1"),
            JsonSerializer.SerializeToElement(new { schemaVersion = "1.0" }),
            null
        );

    [Fact]
    public async Task ApprovalWithoutAFreshStrongSignInIsRefusedBeforeAnythingIsRead()
    {
        var controller = Controller("founder", stepUp: false, out var factory);

        var result = await controller.ApproveAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            Request(),
            CancellationToken.None
        );

        var refused = Assert.IsType<ObjectResult>(result);
        Assert.Equal(403, refused.StatusCode);
        Assert.Contains(
            "INFERENCE_APPROVAL_STEP_UP_REQUIRED",
            JsonSerializer.Serialize(refused.Value)
        );
        factory.VerifyNoOtherCalls();
    }

    [Theory]
    [InlineData(null)]
    [InlineData("pricing_admin")]
    public async Task OnlyTheFounderMayReadOrApprove(string? role)
    {
        var controller = Controller(role, stepUp: true, out var factory);

        var approve = await controller.ApproveAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            Request(),
            CancellationToken.None
        );
        var list = await controller.ListAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            CancellationToken.None
        );

        Assert.Equal(403, Assert.IsType<ObjectResult>(approve).StatusCode);
        Assert.Equal(403, Assert.IsType<ObjectResult>(list).StatusCode);
        factory.VerifyNoOtherCalls();
    }

    [Fact]
    public async Task AFounderWithAStrongSignInStillNeedsABody()
    {
        var controller = Controller("founder", stepUp: true, out var factory);

        var result = await controller.ApproveAsync(
            Guid.NewGuid(),
            Guid.NewGuid(),
            null,
            CancellationToken.None
        );

        Assert.Equal(422, Assert.IsType<ObjectResult>(result).StatusCode);
        factory.VerifyNoOtherCalls();
    }
}
