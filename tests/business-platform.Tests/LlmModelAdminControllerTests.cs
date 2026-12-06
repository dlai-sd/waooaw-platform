// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002, WC198-R003
// constitutional_basis: C-023, C-051, C-059, C-063

using System.Reflection;
using System.Security.Claims;
using System.Text;
using System.Text.Json;
using FluentAssertions;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class LlmModelAdminControllerTests
{
    private readonly Mock<ILlmModelAdminService> _service = new(MockBehavior.Strict);

    private LlmModelAdminController Controller(
        string? role,
        bool stepUp,
        string? body = null,
        bool authenticated = true
    )
    {
        var claims = new List<Claim> { new("participant_id", "founder-1") };
        if (role is not null)
            claims.Add(new("participant_role", role));
        if (stepUp)
        {
            claims.Add(new("amr", "mfa"));
            claims.Add(new("acr", "2"));
            claims.Add(
                new(
                    "auth_time",
                    DateTimeOffset.UtcNow.AddMinutes(-1).ToUnixTimeSeconds().ToString()
                )
            );
        }
        var http = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(
                authenticated ? new ClaimsIdentity(claims, "test") : new ClaimsIdentity()
            ),
        };
        http.Request.Body = new MemoryStream(Encoding.UTF8.GetBytes(body ?? "{}"));
        return new LlmModelAdminController(_service.Object, Mock.Of<IProviderModelLister>())
        {
            ControllerContext = new ControllerContext { HttpContext = http },
        };
    }

    private static (int Status, JsonElement Body) Problem(IActionResult result)
    {
        var content = result.Should().BeOfType<ContentResult>().Subject;
        content.ContentType.Should().Be("application/problem+json");
        return (content.StatusCode!.Value, JsonDocument.Parse(content.Content!).RootElement);
    }

    private static readonly LlmModelSummary Summary = new(
        Guid.NewGuid(),
        Guid.NewGuid(),
        "google",
        "Google Gemini",
        "Gemini Flash",
        "2.0",
        null,
        "FREE",
        true,
        true,
        null,
        DateTimeOffset.UtcNow
    );

    [Fact]
    public void TheRoutesAreStaffAndCustomerRoutesAtTheirOwnPaths()
    {
        var admin = typeof(LlmModelAdminController);
        admin.GetCustomAttribute<AuthorizeAttribute>().Should().NotBeNull();
        admin.GetCustomAttribute<StaffIdentityRouteAttribute>().Should().NotBeNull();
        admin.GetCustomAttribute<RouteAttribute>()!.Template.Should().Be("api/v1/admin/models");

        var customer = typeof(CustomerModelsController);
        customer.GetCustomAttribute<AuthorizeAttribute>().Should().NotBeNull();
        customer
            .GetCustomAttribute<CustomerIdentityRouteAttribute>()!
            .RequiresMembership.Should()
            .BeTrue();
        customer.GetCustomAttribute<RouteAttribute>()!.Template.Should().Be("api/v1/models");
    }

    [Fact]
    public async Task TheFounderCanListWithoutStepUp()
    {
        _service.Setup(s => s.ListAsync(It.IsAny<CancellationToken>())).ReturnsAsync([Summary]);
        var controller = Controller("founder", stepUp: false);

        var result = await controller.ListAsync(CancellationToken.None);

        result.Should().BeOfType<OkObjectResult>();
        controller.Response.Headers.CacheControl.ToString().Should().Be("no-store");
    }

    [Fact]
    public async Task ChangingTheListNeedsAFreshStepUpAndTheFounderRole()
    {
        var withoutStepUp = Problem(
            await Controller("founder", stepUp: false, "{}").CreateAsync(CancellationToken.None)
        );
        withoutStepUp.Status.Should().Be(403);
        withoutStepUp.Body.GetProperty("code").GetString().Should().Be("MODEL_STEP_UP_REQUIRED");

        var notFounder = Problem(
            await Controller("staff", stepUp: true).ListAsync(CancellationToken.None)
        );
        notFounder.Status.Should().Be(403);
        notFounder.Body.GetProperty("code").GetString().Should().Be("MODEL_FORBIDDEN");

        var signedOut = Problem(
            await Controller(null, stepUp: false, authenticated: false)
                .ListAsync(CancellationToken.None)
        );
        signedOut.Status.Should().Be(401);
        _service.VerifyNoOtherCalls();
    }

    [Fact]
    public async Task ACreateAndAnUpdateReadTheBodyAndDeleteAnswersNoContent()
    {
        var id = Guid.NewGuid();
        _service
            .Setup(s =>
                s.CreateAsync(
                    It.Is<LlmModelRequest>(r =>
                        r.DisplayName == "Gemini Flash" && r.CostTier == "FREE"
                    ),
                    "founder-1",
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(Summary);
        _service
            .Setup(s =>
                s.UpdateAsync(
                    id,
                    It.Is<LlmModelRequest>(r => r.Enabled == false),
                    "founder-1",
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(Summary);
        _service
            .Setup(s => s.DeleteAsync(id, It.IsAny<CancellationToken>()))
            .Returns(Task.CompletedTask);

        var created = await Controller(
                "founder",
                stepUp: true,
                "{\"displayName\":\"Gemini Flash\",\"costTier\":\"FREE\"}"
            )
            .CreateAsync(CancellationToken.None);
        var updated = await Controller("founder", stepUp: true, "{\"enabled\":false}")
            .UpdateAsync(id, CancellationToken.None);
        var deleted = await Controller("founder", stepUp: true)
            .DeleteAsync(id, CancellationToken.None);

        created.Should().BeOfType<ObjectResult>().Which.StatusCode.Should().Be(201);
        updated.Should().BeOfType<OkObjectResult>();
        deleted.Should().BeOfType<NoContentResult>();
    }

    [Fact]
    public async Task ABodyThatIsNotValidIsAProblemAndAServiceRefusalKeepsItsStatusAndSentence()
    {
        var notJson = Problem(
            await Controller("founder", stepUp: true, "not json")
                .CreateAsync(CancellationToken.None)
        );
        notJson.Status.Should().Be(400);
        notJson.Body.GetProperty("code").GetString().Should().Be("MODEL_INVALID");

        var unknownField = Problem(
            await Controller("founder", stepUp: true, "{\"apiKey\":\"x\"}")
                .CreateAsync(CancellationToken.None)
        );
        unknownField.Status.Should().Be(400);

        _service
            .Setup(s => s.DeleteAsync(It.IsAny<Guid>(), It.IsAny<CancellationToken>()))
            .ThrowsAsync(
                new ProviderAdminException(404, "MODEL_NOT_FOUND", "That model is not in the list.")
            );
        var missing = Problem(
            await Controller("founder", stepUp: true)
                .DeleteAsync(Guid.NewGuid(), CancellationToken.None)
        );
        missing.Status.Should().Be(404);
        missing
            .Body.GetProperty("detail")
            .GetString()
            .Should()
            .Be("That model is not in the list.");
    }

    [Fact]
    public async Task ACustomerGetsTheEnabledModelsAndNothingAboutTheEndpoint()
    {
        _service
            .Setup(s => s.ListEnabledAsync(It.IsAny<CancellationToken>()))
            .ReturnsAsync([
                new CustomerModelSummary(Guid.NewGuid(), "Gemini Flash", "2.0", "FREE", null, true),
            ]);
        var controller = new CustomerModelsController(_service.Object)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };

        var result = await controller.ListAsync(CancellationToken.None);

        var json = JsonSerializer.Serialize(
            result.Should().BeOfType<OkObjectResult>().Subject.Value,
            new JsonSerializerOptions(JsonSerializerDefaults.Web)
        );
        json.Should()
            .Contain("\"costTier\":\"FREE\"")
            .And.NotContain("endpoint")
            .And.NotContain("provider");
    }
}
