// Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R001
// Constitutional basis: C-005, C-023, C-026, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Operations;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class OperationsSignInRelinkControllerTests
{
    private static readonly DateTimeOffset Now = new(2026, 12, 2, 5, 0, 0, TimeSpan.Zero);
    private static readonly Guid Registration = Guid.NewGuid();

    private sealed class FixedClock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => Now;
    }

    private static OperationsSignInRelinkController Controller(
        Mock<ISignInRelink> relink,
        string role = PlatformRoles.Founder,
        bool stepUp = true
    )
    {
        var controller = new OperationsSignInRelinkController(relink.Object, new FixedClock())
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        var claims = new List<Claim> { new(ClaimTypes.Role, role), new("sub", "founder-subject") };
        if (stepUp)
        {
            claims.Add(new Claim("auth_time", Now.ToUnixTimeSeconds().ToString()));
            claims.Add(new Claim("acr", "2"));
            claims.Add(new Claim("amr", "mfa"));
        }
        controller.HttpContext.User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test"));
        return controller;
    }

    [Fact]
    public async Task OnlyTheFounderWithAFreshSignInMayRelink()
    {
        var relink = new Mock<ISignInRelink>(MockBehavior.Strict);

        var other = await Controller(relink, role: "operations_authority").RelinkAsync(Registration, default);
        var stale = await Controller(relink, stepUp: false).RelinkAsync(Registration, default);

        Assert.Equal(403, Assert.IsType<ObjectResult>(other).StatusCode);
        Assert.Equal(403, Assert.IsType<ObjectResult>(stale).StatusCode);
        relink.VerifyNoOtherCalls();
    }

    [Theory]
    [InlineData(SignInRelinkOutcome.Relinked, 200, "RELINKED")]
    [InlineData(SignInRelinkOutcome.AlreadyCurrent, 200, "ALREADY_CURRENT")]
    [InlineData(SignInRelinkOutcome.NoNewSignIn, 409, "NO_NEW_SIGN_IN")]
    [InlineData(SignInRelinkOutcome.Ambiguous, 409, "AMBIGUOUS_SIGN_IN")]
    [InlineData(SignInRelinkOutcome.NewSignInAlreadyBound, 409, "NEW_SIGN_IN_ALREADY_BOUND")]
    [InlineData(SignInRelinkOutcome.NotEligible, 409, "NOT_ELIGIBLE")]
    [InlineData(SignInRelinkOutcome.Unavailable, 503, "SIGN_IN_LOOKUP_UNAVAILABLE")]
    public async Task EachOutcomeAnswersWithItsOwnStatusAndCode(
        SignInRelinkOutcome outcome,
        int status,
        string code
    )
    {
        var relink = new Mock<ISignInRelink>();
        relink.Setup(value => value.RelinkAsync(Registration, It.IsAny<CancellationToken>())).ReturnsAsync(outcome);

        var result = await Controller(relink).RelinkAsync(Registration, default);

        var objectResult = Assert.IsAssignableFrom<ObjectResult>(result);
        Assert.Equal(status, objectResult.StatusCode);
        Assert.Contains(code, System.Text.Json.JsonSerializer.Serialize(objectResult.Value));
    }
}
