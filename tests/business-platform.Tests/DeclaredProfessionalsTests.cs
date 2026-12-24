// Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.6 (CS-10, 759-R01: declared data resolved per professional type)
// Constitutional basis: C-059 (Implementation Traceability)

using FluentAssertions;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class DeclaredProfessionalsTests
{
    private const string Marketing = "DIGITAL_MARKETING_LOCAL_SERVICE";
    private const string Trading = "TRADING_FO_CRYPTO";
    private const string Tutor = "SYNTHETIC_TUTOR";

    [Fact]
    public void Each_professional_resolves_its_own_requirement_set()
    {
        DeclaredRequirementSet.For(Marketing).RefOf("Business domain").Should().Be("DMA-IND-005");
        DeclaredRequirementSet.For(Trading).RefOf("Risk appetite").Should().Be("TRD-IND-002");
        DeclaredRequirementSet.For(Tutor).RefOf("Learner level").Should().Be("TUT-IND-001");
    }

    [Fact]
    public void A_requirement_label_of_one_professional_is_not_found_in_another()
    {
        var act = () => DeclaredRequirementSet.For(Trading).RefOf("Business domain");

        act.Should().Throw<UndeclaredProfessionalException>().WithMessage($"*{Trading}*Business domain*");
    }

    [Fact]
    public void Each_professional_resolves_its_own_expert_identity()
    {
        var catalogue = DeclaredProfessionals.Packaged;

        catalogue.IdentityFor(Marketing).FamilyName.Should().Be("WOW-DMA");
        catalogue.IdentityFor(Marketing).AvatarPath.Should().Be("/agents/dma-avatar.png");
        catalogue.IdentityFor(Trading).FamilyName.Should().Be("WOW-TRD");
        catalogue.IdentityFor(Tutor).FamilyName.Should().Be("WOW-TUTOR");
        ExpertName.DefaultNameFor(Trading).Should().Be("WOW-TRD");
    }

    [Fact]
    public void The_admitted_professional_keeps_the_existing_marketing_behaviour()
    {
        DeclaredRequirementSet.RefFor("Business domain").Should().Be("DMA-IND-005");
        ExpertName.DefaultName.Should().Be("WOW-DMA");
        ProfileFieldCatalog.ById("domain")!.AgentRef.Should().Be("DMA-IND-005");
    }

    [Fact]
    public void A_type_with_no_declared_data_is_refused_not_given_another_professionals()
    {
        var catalogue = DeclaredProfessionals.Packaged;

        catalogue
            .Invoking(c => c.RequirementsFor("NO_SUCH_PROFESSIONAL"))
            .Should()
            .Throw<UndeclaredProfessionalException>();
        catalogue
            .Invoking(c => c.IdentityFor("NO_SUCH_PROFESSIONAL"))
            .Should()
            .Throw<UndeclaredProfessionalException>();
        ((Action)(() => ExpertName.DefaultNameFor("NO_SUCH_PROFESSIONAL")))
            .Should()
            .Throw<UndeclaredProfessionalException>();
    }

    [Fact]
    public void A_professional_that_declared_a_type_but_no_identity_is_refused_that_identity()
    {
        var root = Path.Join(AppContext.BaseDirectory, "declared-test-" + Guid.NewGuid().ToString("N"));
        var folder = Directory.CreateDirectory(Path.Join(root, "partial")).FullName;
        File.WriteAllText(
            Path.Join(folder, DeclaredProfessionals.DeclarationFile),
            """{"agentType":"SYNTHETIC_PARTIAL"}"""
        );
        try
        {
            var catalogue = new DeclaredProfessionals(root);

            catalogue.Types.Should().Equal("SYNTHETIC_PARTIAL");
            catalogue
                .Invoking(c => c.IdentityFor("SYNTHETIC_PARTIAL"))
                .Should()
                .Throw<UndeclaredProfessionalException>()
                .WithMessage("*expert identity*");
            catalogue
                .Invoking(c => c.RequirementsFor("SYNTHETIC_PARTIAL"))
                .Should()
                .Throw<UndeclaredProfessionalException>();
        }
        finally
        {
            Directory.Delete(root, recursive: true);
        }
    }

    [Fact]
    public void Admitted_types_are_read_from_the_manifest_configuration()
    {
        var directory = Path.Join(AppContext.BaseDirectory, "admitted-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        File.WriteAllText(
            Path.Join(directory, "appsettings.json"),
            """{"EmploymentWorkspace":{"AdmittedManifests":[{"AgentType":"A"},{"AgentType":"B"}]}}"""
        );
        try
        {
            DeclaredProfessionals.AdmittedTypes(directory).Should().Equal("A", "B");
            DeclaredProfessionals.AdmittedTypes(AppContext.BaseDirectory).Should().Equal(Marketing);
        }
        finally
        {
            Directory.Delete(directory, recursive: true);
        }
    }
}
