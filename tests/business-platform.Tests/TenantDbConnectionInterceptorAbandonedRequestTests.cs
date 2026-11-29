// Implements: work-contracts/WC-181 draft R006 (an abandoned request must not raise an unhandled exception)
// constitutional_basis: C-005, C-026, C-059

using System.Collections.Concurrent;
using System.Data;
using System.Data.Common;
using System.Reflection;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Logging.Abstractions;
using Npgsql;
using Waooaw.BusinessPlatform.Infrastructure;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class TenantDbConnectionInterceptorAbandonedRequestTests
{
    [Fact]
    public async Task ARollbackOnAConnectionTheAbandonedRequestAlreadyDisposedIsNotAnError()
    {
        var interceptor = new TenantDbConnectionInterceptor(
            new HttpContextAccessor(),
            NullLogger<TenantDbConnectionInterceptor>.Instance
        );
        using var command = new NpgsqlCommand();
        var transaction = new AbandonedTransaction();
        OwnedTransactions(interceptor)[command] = transaction;

        await interceptor.CommandFailedAsync(command, null!, CancellationToken.None);

        Assert.True(transaction.RollbackAttempted);
        Assert.True(transaction.Disposed);
        Assert.Empty(OwnedTransactions(interceptor));
    }

    [Fact]
    public async Task AnyOtherRollbackFailureIsStillReported()
    {
        var interceptor = new TenantDbConnectionInterceptor(
            new HttpContextAccessor(),
            NullLogger<TenantDbConnectionInterceptor>.Instance
        );
        using var command = new NpgsqlCommand();
        var transaction = new AbandonedTransaction(
            new InvalidOperationException("the server refused")
        );
        OwnedTransactions(interceptor)[command] = transaction;

        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            interceptor.CommandFailedAsync(command, null!, CancellationToken.None)
        );

        Assert.True(transaction.Disposed);
    }

    private static ConcurrentDictionary<DbCommand, DbTransaction> OwnedTransactions(
        TenantDbConnectionInterceptor interceptor
    ) =>
        (ConcurrentDictionary<DbCommand, DbTransaction>)
            typeof(TenantDbConnectionInterceptor)
                .GetField("_ownedTransactions", BindingFlags.Instance | BindingFlags.NonPublic)!
                .GetValue(interceptor)!;

    private sealed class AbandonedTransaction(Exception? failure = null) : DbTransaction
    {
        public bool RollbackAttempted { get; private set; }
        public bool Disposed { get; private set; }

        protected override DbConnection? DbConnection => null;
        public override IsolationLevel IsolationLevel => IsolationLevel.ReadCommitted;

        public override void Commit() { }

        public override void Rollback()
        {
            RollbackAttempted = true;
            throw failure ?? new ObjectDisposedException("NpgsqlConnection");
        }

        protected override void Dispose(bool disposing)
        {
            Disposed = true;
            base.Dispose(disposing);
        }
    }
}
