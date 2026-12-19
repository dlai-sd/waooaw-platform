// Implements: work-contracts/WC-058-goal005-ae01-discover-trial-configure.md §WC058-01
// Constitutional basis: C-009, C-048, C-059, C-076

using System.Runtime.CompilerServices;
using FluentAssertions;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Tests;
using Xunit;

namespace BusinessPlatform.Tests;

public sealed class ProfessionalsControllerTests
{
    private readonly IProfessionalCatalog _catalog;
    private readonly ProfessionalsController _controller;

    public ProfessionalsControllerTests()
    {
        var environment = new Mock<IWebHostEnvironment>();
        environment.SetupGet(value => value.ContentRootPath).Returns(FindBusinessPlatformRoot());
        _catalog = new ProfessionalCatalog(environment.Object);
        _controller = Controller(_catalog);
    }

    [Fact]
    public void Discover_LawfulOutcome_ReturnsFitWithoutPreferredCustomerScore()
    {
        var result = _controller.Discover("get more patient bookings");

        var ok = result.Result.Should().BeOfType<OkObjectResult>().Subject;
        var professionals = ok
            .Value.Should()
            .BeAssignableTo<IReadOnlyList<ProfessionalDiscoveryResult>>()
            .Subject;
        professionals.Should().ContainSingle();
        professionals[0].ProfessionalType.Should().Be("DIGITAL_MARKETING_LOCAL_SERVICE");
        professionals[0].Eligibility.Eligible.Should().BeTrue();
        professionals[0].Eligibility.Explanation.ToLowerInvariant().Should().NotContain("score");
    }

    [Fact]
    public void Discover_ProhibitedOutcome_ReturnsNoProfessional()
    {
        var result = _controller.Discover("help with deceptive impersonation marketing");

        var ok = result.Result.Should().BeOfType<OkObjectResult>().Subject;
        ok.Value.Should()
            .BeAssignableTo<IReadOnlyList<ProfessionalDiscoveryResult>>()
            .Which.Should()
            .BeEmpty();
    }

    [Fact]
    public void Discover_RejectsEveryInvalidOutcomeLength()
    {
        foreach (var outcome in new[] { "", "  ", "ab", new string('x', 501) })
        {
            var result = _controller.Discover(outcome);

            result.Result.Should().BeOfType<BadRequestObjectResult>();
        }
    }

    [Fact]
    public void Disclosure_ReturnsExactlyReleaseOneSkillsAndTrialBoundaries()
    {
        var result = _controller.GetDisclosure("DIGITAL_MARKETING_LOCAL_SERVICE");

        var ok = result.Result.Should().BeOfType<OkObjectResult>().Subject;
        var disclosure = ok.Value.Should().BeOfType<ProfessionalDisclosure>().Subject;
        disclosure.ProjectionVersion.Should().Be("1.0.0");
        disclosure
            .Skills.Select(skill => skill.SkillId)
            .Should()
            .BeEquivalentTo([
                "CUSTOMER_PROFILING",
                "MARKET_RESEARCH_AND_MATURITY",
                "CONTENT_STRATEGY_AND_CALENDAR",
            ]);
        disclosure.Trial.DurationDays.Should().Be(14);
        disclosure.Trial.PaidApiCallsAllowed.Should().BeFalse();
        disclosure.Trial.ExternalActionsAllowed.Should().BeFalse();
        disclosure.CustomerRights.Should().NotBeEmpty();
        disclosure.Limitations.Should().NotBeEmpty();
        disclosure.AuthorityNeeds.Should().NotBeEmpty();
    }

    [Fact]
    public void WC169_R021_TheAnonymousDisclosureCarriesNoPriceAtAll()
    {
        var ok = _controller
            .GetDisclosure("DIGITAL_MARKETING_LOCAL_SERVICE")
            .Result.Should()
            .BeOfType<OkObjectResult>()
            .Subject;

        var json = System.Text.Json.JsonSerializer.Serialize(
            ok.Value,
            new System.Text.Json.JsonSerializerOptions(System.Text.Json.JsonSerializerDefaults.Web)
        );

        json.Should().NotContainEquivalentOf("indicativePrice").And.NotContain("249900");
    }

    [Fact]
    public void Disclosure_UnknownProfessional_ReturnsPrivacySafeNotFound()
    {
        var result = _controller.GetDisclosure("UNKNOWN");

        var problem = result.Result.Should().BeOfType<ObjectResult>().Subject;
        problem.StatusCode.Should().Be(404);
        problem
            .Value.Should()
            .BeOfType<ProblemDetails>()
            .Which.Title.Should()
            .Be("Professional not found");
    }

