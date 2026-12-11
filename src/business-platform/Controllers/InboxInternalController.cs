// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5, §5.1, §5.2, §9 (contact read, merge proposals, hand-over, erasure, proposal routes) (WC219-R005, WC219-R006, WC219-R007, WC219-R015, WC219-R018)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-046, ADR-068

using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Inbox;

namespace Waooaw.BusinessPlatform.Controllers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record InboxContactRequest(string ContactId);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record InboxEvidenceDto(
    string Kind,
    string? Channel = null,
    string? Identity = null,
    string? InContact = null
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record InboxMergeRequest(
    string ContactA,
    string ContactB,
    IReadOnlyList<InboxEvidenceDto> Evidence
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record InboxHandoverRequest(
    string ThreadId,
    string Summary,
    string? TakeoverClass = null
);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record InboxEraseRequest(string ContactId, string? RequestedBy = null);

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record InboxProposalRequest(string Kind, JsonElement Payload);

/// <summary>Maps an inbox refusal to the status the routes answer with; the code is the body.</summary>
public static class InboxStatus
{
    public static int Of(string code) =>
        code switch
        {
            InboxCodes.ContactNotFound
            or InboxCodes.ThreadNotFound
            or InboxCodes.NotEnabled
            or InboxCodes.ChannelNotConnected
            or InboxCodes.RelationshipNotAccessible => 404,
            InboxCodes.RequestInvalid or InboxCodes.ProposalKindUnknown => 400,
            InboxCodes.AuthorityDenied or InboxCodes.Suppressed or InboxCodes.ConsentMissing => 403,
            InboxCodes.IdentityKeyMissing => 503,
            _ => 409,
        };
}

/// <summary>
/// The Professional Runtime's routes into the Contact Book. Every call is an ADR-046 signed workload call whose envelope names the one
/// relationship it is for; a contact, thread or lead of any other relationship is <c>contact_not_found</c> and nothing is searched elsewhere.
/// The routes are fixed POST paths (the workload validator accepts nothing else), so the contact id travels in the body. All of them answer
/// as if they did not exist while <c>dma_inbox_enabled</c> is off.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1")]
public sealed class InboxInternalController(
    IInboxWorkloadAuthority authority,
    IConfiguration configuration,
    ContactAggregate contacts,
    MergeProposalService merges,
    ThreadService threads,
    InboxProposalService proposals,
    ILogger<InboxInternalController> logger
) : ControllerBase
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    [HttpPost("contacts/read")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> ReadContactAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<InboxContactRequest>(
            body,
            InboxWorkloadAuthority.ContactReadRoute,
            async (scope, request) =>
            {
                Response.Headers.CacheControl = "no-store";
                return await contacts.GetCardAsync(
                    scope,
                    GuidOf(request.ContactId, InboxCodes.ContactNotFound),
                    ct
                );
            },
            ct
        );

    [HttpPost("contacts/merge-proposals")]
    [RequestSizeLimit(8192)]
    public Task<IActionResult> ProposeMergeAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<InboxMergeRequest>(
            body,
            InboxWorkloadAuthority.MergeProposalRoute,
            async (scope, request) =>
            {
                var outcome = await merges.ProposeAsync(
                    scope,
                    GuidOf(request.ContactA, InboxCodes.ContactNotFound),
                    GuidOf(request.ContactB, InboxCodes.ContactNotFound),
                    [
                        .. request.Evidence.Select(e => new MergeEvidence(
                            e.Kind,
                            e.Channel,
                            e.Identity,
                            e.InContact is null
                                ? null
                                : GuidOf(e.InContact, InboxCodes.RequestInvalid)
                        )),
                    ],
                    ct
                );
                return new
                {
                    proposalId = outcome.Proposal.ProposalId,
                    state = outcome.Proposal.State,
                    mergedInto = outcome.MergedInto,
                };
            },
            ct
        );

    [HttpPost("threads/handover")]
    [RequestSizeLimit(8192)]
    public Task<IActionResult> HandoverAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync<InboxHandoverRequest>(
            body,
            InboxWorkloadAuthority.HandoverRoute,
            async (scope, request) =>
            {
                var thread = await threads.HandoverAsync(
                    scope,
                    GuidOf(request.ThreadId, InboxCodes.ThreadNotFound),
                    request.Summary,
                    request.TakeoverClass,
                    ct
                );
                return new { threadId = thread.ThreadId, state = thread.State };
            },
            ct
        );

    [HttpPost("contacts/erase")]
    [RequestSizeLimit(4096)]
    public Task<IActionResult> EraseAsync([FromBody] JsonElement body, CancellationToken ct) =>
        RunAsync<InboxEraseRequest>(
            body,
            InboxWorkloadAuthority.EraseRoute,
            async (scope, request) =>
            {
                var erased = await contacts.EraseAsync(
                    scope,
                    GuidOf(request.ContactId, InboxCodes.ContactNotFound),
                    request.RequestedBy ?? "workload:professional-runtime",
                    ct
                );
                return erased
                    ? new { erased }
                    : throw new InboxException(InboxCodes.ContactNotFound);
            },
            ct
        );

    [HttpPost("inbox/proposals")]
    [RequestSizeLimit(16384)]
    public Task<IActionResult> ApplyProposalAsync(
        [FromBody] JsonElement body,
        CancellationToken ct
    ) =>
        RunAsync<InboxProposalRequest>(
            body,
            InboxWorkloadAuthority.ProposalRoute,
            async (scope, request) =>
            {
                var result = await proposals.ApplyAsync(
                    scope,
                    request.Kind,
                    request.Payload,
                    "platform:inbox",
                    ct
                );
                return new
                {
                    kind = result.Kind,
                    applied = result.Applied,
                    threadId = result.ThreadId,
                    contactId = result.ContactId,
                };
            },
            ct
        );

    private static Guid GuidOf(string value, string code) =>
        Guid.TryParse(value, out var id) && id != Guid.Empty ? id : throw new InboxException(code);

    private async Task<IActionResult> RunAsync<TRequest>(
        JsonElement body,
        string route,
        Func<InboxScope, TRequest, Task<object>> work,
        CancellationToken ct
    )
        where TRequest : class
    {
        if (!InboxSettings.On(configuration))
            return NotFound(new { code = InboxCodes.NotEnabled });
        InboxScope scope;
        try
        {
            scope = await authority.RequireAsync(HttpContext, body, route, ct);
        }
        catch (InboxAuthorityDeniedException)
        {
            return StatusCode(403, new { code = InboxCodes.AuthorityDenied });
        }
        try
        {
            var request =
                body.Deserialize<TRequest>(Json)
                ?? throw new InboxException(InboxCodes.RequestInvalid);
            return Ok(await work(scope, request));
        }
        catch (InboxException error)
        {
            logger.LogWarning("Inbox route refused: {Code}", error.Code);
            return StatusCode(InboxStatus.Of(error.Code), new { code = error.Code });
        }
        catch (JsonException)
        {
            return StatusCode(400, new { code = InboxCodes.RequestInvalid });
        }
    }
}
