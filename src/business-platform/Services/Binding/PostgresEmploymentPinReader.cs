// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-24
// Constitutional basis: C-059 (Implementation Traceability)
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Binding;

public sealed record PinRow(
    Guid PinSetId,
    string Element,
    string Ref,
    string? Digest,
    DateTimeOffset PinnedAt,
    string Source
);

/// <summary>Assembles the binding record from the admission row and the pin rows, newest pin set of each element winning.</summary>
public static class VersionBindingAssembler
{
    public static VersionBindingV1? Assemble(
        string professionalTypeId,
        string professionalVersion,
        string? admissionContentDigest,
        string? artifactDigest,
        string? policyVersion,
        IReadOnlyList<PinRow> pins
    )
    {
        if (pins.Count == 0)
            return null;
        var current = CurrentByElement(pins);
        List<PinRow> Of(string element) => current.TryGetValue(element, out var rows) ? rows : [];
        var promptLayers = Of(PinElements.PromptLayer)
            .Select(pin =>
            {
                var (name, version) = Split(pin.Ref);
                return new PromptLayerPin(name, version, pin.Digest);
            })
            .ToList();
        var domainBlocks = Of(PinElements.DomainBlock)
            .Select(pin =>
            {
                var (blockId, version) = Split(pin.Ref);
                return new DomainBlockPin(blockId, version, pin.Digest);
            })
            .ToList();
        var model = Of(PinElements.ModelProfile).FirstOrDefault();
        var newestPin = pins.OrderByDescending(pin => pin.PinnedAt).First();
        var binding = new VersionBindingV1(
            professionalTypeId,
            professionalVersion,
            admissionContentDigest,
            artifactDigest,
            policyVersion,
            promptLayers.Count == 0 ? null : promptLayers,
            domainBlocks.Count == 0 ? null : domainBlocks,
            Of(PinElements.ContextSchema).FirstOrDefault()?.Ref,
            Of(PinElements.ToolRegistry).FirstOrDefault()?.Digest,
            model is null ? null : new ModelProfilePin(model.Ref, model.Digest),
            Of(PinElements.CostPolicy).FirstOrDefault()?.Ref,
            newestPin.PinnedAt,
            newestPin.Source
        );
        return binding with { Missing = binding.MissingElements() };
    }

    /// <summary>The pins in force: for each element, the rows of its newest pin set.</summary>
    public static List<PinInput> CurrentPins(IReadOnlyList<PinRow> pins) =>
        CurrentByElement(pins)
            .Values.SelectMany(rows => rows)
            .Select(row => new PinInput(row.Element, row.Ref, row.Digest))
            .ToList();

    private static Dictionary<string, List<PinRow>> CurrentByElement(IReadOnlyList<PinRow> pins) =>
        pins.GroupBy(pin => pin.Element)
            .ToDictionary(
                group => group.Key,
                group =>
                {
                    var newest = group.OrderByDescending(pin => pin.PinnedAt).First().PinSetId;
                    return group
                        .Where(pin => pin.PinSetId == newest)
                        .OrderBy(pin => pin.Ref, StringComparer.Ordinal)
                        .ToList();
                }
            );

    private static (string Name, string Version) Split(string reference)
    {
        var at = reference.LastIndexOf('@');
        return at <= 0 ? (reference, string.Empty) : (reference[..at], reference[(at + 1)..]);
    }
}

public sealed class PostgresEmploymentPinReader(string connectionString) : IEmploymentPinReader
{
    public async Task<VersionBindingV1?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            tenantId,
            relationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var bound = new NpgsqlCommand(
                "SELECT admission.professional_type_id, admission.professional_version, admission.admission_content_digest, "
                    + "admission.artifact_digest, admission.policy_version "
                    + "FROM business.employment_relationships AS relationship "
                    + "JOIN business.agent_admissions AS admission ON admission.tenant_id = relationship.tenant_id "
                    + "AND admission.admission_id = relationship.professional_admission_id "
                    + "WHERE relationship.tenant_id = @t AND relationship.relationship_id = @r",
                connection,
                transaction
            );
            bound.Parameters.AddWithValue("t", tenantId);
            bound.Parameters.AddWithValue("r", relationshipId);
            string typeId;
            string version;
            string? contentDigest;
            string? artifactDigest;
            string? policyVersion;
            await using (var reader = await bound.ExecuteReaderAsync(ct))
            {
                if (!await reader.ReadAsync(ct))
                    return null;
                typeId = reader.GetString(0);
                version = reader.GetString(1);
                contentDigest = reader.IsDBNull(2) ? null : reader.GetString(2);
                artifactDigest = reader.IsDBNull(3) ? null : reader.GetString(3);
                policyVersion = reader.IsDBNull(4) ? null : reader.GetString(4);
            }

            var pins = await ReadPinsAsync(
                connection,
                transaction,
                tenantId,
                relationshipId,
                null,
                ct
            );
            return VersionBindingAssembler.Assemble(
                typeId,
                version,
                contentDigest,
                artifactDigest,
                policyVersion,
                pins
            );
        }
    }

    /// <summary>The pin rows of a relationship, optionally only those pinned before a moment (the pins a rollback returns to).</summary>
    internal static async Task<IReadOnlyList<PinRow>> ReadPinsAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset? before,
        CancellationToken ct
    )
    {
        await using var command = new NpgsqlCommand(
            "SELECT pin_set_id, element, ref, digest, pinned_at, source FROM business.employment_relationship_pins "
                + "WHERE tenant_id = @t AND relationship_id = @r AND (@before::timestamptz IS NULL OR pinned_at < @before) "
                + "ORDER BY pinned_at DESC, pin_id",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("t", tenantId);
        command.Parameters.AddWithValue("r", relationshipId);
        command.Parameters.Add(
            new NpgsqlParameter("before", NpgsqlTypes.NpgsqlDbType.TimestampTz)
            {
                Value = (object?)before?.ToUniversalTime() ?? DBNull.Value,
            }
        );
        var rows = new List<PinRow>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(
                new PinRow(
                    reader.GetGuid(0),
                    reader.GetString(1),
                    reader.GetString(2),
                    reader.IsDBNull(3) ? null : reader.GetString(3),
                    reader.GetFieldValue<DateTimeOffset>(4),
                    reader.GetString(5)
                )
            );
        return rows;
    }
}
