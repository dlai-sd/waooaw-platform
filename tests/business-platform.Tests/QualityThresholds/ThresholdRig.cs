// Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §9
// Constitutional basis: C-049, C-059, C-063

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.QualityThresholds;

namespace Waooaw.BusinessPlatform.Tests.QualityThresholds;

internal sealed class ThresholdClock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

/// <summary>One thresholds service over an in-memory store with two professional types as data, and the controller a signed-in person reaches.</summary>
internal sealed class ThresholdRig
{
    public static readonly DateTimeOffset Now = new(2026, 12, 22, 9, 0, 0, TimeSpan.Zero);

    public ThresholdRig(IQualityThresholdStore? store = null)
    {
        Store = store ?? new InMemoryQualityThresholdStore();
        Catalogue = QualityThresholdCatalogue.Load(
            RepositoryPaths.Resolve(
                "src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json"
            )
        );
        Service = new QualityThresholdService(
            Store,
            Catalogue,
            new FixedProfessionalTypeSource("alpha_professional", "beta_professional"),
            new ThresholdClock(Now)
        );
    }

    public IQualityThresholdStore Store { get; }

    public QualityThresholdCatalogue Catalogue { get; }

    public QualityThresholdService Service { get; }

    public FounderQualityThresholdsController Controller(string? role = null, bool stepUp = true)
    {
        var claims = new List<Claim> { new("participant_id", "founder-1") };
        if (role is not null)
            claims.Add(new("participant_role", role));
        if (stepUp)
        {
            claims.Add(new("amr", "otp"));
            claims.Add(new("acr", "2"));
            claims.Add(
                new(
                    "auth_time",
                    DateTimeOffset.UtcNow.AddMinutes(-1).ToUnixTimeSeconds().ToString()
                )
            );
        }

        return new FounderQualityThresholdsController(
            Service,
            NullLogger<FounderQualityThresholdsController>.Instance
        )
        {
            ControllerContext = new ControllerContext
            {
                HttpContext = new DefaultHttpContext
                {
                    User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test")),
                },
            },
        };
    }

    public FounderQualityThresholdsController Founder() => Controller(PlatformRoles.Founder);

    public static int StatusOf(IActionResult result) =>
        result switch
        {
            ContentResult content => content.StatusCode!.Value,
            ObjectResult value => value.StatusCode ?? 200,
            _ => 200,
        };

    public static JsonElement BodyOf(IActionResult result) =>
        result switch
        {
            ContentResult content => JsonDocument.Parse(content.Content!).RootElement,
            ObjectResult value => JsonSerializer.SerializeToElement(
                value.Value,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            ),
            _ => default,
        };

    public static string CodeOf(IActionResult result) =>
        BodyOf(result).GetProperty("code").GetString()!;

    public static QualityThresholdChangeRequest Change(
        decimal value,
        Guid? requestId = null,
        bool acknowledge = false
    ) => new(value, "the Founder tuned it", requestId ?? Guid.NewGuid(), acknowledge);

    public static QualityThresholdReasonRequest Reason(Guid? requestId = null) =>
        new("the Founder asked", requestId ?? Guid.NewGuid());
}
