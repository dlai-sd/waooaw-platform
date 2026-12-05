// Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R002, WC198-R003
// Constitutional basis: C-023, C-051, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services;

public sealed record LlmModelRequest(
    Guid? ProviderId,
    string? DisplayName,
    string? Version,
    string? EndpointUrl,
    string? CostTier,
    bool? Enabled,
    bool? TrialDefault,
    string? Guidance
);

public sealed record LlmModelSummary(
    Guid ModelId,
    Guid ProviderId,
    string ProviderName,
    string? ProviderDisplayName,
    string DisplayName,
    string Version,
    string? EndpointUrl,
    string CostTier,
    bool Enabled,
    bool TrialDefault,
    string? Guidance,
    DateTimeOffset UpdatedAt
);

/// <summary>What a customer may see of a model: never the endpoint or the provider behind it.</summary>
public sealed record CustomerModelSummary(
    Guid ModelId,
    string DisplayName,
    string Version,
    string CostTier,
    string? Guidance,
    bool TrialDefault
);

public interface ILlmModelAdminService
{
    Task<IReadOnlyList<LlmModelSummary>> ListAsync(CancellationToken ct);

    Task<LlmModelSummary> CreateAsync(LlmModelRequest request, string actor, CancellationToken ct);

    Task<LlmModelSummary> UpdateAsync(
        Guid modelId,
        LlmModelRequest request,
        string actor,
        CancellationToken ct
    );

    Task DeleteAsync(Guid modelId, CancellationToken ct);

    Task<IReadOnlyList<CustomerModelSummary>> ListEnabledAsync(CancellationToken ct);
}

