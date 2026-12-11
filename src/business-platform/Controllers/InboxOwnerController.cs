// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §4 (take-over, hand-back, merge confirmation, owner corrections), §5 (WC219-R007, WC219-R012, WC219-R013)
// Constitutional basis: C-001, C-023, C-059, C-062, C-063, FD-22, ADR-068

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Inbox;

namespace Waooaw.BusinessPlatform.Controllers;

public sealed record InboxMergeDecisionRequest(bool Accept);

public sealed record InboxCorrectionRequest(string Key, string Value);

public sealed record InboxHideRequest(string Key, bool Hidden = true);

/// <summary>
/// The owner's acts on her Contact Book: take a thread over (the agent is muted at once), hand it back, confirm or reject a merge, correct or
/// hide a field. The owner is a signed-in participant of the relationship in the route; anyone else gets <c>not found</c>. The owner's
/// take-over and hand-back are the portal form of "the owner types in the thread".
/// </summary>
[ApiController]
[Authorize]
[CustomerIdentityRoute(requiresMembership: true)]
[Route("api/v1/employment/relationships/{relationshipId:guid}/inbox")]
public sealed class InboxOwnerController(
    IConfiguration configuration,
    IInboxOwnerAccess access,
    ThreadService threads,
    MergeProposalService merges,
    ContactAggregate contacts
) : ControllerBase
{
    [HttpPost("threads/{threadId:guid}/take-over")]
    public Task<IActionResult> TakeOverAsync(
        Guid relationshipId,
        Guid threadId,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async scope =>
            {
                var thread = await threads.TakeOverAsync(scope, threadId, ct);
                return new { threadId = thread.ThreadId, state = thread.State };
            },
            ct
        );

    [HttpPost("threads/{threadId:guid}/hand-back")]
    public Task<IActionResult> HandBackAsync(
        Guid relationshipId,
        Guid threadId,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async scope =>
            {
                var thread = await threads.HandBackAsync(scope, threadId, ct);
                return new { threadId = thread.ThreadId, state = thread.State };
            },
            ct
        );

    [HttpPost("threads/{threadId:guid}/close")]
    public Task<IActionResult> CloseAsync(
        Guid relationshipId,
        Guid threadId,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async scope =>
            {
                var thread = await threads.CloseAsync(scope, threadId, ct);
                return new { threadId = thread.ThreadId, state = thread.State };
            },
            ct
        );

    [HttpGet("merge-proposals")]
    public Task<IActionResult> ListMergesAsync(Guid relationshipId, CancellationToken ct) =>
        RunAsync(
            relationshipId,
            async scope =>
                (await merges.ListOpenAsync(scope, ct)).Select(p => new
                {
                    proposalId = p.ProposalId,
                    contactA = p.ContactA,
                    contactB = p.ContactB,
                    evidence = p.Evidence,
                }),
            ct
        );

    [HttpPost("merge-proposals/{proposalId:guid}/decision")]
    public Task<IActionResult> DecideMergeAsync(
        Guid relationshipId,
        Guid proposalId,
        [FromBody] InboxMergeDecisionRequest request,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async scope =>
            {
                var outcome = await merges.DecideAsync(
                    scope,
                    proposalId,
                    request.Accept,
                    Owner(),
                    ct
                );
                return new
                {
                    proposalId,
                    state = outcome.Proposal.State,
                    mergedInto = outcome.MergedInto,
                };
            },
            ct
        );

    [HttpPost("contacts/{contactId:guid}/corrections")]
    public Task<IActionResult> CorrectAsync(
        Guid relationshipId,
        Guid contactId,
        [FromBody] InboxCorrectionRequest request,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async scope =>
            {
                await contacts.CorrectAsync(
                    scope,
                    contactId,
                    request.Key,
                    request.Value,
                    Owner(),
                    ct
                );
                return new { corrected = request.Key };
            },
            ct
        );

    [HttpPost("contacts/{contactId:guid}/hidden-fields")]
    public Task<IActionResult> HideAsync(
        Guid relationshipId,
        Guid contactId,
        [FromBody] InboxHideRequest request,
        CancellationToken ct
    ) =>
        RunAsync(
            relationshipId,
            async scope =>
            {
                await contacts.SetHiddenAsync(
                    scope,
                    contactId,
                    request.Key,
                    request.Hidden,
                    Owner(),
                    ct
                );
                return new { key = request.Key, hidden = request.Hidden };
            },
            ct
        );

    private string Owner() =>
        HttpContext.Items[CustomerMembershipMiddleware.MembershipItem]
            is CustomerWorkspaceMembership membership
            ? $"owner:{membership.AccountId:N}"
            : "owner";

    private async Task<IActionResult> RunAsync(
        Guid relationshipId,
        Func<InboxScope, Task<object>> work,
        CancellationToken ct
    )
    {
        if (!InboxSettings.On(configuration))
            return NotFound(new { code = InboxCodes.NotEnabled });
        if (
            HttpContext.Items[CustomerMembershipMiddleware.MembershipItem]
                is not CustomerWorkspaceMembership membership
            || !await access.IsActiveParticipantAsync(
                membership.TenantId,
                membership.AccountId,
                relationshipId,
                ct
            )
        )
            return NotFound(new { code = InboxCodes.RelationshipNotAccessible });
        try
        {
            return Ok(await work(new InboxScope(membership.TenantId, relationshipId)));
        }
        catch (InboxException error)
        {
            return StatusCode(InboxStatus.Of(error.Code), new { code = error.Code });
        }
    }
}
