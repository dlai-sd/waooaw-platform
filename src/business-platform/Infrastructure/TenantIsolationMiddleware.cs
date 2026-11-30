// Implements: architecture/reference/components/business-platform.md § Tenant Isolation
// constitutional_basis: C-005, C-023, C-026, C-059
using System;
using System.Collections.Concurrent;
using System.Data.Common;
using System.Security.Claims;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.EntityFrameworkCore.Diagnostics;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.ConstitutionalEngine.Grpc;

namespace Waooaw.BusinessPlatform.Infrastructure;

/// <summary>
/// C-005, C-026: Extracts the tenant_id claim from the validated Keycloak JWT and stores it
/// in HttpContext.Items so that TenantDbConnectionInterceptor can issue
/// SET LOCAL app.current_tenant_id before every PostgreSQL query.
/// Invalid / missing token → 401. Authenticated but missing tenant_id claim → 403.
/// </summary>
public sealed class TenantIsolationMiddleware
{
    /// <summary>HttpContext.Items key used by TenantDbConnectionInterceptor.</summary>
    public const string TenantIdItemKey = "waooaw:tenant_id";

    private const string TenantIdClaimType = "tenant_id";

    private readonly RequestDelegate _next;
    private readonly ILogger<TenantIsolationMiddleware> _logger;

    public TenantIsolationMiddleware(
        RequestDelegate next,
        ILogger<TenantIsolationMiddleware> logger
    )
    {
        _next = next ?? throw new ArgumentNullException(nameof(next));
        _logger = logger ?? throw new ArgumentNullException(nameof(logger));
    }