public sealed class LlmModelAdminService(
    IDbContextFactory<ProviderRegistryDbContext> dbFactory,
    TimeProvider clock
) : ILlmModelAdminService
{
    public static readonly string[] CostTiers = ["FREE", "LOW", "MEDIUM", "HIGH"];

    public async Task<IReadOnlyList<LlmModelSummary>> ListAsync(CancellationToken ct)
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var rows = await (
            from model in db.LlmModels.AsNoTracking()
            join provider in db.ProviderConfigs.AsNoTracking()
                on model.ProviderId equals provider.Id
            orderby provider.ProviderName, model.DisplayName, model.Version
            select new
            {
                model,
                provider.ProviderName,
                provider.DisplayName,
            }
        ).ToListAsync(ct);
        return rows.Select(row => Summary(row.model, row.ProviderName, row.DisplayName)).ToArray();
    }

    public async Task<LlmModelSummary> CreateAsync(
        LlmModelRequest request,
        string actor,
        CancellationToken ct
    )
    {
        var providerId =
            request.ProviderId ?? throw Invalid("Choose the provider this model belongs to.");
        var model = new LlmModel { ProviderId = providerId };
        Apply(model, request, creating: true);
        model.UpdatedAt = clock.GetUtcNow();
        model.UpdatedBy = actor;
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var provider = await RequireProviderAsync(db, providerId, ct);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        try
        {
            if (model.TrialDefault)
                await ClearTrialDefaultAsync(db, model.ModelId, ct);
            db.LlmModels.Add(model);
            await db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
        }
        catch (DbUpdateException exception) when (IsUniqueViolation(exception))
        {
            throw Conflict();
        }
        return Summary(model, provider.ProviderName, provider.DisplayName);
    }

    public async Task<LlmModelSummary> UpdateAsync(
        Guid modelId,
        LlmModelRequest request,
        string actor,
        CancellationToken ct
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var model =
            await db.LlmModels.SingleOrDefaultAsync(value => value.ModelId == modelId, ct)
            ?? throw NotFound();
        Apply(model, request, creating: false);
        model.UpdatedAt = clock.GetUtcNow();
        model.UpdatedBy = actor;
        var provider = await RequireProviderAsync(db, model.ProviderId, ct);
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        try
        {
            if (model.TrialDefault)
                await ClearTrialDefaultAsync(db, model.ModelId, ct);
            await db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
        }
        catch (DbUpdateException exception) when (IsUniqueViolation(exception))
        {
            throw Conflict();
        }
        return Summary(model, provider.ProviderName, provider.DisplayName);
    }

    public async Task DeleteAsync(Guid modelId, CancellationToken ct)
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var model =
            await db.LlmModels.SingleOrDefaultAsync(value => value.ModelId == modelId, ct)
            ?? throw NotFound();
        db.LlmModels.Remove(model);
        await db.SaveChangesAsync(ct);
    }

    public async Task<IReadOnlyList<CustomerModelSummary>> ListEnabledAsync(CancellationToken ct)
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var rows = await db
            .LlmModels.AsNoTracking()
            .Where(model => model.Enabled)
            .OrderByDescending(model => model.TrialDefault)
            .ThenBy(model => model.DisplayName)
            .ThenBy(model => model.Version)
            .ToListAsync(ct);
        return rows.Select(model => new CustomerModelSummary(
                model.ModelId,
                model.DisplayName,
                model.Version,
                model.CostTier,
                model.Guidance,
                model.TrialDefault
            ))
            .ToArray();
    }

    // A request names only what it changes; a create must name every required field.
    private static void Apply(LlmModel model, LlmModelRequest request, bool creating)
    {
        if (request.ProviderId is { } providerId)
            model.ProviderId = providerId;
        if (request.DisplayName is not null || creating)
            model.DisplayName = Bounded(request.DisplayName, "The name", 80);
        if (request.Version is not null || creating)
            model.Version = Bounded(request.Version, "The version", 40);
        if (request.EndpointUrl is not null)
            model.EndpointUrl = EndpointOf(request.EndpointUrl);
        if (request.CostTier is not null || creating)
        {
            var tier = request.CostTier?.Trim().ToUpperInvariant();
            if (tier is null || !CostTiers.Contains(tier))
                throw Invalid("The cost level must be Free, Low, Medium or High.");
            model.CostTier = tier;
        }
        if (request.Enabled is { } enabled)
        {
            model.Enabled = enabled;
            // Switching a model off also ends its place as the Trial default, unless the same request says otherwise.
            if (!enabled && request.TrialDefault is null)
                model.TrialDefault = false;
        }
        if (request.TrialDefault is { } trialDefault)
            model.TrialDefault = trialDefault;
        if (request.Guidance is not null)
        {
            var guidance = request.Guidance.Trim();
            if (guidance.Length > 240)
                throw Invalid("The cost guidance is limited to 240 characters.");
            model.Guidance = guidance.Length == 0 ? null : guidance;
        }
        if (model.TrialDefault && !model.Enabled)
            throw Invalid("Only a model that is switched on can be the default for a Trial.");
    }

    private static string Bounded(string? value, string what, int maximum)
    {
        var text = value?.Trim() ?? string.Empty;
        if (text.Length == 0 || text.Length > maximum)
            throw Invalid($"{what} is required and is limited to {maximum} characters.");
        return text;
    }

    private static string? EndpointOf(string value)
    {
        var text = value.Trim();
        if (text.Length == 0)
            return null;
        if (
            text.Length > 500
            || !Uri.TryCreate(text, UriKind.Absolute, out var uri)
            || uri.Scheme != Uri.UriSchemeHttps
            || string.IsNullOrEmpty(uri.Host)
            || !string.IsNullOrEmpty(uri.UserInfo)
        )
            throw Invalid("The endpoint must be an https address without a user name or password.");
        return text;
    }

    private static async Task<ProviderConfig> RequireProviderAsync(
        ProviderRegistryDbContext db,
        Guid providerId,
        CancellationToken ct
    )
    {
        var provider =
            await db
                .ProviderConfigs.AsNoTracking()
                .SingleOrDefaultAsync(value => value.Id == providerId, ct)
            ?? throw Invalid("That provider does not exist.");
        if (provider.Category != "PLATFORM_LLM")
            throw Invalid("Choose a provider that serves language models.");
        return provider;
    }

    private static Task<int> ClearTrialDefaultAsync(
        ProviderRegistryDbContext db,
        Guid except,
        CancellationToken ct
    ) =>
        db
            .LlmModels.Where(model => model.TrialDefault && model.ModelId != except)
            .ExecuteUpdateAsync(
                setters => setters.SetProperty(model => model.TrialDefault, false),
                ct
            );

    private static LlmModelSummary Summary(
        LlmModel model,
        string providerName,
        string? providerDisplayName
    ) =>
        new(
            model.ModelId,
            model.ProviderId,
            providerName,
            providerDisplayName,
            model.DisplayName,
            model.Version,
            model.EndpointUrl,
            model.CostTier,
            model.Enabled,
            model.TrialDefault,
            model.Guidance,
            model.UpdatedAt
        );

    private static bool IsUniqueViolation(DbUpdateException exception) =>
        exception.InnerException
            is PostgresException { SqlState: PostgresErrorCodes.UniqueViolation };

    private static ProviderAdminException Invalid(string detail) =>
        new(400, "MODEL_INVALID", detail);

    private static ProviderAdminException NotFound() =>
        new(404, "MODEL_NOT_FOUND", "That model is not in the list.");

    private static ProviderAdminException Conflict() =>
        new(
            409,
            "MODEL_CONFLICT",
            "That provider already has a model with this name and version, or another model is the Trial default."
        );
}
