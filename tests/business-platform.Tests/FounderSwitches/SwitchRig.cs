// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderSwitches;

internal sealed class FakeSwitchNeedsProbe : ISwitchNeedsProbe
{
    public bool Connected { get; set; }

    public Task<bool> ImageVendorConnectedAsync(string vendor, CancellationToken ct) =>
        Task.FromResult(Connected);
}

internal sealed class SwitchClock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

/// <summary>One Founder switches service over an in-memory store, with the controller a signed-in person would reach.</summary>
internal sealed class SwitchRig
{
    public static readonly DateTimeOffset Now = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);

    public SwitchRig(
        string environment = "demo",
        Dictionary<string, string?>? settings = null,
        IPlatformSwitchStore? store = null
    )
    {
        Store = store ?? new InMemoryPlatformSwitchStore();
        var values = new Dictionary<string, string?>
        {
            ["FounderSwitches:Environment"] = environment,
        };
        foreach (var pair in settings ?? [])
            values[pair.Key] = pair.Value;
        Configuration = new ConfigurationBuilder().AddInMemoryCollection(values).Build();
        Service = new FounderSwitchService(Store, Probe, Configuration, new SwitchClock(Now));
    }

    public IPlatformSwitchStore Store { get; }

    public InMemoryPlatformSwitchStore Memory => (InMemoryPlatformSwitchStore)Store;

    public FakeSwitchNeedsProbe Probe { get; } = new();

    public IConfigurationRoot Configuration { get; }

    public FounderSwitchService Service { get; }

    public FounderSwitchesController Controller(string? role = null, bool stepUp = true)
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

        return new FounderSwitchesController(
            Service,
            NullLogger<FounderSwitchesController>.Instance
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

    public FounderSwitchesController Founder() => Controller(PlatformRoles.Founder);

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

    public static FounderSwitchChangeRequest Change(
        string value,
        Guid? requestId = null,
        bool acknowledge = false
    ) => new(value, "the Founder asked for it", requestId ?? Guid.NewGuid(), acknowledge);
}
