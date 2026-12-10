// Implements: architecture/reference/components/dma-group-d-inference-build-pack.md §6 (prompt_layers, append-only)
// Constitutional basis: C-023, C-059, C-062, C-063
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.PromptLayers;

/// <summary>The layer registry on PostgreSQL. Layers are platform-wide; the table is append-only and a published text never changes.</summary>
public sealed class SqlPromptLayerStore(IDbContextFactory<ConversationStoreDbContext> contexts)
    : IPromptLayerStore
{
    private sealed class LayerRow
    {
        public Guid LayerId { get; set; }
        public string Layer { get; set; } = "";
        public string Name { get; set; } = "";
        public int Version { get; set; }
        public string Text { get; set; } = "";
        public string TextDigest { get; set; } = "";
        public string Status { get; set; } = "";
        public string Owner { get; set; } = "";

        public PromptLayer ToLayer() =>
            new(LayerId, Layer, Name, Version, Text, TextDigest, Status, Owner);
    }

    private sealed class ReportRow
    {
        public string ReportDigest { get; set; } = "";
        public bool Passed { get; set; }
    }

    public async Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        return (
            await db
                .Database.SqlQuery<LayerRow>(
                    $"""
                    SELECT layer_id AS "LayerId", layer AS "Layer", name AS "Name", version AS "Version", text AS "Text",
                           text_digest AS "TextDigest", status AS "Status", owner AS "Owner"
                    FROM business.prompt_layers WHERE name = {name} AND version = {version}
                    """
                )
                .SingleOrDefaultAsync(ct)
        )?.ToLayer();
    }

    public async Task<PromptLayer?> FindByIdAsync(Guid layerId, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        return (
            await db
                .Database.SqlQuery<LayerRow>(
                    $"""
                    SELECT layer_id AS "LayerId", layer AS "Layer", name AS "Name", version AS "Version", text AS "Text",
                           text_digest AS "TextDigest", status AS "Status", owner AS "Owner"
                    FROM business.prompt_layers WHERE layer_id = {layerId}
                    """
                )
                .SingleOrDefaultAsync(ct)
        )?.ToLayer();
    }

    public async Task<PromptLayer?> CurrentPublishedAsync(string layer, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        return (
            await db
                .Database.SqlQuery<LayerRow>(
                    $"""
                    SELECT layer_id AS "LayerId", layer AS "Layer", name AS "Name", version AS "Version", text AS "Text",
                           text_digest AS "TextDigest", status AS "Status", owner AS "Owner"
                    FROM business.prompt_layers WHERE layer = {layer} AND status = 'PUBLISHED'
                    ORDER BY published_at DESC, version DESC LIMIT 1
                    """
                )
                .SingleOrDefaultAsync(ct)
        )?.ToLayer();
    }

    public async Task<int> NextVersionAsync(string name, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        var current = await db
            .Database.SqlQuery<int>(
                $"""SELECT COALESCE(MAX(version), 0) AS "Value" FROM business.prompt_layers WHERE name = {name}"""
            )
            .SingleAsync(ct);
        return current + 1;
    }

    public async Task AddDraftAsync(PromptLayer layer, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        await db.Database.ExecuteSqlAsync(
            $"""
            INSERT INTO business.prompt_layers (layer_id, layer, name, version, text, text_digest, status, owner)
            VALUES ({layer.LayerId}, {layer.Layer}, {layer.Name}, {layer.Version}, {layer.Text}, {layer.TextDigest}, 'DRAFT', {layer.Owner})
            """,
            ct
        );
    }

    public async Task MarkPublishedAsync(Guid layerId, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        await db.Database.ExecuteSqlAsync(
            $"UPDATE business.prompt_layers SET status = 'PUBLISHED', published_at = now() WHERE layer_id = {layerId} AND status = 'DRAFT'",
            ct
        );
    }

    public async Task MarkRetiredAsync(Guid layerId, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        await db.Database.ExecuteSqlAsync(
            $"UPDATE business.prompt_layers SET status = 'RETIRED' WHERE layer_id = {layerId} AND status = 'PUBLISHED'",
            ct
        );
    }

    public async Task<ReplayReport?> LatestReplayAsync(Guid layerId, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        var row = await db
            .Database.SqlQuery<ReportRow>(
                $"""
                SELECT report_digest AS "ReportDigest", passed AS "Passed" FROM business.prompt_layer_replay_reports
                WHERE layer_id = {layerId} ORDER BY created_at DESC LIMIT 1
                """
            )
            .SingleOrDefaultAsync(ct);
        return row is null ? null : new ReplayReport(row.ReportDigest, row.Passed);
    }

    public async Task AddReplayAsync(Guid layerId, ReplayReport report, CancellationToken ct)
    {
        await using var db = await contexts.CreateDbContextAsync(ct);
        await db.Database.ExecuteSqlAsync(
            $"INSERT INTO business.prompt_layer_replay_reports (layer_id, report_digest, passed) VALUES ({layerId}, {report.ReportDigest}, {report.Passed})",
            ct
        );
    }
}
