// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R001, WC205-R002
// Constitutional basis: C-023, C-026, C-059, C-063

using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class ExpertNameTests
{
    [Theory]
    [InlineData("Priya")]
    [InlineData("Ra")]
    [InlineData("WOW-DMA")]
    [InlineData("Ravi-Kumar")]
    [InlineData("O'Neil Jr.")]
    [InlineData("7th Heaven")]
    [InlineData("प्रिया")]
    [InlineData("அருண்")]
    [InlineData("नमस्ते मित्र")]
    public void AcceptsNamesInAnyScript(string value) =>
        Assert.Equal(value, ExpertName.Normalize(value));

    [Fact]
    public void TrimsTheEndsAndCollapsesInnerWhitespace() =>
        Assert.Equal("Asha Rao", ExpertName.Normalize("  Asha \t  Rao  "));

    [Fact]
    public void AllowsTwentyFourCharactersAndRefusesTwentyFive()
    {
        Assert.Equal(new string('a', 24), ExpertName.Normalize(new string('a', 24)));
        Assert.Null(ExpertName.Normalize(new string('a', 25)));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("A")]
    [InlineData("<b>Priya</b>")]
    [InlineData("Priya/Rao")]
    [InlineData("Priya@home")]
    [InlineData("Pri_ya")]
    [InlineData("-Priya")]
    [InlineData(".Priya")]
    [InlineData("'Priya")]
    [InlineData("Priya 😀")]
    public void RefusesAnythingElse(string? value) => Assert.Null(ExpertName.Normalize(value));

    [Theory]
    [InlineData("<script>")]
    [InlineData("x")]
    [InlineData(null)]
    public async Task RefusesAnInvalidNameAndSavesNothing(string? name)
    {
        var store = new Mock<IExpertNameStore>();
        var controller = new ExpertNameController(null!, store.Object)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };

        var refused = Assert.IsType<ObjectResult>(
            await controller.ReplaceAsync(
                Guid.NewGuid(),
                new ReplaceExpertNameRequest(name),
                default
            )
        );

        Assert.Equal(400, refused.StatusCode);
        store.Verify(
            s =>
                s.SaveAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<string>(),
                    It.IsAny<CancellationToken>()
                ),
            Times.Never
        );
    }
}