    [Fact]
    public void Marketplace_MapsActiveCatalogToServerOwnedOfferabilityAndPrice()
    {
        var result = _controller.BrowseMarketplace(null, 20);

        var ok = result.Should().BeOfType<OkObjectResult>().Subject;
        var json = System.Text.Json.JsonSerializer.SerializeToElement(ok.Value);
        var listing = json.GetProperty("items").EnumerateArray().Should().ContainSingle().Subject;
        listing
            .GetProperty("professionalType")
            .GetString()
            .Should()
            .Be("DIGITAL_MARKETING_LOCAL_SERVICE");
        listing
            .GetProperty("disclosurePath")
            .GetString()
            .Should()
            .Be("/marketplace/digital-marketing");
        listing
            .GetProperty("availableIntents")
            .EnumerateArray()
            .Select(value => value.GetString())
            .Should()
            .Equal("TRIAL", "HIRE");
        listing.GetProperty("disclosureRevision").GetString().Should().Be("1.0.0");
        listing.GetProperty("termsVersion").GetString().Should().Be("2026-07-18");
        listing
            .GetProperty("capabilitySignals")
            .EnumerateArray()
            .Select(value => value.GetString())
            .Should()
            .Equal(
                "Customer Profiling",
                "Market Research and Maturity Scoring",
                "Content Strategy and Calendar"
            );
        listing.GetProperty("limitations").EnumerateArray().Should().NotBeEmpty();
        listing.GetProperty("customerRights").EnumerateArray().Should().NotBeEmpty();
        listing.GetProperty("trial").GetProperty("DurationDays").GetInt32().Should().Be(14);
        listing.GetProperty("evidencePosture").GetString().Should().NotBeNullOrWhiteSpace();
        listing.GetProperty("offerabilityState").GetString().Should().Be("OFFERABLE");
        listing.GetProperty("nextAction").GetString().Should().Be("VIEW_DISCLOSURE");
        listing
            .TryGetProperty("indicativePrice", out _)
            .Should()
            .BeFalse("the descriptor price is never projected");
    }

    [Theory]
    [InlineData("true", true)]
    [InlineData("TRUE", true)]
    [InlineData("false", false)]
    [InlineData("yes", false)]
    [InlineData(null, false)]
    public void Marketplace_CarriesTheFounderTrialSwitchAsAPlainFlag(string? value, bool expected)
    {
        var controller = Controller(_catalog, nativeTrialUi: value);

        var ok = controller.BrowseMarketplace(null, 20).Should().BeOfType<OkObjectResult>().Subject;
        var json = System.Text.Json.JsonSerializer.SerializeToElement(ok.Value);

        json.GetProperty("nativeTrialCard").GetBoolean().Should().Be(expected);
    }