    public async Task InvokeAsync(HttpContext context)
    {
        if (context.GetEndpoint()?.Metadata.GetMetadata<IAllowAnonymous>() is not null)
        {
            await _next(context);
            return;
        }

        // Health endpoint is unauthenticated — pass through without tenant extraction.
        if (context.Request.Path.StartsWithSegments("/health", StringComparison.OrdinalIgnoreCase))
        {
            await _next(context);
            return;
        }

        // Razorpay webhook is authenticated by signature, not by JWT.
        if (
            context.Request.Path.StartsWithSegments(
                "/api/v1/payments/webhooks/razorpay",
                StringComparison.OrdinalIgnoreCase
            )
        )
        {
            await _next(context);
            return;
        }

        // WhatsApp inbound identity is established only after raw-body signature verification.
        if (
            context.Request.Path.Equals(
                "/api/v1/whatsapp/webhook",
                StringComparison.OrdinalIgnoreCase
            )
        )
        {
            await _next(context);
            return;
        }

        // Pre-account identity registration paths use a Keycloak pre-account JWT (PreAccountBearerAuth)
        // that carries a `sub` claim but no `tenant_id`. Authentication is enforced by JwtBearer;
        // the tenant_id requirement is deliberately absent per identity-boundary.md §1.7.
        if (
            context.Request.Path.StartsWithSegments(
                "/api/v1/identity/registrations",
                StringComparison.OrdinalIgnoreCase
            )
        )
        {
            await _next(context);
            return;
        }

        // C-026: The user must be authenticated before we can extract the tenant claim.
        if (context.User?.Identity is null || !context.User.Identity.IsAuthenticated)
        {
            _logger.LogWarning(
                "TenantIsolation: unauthenticated request to {Path} — returning 401",
                context.Request.Path
            );

            context.Response.StatusCode = StatusCodes.Status401Unauthorized;
            await context.Response.WriteAsJsonAsync(
                new
                {
                    type = "https://waooaw.com/errors/identity/identity-session-required",
                    title = "IDENTITY_SESSION_REQUIRED",
                    status = 401,
                    detail = "A valid Keycloak-issued Bearer token is required.",
                    code = "IDENTITY_SESSION_REQUIRED",
                    correlationId = Guid.NewGuid(),
                },
                options: null,
                contentType: "application/problem+json",
                cancellationToken: context.RequestAborted
            );
            return;
        }

        if (context.GetEndpoint()?.DisplayName == "405 HTTP Method Not Supported")
        {
            await _next(context);
            return;
        }

        // C-005, C-026: Extract tenant_id. Per ADR-003 this claim is mandatory;
        // its absence is treated as a forbidden request, NOT a 500.
        var tenantIdValue = context.User.FindFirstValue(TenantIdClaimType);

        if (string.IsNullOrWhiteSpace(tenantIdValue))
        {
            _logger.LogWarning(
                "TenantIsolation: authenticated user {Subject} has no tenant_id claim — returning 403",
                context.User.FindFirstValue(ClaimTypes.NameIdentifier) ?? "<unknown>"
            );

            context.Response.StatusCode = StatusCodes.Status403Forbidden;
            await context.Response.WriteAsJsonAsync(
                new
                {
                    type = "https://waooaw.com/errors/missing-tenant-claim",
                    title = "Tenant identity missing",
                    status = 403,
                    detail = "The JWT does not carry the required tenant_id claim. "
                        + "This indicates a Keycloak misconfiguration — contact support.",
                    traceId = context.TraceIdentifier,
                },
                options: null,
                contentType: "application/problem+json",
                cancellationToken: context.RequestAborted
            );
            return;
        }

        // Validate that the value is a well-formed UUID (ADR-003 — tenant_id is an org-uuid).
        if (!Guid.TryParse(tenantIdValue, out var tenantId))
        {
            _logger.LogWarning(
                "TenantIsolation: tenant_id claim '{Value}' is not a valid UUID — returning 403",
                tenantIdValue
            );

            context.Response.StatusCode = StatusCodes.Status403Forbidden;
            await context.Response.WriteAsJsonAsync(
                new
                {
                    type = "https://waooaw.com/errors/invalid-tenant-claim",
                    title = "Tenant identity invalid",
                    status = 403,
                    detail = "The tenant_id claim is not a valid UUID.",
                    traceId = context.TraceIdentifier,
                },
                options: null,
                contentType: "application/problem+json",
                cancellationToken: context.RequestAborted
            );
            return;
        }

        // Store the validated, canonical string form of the tenant UUID.
        // TenantDbConnectionInterceptor reads this before every DB command.
        context.Items[TenantIdItemKey] = tenantId.ToString("D");

        _logger.LogDebug(
            "TenantIsolation: tenant {TenantId} resolved for {Method} {Path}",
            tenantId,
            context.Request.Method,
            context.Request.Path
        );

        await _next(context);
    }
}

/// <summary>
/// C-026: EF Core DbCommandInterceptor that issues
///     SET LOCAL app.current_tenant_id = '{tenant_id}'
/// before every database command, enabling PostgreSQL RLS enforcement.
/// Reads the tenant from IHttpContextAccessor — populated by TenantIsolationMiddleware.
/// </summary>
public sealed class TenantDbConnectionInterceptor : DbCommandInterceptor
{
    private readonly IHttpContextAccessor _httpContextAccessor;
    private readonly ILogger<TenantDbConnectionInterceptor> _logger;
    private readonly WhatsAppTenantExecutionScope? _whatsAppTenantExecution;
    private readonly ConversationRuntimeWorkScope? _runtimeWork;
    private readonly ConversationBatchWorkScope? _batchWork;
    private readonly WorkflowTenantScope? _workflowTenant;
    private readonly ConcurrentDictionary<DbCommand, DbTransaction> _ownedTransactions = new();

    public TenantDbConnectionInterceptor(
        IHttpContextAccessor httpContextAccessor,
        ILogger<TenantDbConnectionInterceptor> logger,
        WhatsAppTenantExecutionScope? whatsAppTenantExecution = null,
        ConversationRuntimeWorkScope? runtimeWork = null,
        ConversationBatchWorkScope? batchWork = null,
        WorkflowTenantScope? workflowTenant = null
    )
    {
        _httpContextAccessor =
            httpContextAccessor ?? throw new ArgumentNullException(nameof(httpContextAccessor));
        _logger = logger ?? throw new ArgumentNullException(nameof(logger));
        _whatsAppTenantExecution = whatsAppTenantExecution;
        _runtimeWork = runtimeWork;
        _batchWork = batchWork;
        _workflowTenant = workflowTenant;
    }

