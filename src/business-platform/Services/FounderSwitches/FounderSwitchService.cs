// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the service behind the screen and the internal read, package F)
// Constitutional basis: C-023, C-059, C-063, FD-24

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.TrialEndHire;
using Waooaw.BusinessPlatform.Services.TrialPass;

namespace Waooaw.BusinessPlatform.Services.FounderSwitches;

/// <summary>Whether a vendor's credential is connected on Admin > Providers. It reads the registry and never the secret.</summary>
public interface ISwitchNeedsProbe
{
    Task<bool> ImageVendorConnectedAsync(string vendor, CancellationToken ct);
}

/// <summary>With no provider registry in reach nothing can show a credential, so a hard need stays unmet.</summary>
public sealed class UnreadableSwitchNeedsProbe : ISwitchNeedsProbe
{
    public Task<bool> ImageVendorConnectedAsync(string vendor, CancellationToken ct) =>
        Task.FromResult(false);
}

public sealed class ProviderRegistrySwitchNeedsProbe(IProviderCredentialResolver resolver)
    : ISwitchNeedsProbe
{
    public async Task<bool> ImageVendorConnectedAsync(string vendor, CancellationToken ct)
    {
        if (!FounderSwitchCatalogue.ImageVendorProviders.TryGetValue(vendor, out var provider))
            return false;
        try
        {
            return await resolver.ResolveAsync(provider, ct) is not null;
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            return false;
        }
    }
}

public sealed record SwitchNeedView(string Text, bool Hard, bool? Met);

public sealed record SwitchView(
    string Key,
    string Title,
    string Group,
    string Kind,
    IReadOnlyList<string>? Options,
    string? Recommended,
    string EffectiveValue,
    string BaseValue,
    string? RuntimeValue,
    string Source,
    bool Locked,
    string? LockedReason,
    bool AppliesLive,
    IReadOnlyList<SwitchNeedView> Needs,
    string? ChangedBy,
    DateTimeOffset? ChangedAt
);

public sealed record SwitchListView(string Environment, IReadOnlyList<SwitchView> Switches);

public enum SwitchSetStatus
{
    Applied,
    Replayed,
    Unchanged,
    Unknown,
    Locked,
    ValueNotAllowed,
    RequestInvalid,
    NeedsNotMet,
    AcknowledgeNeeds,
    RequestConflict,
}

public sealed record SwitchSetResult(
    SwitchSetStatus Status,
    SwitchView? Switch = null,
    IReadOnlyList<SwitchNeedView>? UnmetNeeds = null,
    string? Message = null
);

