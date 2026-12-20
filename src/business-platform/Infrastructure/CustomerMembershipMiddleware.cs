// Implements: architecture/reference/product/wc085-identity-architecture-decision.md First Slice Defaults
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// constitutional_basis: C-001, C-023, C-026, C-059, C-063

using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc.Controllers;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.FounderViewAs;

namespace Waooaw.BusinessPlatform.Infrastructure;

[AttributeUsage(AttributeTargets.Method | AttributeTargets.Class)]
public sealed class CustomerIdentityRouteAttribute(
    bool requiresMembership = false,
    bool registrationRequiredWhenMissing = false,
    bool membershipWhenRegistered = false
) : Attribute
{
    public bool RequiresMembership { get; } = requiresMembership;
    public bool RegistrationRequiredWhenMissing { get; } = registrationRequiredWhenMissing;

    /// <summary>
    /// The route works for a person who has not registered (no membership) and for one who has. When the person is
    /// registered the membership is attached, so a Hire price can be locked against their workspace.
    /// </summary>
    public bool MembershipWhenRegistered { get; } = membershipWhenRegistered;
}

/// <summary>
/// Marks a route staff reach with the same web sign-in a customer uses. The route skips the customer journey; its
/// authority is decided only by stored platform role grants, never by anything the token claims about itself.
/// </summary>
[AttributeUsage(AttributeTargets.Class)]
public sealed class StaffIdentityRouteAttribute : Attribute;

