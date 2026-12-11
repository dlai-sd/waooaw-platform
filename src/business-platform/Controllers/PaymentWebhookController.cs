// Implements: architecture/reference/components/dma-executors-pack.md §6.3 (payment webhook receiver), §6.5 (signature), §6.11 GX-BKP-R005 (WC217-R050)
// Constitutional basis: C-023, C-026, C-059, C-063

using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Controllers;

/// <summary>
/// Receives the payment provider's signed events. The route is anonymous because the provider holds no platform identity; the signature
/// over the raw body is the only authority and it is verified before the body is parsed. A bad or absent signature changes nothing and no
/// setting skips the check. The header name is the one the provider documents and is unverified until it confirms it in writing (pack 6.4
/// fact 5).
/// </summary>
[ApiController]
[AllowAnonymous]
[Route("api/v1/channels/payment/webhook")]
public sealed class PaymentWebhookController(PaymentWebhookReceiver receiver) : ControllerBase
{
    public const string SignatureHeader = "X-Razorpay-Signature";
    public const int MaxBodyBytes = 65_536;

    [HttpPost]
    public async Task<IActionResult> ReceiveAsync(CancellationToken cancellationToken)
    {
        if (Request.ContentLength > MaxBodyBytes)
            return StatusCode(StatusCodes.Status413PayloadTooLarge);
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
            WebhookStatuses.Refused => outcome.Code == PublicationCodes.NotConfigured
                ? NotFound()
                : Unauthorized(new { code = outcome.Code }),
            WebhookStatuses.Invalid => BadRequest(new { code = outcome.Code }),
            WebhookStatuses.Conflict => Conflict(new { code = outcome.Code }),
            WebhookStatuses.Held => Accepted(new { code = outcome.Code }),
            _ => Ok(new { status = outcome.Status }),
        };
    }
}