    [Fact]
    public void Marketplace_OffersUpToFourCapabilitySignalsForTheTrialCardTiles()
    {
        var skills = Enumerable
            .Range(1, 5)
            .Select(number => new ProfessionalSkillDisclosure($"S{number}", $"Skill {number}", true, null))
            .ToArray();
        var catalog = new Mock<IProfessionalCatalog>();
        catalog
            .Setup(value => value.Browse(null, null))
            .Returns([Disclosure("A") with { Skills = skills }]);

        var ok = Controller(catalog.Object)
            .BrowseMarketplace(null, 20)
            .Should()
            .BeOfType<OkObjectResult>()
            .Subject;
        var listing = System
            .Text.Json.JsonSerializer.SerializeToElement(ok.Value)
            .GetProperty("items")
            .EnumerateArray()
            .Should()
            .ContainSingle()
            .Subject;

        listing
            .GetProperty("capabilitySignals")
            .EnumerateArray()
            .Select(value => value.GetString())
            .Should()
            .Equal("Skill 1", "Skill 2", "Skill 3", "Skill 4");
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void WC180_R012_TheMarketplaceOffersOnlyAnAgentVersionWithADeclaredManifestBinding(
        bool bound
    )
    {
        var environment = new Mock<IWebHostEnvironment>();
        environment.SetupGet(value => value.ContentRootPath).Returns(FindBusinessPlatformRoot());
        var options = new EmploymentWorkspaceOptions();
        if (bound)
            options.AdmittedManifests.Add(
                new AdmittedManifestBinding
                {
                    AgentType = "DIGITAL_MARKETING_LOCAL_SERVICE",
                    AgentVersion = "1.0.0",
                    ManifestVersion = "1.2.0",
                }
            );
        var controller = Controller(
            new ProfessionalCatalog(
                environment.Object,
                Microsoft.Extensions.Options.Options.Create(options)
            )
        );

        var ok = controller.BrowseMarketplace(null, 20).Should().BeOfType<OkObjectResult>().Subject;
        var listing = System
            .Text.Json.JsonSerializer.SerializeToElement(ok.Value)
            .GetProperty("items")
            .EnumerateArray()
            .Should()
            .ContainSingle()
            .Subject;

        listing
            .GetProperty("availableIntents")
            .EnumerateArray()
            .Select(value => value.GetString())
            .Should()
            .Equal(bound ? new[] { "TRIAL", "HIRE" } : Array.Empty<string>());
        listing
            .GetProperty("offerabilityState")
            .GetString()
            .Should()
            .Be(bound ? "OFFERABLE" : "NOT_OFFERABLE");
        listing.GetProperty("eligibility").GetProperty("Eligible").GetBoolean().Should().Be(bound);
        if (!bound)
            listing
                .GetProperty("eligibility")
                .GetProperty("Explanation")
                .GetString()
                .Should()
                .Be("This professional is not open yet.");
    }

    [Fact]
    public void Marketplace_KeepsTrialChoiceVisibleWhenOwnerServicesAreUnconfigured()
    {
        var controller = Controller(_catalog, new UnconfiguredRelationshipTrialOwnerGateway());

        var result = controller
            .BrowseMarketplace(null, 20)
            .Should()
            .BeOfType<OkObjectResult>()
            .Subject;
        var listing = System
            .Text.Json.JsonSerializer.SerializeToElement(result.Value)
            .GetProperty("items")
            .EnumerateArray()
            .Should()
            .ContainSingle()
            .Subject;

        listing
            .GetProperty("availableIntents")
            .EnumerateArray()
            .Select(value => value.GetString())
            .Should()
            .Equal("TRIAL", "HIRE");
        listing.GetProperty("trialTerms").GetString().Should().Contain("14-day trial");
    }

    [Fact]
    public void Marketplace_FilterBoundCursorRejectsReuseAgainstDifferentQuery()
    {
        var catalog = new Mock<IProfessionalCatalog>();
        catalog
            .Setup(value => value.Browse(null, null))
            .Returns([Disclosure("A"), Disclosure("B")]);
        var controller = Controller(catalog.Object);
        var first = controller
            .BrowseMarketplace(null, 1)
            .Should()
            .BeOfType<OkObjectResult>()
            .Subject;
        var cursor = System
            .Text.Json.JsonSerializer.SerializeToElement(first.Value)
            .GetProperty("nextCursor")
            .GetString();

        var invalid = controller
            .BrowseMarketplace(cursor, 1, query: "different")
            .Should()
            .BeOfType<ObjectResult>()
            .Subject;

        invalid.StatusCode.Should().Be(404);
    }

    [Fact]
    public void Marketplace_RejectsEveryInvalidQueryBoundary()
    {
        var cases = new[]
        {
            (
                Query: "?limit=0",
                Cursor: (string?)null,
                Limit: 0,
                Type: (string?)null,
                Search: (string?)null
            ),
            (
                Query: "?limit=101",
                Cursor: (string?)null,
                Limit: 101,
                Type: (string?)null,
                Search: (string?)null
            ),
            (
                Query: "?unknown=value",
                Cursor: (string?)null,
                Limit: 20,
                Type: (string?)null,
                Search: (string?)null
            ),
            (Query: "?cursor=", Cursor: "", Limit: 20, Type: (string?)null, Search: (string?)null),
            (
                Query: "?cursor=short",
                Cursor: "short",
                Limit: 20,
                Type: (string?)null,
                Search: (string?)null
            ),
            (
                Query: "?cursor=" + new string('x', 2049),
                Cursor: new string('x', 2049),
                Limit: 20,
                Type: (string?)null,
                Search: (string?)null
            ),
            (
                Query: "?professionalType=",
                Cursor: (string?)null,
                Limit: 20,
                Type: "",
                Search: (string?)null
            ),
            (
                Query: "?professionalType=" + new string('x', 101),
                Cursor: (string?)null,
                Limit: 20,
                Type: new string('x', 101),
                Search: (string?)null
            ),
            (Query: "?q=", Cursor: (string?)null, Limit: 20, Type: (string?)null, Search: ""),
            (
                Query: "?q=" + new string('x', 121),
                Cursor: (string?)null,
                Limit: 20,
                Type: (string?)null,
                Search: new string('x', 121)
            ),
        };

        foreach (var testCase in cases)
        {
            var controller = Controller(_catalog);
            controller.Request.QueryString = new QueryString(testCase.Query);

            var result = controller.BrowseMarketplace(
                testCase.Cursor,
                testCase.Limit,
                testCase.Type,
                testCase.Search
            );

            result.Should().BeOfType<ObjectResult>().Which.StatusCode.Should().Be(400);
        }
    }

    [Fact]
    public void Marketplace_AcceptsMatchingCursorAndRejectsMalformedCursor()
    {
        var catalog = new Mock<IProfessionalCatalog>();
        catalog
            .Setup(value => value.Browse(null, null))
            .Returns([Disclosure("A"), Disclosure("B")]);
        var controller = Controller(catalog.Object);
        var first = controller
            .BrowseMarketplace(null, 1)
            .Should()
            .BeOfType<OkObjectResult>()
            .Subject;
        var cursor = System
            .Text.Json.JsonSerializer.SerializeToElement(first.Value)
            .GetProperty("nextCursor")
            .GetString();

        controller.BrowseMarketplace(cursor, 1).Should().BeOfType<OkObjectResult>();
        controller
            .BrowseMarketplace(new string('!', 16), 1)
            .Should()
            .BeOfType<ObjectResult>()
            .Which.StatusCode.Should()
            .Be(404);
    }

    [Fact]
    public void Marketplace_IsAvailableBeforeCustomerRegistration()
    {
        var result = _controller
            .BrowseMarketplace(null, 20)
            .Should()
            .BeOfType<OkObjectResult>()
            .Subject;
        var json = System.Text.Json.JsonSerializer.SerializeToElement(result.Value);

        json.GetProperty("items").EnumerateArray().Should().ContainSingle();
        var route = typeof(ProfessionalsController)
            .GetMethod(nameof(ProfessionalsController.BrowseMarketplace))!
            .GetCustomAttributes(typeof(CustomerIdentityRouteAttribute), true)
            .Cast<CustomerIdentityRouteAttribute>()
            .Single();
        route.RequiresMembership.Should().BeFalse();
    }

    [Theory]
    [InlineData(nameof(ProfessionalsController.Discover))]
    [InlineData(nameof(ProfessionalsController.GetDisclosure))]
    public void InformedPreTrialCatalog_IsAvailableBeforeAuthentication(string methodName)
    {
        var method = typeof(ProfessionalsController).GetMethod(methodName);

        method.Should().NotBeNull();
        method!.GetCustomAttributes(typeof(AllowAnonymousAttribute), true).Should().ContainSingle();
    }

    private static string FindBusinessPlatformRoot([CallerFilePath] string sourcePath = "")
    {
        foreach (
            var startPath in new[]
            {
                Path.GetDirectoryName(sourcePath)!,
                Directory.GetCurrentDirectory(),
                AppContext.BaseDirectory,
            }
        )
        {
            var directory = new DirectoryInfo(startPath);
            while (directory is not null)
            {
                var candidate = Path.Combine(directory.FullName, "src", "business-platform");
                if (Directory.Exists(candidate))
                {
                    return candidate;
                }

                directory = directory.Parent;
            }
        }

        throw new DirectoryNotFoundException("Could not locate src/business-platform.");
    }

    private static ProfessionalDisclosure Disclosure(string type) =>
        new(
            type,
            "1.0.0",
            type.ToLowerInvariant(),
            type,
            ["Suitable"],
            [],
            [],
            [],
            [],
            new ProfessionalTrialDisclosure(true, 14, false, false),
            "RECORDED",
            new ProfessionalEligibility(true, "Eligible")
        );

    private static ProfessionalsController Controller(
        IProfessionalCatalog catalog,
        IRelationshipTrialOwnerGateway? trialOwners = null,
        string? nativeTrialUi = null
    )
    {
        var settings = new Dictionary<string, string?>();
        if (nativeTrialUi is not null)
            settings[AiNativeTrialSwitch.ConfigurationKey] = nativeTrialUi;
        var controller = new ProfessionalsController(
            catalog,
            trialOwners ?? new TrialOwnerGatewayStub(),
            new ConfigurationBuilder().AddInMemoryCollection(settings).Build()
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        return controller;
    }
}