public sealed class CustomerMembershipMiddleware(
    RequestDelegate next,
    ILogger<CustomerMembershipMiddleware>? logger = null
)
{
    public const string JourneyItem = "waooaw:customer-identity-journey";
    public const string StaffItem = "waooaw:staff-identity-route";
    public const string MembershipItem = "waooaw:customer-membership";
    public const string AuthenticationTimeItem = "waooaw:customer-authentication-time";
    public const string MembershipSelectionHeader = "x-waooaw-membership-reference";
    private const string SessionDecision = "Customer session decision kind={Kind}";

    public async Task InvokeAsync(HttpContext context)
    {
        var customer = IsCustomer(context.User);
        var forgedAuthority =
            customer
            && (
                context.User.HasClaim(claim => claim.Type == "tenant_id")
                || context.User.HasClaim(claim => claim.Type == "waooaw_roles")
            );

        var endpoint = context.GetEndpoint();
        if (endpoint is null)
        {
            if (forgedAuthority)
                await ProblemAsync(
                    context,
                    StatusCodes.Status403Forbidden,
                    "IDENTITY_ACTION_DENIED"
                );
            else if (customer)
                await ContinueCustomerJourneyAsync(context);
            else
                await next(context);
            return;
        }
        if (endpoint.DisplayName == "405 HTTP Method Not Supported")
        {
            if (forgedAuthority)
                await ProblemAsync(
                    context,
                    StatusCodes.Status403Forbidden,
                    "IDENTITY_ACTION_DENIED"
                );
            else if (customer)
                await ContinueCustomerJourneyAsync(context);
            else
                await next(context);
            return;
        }
        if (endpoint.Metadata.GetMetadata<IAllowAnonymous>() is not null)
        {
            await next(context);
            return;
        }
        var route = endpoint.Metadata.GetMetadata<CustomerIdentityRouteAttribute>();
        var controllerAction = endpoint.Metadata.GetMetadata<ControllerActionDescriptor>();
        if (
            route is null
            && endpoint.Metadata.GetMetadata<StaffIdentityRouteAttribute>() is not null
        )
        {
            // Web sign-ins may carry an environment-mapped tenant_id (Demo hardcodes it). Staff routes never
            // take their tenant from the token, so only a self-claimed role list counts as forged authority.
            if (customer && context.User.HasClaim(claim => claim.Type == "waooaw_roles"))
            {
                await ProblemAsync(
                    context,
                    StatusCodes.Status403Forbidden,
                    "IDENTITY_ACTION_DENIED"
                );
                return;
            }
            if (customer)
            {
                context.Items.Remove(TenantIsolationMiddleware.TenantIdItemKey);
                context.Items[StaffItem] = true;
            }
            await next(context);
            return;
        }
        if (route is null && controllerAction is null)
        {
            await next(context);
            return;
        }
        var identityController = controllerAction?.ControllerTypeInfo == typeof(IdentityController);
        var internalServiceRoute =
            endpoint
                .Metadata.GetOrderedMetadata<IAuthorizeData>()
                .Any(authorize => authorize.Policy == "InternalService") == true;
        if (internalServiceRoute && !customer)
        {
            await next(context);
            return;
        }
        if (route is null && !identityController && !customer)
        {
            await next(context);
            return;
        }
        context.Response.Headers.CacheControl = "no-store";
        context.Items.Remove(TenantIsolationMiddleware.TenantIdItemKey);
        try
        {
            if (route is null)
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            var journey =
                context.RequestServices.GetRequiredService<CustomerIdentityJourneyService>();
            journey.ValidateActor(context.User);
            var view = await EvaluateViewAsAsync(context);
            if (view.Refusal is { } refusal)
            {
                await ProblemAsync(context, refusal.Status, refusal.Code);
                return;
            }
            // From here the request is the viewed customer's: the Founder's subject, email and roles are not read as customer data.
            if (view.Principal is not null)
                context.User = view.Principal;
            if (route.RequiresMembership)
            {
                Guid? selectedMembershipId = null;
                if (
                    context.Request.Headers.TryGetValue(
                        MembershipSelectionHeader,
                        out var selectedMembership
                    )
                )
                {
                    if (
                        selectedMembership.Count != 1
                        || !Guid.TryParse(selectedMembership[0], out var parsedMembershipId)
                        || parsedMembershipId == Guid.Empty
                    )
                        throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
                    selectedMembershipId = parsedMembershipId;
                }
                var membership =
                    view.Membership
                    ?? await journey.ResolveAsync(
                        context.User,
                        selectedMembershipId,
                        context.RequestAborted
                    );
                CheckHeader(context, "x-tenant-id", membership.TenantId);
                CheckHeader(context, "x-account-id", membership.AccountId);
                var authenticatedAt = TokenTime(context, "auth_time");
                context.Items[MembershipItem] = membership;
                context.Items[AuthenticationTimeItem] = authenticatedAt;
                context.Items[TenantIsolationMiddleware.TenantIdItemKey] =
                    membership.TenantId.ToString();
                if (route.RegistrationRequiredWhenMissing)
                    logger?.LogInformation(SessionDecision, "ready");
            }
            else if (
                context.Request.Headers.ContainsKey("x-tenant-id")
                || context.Request.Headers.ContainsKey("x-account-id")
                || context.Request.Headers.ContainsKey(MembershipSelectionHeader)
            )
                throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
            else if (route.MembershipWhenRegistered)
            {
                try
                {
                    var membership =
                        view.Membership
                        ?? await journey.ResolveAsync(context.User, null, context.RequestAborted);
                    context.Items[MembershipItem] = membership;
                    context.Items[AuthenticationTimeItem] = TokenTime(context, "auth_time");
                }
                catch (CustomerWorkspaceException exception)
                    when (exception.Error
                            is CustomerWorkspaceError.MembershipRequired
                                or CustomerWorkspaceError.MembershipInactive
                    )
                {
                    // Not registered yet: the route proceeds without a workspace, as it did before.
                }
            }
            context.Items[JourneyItem] = true;
            await next(context);
        }
        catch (CustomerWorkspaceException exception)
        {
            var registrationRequired =
                exception.Error == CustomerWorkspaceError.MembershipRequired
                && route?.RegistrationRequiredWhenMissing == true;
            LogSessionDecision(logger, exception.Error, registrationRequired);
            var code = registrationRequired
                ? "REGISTRATION_REQUIRED"
                : exception.Error switch
                {
                    CustomerWorkspaceError.IdempotencyConflict => "IDENTITY_IDEMPOTENCY_CONFLICT",
                    CustomerWorkspaceError.RegistrationNotFound =>
                        "IDENTITY_RESOURCE_NOT_ACCESSIBLE",
                    CustomerWorkspaceError.FreshAuthenticationRequired =>
                        "IDENTITY_STEP_UP_REQUIRED",
                    CustomerWorkspaceError.RecoveryRequired => "DUPLICATE_RESOLUTION_REQUIRED",
                    CustomerWorkspaceError.RegistrationIneligible =>
                        "IDENTITY_VERIFICATION_REQUIRED",
                    CustomerWorkspaceError.MembershipRequired => "IDENTITY_ACTION_DENIED",
                    CustomerWorkspaceError.MembershipInactive => "IDENTITY_ACTION_DENIED",
                    CustomerWorkspaceError.InvalidInput => "IDENTITY_REQUEST_INVALID",
                    _ => "IDENTITY_DEPENDENCY_UNAVAILABLE",
                };
            await ProblemAsync(
                context,
                registrationRequired ? StatusCodes.Status409Conflict : exception.StatusCode,
                code
            );
        }
        catch (IdentityActionDeniedException)
        {
            await ProblemAsync(context, 403, "IDENTITY_ACTION_DENIED");
        }
        catch (Exception exception)
            when (exception is NpgsqlException or DbUpdateException
                || exception is OperationCanceledException
                    && !context.RequestAborted.IsCancellationRequested
            )
        {
            await ProblemAsync(context, 503, "IDENTITY_DEPENDENCY_UNAVAILABLE");
        }
        finally
        {
            context.Items.Remove(JourneyItem);
            context.Items.Remove(MembershipItem);
            context.Items.Remove(AuthenticationTimeItem);
            context.Items.Remove(FounderViewAsGate.ItemKey);
            context.Items.Remove(TenantIsolationMiddleware.TenantIdItemKey);
        }
    }

    // Kind only: a new person (registration-required) and a returning person whose sign-in is already linked
    // (duplicate-resolution) must be told apart without writing any identifier to the log.
    internal static void LogSessionDecision(
        ILogger? logger,
        CustomerWorkspaceError error,
        bool registrationRequired
    )
    {
        if (logger is null)
            return;
        if (registrationRequired)
            logger.LogInformation(SessionDecision, "registration-required");
        else if (error == CustomerWorkspaceError.RecoveryRequired)
            logger.LogInformation(SessionDecision, "duplicate-resolution");
        else if (error == CustomerWorkspaceError.MembershipInactive)
            logger.LogWarning(SessionDecision, "membership-inactive");
        else if (error == CustomerWorkspaceError.MembershipRequired)
            logger.LogInformation(SessionDecision, "no-binding");
    }

    // A request that carries the Founder view header is served as the viewed customer or refused (WC222-R002); never as the caller.
    private static async Task<ViewAsDecision> EvaluateViewAsAsync(HttpContext context)
    {
        if (!context.Request.Headers.ContainsKey(FounderViewAsSwitch.HeaderName))
            return ViewAsDecision.NotRequested;
        if (context.RequestServices?.GetService<FounderViewAsGate>() is not { } gate)
            return new ViewAsDecision(null, new ViewAsRefusal(403, "VIEW_AS_DISABLED"), null);
        return await gate.EvaluateAsync(context, context.RequestAborted);
    }

    private async Task ContinueCustomerJourneyAsync(HttpContext context)
    {
        context.Items[JourneyItem] = true;
        try
        {
            await next(context);
        }
        finally
        {
            context.Items.Remove(JourneyItem);
        }
    }

    private static DateTimeOffset TokenTime(HttpContext context, string claim)
    {
        var value = context.User.FindFirstValue(claim);
        if (
            value is null
            && claim == "auth_time"
            && context.RequestServices.GetRequiredService<IHostEnvironment>().IsDevelopment()
            && context.User.HasClaim("azp", "waooaw-web-preview")
        )
            value = context.User.FindFirstValue("iat");
        return value is not null && long.TryParse(value, out var seconds)
            ? DateTimeOffset.FromUnixTimeSeconds(seconds)
            : throw new IdentityActionDeniedException("IDENTITY_SESSION_REQUIRED");
    }

    private static void CheckHeader(HttpContext context, string name, Guid expected)
    {
        if (
            context.Request.Headers.TryGetValue(name, out var values)
            && (
                values.Count != 1 || !Guid.TryParse(values[0], out var actual) || actual != expected
            )
        )
            throw new IdentityActionDeniedException("IDENTITY_ACTION_DENIED");
    }

    private static bool IsCustomer(ClaimsPrincipal principal)
    {
        if (principal.HasClaim("client_type", "service"))
            return false;
        return principal.HasClaim("azp", "waooaw-web")
            || principal.HasClaim("azp", "waooaw-mobile")
            || principal.HasClaim("azp", "waooaw-web-preview");
    }

    private static Task ProblemAsync(HttpContext context, int status, string code)
    {
        context.Response.StatusCode = status;
        return context.Response.WriteAsJsonAsync(
            new
            {
                type = "https://waooaw.com/errors/identity/"
                    + code.ToLowerInvariant().Replace('_', '-'),
                title = code,
                status,
                code,
                detail = "The identity operation could not be completed.",
                correlationId = Guid.NewGuid(),
            },
            options: null,
            contentType: "application/problem+json",
            cancellationToken: context.RequestAborted
        );
    }
}
