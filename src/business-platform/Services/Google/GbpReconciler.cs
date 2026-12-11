// Implements: architecture/reference/components/dma-executors-pack.md §3.5 (WC217-R034, WC217-R038, WC217-R040)
// Constitutional basis: C-023, C-041, C-059, C-063

using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Google;

/// <summary>
/// Settles the Google intents that timed out. It reads Google first and never writes again: it holds only the read-only
/// <see cref="IGoogleBusinessReader"/>. An outcome it cannot prove inside the window becomes <c>OUTCOME_UNKNOWN</c>, which stays visible
/// and blocks a replacement.
/// </summary>
public sealed class GbpReconciler(
    IPublicationIntentStore intents,
    IGoogleBusinessReader reader,
    IGoogleProfileConnection connection,
    GoogleOptions options,
    TimeProvider clock
)
{
    /// <summary>Reads each reconciling Google intent once and returns how many reached a final state.</summary>
    public async Task<int> RunOnceAsync(CancellationToken ct)
    {
        var settled = 0;
        foreach (
            var intent in await intents.ListReconcilingAsync(SandboxFamilies.GoogleProfile, ct)
        )
        {
            var next = await ReconcileAsync(intent, ct);
            if (next is null)
                continue;
            await intents.SaveAsync(next, ct);
            settled++;
        }
        return settled;
    }

    private async Task<PublicationIntent?> ReconcileAsync(
        PublicationIntent intent,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var hint = GbpStepHint.Parse(intent.StepRef);
        if (hint is null)
            return Unknown(intent, now);
        var facts = await connection.GetFactsAsync(intent.TenantId, ct);
        if (facts is null)
            return null;
        var call = new GoogleCallContext(intent.TenantId, facts.ConnectionId, hint.LocationRef);

        string? reference = intent.PublicationRef;
        bool proven;
        try
        {
            switch (hint.Operation)
            {
                case ExecutorOperations.GbpPostCreate:
                    var post = intent.PublicationRef is { } postRef
                        ? await reader.GetPostAsync(call, postRef, ct)
                        : await reader.FindPostByContentAsync(call, hint.ExpectedDigest, ct);
                    proven = post.Exists && post.ContentDigest == hint.ExpectedDigest;
                    reference ??= proven ? post.Ref : null;
                    break;
                case ExecutorOperations.GbpProfileUpdate:
                    proven =
                        (await reader.GetProfileFieldAsync(call, hint.Subject, ct)).ValueDigest
                        == hint.ExpectedDigest;
                    break;
                default:
                    var review = await reader.GetReviewAsync(call, hint.Subject, ct);
                    proven = review.HasReply && review.ReplyDigest == hint.ExpectedDigest;
                    break;
            }
        }
        catch (GoogleClientException failure)
        {
            // An expired grant needs the owner; any other read failure leaves the intent to be read again.
            if (failure.Failure == GoogleClientFailure.InvalidGrant)
                await connection.MarkNeedsRepairAsync(intent.TenantId, facts.ConnectionId, ct);
            return now - intent.UpdatedAt > options.ReconcileWindow ? Unknown(intent, now) : null;
        }

        if (proven)
            return intent with
            {
                State = PublicationStates.Published,
                PublicationRef = reference,
                ReceiptDigest = GbpDigests.Sha256Hex(
                    $"{hint.Operation}|{reference}|{hint.ExpectedDigest}"
                ),
                Code = null,
                UpdatedAt = now,
            };
        return now - intent.UpdatedAt > options.ReconcileWindow ? Unknown(intent, now) : null;
    }

    private static PublicationIntent Unknown(PublicationIntent intent, DateTimeOffset now) =>
        intent with
        {
            State = PublicationStates.OutcomeUnknown,
            Code = PublicationCodes.OutcomeUnknown,
            UpdatedAt = now,
        };
}
