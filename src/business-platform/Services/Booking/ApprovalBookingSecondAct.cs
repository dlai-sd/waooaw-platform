// Implements: architecture/reference/components/dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md option B (the owner's second act recorded at the tap) (WC-219 package W1)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The owner's second act for a booking through the platform's own approval records: the scope confirmation of the payee account and the
/// slot days, recorded as Constitutional Engine evidence by the same service the other owner acts use (it admits only the owner or the
/// named delegate). The first act's evidence id is read from the same artifact's decision state. A scope that already stands for this
/// account and slot is returned as it is, so a repeated tap records nothing twice.
/// </summary>
public sealed class ApprovalBookingSecondAct(
    ApprovalArtifactService approvals,
    RealWorkDecisionService decisions
) : IBookingSecondAct
{
    /// <summary>The platform the scope names: the owner's merchant account connector.</summary>
    public const string Platform = ConnectedPaymentAccountReadiness.Connector;

    public async Task<BookingOwnerActEvidence?> RecordAsync(
        ApprovalActor actor,
        ApprovedBookingTerms terms,
        Guid itemId,
        int itemVersion,
        Guid bookingRef,
        CancellationToken ct
    )
    {
        DecisionView scope;
        try
        {
            scope = await approvals.ConfirmScopeAsync(
                actor,
                new ScopeTarget(
                    itemId,
                    itemVersion,
                    bookingRef,
                    Platform,
                    terms.PayeeAccountRef,
                    DateOnly.FromDateTime(terms.SlotStart.UtcDateTime),
                    DateOnly.FromDateTime(terms.SlotEnd.UtcDateTime)
                ),
                ct
            );
        }
        catch (RealWorkConflictException)
        {
            return null;
        }
        var link = await approvals.FindLinkAsync(
            actor.TenantId,
            actor.RelationshipId,
            itemId,
            itemVersion,
            ct
        );
        if (link is null)
            return null;
        var state = decisions.Check(
            actor.TenantId,
            actor.RelationshipId,
            link.ArtifactId,
            link.ArtifactDigest
        );
        return state.Approval is { } approval
            ? new BookingOwnerActEvidence(approval.EvidenceId, scope.EvidenceId)
            : null;
    }
}

/// <summary>The paid holds of a relationship through the application role, inside the tenant and relationship scope. It returns the fields the digest shows and nothing else.</summary>
public sealed class PostgresPaidBookingHolds(string connectionString) : IPaidBookingHolds
{
    public async Task<IReadOnlyList<PaidHoldSummary>> ListAsync(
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
            await using var select = new NpgsqlCommand(
                "SELECT hold_id, version, contact_ref, service, slot_start, slot_end, hold_expires_at, approved_amount_minor, approved_currency "
                    + "FROM business.booking_holds WHERE tenant_id=@t AND relationship_id=@r AND state='HELD' AND payment_status='PAID' "
                    + "ORDER BY slot_start",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            var found = new List<PaidHoldSummary>();
            await using var reader = await select.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
                found.Add(
                    new PaidHoldSummary(
                        reader.GetGuid(0),
                        reader.GetInt32(1),
                        reader.GetString(2),
                        reader.GetString(3),
                        reader.GetFieldValue<DateTimeOffset>(4),
                        reader.GetFieldValue<DateTimeOffset>(5),
                        reader.GetFieldValue<DateTimeOffset>(6),
                        reader.IsDBNull(7) ? null : reader.GetInt64(7),
                        reader.IsDBNull(8) ? null : reader.GetString(8)
                    )
                );
            return found;
        }
    }
}
