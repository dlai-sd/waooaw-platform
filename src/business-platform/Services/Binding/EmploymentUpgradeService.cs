// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-25
// Constitutional basis: C-059 (Implementation Traceability)
using Npgsql;
using NpgsqlTypes;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Binding;

public enum UpgradeApprover
{
    Founder,
    Customer,
}

public sealed class UpgradeRefusedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

/// <summary>One relationship, one target admission. There is no list of relationships: a bulk upgrade does not exist.</summary>
public sealed record UpgradeRequest(
    Guid TenantId,
    Guid RelationshipId,
    Guid ToAdmissionId,
    string RequestedBy,
    string ApprovedBy,
    UpgradeApprover Approver,
    string ChangeSummary,
    IReadOnlyList<PinInput> Pins,
    DateTimeOffset? ReversibleUntil = null
);

public sealed record RollbackRequest(
    Guid TenantId,
    Guid RelationshipId,
    Guid PreviousAdmissionId,
    string RequestedBy,
    string ApprovedBy,
    UpgradeApprover Approver,
    string ChangeSummary
);

public sealed class EmploymentUpgradeOptions
{
    /// <summary>Whether a customer may approve an upgrade of their own engagement; the Founder always may. Off unless the product allows it.</summary>
    public bool CustomerMayApprove { get; init; }

    public TimeSpan ReversibleFor { get; init; } = TimeSpan.FromDays(14);
}

/// <summary>
/// Wraps <c>business.upgrade_agent_instance_binding</c>, the only path through the immutable-binding trigger. The request and the
/// approval are both named and recorded; the change is summarised in plain words; the rollback is a second recorded upgrade.
/// </summary>
public sealed class EmploymentUpgradeService(
    string connectionString,
    EmploymentUpgradeOptions? options = null,
    TimeProvider? clock = null
)
{
    private const int SummaryMinimum = 10;
    private readonly EmploymentUpgradeOptions _options = options ?? new EmploymentUpgradeOptions();
    private readonly TimeProvider _clock = clock ?? TimeProvider.System;

    public async Task<Guid> UpgradeAsync(UpgradeRequest request, CancellationToken ct)
    {
        Validate(request.RequestedBy, request.ApprovedBy, request.Approver, request.ChangeSummary);
        var until = request.ReversibleUntil ?? _clock.GetUtcNow().Add(_options.ReversibleFor);
        return await CallAsync(
            request.TenantId,
            request.RelationshipId,
            request.ToAdmissionId,
            PinSources.Upgrade,
            request.RequestedBy,
            request.ApprovedBy,
            request.ChangeSummary,
            until,
            request.Pins,
            ct
        );
    }

    /// <summary>Returns to the previous admission and to the pins that were current before the upgrade being undone.</summary>
    public async Task<Guid> RollbackAsync(RollbackRequest request, CancellationToken ct)
    {
        Validate(request.RequestedBy, request.ApprovedBy, request.Approver, request.ChangeSummary);
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            request.TenantId,
            request.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            var lastUpgrade = await LastUpgradeAtAsync(
                connection,
                transaction,
                request.TenantId,
                request.RelationshipId,
                ct
            );
            var earlier = lastUpgrade is null
                ? []
                : await PostgresEmploymentPinReader.ReadPinsAsync(
                    connection,
                    transaction,
                    request.TenantId,
                    request.RelationshipId,
                    lastUpgrade,
                    ct
                );
            var pins = VersionBindingAssembler.CurrentPins(earlier);
            return await InvokeAsync(
                connection,
                transaction,
                request.TenantId,
                request.RelationshipId,
                request.PreviousAdmissionId,
                PinSources.Rollback,
                request.RequestedBy,
                request.ApprovedBy,
                request.ChangeSummary,
                _clock.GetUtcNow().Add(_options.ReversibleFor),
                pins,
                ct
            );
        }
    }

    private void Validate(
        string requestedBy,
        string approvedBy,
        UpgradeApprover approver,
        string summary
    )
    {
        if (string.IsNullOrWhiteSpace(requestedBy) || string.IsNullOrWhiteSpace(approvedBy))
            throw new UpgradeRefusedException("upgrade_requires_request_and_approval");
        if (approver == UpgradeApprover.Customer && !_options.CustomerMayApprove)
            throw new UpgradeRefusedException("upgrade_customer_approval_not_allowed");
        if (summary is null || summary.Trim().Length < SummaryMinimum)
            throw new UpgradeRefusedException("upgrade_requires_change_summary");
    }

    private async Task<Guid> CallAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid toAdmissionId,
        string kind,
        string requestedBy,
        string approvedBy,
        string summary,
        DateTimeOffset reversibleUntil,
        IReadOnlyList<PinInput> pins,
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
            return await InvokeAsync(
                connection,
                transaction,
                tenantId,
                relationshipId,
                toAdmissionId,
                kind,
                requestedBy,
                approvedBy,
                summary,
                reversibleUntil,
                pins,
                ct
            );
        }
    }

    private static async Task<DateTimeOffset?> LastUpgradeAtAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        await using var command = new NpgsqlCommand(
            "SELECT max(at) FROM business.employment_relationship_upgrades WHERE tenant_id = @t AND relationship_id = @r",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("t", tenantId);
        command.Parameters.AddWithValue("r", relationshipId);
        var value = await command.ExecuteScalarAsync(ct);
        return value switch
        {
            DateTimeOffset at => at,
            DateTime at => new DateTimeOffset(at.ToUniversalTime()),
            _ => null,
        };
    }

    private static async Task<Guid> InvokeAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid tenantId,
        Guid relationshipId,
        Guid toAdmissionId,
        string kind,
        string requestedBy,
        string approvedBy,
        string summary,
        DateTimeOffset reversibleUntil,
        IReadOnlyList<PinInput> pins,
        CancellationToken ct
    )
    {
        var pinJson = System.Text.Json.JsonSerializer.Serialize(
            pins.Select(pin => new
            {
                element = pin.Element,
                @ref = pin.Ref,
                digest = pin.Digest,
            })
        );
        await using var command = new NpgsqlCommand(
            "SELECT business.upgrade_agent_instance_binding(@t, @r, @to, @kind, @by, @approved, @summary, @until, @pins::jsonb)",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("t", tenantId);
        command.Parameters.AddWithValue("r", relationshipId);
        command.Parameters.AddWithValue("to", toAdmissionId);
        command.Parameters.AddWithValue("kind", kind);
        command.Parameters.AddWithValue("by", requestedBy.Trim());
        command.Parameters.AddWithValue("approved", approvedBy.Trim());
        command.Parameters.AddWithValue("summary", summary.Trim());
        command.Parameters.Add(
            new NpgsqlParameter("until", NpgsqlDbType.TimestampTz)
            {
                Value = reversibleUntil.ToUniversalTime(),
            }
        );
        command.Parameters.AddWithValue("pins", NpgsqlDbType.Text, pinJson);
        try
        {
            var upgradeId = (Guid)(await command.ExecuteScalarAsync(ct))!;
            await transaction.CommitAsync(ct);
            return upgradeId;
        }
        catch (PostgresException exception)
            when (exception.SqlState is "22023" or "42501" or "P0001")
        {
            throw new UpgradeRefusedException(exception.MessageText);
        }
    }
}