/// <summary>
/// The Founder's runtime switches. A runtime value may turn a switch on only when its hard needs are met and its soft needs are
/// acknowledged; turning off is always allowed. A locked switch, a Production-locked switch in Production and a key outside the catalogue
/// never change. Every change appends one audit row (who, old, new, reason, time). Nothing here stores or returns a secret.
/// </summary>
public sealed class FounderSwitchService(
    IPlatformSwitchStore store,
    ISwitchNeedsProbe needsProbe,
    IConfiguration configuration,
    TimeProvider clock
)
{
    public const string AppliesNextDeploymentNote = "Saved. It applies at the next deployment.";
    public const string AppliesNowNote = "Saved. It applies within about fifteen seconds.";
    private const string ProductionLockedReason =
        "It spends money or sends to customers, so it stays read-only in Production until the Founder's separate act.";

    public string Environment =>
        FirstNonEmpty(
            configuration["FounderSwitches:Environment"],
            configuration["EmploymentReadiness:Environment"],
            configuration["ASPNETCORE_ENVIRONMENT"]
        ) ?? "unknown";

    public static bool IsProduction(string? environment) =>
        string.Equals(environment, "prod", StringComparison.OrdinalIgnoreCase)
        || string.Equals(environment, "production", StringComparison.OrdinalIgnoreCase);

    public async Task<SwitchListView> ListAsync(CancellationToken ct)
    {
        var overrides = await OverridesAsync(ct);
        var views = new List<SwitchView>();
        foreach (var definition in FounderSwitchCatalogue.All)
            views.Add(await ViewAsync(definition, overrides, ct));
        return new SwitchListView(Environment, views);
    }

    public async Task<SwitchSetResult> SetAsync(
        string founder,
        string? key,
        string? value,
        string? reason,
        Guid? requestId,
        bool acknowledgeNeeds,
        CancellationToken ct
    )
    {
        if (FounderSwitchCatalogue.Find(key) is not { } definition)
            return new SwitchSetResult(SwitchSetStatus.Unknown);
        if (LockReason(definition) is { } locked)
            return new SwitchSetResult(SwitchSetStatus.Locked, Message: locked);
        if (!definition.Allows(value))
            return new SwitchSetResult(SwitchSetStatus.ValueNotAllowed);
        var why = reason?.Trim();
        if (
            why is null
            || why.Length is < 3 or > 300
            || requestId is null
            || requestId == Guid.Empty
        )
            return new SwitchSetResult(SwitchSetStatus.RequestInvalid);

        var overrides = await OverridesAsync(ct);
        if (!definition.IsOff(value))
        {
            var needs = await NeedsAsync(definition, overrides, ct);
            var unmet = needs.Where(need => need is { Hard: true, Met: not true }).ToArray();
            if (unmet.Length > 0)
                return new SwitchSetResult(SwitchSetStatus.NeedsNotMet, UnmetNeeds: unmet);
            if (needs.Any(need => !need.Hard) && !acknowledgeNeeds)
                return new SwitchSetResult(
                    SwitchSetStatus.AcknowledgeNeeds,
                    UnmetNeeds: [.. needs.Where(need => !need.Hard)]
                );
        }

        var result = await store.ApplyAsync(
            requestId.Value,
            definition.Key,
            value,
            why,
            founder,
            acknowledgeNeeds,
            clock.GetUtcNow(),
            ct
        );
        if (result.Outcome == SwitchApplyOutcome.Conflict)
            return new SwitchSetResult(SwitchSetStatus.RequestConflict);
        return new SwitchSetResult(
            result.Outcome == SwitchApplyOutcome.Replayed
                ? SwitchSetStatus.Replayed
                : SwitchSetStatus.Applied,
            await ViewAsync(definition, await OverridesAsync(ct), ct),
            Message: definition.AppliesLive ? AppliesNowNote : AppliesNextDeploymentNote
        );
    }

    public async Task<SwitchSetResult> ClearAsync(
        string founder,
        string? key,
        string? reason,
        Guid? requestId,
        CancellationToken ct
    )
    {
        if (FounderSwitchCatalogue.Find(key) is not { } definition)
            return new SwitchSetResult(SwitchSetStatus.Unknown);
        if (LockReason(definition) is { } locked)
            return new SwitchSetResult(SwitchSetStatus.Locked, Message: locked);
        var why = reason?.Trim();
        if (
            why is null
            || why.Length is < 3 or > 300
            || requestId is null
            || requestId == Guid.Empty
        )
            return new SwitchSetResult(SwitchSetStatus.RequestInvalid);
        var overrides = await OverridesAsync(ct);
        if (!overrides.ContainsKey(definition.Key))
            return new SwitchSetResult(
                SwitchSetStatus.Unchanged,
                await ViewAsync(definition, overrides, ct)
            );
        var result = await store.ApplyAsync(
            requestId.Value,
            definition.Key,
            null,
            why,
            founder,
            false,
            clock.GetUtcNow(),
            ct
        );
        if (result.Outcome == SwitchApplyOutcome.Conflict)
            return new SwitchSetResult(SwitchSetStatus.RequestConflict);
        return new SwitchSetResult(
            result.Outcome == SwitchApplyOutcome.Replayed
                ? SwitchSetStatus.Replayed
                : SwitchSetStatus.Applied,
            await ViewAsync(definition, await OverridesAsync(ct), ct),
            Message: definition.AppliesLive ? AppliesNowNote : AppliesNextDeploymentNote
        );
    }

    /// <summary>
    /// What a non-Business-Platform consumer applies: the runtime values it reads. A consumer keeps its own environment value for any key
    /// that is absent here, so an absent key and a failed call mean the same thing: the settings value.
    /// </summary>
    public async Task<IReadOnlyDictionary<string, string>> RuntimeValuesAsync(CancellationToken ct)
    {
        var overrides = await OverridesAsync(ct);
        var values = new SortedDictionary<string, string>(StringComparer.Ordinal);
        foreach (var definition in FounderSwitchCatalogue.All)
            if (
                !definition.Locked
                && LockReason(definition) is null
                && definition.Consumers.Any(consumer => consumer is "pr" or "air")
                && overrides.TryGetValue(definition.Key, out var found)
                && definition.Allows(found.Value)
            )
                values[definition.Key] = found.Value;
        return values;
    }

    private string? LockReason(SwitchDefinition definition) =>
        definition.LockedReason
        ?? (definition.ProdLocked && IsProduction(Environment) ? ProductionLockedReason : null);

    private async Task<Dictionary<string, SwitchOverride>> OverridesAsync(CancellationToken ct) =>
        (await store.ListOverridesAsync(ct)).ToDictionary(item => item.Key, StringComparer.Ordinal);

    private async Task<SwitchView> ViewAsync(
        SwitchDefinition definition,
        IReadOnlyDictionary<string, SwitchOverride> overrides,
        CancellationToken ct
    )
    {
        var lockReason = LockReason(definition);
        var baseValue = BaseValue(definition);
        var runtime =
            lockReason is null
            && overrides.TryGetValue(definition.Key, out var found)
            && definition.Allows(found.Value)
                ? found
                : null;
        var needs = definition.Locked ? [] : await NeedsAsync(definition, overrides, ct);
        return new SwitchView(
            definition.Key,
            definition.Title,
            definition.Group,
            definition.Kind,
            definition.Options,
            definition.Recommended,
            runtime?.Value ?? baseValue,
            baseValue,
            runtime?.Value,
            runtime is null ? "settings" : "runtime",
            lockReason is not null,
            lockReason,
            definition.AppliesLive,
            needs,
            runtime?.ChangedBy,
            runtime?.ChangedAt
        );
    }

    private async Task<IReadOnlyList<SwitchNeedView>> NeedsAsync(
        SwitchDefinition definition,
        IReadOnlyDictionary<string, SwitchOverride> overrides,
        CancellationToken ct
    )
    {
        var views = new List<SwitchNeedView>();
        foreach (var need in definition.Needs)
        {
            bool? met = null;
            if (need.Kind == SwitchNeedKind.Provider)
                met = await needsProbe.ImageVendorConnectedAsync(need.Target ?? string.Empty, ct);
            else if (
                need.Kind == SwitchNeedKind.Switch
                && FounderSwitchCatalogue.Find(need.Target) is { } other
            )
                met = !other.IsOff(
                    overrides.TryGetValue(other.Key, out var found) && other.Allows(found.Value)
                        ? found.Value
                        : BaseValue(other)
                );
            else if (
                need.Kind == SwitchNeedKind.Setting
                && need.Target == FounderSwitchCatalogue.TrialModelSettingsTarget
            )
                met = TrialPassInferenceOptions.AllComplete(configuration);
            else if (
                need.Kind == SwitchNeedKind.Setting
                && need.Target == FounderSwitchCatalogue.TrialCeilingAmountsTarget
            )
                met =
                    TrialEndHireSwitches.Number(
                        configuration,
                        TrialEndHireSwitches.DailyPaiseKey,
                        0
                    ) > 0
                    && TrialEndHireSwitches.Number(
                        configuration,
                        TrialEndHireSwitches.FirstSlicePaiseKey,
                        0
                    ) > 0;
            views.Add(new SwitchNeedView(need.Text, need.Hard, met));
        }

        return views;
    }

    /// <summary>The settings value: the configuration as it is without the runtime overlay, or the default when this service cannot see it.</summary>
    private string BaseValue(SwitchDefinition definition)
    {
        foreach (var key in definition.BpConfigKeys)
        {
            var raw = SettingsValue(key);
            if (string.IsNullOrWhiteSpace(raw))
                continue;
            raw = raw.Trim();
            if (definition.Locked)
                return raw.Length <= 200 ? raw : raw[..200];
            if (definition.Kind == SwitchDefinition.BoolKind)
                return string.Equals(raw, "true", StringComparison.OrdinalIgnoreCase)
                    ? "true"
                    : "false";
            if (definition.Allows(raw))
                return raw;
        }

        return definition.DefaultValue;
    }

    private string? SettingsValue(string key)
    {
        if (configuration is not IConfigurationRoot root)
            return configuration[key];
        foreach (var provider in root.Providers.Reverse())
            if (
                provider is not RuntimeSwitchConfigurationProvider
                && provider.TryGet(key, out var value)
            )
                return value;
        return null;
    }

    private static string? FirstNonEmpty(params string?[] values) =>
        values.FirstOrDefault(value => !string.IsNullOrWhiteSpace(value));
}
