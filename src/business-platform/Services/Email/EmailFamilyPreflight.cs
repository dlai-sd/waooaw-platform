// Implements: architecture/reference/components/dma-executors-pack.md §4.6 (checks 2 to 5 for E2), §4.9, §4.11 GX-EML-R005, GX-EML-R007, GX-EML-R008, GX-EML-R011, GX-EML-R013 (WC219-R027, WC219-R029, WC219-R030, WC219-R033, WC219-R035)
// Constitutional basis: C-023, C-041, C-048, C-059, C-063

using System.Collections.Concurrent;
using System.Globalization;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Services.Email;

/// <summary>
/// The family part of checks 4 and 5 for E2. Check 4: the executor is on and the sender identity is <c>READY</c> for the sending domain
/// of the approved <c>from</c> address, and that domain is the owner's, never a WAOOAW one (<c>SENDER_NOT_AUTHENTICATED</c>). Check 5:
/// <c>SandboxGuard.Check(EMAIL, RECIPIENT_DOMAIN or ADDRESS_HASH, recipient)</c> allows the recipient before any provider call, the
/// confirmed sender and days are the ones sent with, and the send window of the approval is open.
/// </summary>
public sealed class EmailFamilyPreflight(
    IEmailSenderVerifier verifier,
    IEmailApprovalReader approvals,
    ISandboxGuard guard,
    EmailOptions options,
    TimeProvider clock
) : IFamilyPreflight
{
    public string Family => SandboxFamilies.Email;

    public static bool IsPlatformDomain(string domain) =>
        domain.Contains("waooaw", StringComparison.OrdinalIgnoreCase);

    public async Task<PreflightResult> CheckConnectionAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return PreflightResult.Refuse(PublicationCodes.NotConfigured);
        if (request.Operation != ExecutorOperations.EmailSend)
            return PreflightResult.Refuse(PublicationCodes.OperationNotAdmitted);
        var (rendering, code) = EmailRendering.Parse(request.Rendering);
        if (rendering is null)
            return PreflightResult.Refuse(code ?? PublicationCodes.InvalidRequest);
        // WAOOAW's own domain is never a customer's sender identity, whatever the provider says.
        if (IsPlatformDomain(rendering.SenderDomain))
            return PreflightResult.Refuse(EmailCodes.SenderNotAuthenticated);

        EmailSenderVerification sender;
        try
        {
            sender = await verifier.VerifyAsync(request.TenantId, rendering.SenderIdentityRef, ct);
        }
        catch (EmailClientException failure)
        {
            return PreflightResult.Refuse(
                failure.Failure == EmailClientFailure.NotConfigured
                    ? PublicationCodes.NotConfigured
                    : PublicationCodes.NeedsConnection
            );
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return PreflightResult.Refuse(PublicationCodes.NeedsConnection);
        }
        return
            sender.State == EmailSenderStates.Ready
            && sender.Domain is { Length: > 0 } domain
            && !IsPlatformDomain(domain)
            && string.Equals(domain, rendering.SenderDomain, StringComparison.OrdinalIgnoreCase)
            ? PreflightResult.Pass
            : PreflightResult.Refuse(EmailCodes.SenderNotAuthenticated);
    }

    public async Task<PreflightResult> CheckTargetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var (rendering, parseCode) = EmailRendering.Parse(request.Rendering);
        if (
            request.TargetKind != SandboxTargetKinds.AddressHash
            || rendering?.Recipient is not { } recipient
            || !string.Equals(request.TargetRef, recipient.AddressHash, StringComparison.Ordinal)
        )
            return PreflightResult.Refuse(parseCode ?? PublicationCodes.InvalidRequest);

        // Absent or unreadable means the guard is on, so a failure of the guard is a refusal, never a pass.
        try
        {
            var byDomain = await guard.CheckAsync(
                SandboxFamilies.Email,
                SandboxTargetKinds.RecipientDomain,
                recipient.Domain,
                ct
            );
            var allowed =
                byDomain.Allowed
                || (
                    await guard.CheckAsync(
                        SandboxFamilies.Email,
                        SandboxTargetKinds.AddressHash,
                        recipient.AddressHash,
                        ct
                    )
                ).Allowed;
            if (!allowed)
                return PreflightResult.Refuse(PublicationCodes.SandboxOnly);
        }
        catch (Exception) when (!ct.IsCancellationRequested)
        {
            return PreflightResult.Refuse(PublicationCodes.SandboxOnly);
        }

        var approval = await approvals.ReadAsync(request, ct);
        if (approval is null)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        var now = clock.GetUtcNow();
        var today = DateOnly.FromDateTime(now.UtcDateTime);
        if (
            !string.Equals(
                approval.SenderIdentityRef,
                rendering.SenderIdentityRef,
                StringComparison.Ordinal
            )
            || today < approval.WindowStart
            || today > approval.WindowEnd
        )
            return PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);
        return now < rendering.Window.Start || now > rendering.Window.End
            ? PreflightResult.Refuse(EmailCodes.WindowClosed)
            : PreflightResult.Pass;
    }
}

/// <summary>
/// Check 3 of the shared pre-flight is family-blind: the email family goes to the reservation made before the fan-out, every other
/// family to the port that was registered before. A send with no unit or no reservation is <c>price_unknown</c>.
/// </summary>
public sealed class EmailCostReservationPort(
    ICostReservationPort inner,
    IEmailSpendReservations reservations
) : ICostReservationPort
{
    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct) =>
        request.Family != SandboxFamilies.Email ? await inner.CheckAsync(request, ct)
        : await reservations.IsReservedAsync(request, ct) ? PreflightResult.Pass
        : PreflightResult.Refuse(EmailCodes.PriceUnknown);
}