    // ── Synchronous intercepts ───────────────────────────────────────────────

    public override InterceptionResult<DbDataReader> ReaderExecuting(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<DbDataReader> result
    )
    {
        SetTenantLocal(command);
        return base.ReaderExecuting(command, eventData, result);
    }

    public override InterceptionResult<object> ScalarExecuting(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<object> result
    )
    {
        SetTenantLocal(command);
        return base.ScalarExecuting(command, eventData, result);
    }

    public override InterceptionResult<int> NonQueryExecuting(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<int> result
    )
    {
        SetTenantLocal(command);
        return base.NonQueryExecuting(command, eventData, result);
    }

    public override object? ScalarExecuted(
        DbCommand command,
        CommandExecutedEventData eventData,
        object? result
    )
    {
        CompleteOwnedTransaction(command);
        return base.ScalarExecuted(command, eventData, result);
    }

    public override int NonQueryExecuted(
        DbCommand command,
        CommandExecutedEventData eventData,
        int result
    )
    {
        CompleteOwnedTransaction(command);
        return base.NonQueryExecuted(command, eventData, result);
    }

    public override InterceptionResult DataReaderDisposing(
        DbCommand command,
        DataReaderDisposingEventData eventData,
        InterceptionResult result
    )
    {
        CompleteOwnedTransaction(command);
        return base.DataReaderDisposing(command, eventData, result);
    }

    public override void CommandFailed(DbCommand command, CommandErrorEventData eventData)
    {
        RollBackOwnedTransaction(command);
        base.CommandFailed(command, eventData);
    }

    public override void CommandCanceled(DbCommand command, CommandEndEventData eventData)
    {
        RollBackOwnedTransaction(command);
        base.CommandCanceled(command, eventData);
    }

