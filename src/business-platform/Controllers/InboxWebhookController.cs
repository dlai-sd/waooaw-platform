// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5 (signed idempotent webhook receiver; fake channel first) (WC219-R017)
// Constitutional basis: C-023, C-026, C-059, C-063, ADR-068

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Inbox;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// Receives a channel's signed inbound messages. The route is anonymous because a channel holds no platform identity; the signature over the
/// raw body is the only authority and it is checked before the body is parsed. No setting skips it. Only the fake channel is connected; every
/// other channel is <c>channel_not_connected</c> until the Founder connects it.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("internal/v1/channels/{channel}/webhook")]
public sealed class InboxWebhookController(ChannelWebhookReceiver receiver) : ControllerBase
{
    public const string SignatureHeader = "X-Inbox-Signature";

    [HttpPost]
    public async Task<IActionResult> ReceiveAsync(string channel, CancellationToken ct)
    {
        // The size limit is enforced while reading, never from the caller's declared length.
        using var body = new MemoryStream();
        var buffer = new byte[8192];
        while (true)
        {
            var read = await Request.Body.ReadAsync(buffer, ct);
            if (read == 0)
                break;
            if (body.Length + read > ChannelWebhookReceiver.MaxBodyBytes)
                return StatusCode(StatusCodes.Status413PayloadTooLarge);
            await body.WriteAsync(buffer.AsMemory(0, read), ct);
        }
        try
        {
            var (status, _) = await receiver.ReceiveAsync(
                channel,
                body.ToArray(),
                Request.Headers[SignatureHeader].ToString(),
                ct
            );
            return Ok(new { status });
        }
        catch (InboxException error)
        {
            return error.Code == InboxCodes.AuthorityDenied
                ? Unauthorized(new { code = error.Code })
                : StatusCode(InboxStatus.Of(error.Code), new { code = error.Code });
        }
    }
}
