// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using Microsoft.AspNetCore.DataProtection;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.FounderViewAs;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderViewAs;

public sealed class Wc222ViewAsTicketAndSwitchTests
{
    private static readonly DateTimeOffset Start = new(2026, 12, 20, 9, 0, 0, TimeSpan.Zero);

    [Fact]
    public void ATicketCarriesTheFounderTheRegistrationAndAFifteenMinuteEndAndNothingElse()
    {
        var clock = new ViewAsClock(Start);
        var service = new ViewAsTicketService(new EphemeralDataProtectionProvider(), clock);
        var registration = Guid.NewGuid();

        var (value, expiresAt) = service.Issue("founder-subject-1", registration);
        var ticket = service.Read(value);

        Assert.Equal(Start.AddMinutes(15), expiresAt);
        Assert.Equal(new ViewAsTicket("founder-subject-1", registration, Start, expiresAt), ticket);
        Assert.DoesNotContain("founder-subject-1", value);
        clock.Now = Start.AddMinutes(15).AddSeconds(-1);
        Assert.NotNull(service.Read(value));
        clock.Now = Start.AddMinutes(15);
        Assert.Null(service.Read(value));
    }

    [Fact]
    public void ATicketFromAnotherKeyRingAGuessOrNothingIsNeverAView()
    {
        var clock = new ViewAsClock(Start);
        var ours = new ViewAsTicketService(new EphemeralDataProtectionProvider(), clock);
        var theirs = new ViewAsTicketService(new EphemeralDataProtectionProvider(), clock);
        var foreign = theirs.Issue("founder-subject-1", Guid.NewGuid()).Value;

        Assert.Null(ours.Read(foreign));
        Assert.Null(ours.Read("not-a-ticket"));
        Assert.Null(ours.Read(new string('A', 5_000)));
        Assert.Null(ours.Read(" "));
        Assert.Null(ours.Read(null));
    }

    [Theory]
    [InlineData(null, false)]
    [InlineData("", false)]
    [InlineData("false", false)]
    [InlineData("yes", false)]
    [InlineData("1", false)]
    [InlineData("true", true)]
    [InlineData("TRUE", true)]
    public void TheSwitchIsOnOnlyWhenItsValueIsExactlyTrue(string? value, bool expected)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { [FounderViewAsSwitch.ConfigurationKey] = value }
            )
            .Build();

        Assert.Equal(expected, FounderViewAsSwitch.On(configuration));
        Assert.False(FounderViewAsSwitch.On(null));
    }

    [Fact]
    public void TheSwitchIsOnTheFounderScreenOffByDefaultAndAppliesLive()
    {
        var definition = FounderSwitchCatalogue.Find(FounderViewAsSwitch.Key);

        Assert.NotNull(definition);
        Assert.Equal("founder_view_as_enabled", definition.Key);
        Assert.Equal(SwitchDefinition.BoolKind, definition.Kind);
        Assert.Equal("false", definition.DefaultValue);
        Assert.False(definition.Locked);
        Assert.True(definition.AppliesLive);
        Assert.Contains(FounderViewAsSwitch.ConfigurationKey, definition.BpConfigKeys);
        Assert.True(FounderSwitchCatalogue.IsSafeValue(FounderViewAsSwitch.Key, "false"));
        Assert.False(FounderSwitchCatalogue.IsSafeValue(FounderViewAsSwitch.Key, "true"));
        Assert.Equal(
            1,
            FounderSwitchCatalogue
                .All.SelectMany(item => item.BpConfigKeys)
                .Count(key => key == FounderViewAsSwitch.ConfigurationKey)
        );
    }
}
