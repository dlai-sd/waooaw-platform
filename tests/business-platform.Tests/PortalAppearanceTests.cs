// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R001, WC203-R004
// Constitutional basis: C-023, C-026, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class PortalAppearanceTests
{
    [Theory]
    [InlineData("")]
    [InlineData("skin=classic")]
    [InlineData("skin=sunrise&accent=%23ad994c&tone=ink&corners=round&depth=rich&pulse=off")]
    [InlineData(
        "density=compact&motion=reduce&dock=bottom&edit=modal&voice=guide&sections=steps&welcomed=1"
    )]
    public void AcceptsKnownChoices(string value) => Assert.True(PortalAppearance.IsValid(value));

    [Fact]
    public void AnAbsentValueIsAccepted() => Assert.True(PortalAppearance.IsValid(null));

    [Theory]
    [InlineData("skin=neon")]
    [InlineData("colour=red")]
    [InlineData("skin=classic&skin=pulse")]
    [InlineData("skin=")]
    [InlineData("=classic")]
    [InlineData("skin")]
    [InlineData("skin=classic&")]
    [InlineData("accent=%23ad994")]
    [InlineData("accent=%23ad99zz")]
    [InlineData("accent=%23ad994c1")]
    [InlineData("accent=ad994c1111")]
    [InlineData("welcomed=2")]
    [InlineData("motion=on")]
    [InlineData("skin=classic;drop table")]
    [InlineData("skin=<script>")]
    public void RefusesAnythingElse(string value) => Assert.False(PortalAppearance.IsValid(value));

    [Fact]
    public void RefusesAValueThatIsTooLong() =>
        Assert.False(PortalAppearance.IsValid(new string('a', PortalAppearance.MaxLength + 1)));

    private static PortalAppearanceController Controller(
        Mock<IPortalAppearanceStore> store,
        params Claim[] claims
    )
    {
        var context = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test")),
        };
        return new PortalAppearanceController(store.Object)
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };
    }

    [Fact]
    public async Task ReadsAndReplacesTheAppearanceOfTheSignedInPersonOnly()
    {
        var store = new Mock<IPortalAppearanceStore>();
        store.Setup(s => s.GetAsync("issuer-1", "person-1", default)).ReturnsAsync("skin=classic");
        var controller = Controller(
            store,
            new Claim("iss", "issuer-1"),
            new Claim("sub", "person-1")
        );

        var read = Assert.IsType<OkObjectResult>(await controller.GetAsync(default));
        Assert.Contains("skin=classic", read.Value!.ToString());

        var saved = Assert.IsType<OkObjectResult>(
            await controller.ReplaceAsync(new("1", "dock=bottom"), default)
        );
        Assert.Contains("dock=bottom", saved.Value!.ToString());
        store.Verify(s => s.SaveAsync("issuer-1", "person-1", "dock=bottom", default), Times.Once);
    }

    [Fact]
    public async Task RefusesAnInvalidValueOrSchemaAndSavesNothing()
    {
        var store = new Mock<IPortalAppearanceStore>();
        var controller = Controller(store, new Claim("sub", "person-1"));

        var badValue = Assert.IsType<ObjectResult>(
            await controller.ReplaceAsync(new("1", "skin=neon"), default)
        );
        var badSchema = Assert.IsType<ObjectResult>(
            await controller.ReplaceAsync(new("2", "skin=classic"), default)
        );

        Assert.Equal(400, badValue.StatusCode);
        Assert.Equal(400, badSchema.StatusCode);
        store.Verify(
            s => s.SaveAsync(It.IsAny<string>(), It.IsAny<string>(), It.IsAny<string>(), default),
            Times.Never
        );
    }

    [Fact]
    public async Task ClearsTheAppearanceWhenTheValueIsAbsent()
    {
        var store = new Mock<IPortalAppearanceStore>();
        var controller = Controller(store, new Claim("sub", "person-1"));

        Assert.IsType<OkObjectResult>(await controller.ReplaceAsync(new("1", null!), default));

        store.Verify(s => s.SaveAsync("keycloak-local", "person-1", "", default), Times.Once);
    }

    [Fact]
    public async Task WithoutASubjectTheAnswerIsUnauthorized()
    {
        var store = new Mock<IPortalAppearanceStore>();
        var controller = Controller(store);

        Assert.IsType<UnauthorizedResult>(await controller.GetAsync(default));
        Assert.IsType<UnauthorizedResult>(await controller.ReplaceAsync(new("1", ""), default));
    }
}
