// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md U10, GG-R011, GG-R020, GG-R026 (WC217-R011, WC217-R019, WC217-R024)
// Implements: architecture/reference/components/dma-executors-pack.md §2.2 (one SandboxGuard for every family)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Globalization;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>Today's <c>PublishSandboxOnly</c> and <c>SandboxAccountIds</c>: the allow-list of the <c>META_PUBLISH</c> family.</summary>
public sealed record MetaSandboxSettings(bool SandboxOnly, IReadOnlyList<string> AccountIds);

public interface IMetaSandboxSettings
{
    Task<MetaSandboxSettings> ReadAsync(CancellationToken ct);
}

/// <summary>The alias: <c>META_PUBLISH</c> reads the Founder's existing Agent Operation settings, unchanged (FD-24).</summary>
public sealed class AgentOperationMetaSandboxSettings(IAgentOperationStore store)
    : IMetaSandboxSettings
{
    public async Task<MetaSandboxSettings> ReadAsync(CancellationToken ct)
    {
        var settings = await store.GetSettingsAsync(ct);
        return new MetaSandboxSettings(settings.PublishSandboxOnly, settings.SandboxAccountIds);
    }
}

/// <summary>The allow-lists of the other families. A list that cannot be read is <c>null</c>, which the guard treats as "on".</summary>
public interface ISandboxAllowLists
{
    IReadOnlyList<string>? For(string family);
}

/// <summary>
/// Reads <c>Sandbox:Allow{Family}</c> (for example <c>Sandbox:AllowGoogleProfile</c>, <c>Sandbox:AllowPayment</c>) as a comma separated
/// value or an indexed list of opaque ids. Absent means empty, so nothing is allowed.
/// </summary>
public sealed class ConfigurationSandboxAllowLists(IConfiguration configuration)
    : ISandboxAllowLists
{
    public static string KeyFor(string family)
    {
        var words = family
            .ToLowerInvariant()
            .Split('_', StringSplitOptions.RemoveEmptyEntries)
            .Select(word => CultureInfo.InvariantCulture.TextInfo.ToTitleCase(word));
        return $"Sandbox:Allow{string.Concat(words)}";
    }

    public IReadOnlyList<string>? For(string family)
    {
        try
        {
            var section = configuration.GetSection(KeyFor(family));
            var values = new List<string>();
            if (section.Value is { Length: > 0 } raw)
                values.AddRange(
                    raw.Split(
                        ',',
                        StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries
                    )
                );
            foreach (var child in section.GetChildren())
                if (child.Value is { Length: > 0 } value)
                    values.Add(value.Trim());
            return values;
        }
        catch (Exception)
        {
            return null;
        }
    }
}

/// <summary>
/// The lift needs, for one family, CE-2 landed, the custody keep-or-exit decision recorded and a pilot owner named (WC217-R019). Until the
/// Founder enables an implementation that reads all three, nothing is met, so no lift is honoured by this pipeline.
/// </summary>
public interface ISandboxLiftPrerequisites
{
    Task<bool> AllMetAsync(string family, CancellationToken ct);
}

public sealed class ClosedSandboxLift : ISandboxLiftPrerequisites
{
    public Task<bool> AllMetAsync(string family, CancellationToken ct) => Task.FromResult(false);
}

/// <summary>
/// <c>SandboxGuard.Check(family, targetKind, targetRef)</c>. On by default for every family and environment: an unknown family or kind,
/// a missing, absent or unreadable setting and a target outside the family's allow-list all refuse with <c>SANDBOX_ONLY</c>. A lift of
/// one family is read for that family only.
/// </summary>
public sealed class SandboxGuard(
    IMetaSandboxSettings meta,
    ISandboxAllowLists allowLists,
    ISandboxLiftPrerequisites lift
) : ISandboxGuard
{
    private static readonly IReadOnlyDictionary<string, string[]> KindsOf = new Dictionary<
        string,
        string[]
    >(StringComparer.Ordinal)
    {
        [SandboxFamilies.MetaPublish] = [SandboxTargetKinds.Account],
        [SandboxFamilies.GoogleProfile] = [SandboxTargetKinds.GbpLocation],
        [SandboxFamilies.Payment] = [SandboxTargetKinds.PayeeAccount],
        [SandboxFamilies.Messaging] = [SandboxTargetKinds.Account, "NUMBER"],
        [SandboxFamilies.Email] = ["RECIPIENT_DOMAIN", "ADDRESS_HASH"],
        [SandboxFamilies.Ads] = ["AD_ACCOUNT"],
    };

    private static readonly SandboxVerdict Allow = new(true, null);
    private static readonly SandboxVerdict Refuse = new(false, PublicationCodes.SandboxOnly);

    public static IReadOnlyCollection<string> Families => KindsOf.Keys.ToArray();

    public async Task<SandboxVerdict> CheckAsync(
        string family,
        string targetKind,
        string targetRef,
        CancellationToken ct
    )
    {
        if (
            family is null
            || targetKind is null
            || !KindsOf.TryGetValue(family, out var kinds)
            || !kinds.Contains(targetKind, StringComparer.Ordinal)
            || string.IsNullOrWhiteSpace(targetRef)
        )
            return Refuse;
        try
        {
            if (family == SandboxFamilies.MetaPublish)
            {
                var settings = await meta.ReadAsync(ct);
                if (settings.AccountIds.Contains(targetRef, StringComparer.Ordinal))
                    return Allow;
                if (settings.SandboxOnly)
                    return Refuse;
                return await lift.AllMetAsync(family, ct) ? Allow : Refuse;
            }
            var list = allowLists.For(family);
            return list is not null && list.Contains(targetRef, StringComparer.Ordinal)
                ? Allow
                : Refuse;
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return Refuse;
        }
    }
}