/// <summary>When a recipient was moved to the next allowed time: the policy port notes it, the executor reads it. One per scope.</summary>
public sealed class EmailRecheckNotes
{
    private readonly ConcurrentDictionary<string, DateTimeOffset> _notBefore = new();

    public void Note(string addressHash, DateTimeOffset notBefore) =>
        _notBefore[addressHash] = notBefore;

    public DateTimeOffset? Take(string addressHash) =>
        _notBefore.TryRemove(addressHash, out var value) ? value : null;
}

/// <summary>
/// Check 2 for the email family, run for one recipient at dispatch: a live <c>consent.optin</c> for <c>email</c> and the purpose of the
/// send, no STOP, and then the dynamic checks of the policy service again for the digest (quiet hours, frequency caps). A recipient
/// who fails is dropped with a recipient code and the rest continue (GX-EML-R005); a verdict about the whole artifact, or no policy
/// service, refuses the whole send. Every other family keeps the port it had.
/// </summary>
public sealed class EmailPolicyPort(
    IPublicationPolicyPort inner,
    IConsentReader consent,
    IContactThreadReader threads,
    IPublicationApprovalReader approvals,
    EmailRecheckNotes notes,
    TimeProvider clock,
    IPolicyCheckService? policy = null
) : IPublicationPolicyPort
{
    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (request.Family != SandboxFamilies.Email)
            return await inner.CheckAsync(request, ct);
        var (rendering, parseCode) = EmailRendering.Parse(request.Rendering);
        if (rendering?.Recipient is not { } recipient)
            return PreflightResult.Refuse(parseCode ?? PublicationCodes.InvalidRequest);

        var gate = await ConsentGateAsync(request, rendering, recipient, ct);
        if (gate is not null)
            return gate;
        if (policy is not { Enabled: true })
            return PreflightResult.Refuse(PublicationCodes.PolicyBlocked);
        var facts = await approvals.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            ct
        );
        if (facts.ArtifactId is not { } artifactId || facts.ArtifactDigest is null)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);

        var result = await policy.RecheckAsync(
            new PolicyCheckRequest(
                request.TenantId,
                request.RelationshipId,
                artifactId,
                facts.ArtifactDigest,
                request.IdempotencyKey,
                "MESSAGE_OUTBOUND",
                "email",
                recipient.ContactId,
                "und",
                rendering.Body,
                null,
                rendering.Purpose,
                request.Operation,
                clock.GetUtcNow(),
                request.Rendering
            ),
            ct
        );
        return Map(result, recipient);
    }

    private async Task<PreflightResult?> ConsentGateAsync(
        ExecutorRequest request,
        EmailRendering rendering,
        EmailRecipientRef recipient,
        CancellationToken ct
    )
    {
        var entries = await consent.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            recipient.ContactId,
            ct
        );
        var thread = await threads.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            recipient.ContactId,
            ct
        );
        // A source that cannot answer drops the recipient: nothing is sent on a consent nobody could read.
        if (entries is null || thread is null)
            return PreflightResult.Refuse(EmailCodes.ConsentUnavailable);
        if (thread.StopReceived)
            return PreflightResult.Refuse(EmailCodes.Suppressed);
        // Only the contact's own opt-in is consent for an email; an imported list or the owner's word never is (interim rule 4).
        return entries.Any(entry =>
            entry.Live
            && entry.Source == ConsentSources.ContactOptIn
            && string.Equals(entry.Channel, "email", StringComparison.OrdinalIgnoreCase)
            && string.Equals(entry.Purpose, rendering.Purpose, StringComparison.OrdinalIgnoreCase)
        )
            ? null
            : PreflightResult.Refuse(EmailCodes.ConsentMissing);
    }

    private PreflightResult Map(PolicyCheckResult result, EmailRecipientRef recipient)
    {
        if (result.Verdict == PolicyVerdictKind.Allow)
            return PreflightResult.Pass;
        var codes = result
            .Checks.Where(finding => finding.Result != "pass")
            .Select(finding => finding.Code)
            .ToArray();
        if (result.Verdict == PolicyVerdictKind.AllowWithChanges)
        {
            // The rule set moved the send to its next allowed time: the recipient is held, never sent now.
            if (
                result.RequiredChanges.FirstOrDefault()?.To is { } to
                && DateTimeOffset.TryParse(
                    to,
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal,
                    out var notBefore
                )
            )
                notes.Note(recipient.AddressHash, notBefore);
            return PreflightResult.Refuse(EmailCodes.QuietHours);
        }
        if (result.Verdict == PolicyVerdictKind.Block)
        {
            if (codes.Contains("stop_received"))
                return PreflightResult.Refuse(EmailCodes.Suppressed);
            if (codes.Contains("frequency_cap_reached"))
                return PreflightResult.Refuse(EmailCodes.CapReached);
            if (codes.Contains("consent_missing") || codes.Contains("consent_not_from_contact"))
                return PreflightResult.Refuse(EmailCodes.ConsentMissing);
            if (codes.Contains(EmailCodes.InterimNoEmail))
                return PreflightResult.Refuse(EmailCodes.InterimNoEmail);
            if (codes.Contains(EmailCodes.InterimMarketingOff))
                return PreflightResult.Refuse(EmailCodes.InterimMarketingOff);
        }
        return PreflightResult.Refuse(PublicationCodes.PolicyBlocked);
    }
}
