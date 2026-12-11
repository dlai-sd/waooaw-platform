// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §5 F3, §9 GF-R007, GF-R028 (WC215-R037)
// Constitutional basis: C-023, C-059, C-063, ADR-058

using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>
/// The approval window in whole hours for an artifact type: the environment's 24-hour setting for the 24-hour class and its long
/// setting for the 72-hour class (the kind table is <see cref="ApprovalClasses"/>). A kind with no window and an environment without
/// the settings give null, so the publish guard refuses; nothing falls back to a built-in number (ADR-058). A dormant kind has its window
/// here but can never be approved (<see cref="ApprovalArtifactService"/> refuses it).
/// </summary>
public sealed class ApprovalWindows : IApprovalWindows
{
    private readonly Lazy<ApprovalWindowOptions?> _options;

    public ApprovalWindows(ApprovalWindowOptions? options)
    {
        _options = new Lazy<ApprovalWindowOptions?>(() => options);
    }

    public ApprovalWindows(IConfiguration configuration)
    {
        _options = new Lazy<ApprovalWindowOptions?>(() => Read(configuration));
    }

    public int? HoursFor(string artifactType)
    {
        var kind = ApprovalClasses.Find(artifactType);
        if (kind is null || _options.Value is not { } options)
            return null;
        return kind.Window switch
        {
            ApprovalWindowClass.Hours24 => options.Hours,
            ApprovalWindowClass.Hours72 => options.ExtendedHours,
            _ => null,
        };
    }

    private static ApprovalWindowOptions? Read(IConfiguration configuration)
    {
        try
        {
            return ApprovalWindowOptions.From(configuration);
        }
        catch (ApprovalWindowNotConfiguredException)
        {
            return null;
        }
    }
}
