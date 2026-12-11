// Implements: architecture/reference/components/dma-executors-pack.md §6.6 check 4 (connector PAYMENT_ACCOUNT readiness) (WC-218 package I; replaces the unconfigured readiness)
// Constitutional basis: C-023, C-041, C-059, C-063

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// Reads the connection facts of the owner's merchant account (connector <c>PAYMENT_ACCOUNT</c>, the account being the payee the request
/// targets): connected, healthy and, for a payment link, holding the scope the connection names. No connection is <c>NEEDS_CONNECTION</c>;
/// an unhealthy one <c>NEEDS_REPAIR</c>. The scope a payment link needs is a setting (<c>BookingExecutor:PaymentLinkScope</c>) because the
/// provider and its scope are not decided: while it is unset a payment link is <c>SCOPE_MISSING</c>. A fact source that fails answers
/// <c>NEEDS_CONNECTION</c>, never ready.
/// </summary>
public sealed class ConnectedPaymentAccountReadiness(
    ICustomerConnectionInterface connections,
    IConfiguration configuration
) : IPaymentAccountReadiness
{
    public const string Connector = "PAYMENT_ACCOUNT";
    public const string PaymentLinkScopeKey = "BookingExecutor:PaymentLinkScope";

    public async Task<string> GetStateAsync(
        Guid tenantId,
        Guid relationshipId,
        string payeeAccountRef,
        string operation,
        CancellationToken ct
    )
    {
        IReadOnlyList<ConnectionFacts> facts;
        try
        {
            facts = await connections.ListAsync(tenantId, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return PaymentAccountStates.NeedsConnection;
        }
        var account = facts.FirstOrDefault(fact =>
            string.Equals(fact.Connector, Connector, StringComparison.Ordinal)
            && string.Equals(fact.AccountId, payeeAccountRef, StringComparison.Ordinal)
            && fact.Status != CustomerConnectionStatuses.Revoked
        );
        if (account is null)
            return PaymentAccountStates.NeedsConnection;
        if (
            account.Status != CustomerConnectionStatuses.Connected
            || account.Health != ConnectionHealth.Ok
        )
            return PaymentAccountStates.NeedsRepair;
        if (operation != ExecutorOperations.PaymentLinkCreate)
            return PaymentAccountStates.Ready;
        var scope = configuration[PaymentLinkScopeKey];
        return
            !string.IsNullOrWhiteSpace(scope)
            && (account.Scopes ?? []).Contains(scope, StringComparer.Ordinal)
            ? PaymentAccountStates.Ready
            : PaymentAccountStates.ScopeMissing;
    }
}
