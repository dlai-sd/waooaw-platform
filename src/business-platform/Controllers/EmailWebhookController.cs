// Implements: architecture/reference/components/dma-executors-pack.md §4.3 (unsubscribe route, provider events), §4.11 GX-EML-R006, GX-EML-R009 (WC219-R028, WC219-R031)
// Constitutional basis: C-023, C-026, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Email;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// The unsubscribe link of an email. It is anonymous because the person holds no platform identity; the signed per-recipient token is the
/// only authority and it names no address. Both a click (GET) and the one-click post of RFC 8058 (POST) record STOP once; a repeat changes
/// nothing, so a mail scanner that opens the link does no harm beyond the unsubscribe it stands for. A bad token answers 404 and changes
/// nothing; a ledger that cannot be written answers 503 so the click is tried again.
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("api/v1/channels/email/unsubscribe")]
public sealed class EmailUnsubscribeController(EmailUnsubscribeReceiver receiver) : ControllerBase
{
    [HttpGet("{token}")]
    [HttpPost("{token}")]
    public async Task<IActionResult> UnsubscribeAsync(
        string token,
        CancellationToken cancellationToken
    )
    {
        var outcome = await receiver.UnsubscribeAsync(token, cancellationToken);
        return outcome.Status switch
        {
            EmailReceiverStatuses.Refused => NotFound(),
            EmailReceiverStatuses.Unavailable => StatusCode(
                StatusCodes.Status503ServiceUnavailable,
                new { code = outcome.Code }
            ),
            _ => Ok(new { status = outcome.Status }),
        };
    }
}

/// <summary>
/// Receives the email provider's signed delivery, bounce and complaint events. The route is anonymous because the provider holds no
/// platform identity; the signature over the raw body is the only authority and it is verified before the body is parsed. The header name
/// is the provider's and is unverified until it confirms it in writing (pack 4.4 fact 4).
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("api/v1/channels/email/webhook")]
public sealed class EmailWebhookController(EmailEventReceiver receiver) : ControllerBase
{
    public const string SignatureHeader = "X-Email-Signature";
    public const int MaxBodyBytes = 65_536;

    [HttpPost]
    public async Task<IActionResult> ReceiveAsync(CancellationToken cancellationToken)
    {
        // The size limit is enforced while reading, never from the caller's declared length.
        using var body = new MemoryStream();
        var buffer = new byte[8192];
        while (true)
        {
            var read = await Request.Body.ReadAsync(buffer, cancellationToken);
            if (read == 0)
                break;
            if (body.Length + read > MaxBodyBytes)
                return StatusCode(StatusCodes.Status413PayloadTooLarge);
            await body.WriteAsync(buffer.AsMemory(0, read), cancellationToken);
        }
        var outcome = await receiver.ReceiveAsync(
            body.ToArray(),
            Request.Headers[SignatureHeader].ToString(),
            cancellationToken
        );
        return outcome.Status switch
        {
            EmailReceiverStatuses.Refused => outcome.Code == "NOT_CONFIGURED"
                ? NotFound()
                : Unauthorized(new { code = outcome.Code }),
            EmailReceiverStatuses.Invalid => BadRequest(new { code = outcome.Code }),
            EmailReceiverStatuses.Conflict => Conflict(new { code = outcome.Code }),
            EmailReceiverStatuses.Unavailable => StatusCode(
                StatusCodes.Status503ServiceUnavailable,
                new { code = outcome.Code }
            ),
            _ => Ok(new { status = outcome.Status }),
        };
    }
}