    // ── Asynchronous intercepts ──────────────────────────────────────────────

    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<DbDataReader> result,
        CancellationToken cancellationToken = default
    )
    {
        return SetTenantAndContinueReaderAsync(command, eventData, result, cancellationToken);
    }

    public override ValueTask<InterceptionResult<object>> ScalarExecutingAsync(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<object> result,
        CancellationToken cancellationToken = default
    )
    {
        return SetTenantAndContinueScalarAsync(command, eventData, result, cancellationToken);
    }

    public override ValueTask<InterceptionResult<int>> NonQueryExecutingAsync(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<int> result,
        CancellationToken cancellationToken = default
    )
    {
        return SetTenantAndContinueNonQueryAsync(command, eventData, result, cancellationToken);
    }

    public override ValueTask<object?> ScalarExecutedAsync(
        DbCommand command,
        CommandExecutedEventData eventData,
        object? result,
        CancellationToken cancellationToken = default
    )
    {
        CompleteOwnedTransaction(command);
        return base.ScalarExecutedAsync(command, eventData, result, cancellationToken);
    }

    public override ValueTask<int> NonQueryExecutedAsync(
        DbCommand command,
        CommandExecutedEventData eventData,
        int result,
        CancellationToken cancellationToken = default
    )
    {
        CompleteOwnedTransaction(command);
        return base.NonQueryExecutedAsync(command, eventData, result, cancellationToken);
    }

    public override Task CommandFailedAsync(
        DbCommand command,
        CommandErrorEventData eventData,
        CancellationToken cancellationToken = default
    )
    {
        RollBackOwnedTransaction(command);
        return base.CommandFailedAsync(command, eventData, cancellationToken);
    }

    public override Task CommandCanceledAsync(
        DbCommand command,
        CommandEndEventData eventData,
        CancellationToken cancellationToken = default
    )
    {
        RollBackOwnedTransaction(command);
        return base.CommandCanceledAsync(command, eventData, cancellationToken);
    }

    // ── Private helpers ──────────────────────────────────────────────────────

    /// <summary>
    /// C-026: Sets app.current_tenant_id in the command transaction
    /// so that PostgreSQL RLS policies evaluate the correct tenant before any data access.
    /// If no tenant is present in context (e.g. health check) the command is left unmodified.
    /// </summary>
    private void SetTenantLocal(DbCommand command)
    {
        var tenantId = CurrentTenantId();
        if (tenantId is null)
            return;

        if (command.Transaction is null)
        {
            var connection =
                command.Connection
                ?? throw new InvalidOperationException(
                    "Tenant-scoped database commands require an open connection."
                );
            var transaction = connection.BeginTransaction();
            command.Transaction = transaction;
            if (!_ownedTransactions.TryAdd(command, transaction))
            {
                transaction.Dispose();
                throw new InvalidOperationException(
                    "Tenant-scoped database command already owns a transaction."
                );
            }
        }

        using var tenantCommand = TenantCommand(command, tenantId);
        tenantCommand.ExecuteNonQuery();

        _logger.LogTrace(
            "TenantDbInterceptor: injected SET LOCAL app.current_tenant_id for tenant {TenantId}",
            tenantId
        );
    }

    private async ValueTask SetTenantLocalAsync(
        DbCommand command,
        CancellationToken cancellationToken
    )
    {
        var tenantId = CurrentTenantId();
        if (tenantId is null)
            return;

        if (command.Transaction is null)
        {
            var connection =
                command.Connection
                ?? throw new InvalidOperationException(
                    "Tenant-scoped database commands require an open connection."
                );
            var transaction = await connection.BeginTransactionAsync(cancellationToken);
            command.Transaction = transaction;
            if (!_ownedTransactions.TryAdd(command, transaction))
            {
                await transaction.DisposeAsync();
                throw new InvalidOperationException(
                    "Tenant-scoped database command already owns a transaction."
                );
            }
        }

        await using var tenantCommand = TenantCommand(command, tenantId);
        await tenantCommand.ExecuteNonQueryAsync(cancellationToken);
        _logger.LogTrace(
            "TenantDbInterceptor: set app.current_tenant_id for tenant {TenantId}",
            tenantId
        );
    }

    private string? CurrentTenantId()
    {
        if (_batchWork?.Current is { } batch)
            return batch.TenantId.ToString("D");
        if (_workflowTenant?.Current is { } workflowTenant)
        {
            if (
                _httpContextAccessor.HttpContext?.Items[TenantIsolationMiddleware.TenantIdItemKey]
                    is string requestTenant
                && requestTenant != workflowTenant.ToString("D")
            )
                throw new InvalidOperationException(
                    "Workflow work cannot override HTTP tenant authority."
                );
            return workflowTenant.ToString("D");
        }
        if (_runtimeWork?.Current is { } runtime)
        {
            if (
                _whatsAppTenantExecution?.CurrentTenantId is { } whatsAppTenant
                && whatsAppTenant != runtime.TenantId
            )
                throw new InvalidOperationException(
                    "Runtime work cannot override another tenant authority."
                );
            if (
                _httpContextAccessor.HttpContext?.Items[TenantIsolationMiddleware.TenantIdItemKey]
                    is string httpTenant
                && httpTenant != runtime.TenantId.ToString("D")
            )
                throw new InvalidOperationException(
                    "Runtime work cannot override HTTP tenant authority."
                );
            return runtime.TenantId.ToString("D");
        }
        if (_whatsAppTenantExecution?.DatabaseTenantOverrideId is Guid overrideTenantId)
            return overrideTenantId.ToString("D");
        if (
            _whatsAppTenantExecution?.CurrentTenantId is { } executionTenant
            && _whatsAppTenantExecution.ServiceTenantId != executionTenant
        )
        {
            if (
                _httpContextAccessor.HttpContext?.Items[TenantIsolationMiddleware.TenantIdItemKey]
                    is string requestTenant
                && requestTenant != executionTenant.ToString("D")
            )
                throw new InvalidOperationException(
                    "WhatsApp routing cannot override HTTP tenant authority."
                );
            return executionTenant.ToString("D");
        }
        var httpContext = _httpContextAccessor.HttpContext;
        if (
            httpContext is null
            || !httpContext.Items.TryGetValue(
                TenantIsolationMiddleware.TenantIdItemKey,
                out var tenantObj
            )
            || tenantObj is not string tenantId
            || string.IsNullOrWhiteSpace(tenantId)
        )
            return _whatsAppTenantExecution?.CurrentTenantId?.ToString("D");
        return tenantId;
    }

    private static DbCommand TenantCommand(DbCommand command, string tenantId)
    {
        var tenantCommand = command.Connection!.CreateCommand();
        tenantCommand.Transaction = command.Transaction;
        tenantCommand.CommandText =
            "SELECT pg_catalog.set_config('app.current_tenant_id', @tenant_id, true)";
        var parameter = tenantCommand.CreateParameter();
        parameter.ParameterName = "tenant_id";
        parameter.Value = tenantId;
        tenantCommand.Parameters.Add(parameter);
        return tenantCommand;
    }

    private async ValueTask<InterceptionResult<DbDataReader>> SetTenantAndContinueReaderAsync(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<DbDataReader> result,
        CancellationToken cancellationToken
    )
    {
        await SetTenantLocalAsync(command, cancellationToken);
        return await base.ReaderExecutingAsync(command, eventData, result, cancellationToken);
    }

    private async ValueTask<InterceptionResult<object>> SetTenantAndContinueScalarAsync(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<object> result,
        CancellationToken cancellationToken
    )
    {
        await SetTenantLocalAsync(command, cancellationToken);
        return await base.ScalarExecutingAsync(command, eventData, result, cancellationToken);
    }

    private async ValueTask<InterceptionResult<int>> SetTenantAndContinueNonQueryAsync(
        DbCommand command,
        CommandEventData eventData,
        InterceptionResult<int> result,
        CancellationToken cancellationToken
    )
    {
        await SetTenantLocalAsync(command, cancellationToken);
        return await base.NonQueryExecutingAsync(command, eventData, result, cancellationToken);
    }

    private void CompleteOwnedTransaction(DbCommand command)
    {
        if (!_ownedTransactions.TryRemove(command, out var transaction))
            return;

        try
        {
            transaction.Commit();
        }
        finally
        {
            transaction.Dispose();
        }
    }

    private void RollBackOwnedTransaction(DbCommand command)
    {
        if (!_ownedTransactions.TryRemove(command, out var transaction))
            return;

        try
        {
            transaction.Rollback();
        }
        catch (ObjectDisposedException)
        {
            // The caller abandoned the request and the connection is already gone, so the server has rolled back.
        }
        finally
        {
            transaction.Dispose();
        }
    }
}

/// <summary>
/// Extension methods to register tenant isolation into the DI container and middleware pipeline.
/// C-005, C-026.
/// </summary>
public static class TenantIsolationMiddlewareExtensions
{
    /// <summary>
    /// Registers IHttpContextAccessor and TenantDbConnectionInterceptor as singletons.
    /// Call from Program.cs before builder.Build().
    /// </summary>
    public static IServiceCollection AddTenantIsolation(this IServiceCollection services)
    {
        services.AddHttpContextAccessor();
        services.AddSingleton<TenantDbConnectionInterceptor>();
        return services;
    }

    /// <summary>
    /// Inserts TenantIsolationMiddleware into the pipeline.
    /// Must be called AFTER UseAuthentication() and UseAuthorization().
    /// </summary>
    public static IApplicationBuilder UseTenantIsolation(this IApplicationBuilder app)
    {
        return app.UseMiddleware<TenantIsolationMiddleware>();
    }
}
