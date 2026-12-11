// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5, §5.2, §9, §10 GJ-R008, GJ-R009 (WC219-R005, WC219-R006, WC219-R007, WC219-R013, WC219-R017, WC219-R018)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-046, ADR-068

using System.Diagnostics;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Inbox;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

/// <summary>The workload credentials of the CI environment, built from the real registry, so the new route grants are exercised.</summary>
public sealed class Wc219AIdentityFixture : IDisposable
{
    public string CredentialsPath { get; } =
        Path.Combine(Path.GetTempPath(), $"waooaw-inbox-{Guid.NewGuid():N}");

    public Wc219AIdentityFixture()
    {
        // The five inbox grants are not in the shared registry until the Professional Runtime has a gateway that calls them
        // (the grouped grant secret has almost no headroom), so the fixture adds them to its own copy.
        var registryLines = File.ReadAllLines(
                RepositoryPaths.Resolve("infrastructure/workload-identity/registry.yaml")
            )
            .ToList();
        var anchor = registryLines.FindIndex(line => line.Contains("operation: readPolicyVerdict"));
        (string Route, string Operation)[] grants =
        [
            ("/internal/v1/contacts/read", "readContact"),
            ("/internal/v1/contacts/merge-proposals", "proposeContactMerge"),
            ("/internal/v1/threads/handover", "handoverThread"),
            ("/internal/v1/contacts/erase", "eraseContact"),
            ("/internal/v1/inbox/proposals", "applyInboxProposal"),
        ];
        registryLines.InsertRange(
            anchor + 1,
            grants.Select(grant =>
                $"  - {{ caller: professional-runtime, target: business-platform, method: POST, route: \"{grant.Route}\", operation: {grant.Operation}, contract_major: 1 }}"
            )
        );
        var registryCopy = CredentialsPath + ".registry.yaml";
        File.WriteAllLines(registryCopy, registryLines);
        var process =
            Process.Start(
                new ProcessStartInfo
                {
                    FileName = "python3",
                    ArgumentList =
                    {
                        RepositoryPaths.Resolve("scripts/bootstrap_workload_identity.py"),
                        "--registry",
                        registryCopy,
                        "--environment",
                        "ci",
                        "--output",
                        CredentialsPath,
                    },
                    RedirectStandardError = true,
                    UseShellExecute = false,
                }
            ) ?? throw new InvalidOperationException("Could not start credential bootstrap");
        process.WaitForExit();
        if (process.ExitCode != 0)
            throw new InvalidOperationException(process.StandardError.ReadToEnd());
    }

    public void Dispose()
    {
        if (File.Exists(CredentialsPath + ".registry.yaml"))
            File.Delete(CredentialsPath + ".registry.yaml");
        if (Directory.Exists(CredentialsPath))
            Directory.Delete(CredentialsPath, recursive: true);
    }
}

public sealed class Wc219AInboxControllerTests(Wc219AIdentityFixture fixture)
    : IClassFixture<Wc219AIdentityFixture>,
        IDisposable
{
    private const string Meera = "+91 98765 43210";

    private readonly X509Certificate2 _peer = X509Certificate2.CreateFromPem(
        File.ReadAllText(
            Path.Combine(
                fixture.CredentialsPath,
                "workloads",
                "professional-runtime",
                "tls-cert.pem"
            )
        )
    );

    public void Dispose() => _peer.Dispose();

    private sealed class FixedAuthority(InboxScope? scope) : IInboxWorkloadAuthority
    {
        public Task<InboxScope> RequireAsync(
            HttpContext http,
            JsonElement body,
            string route,
            CancellationToken ct
        ) =>
            scope is { } value ? Task.FromResult(value) : throw new InboxAuthorityDeniedException();
    }

    private static InboxInternalController Controller(
        InboxRig rig,
        IInboxWorkloadAuthority authority
    ) =>
        new(
            authority,
            rig.Configuration,
            rig.Contacts,
            rig.Merges,
            rig.Threads,
            rig.Proposals,
            NullLogger<InboxInternalController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    private static (int Status, JsonElement Body) Read(IActionResult result)
    {
        var (status, value) = result switch
        {
            ObjectResult o => (o.StatusCode ?? 200, o.Value),
            StatusCodeResult s => (s.StatusCode, null),
            _ => (200, null),
        };
        return (
            status,
            JsonSerializer.SerializeToElement(
                value,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            )
        );
    }

    // ───────────────────────── the internal routes ─────────────────────────

    [Fact]
    public async Task ContactReadReturnsTheCardOfThisRelationshipAndNotFoundForAnythingElse()
    {
        var rig = new InboxRig();
        var mine = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var theirs = await rig.MessageAsync(
            Meera,
            channel: InboxChannels.WhatsApp,
            scope: InboxRig.OtherScope
        );
        var controller = Controller(rig, new FixedAuthority(InboxRig.Scope));

        var ok = Read(
            await controller.ReadContactAsync(
                Json(new { contactId = mine.ContactId.ToString("D") }),
                default
            )
        );
        Assert.Equal(200, ok.Status);
        Assert.Equal(mine.ContactId.ToString("D"), ok.Body.GetProperty("contactId").GetString());
        Assert.Equal("no-store", controller.Response.Headers.CacheControl.ToString());
        Assert.DoesNotContain("9876", ok.Body.GetRawText(), StringComparison.Ordinal);

        foreach (
            var other in new[]
            {
                theirs.ContactId.ToString("D"),
                Guid.NewGuid().ToString("D"),
                "c_meera",
                Guid.Empty.ToString("D"),
            }
        )
        {
            var refused = Read(
                await controller.ReadContactAsync(Json(new { contactId = other }), default)
            );
            Assert.Equal(
                (404, InboxCodes.ContactNotFound),
                (refused.Status, refused.Body.GetProperty("code").GetString())
            );
        }
    }

    [Fact]
    public async Task EveryRouteAnswersAsIfItDidNotExistWhileTheInboxIsOffAndRefusesAnUnsignedCall()
    {
        var off = new InboxRig(enabled: false);
        var offController = Controller(off, new FixedAuthority(InboxRig.Scope));
        var body = Json(new { contactId = Guid.NewGuid().ToString("D") });
        foreach (
            var result in new[]
            {
                await offController.ReadContactAsync(body, default),
                await offController.EraseAsync(body, default),
                await offController.ProposeMergeAsync(body, default),
                await offController.HandoverAsync(body, default),
                await offController.ApplyProposalAsync(body, default),
            }
        )
            Assert.Equal(
                (404, InboxCodes.NotEnabled),
                (Read(result).Status, Read(result).Body.GetProperty("code").GetString())
            );

        var denied = Controller(new InboxRig(), new FixedAuthority(null));
        var refused = Read(await denied.ReadContactAsync(body, default));
        Assert.Equal(
            (403, InboxCodes.AuthorityDenied),
            (refused.Status, refused.Body.GetProperty("code").GetString())
        );
    }

    [Fact]
    public async Task AMalformedBodyIsRequestInvalidAndAnUnknownMemberIsRefused()
    {
        var rig = new InboxRig();
        var controller = Controller(rig, new FixedAuthority(InboxRig.Scope));

        foreach (
            var body in new[]
            {
                Json(new { contactId = "x", extra = 1 }),
                JsonDocument.Parse("null").RootElement.Clone(),
                JsonDocument.Parse("[]").RootElement.Clone(),
            }
        )
        {
            var result = Read(await controller.ReadContactAsync(body, default));
            Assert.Equal(
                (400, InboxCodes.RequestInvalid),
                (result.Status, result.Body.GetProperty("code").GetString())
            );
        }
    }

    [Fact]
    public async Task AMergeProposalMergesOnHerTypedLinkAndAConflictIs409()
    {
        var rig = new InboxRig();
        var whatsApp = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var instagram = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);
        var controller = Controller(rig, new FixedAuthority(InboxRig.Scope));
        object Request(object[] evidence) =>
            new
            {
                contactA = instagram.ContactId.ToString("D"),
                contactB = whatsApp.ContactId.ToString("D"),
                evidence,
            };

        var conflict = Read(
            await controller.ProposeMergeAsync(
                Json(
                    Request([
                        new
                        {
                            kind = "typed_link",
                            channel = "whatsapp",
                            identity = Meera,
                            inContact = instagram.ContactId.ToString("D"),
                        },
                        new { kind = "contradiction" },
                    ])
                ),
                default
            )
        );
        Assert.Equal(
            (409, InboxCodes.MergeConflict),
            (conflict.Status, conflict.Body.GetProperty("code").GetString())
        );

        var merged = Read(
            await controller.ProposeMergeAsync(
                Json(
                    Request([
                        new
                        {
                            kind = "typed_link",
                            channel = "whatsapp",
                            identity = Meera,
                            inContact = instagram.ContactId.ToString("D"),
                        },
                    ])
                ),
                default
            )
        );
        Assert.Equal(200, merged.Status);
        Assert.Equal("MERGED", merged.Body.GetProperty("state").GetString());
        Assert.Equal(whatsApp.ContactId, merged.Body.GetProperty("mergedInto").GetGuid());

        var badLink = Read(
            await controller.ProposeMergeAsync(
                Json(Request([new { kind = "typed_link", inContact = "nope" }])),
                default
            )
        );
        Assert.Equal(
            (400, InboxCodes.RequestInvalid),
            (badLink.Status, badLink.Body.GetProperty("code").GetString())
        );
    }

    [Fact]
    public async Task AHandoverMutesTheThreadAndAnUnknownThreadIsNotFound()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var controller = Controller(rig, new FixedAuthority(InboxRig.Scope));

        var ok = Read(
            await controller.HandoverAsync(
                Json(
                    new
                    {
                        threadId = inbound.ThreadId.ToString("D"),
                        summary = "She asked for a discount",
                        takeoverClass = "HIGH_VALUE",
                    }
                ),
                default
            )
        );
        Assert.Equal(
            (200, ThreadStates.WaitingOwner),
            (ok.Status, ok.Body.GetProperty("state").GetString())
        );

        var missing = Read(
            await controller.HandoverAsync(
                Json(new { threadId = Guid.NewGuid().ToString("D"), summary = "x" }),
                default
            )
        );
        Assert.Equal(
            (404, InboxCodes.ThreadNotFound),
            (missing.Status, missing.Body.GetProperty("code").GetString())
        );
        var malformed = Read(
            await controller.HandoverAsync(Json(new { threadId = "nope", summary = "x" }), default)
        );
        Assert.Equal(404, malformed.Status);
    }

    [Fact]
    public async Task ErasureRemovesTheContactOnceAndAnotherRelationshipsContactIsNotFound()
    {
        var rig = new InboxRig();
        var mine = await rig.MessageAsync(Meera);
        var theirs = await rig.MessageAsync(Meera, scope: InboxRig.OtherScope);
        var controller = Controller(rig, new FixedAuthority(InboxRig.Scope));

        Assert.Equal(
            404,
            Read(
                await controller.EraseAsync(
                    Json(new { contactId = theirs.ContactId.ToString("D") }),
                    default
                )
            ).Status
        );
        var erased = Read(
            await controller.EraseAsync(
                Json(new { contactId = mine.ContactId.ToString("D"), requestedBy = "owner:1" }),
                default
            )
        );
        Assert.Equal(200, erased.Status);
        Assert.True(erased.Body.GetProperty("erased").GetBoolean());
        Assert.Equal(
            404,
            Read(
                await controller.EraseAsync(
                    Json(new { contactId = mine.ContactId.ToString("D") }),
                    default
                )
            ).Status
        );
        Assert.NotNull(
            await rig.Store.GetContactAsync(InboxRig.OtherScope, theirs.ContactId, default)
        );
    }

    [Fact]
    public async Task TheProposalRouteAppliesTheThreeKindsAndMapsEveryRefusal()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var lead = (await rig.Store.GetLeadAsync(InboxRig.Scope, inbound.ContactId, default))!;
        var controller = Controller(rig, new FixedAuthority(InboxRig.Scope));
        var move = new
        {
            type = "LEAD_STATE_MOVE",
            leadId = lead.LeadId.ToString("D"),
            fromState = "CAPTURED",
            toState = "ACKNOWLEDGEMENT_PENDING",
            reason = "first_reply",
        };
        var fact = new
        {
            type = "LEAD_CONTACT_FACT",
            contactRef = inbound.ContactId.ToString("D"),
            key = "service",
            value = "bridal",
            provenance = "SAID",
            evidence = new[]
            {
                new
                {
                    id = "m-1",
                    provenance = "SAID",
                    observedAt = "2026-12-14T09:00:00Z",
                },
            },
        };

        var applied = Read(
            await controller.ApplyProposalAsync(
                Json(new { kind = "LEAD_TRANSITION", payload = move }),
                default
            )
        );
        Assert.Equal(
            (200, "ACKNOWLEDGEMENT_PENDING"),
            (applied.Status, applied.Body.GetProperty("applied").GetString())
        );
        var written = Read(
            await controller.ApplyProposalAsync(
                Json(new { kind = "CONTACT_FACT", payload = fact }),
                default
            )
        );
        Assert.Equal(
            (200, "written"),
            (written.Status, written.Body.GetProperty("applied").GetString())
        );
        var illegal = Read(
            await controller.ApplyProposalAsync(
                Json(
                    new
                    {
                        kind = "LEAD_TRANSITION",
                        payload = new
                        {
                            type = "LEAD_STATE_MOVE",
                            leadId = lead.LeadId.ToString("D"),
                            fromState = "ACKNOWLEDGEMENT_PENDING",
                            toState = "QUALIFIED",
                            reason = "x_y",
                        },
                    }
                ),
                default
            )
        );
        Assert.Equal(
            (409, InboxCodes.IllegalTransition),
            (illegal.Status, illegal.Body.GetProperty("code").GetString())
        );
        var unknown = Read(
            await controller.ApplyProposalAsync(
                Json(new { kind = "SEND_MESSAGE", payload = move }),
                default
            )
        );
        Assert.Equal(
            (400, InboxCodes.ProposalKindUnknown),
            (unknown.Status, unknown.Body.GetProperty("code").GetString())
        );
        var handover = Read(
            await controller.ApplyProposalAsync(
                Json(
                    new
                    {
                        kind = "HANDOVER",
                        payload = new
                        {
                            type = "LEAD_HANDOVER",
                            takeoverClass = "COMPLAINT",
                            commitment = (string?)null,
                            understood = Array.Empty<string>(),
                            undecided = Array.Empty<string>(),
                            quotedWords = (object?)null,
                            contactRef = inbound.ContactId.ToString("D"),
                            threadRef = inbound.ThreadId.ToString("D"),
                        },
                    }
                ),
                default
            )
        );
        Assert.Equal(
            (200, ThreadStates.WaitingOwner),
            (handover.Status, handover.Body.GetProperty("applied").GetString())
        );
    }

    [Theory]
    [InlineData(InboxCodes.ContactNotFound, 404)]
    [InlineData(InboxCodes.ThreadNotFound, 404)]
    [InlineData(InboxCodes.NotEnabled, 404)]
    [InlineData(InboxCodes.ChannelNotConnected, 404)]
    [InlineData(InboxCodes.RelationshipNotAccessible, 404)]
    [InlineData(InboxCodes.RequestInvalid, 400)]
    [InlineData(InboxCodes.ProposalKindUnknown, 400)]
    [InlineData(InboxCodes.AuthorityDenied, 403)]
    [InlineData(InboxCodes.Suppressed, 403)]
    [InlineData(InboxCodes.ConsentMissing, 403)]
    [InlineData(InboxCodes.IdentityKeyMissing, 503)]
    [InlineData(InboxCodes.ThreadMuted, 409)]
    [InlineData(InboxCodes.TakeoverRequired, 409)]
    [InlineData(InboxCodes.IdempotencyConflict, 409)]
    public void EveryRefusalHasItsStatus(string code, int status) =>
        Assert.Equal(status, InboxStatus.Of(code));

    // ───────────────────────── the signed workload call ─────────────────────────

    private InboxWorkloadAuthority Authority()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                }
            )
            .Build();
        return new InboxWorkloadAuthority(
            new InferenceWorkloadValidator(configuration, TimeProvider.System)
        );
    }

    [Theory]
    [InlineData(InboxWorkloadAuthority.ContactReadRoute)]
    [InlineData(InboxWorkloadAuthority.MergeProposalRoute)]
    [InlineData(InboxWorkloadAuthority.HandoverRoute)]
    [InlineData(InboxWorkloadAuthority.EraseRoute)]
    [InlineData(InboxWorkloadAuthority.ProposalRoute)]
    public async Task ASignedCallOfTheProfessionalRuntimeIsScopedToTheRelationshipOfItsEnvelope(
        string route
    )
    {
        var http = new DefaultHttpContext();
        var body = Json(new { contactId = Guid.NewGuid().ToString("D") });
        Sign(http, body, route, InboxRig.Relationship);

        var scope = await Authority().RequireAsync(http, body, route, default);

        Assert.Equal(InboxRig.Scope, scope);
    }

    [Fact]
    public async Task ACallSignedForAnotherRouteOrBodyOrWithoutIdentityIsDenied()
    {
        var authority = Authority();
        var body = Json(new { contactId = Guid.NewGuid().ToString("D") });

        var http = new DefaultHttpContext();
        Sign(http, body, InboxWorkloadAuthority.ContactReadRoute, InboxRig.Relationship);
        // The same signature presented for another route, or with another body.
        http.Request.Path = InboxWorkloadAuthority.EraseRoute;
        await Assert.ThrowsAsync<InboxAuthorityDeniedException>(() =>
            authority.RequireAsync(http, body, InboxWorkloadAuthority.EraseRoute, default)
        );
        var tampered = new DefaultHttpContext();
        Sign(tampered, body, InboxWorkloadAuthority.ContactReadRoute, InboxRig.Relationship);
        await Assert.ThrowsAsync<InboxAuthorityDeniedException>(() =>
            authority.RequireAsync(
                tampered,
                Json(new { contactId = Guid.NewGuid().ToString("D") }),
                InboxWorkloadAuthority.ContactReadRoute,
                default
            )
        );
        await Assert.ThrowsAsync<InboxAuthorityDeniedException>(() =>
            authority.RequireAsync(
                new DefaultHttpContext(),
                body,
                InboxWorkloadAuthority.ContactReadRoute,
                default
            )
        );
        await Assert.ThrowsAsync<InboxAuthorityDeniedException>(() =>
            authority.RequireAsync(
                new DefaultHttpContext(),
                JsonDocument.Parse("""{"a":1,"a":2}""").RootElement.Clone(),
                InboxWorkloadAuthority.ContactReadRoute,
                default
            )
        );
        // A signed envelope with no relationship is refused.
        var unscoped = new DefaultHttpContext();
        Sign(unscoped, body, InboxWorkloadAuthority.ContactReadRoute, Guid.Empty);
        await Assert.ThrowsAsync<InboxAuthorityDeniedException>(() =>
            authority.RequireAsync(unscoped, body, InboxWorkloadAuthority.ContactReadRoute, default)
        );
    }

    [Fact]
    public async Task ASignedContactReadThroughTheRealAuthorityReturnsTheCard()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var controller = Controller(rig, Authority());
        var body = Json(new { contactId = inbound.ContactId.ToString("D") });
        Sign(
            controller.HttpContext,
            body,
            InboxWorkloadAuthority.ContactReadRoute,
            InboxRig.Relationship
        );

        var result = Read(await controller.ReadContactAsync(body, default));

        Assert.Equal(200, result.Status);
        Assert.Equal(
            inbound.ContactId.ToString("D"),
            result.Body.GetProperty("contactId").GetString()
        );
    }

    private void Sign(HttpContext http, JsonElement body, string route, Guid relationship)
    {
        using var manifest = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(fixture.CredentialsPath, "manifest.json"))
        );
        var workloads = manifest.RootElement.GetProperty("workloads");
        var source = workloads.GetProperty("professional-runtime");
        var target = workloads.GetProperty("business-platform");
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var envelope = new Dictionary<string, object>
        {
            ["issuer_uri"] = source.GetProperty("identity_uri").GetString()!,
            ["key_id"] = source.GetProperty("delegation_key_id").GetString()!,
            ["target_audience"] = target.GetProperty("audience").GetString()!,
            ["method"] = "POST",
            ["route"] = route,
            ["operation"] = InboxWorkloadAuthority.OperationOf(route),
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = InboxWorkloadAuthority.PurposeOf(route),
            ["actor_source"] = InboxWorkloadAuthority.ActorSource,
            ["request_digest"] = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            ),
            ["issued_at"] = now,
            ["not_before"] = now,
            ["expires_at"] = now + 60,
            ["tenant_id"] = InboxRig.Tenant.ToString("D"),
            ["relationship_id"] = relationship.ToString("D"),
            ["actor_subject"] = "professional-runtime",
            ["effective_role"] = "PROFESSIONAL_RUNTIME",
            ["subject_reference"] = Guid.NewGuid().ToString("D"),
            ["command_id"] = Guid.NewGuid().ToString("D"),
            ["idempotency_key"] = Guid.NewGuid().ToString("D"),
            ["expected_versions"] = new Dictionary<string, string>(),
            ["envelope_id"] = Guid.NewGuid().ToString("D"),
        };
        using var signing = ECDsa.Create();
        signing.ImportFromPem(
            File.ReadAllText(
                Path.Combine(
                    fixture.CredentialsPath,
                    "workloads",
                    "professional-runtime",
                    "delegation-key.pem"
                )
            )
        );
        var payload = JsonSerializer.SerializeToUtf8Bytes(envelope);
        static string Encode(byte[] value) =>
            Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
        http.Request.Method = "POST";
        http.Request.Path = route;
        http.Connection.ClientCertificate = _peer;
        http.Request.Headers.Authorization =
            "Bearer "
            + Encode(payload)
            + "."
            + Encode(
                signing.SignData(
                    payload,
                    HashAlgorithmName.SHA256,
                    DSASignatureFormat.Rfc3279DerSequence
                )
            );
    }

    // ───────────────────────── the webhook ─────────────────────────

    private static InboxWebhookController Webhook(InboxRig rig, byte[] body, string? signature)
    {
        var controller = new InboxWebhookController(rig.Receiver)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        controller.HttpContext.Request.Body = new MemoryStream(body);
        if (signature is not null)
            controller.HttpContext.Request.Headers[InboxWebhookController.SignatureHeader] =
                signature;
        return controller;
    }

    [Fact]
    public async Task TheWebhookAcceptsASignedMessageIgnoresARepeatAndRefusesBadSignaturesAndConflicts()
    {
        var rig = new InboxRig();
        var (body, signature) = FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            InboxRig.Scope,
            "evt-w1",
            Meera,
            "Hello",
            "ad",
            "cmp"
        );

        var first = Read(
            await Webhook(rig, body, signature).ReceiveAsync(InboxChannels.Fake, default)
        );
        var repeat = Read(
            await Webhook(rig, body, signature).ReceiveAsync(InboxChannels.Fake, default)
        );
        Assert.Equal(
            ("accepted", "ignored"),
            (
                first.Body.GetProperty("status").GetString(),
                repeat.Body.GetProperty("status").GetString()
            )
        );

        var unsigned = Read(
            await Webhook(rig, body, "deadbeef").ReceiveAsync(InboxChannels.Fake, default)
        );
        Assert.Equal(401, unsigned.Status);
        var (changed, changedSignature) = FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            InboxRig.Scope,
            "evt-w1",
            Meera,
            "Other"
        );
        Assert.Equal(
            409,
            Read(
                await Webhook(rig, changed, changedSignature)
                    .ReceiveAsync(InboxChannels.Fake, default)
            ).Status
        );
        Assert.Equal(
            404,
            Read(
                await Webhook(rig, body, signature).ReceiveAsync(InboxChannels.WhatsApp, default)
            ).Status
        );
        Assert.Equal(
            404,
            Read(
                await Webhook(new InboxRig(enabled: false), body, signature)
                    .ReceiveAsync(InboxChannels.Fake, default)
            ).Status
        );
        Assert.Equal(
            400,
            Read(
                await Webhook(
                        rig,
                        Encoding.UTF8.GetBytes("{}"),
                        ChannelWebhookReceiver.Sign(
                            InboxRig.ChannelSecret,
                            Encoding.UTF8.GetBytes("{}")
                        )
                    )
                    .ReceiveAsync(InboxChannels.Fake, default)
            ).Status
        );
        var tooLarge = new byte[ChannelWebhookReceiver.MaxBodyBytes + 10];
        Assert.Equal(
            413,
            Read(await Webhook(rig, tooLarge, "x").ReceiveAsync(InboxChannels.Fake, default)).Status
        );
    }

    // ───────────────────────── the owner's acts ─────────────────────────

    private sealed class FixedAccess(bool allowed) : IInboxOwnerAccess
    {
        public Task<bool> IsActiveParticipantAsync(
            Guid tenantId,
            Guid participantId,
            Guid relationshipId,
            CancellationToken ct
        ) =>
            Task.FromResult(
                allowed && tenantId == InboxRig.Tenant && relationshipId == InboxRig.Relationship
            );
    }

    private static InboxOwnerController Owner(InboxRig rig, bool allowed = true, bool member = true)
    {
        var controller = new InboxOwnerController(
            rig.Configuration,
            new FixedAccess(allowed),
            rig.Threads,
            rig.Merges,
            rig.Contacts
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        if (member)
            controller.HttpContext.Items[
                Waooaw.BusinessPlatform.Infrastructure.CustomerMembershipMiddleware.MembershipItem
            ] = new CustomerWorkspaceMembership(
                Guid.NewGuid(),
                InboxRig.Tenant,
                Guid.NewGuid(),
                ["OWNER"]
            );
        return controller;
    }

    [Fact]
    public async Task TheOwnerTakesAThreadOverHandsItBackAndClosesItInThePortal()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);
        var owner = Owner(rig);

        var taken = Read(
            await owner.TakeOverAsync(InboxRig.Relationship, inbound.ThreadId, default)
        );
        Assert.Equal(
            (200, ThreadStates.MutedByOwner),
            (taken.Status, taken.Body.GetProperty("state").GetString())
        );
        Assert.Equal(
            InboxCodes.ThreadMuted,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Threads.AcceptAgentReplyAsync(
                        InboxRig.Scope,
                        inbound.ThreadId,
                        null,
                        default
                    )
                )
            ).Code
        );
        var back = Read(
            await owner.HandBackAsync(InboxRig.Relationship, inbound.ThreadId, default)
        );
        Assert.Equal(ThreadStates.Open, back.Body.GetProperty("state").GetString());
        var closed = Read(await owner.CloseAsync(InboxRig.Relationship, inbound.ThreadId, default));
        Assert.Equal(ThreadStates.Closed, closed.Body.GetProperty("state").GetString());
        var unknown = Read(
            await owner.TakeOverAsync(InboxRig.Relationship, Guid.NewGuid(), default)
        );
        Assert.Equal(
            (404, InboxCodes.ThreadNotFound),
            (unknown.Status, unknown.Body.GetProperty("code").GetString())
        );
        var closedAgain = Read(
            await owner.TakeOverAsync(InboxRig.Relationship, inbound.ThreadId, default)
        );
        Assert.Equal(409, closedAgain.Status);
    }

    [Fact]
    public async Task OnlyAnActiveParticipantOfTheRelationshipMayActAndOnlyWhileTheInboxIsOn()
    {
        var rig = new InboxRig();
        var inbound = await rig.MessageAsync(Meera);

        foreach (var controller in new[] { Owner(rig, allowed: false), Owner(rig, member: false) })
        {
            var result = Read(
                await controller.TakeOverAsync(InboxRig.Relationship, inbound.ThreadId, default)
            );
            Assert.Equal(
                (404, InboxCodes.RelationshipNotAccessible),
                (result.Status, result.Body.GetProperty("code").GetString())
            );
        }
        // A relationship other than the one she belongs to.
        var elsewhere = Read(
            await Owner(rig).TakeOverAsync(InboxRig.OtherRelationship, inbound.ThreadId, default)
        );
        Assert.Equal(404, elsewhere.Status);
        Assert.Equal(
            ThreadStates.Open,
            (await rig.Store.GetThreadAsync(InboxRig.Scope, inbound.ThreadId, default))!.State
        );
        var off = Read(
            await Owner(new InboxRig(enabled: false))
                .TakeOverAsync(InboxRig.Relationship, inbound.ThreadId, default)
        );
        Assert.Equal(
            (404, InboxCodes.NotEnabled),
            (off.Status, off.Body.GetProperty("code").GetString())
        );
    }

    [Fact]
    public async Task TheOwnerConfirmsOrRejectsMergesAndCorrectsOrHidesFields()
    {
        var rig = new InboxRig();
        var a = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var b = await rig.MessageAsync("meera.k", channel: InboxChannels.Instagram);
        var proposal = await rig.Merges.ProposeAsync(
            InboxRig.Scope,
            a.ContactId,
            b.ContactId,
            [new MergeEvidence(MergeProposalService.SimilarName)],
            default
        );
        await rig.Contacts.WriteFactAsync(
            InboxRig.Scope,
            a.ContactId,
            "service",
            "bridal",
            Provenances.Said,
            "m-1",
            "p",
            default
        );
        var owner = Owner(rig);

        var listed = Read(await owner.ListMergesAsync(InboxRig.Relationship, default));
        Assert.Equal(1, listed.Body.GetArrayLength());
        var decided = Read(
            await owner.DecideMergeAsync(
                InboxRig.Relationship,
                proposal.Proposal.ProposalId,
                new InboxMergeDecisionRequest(true),
                default
            )
        );
        Assert.Equal(
            (200, "MERGED"),
            (decided.Status, decided.Body.GetProperty("state").GetString())
        );
        rig.Clock.Advance(TimeSpan.FromMinutes(1));
        var corrected = Read(
            await owner.CorrectAsync(
                InboxRig.Relationship,
                a.ContactId,
                new InboxCorrectionRequest("service", "party makeup"),
                default
            )
        );
        Assert.Equal(200, corrected.Status);
        rig.Clock.Advance(TimeSpan.FromMinutes(1));
        var hidden = Read(
            await owner.HideAsync(
                InboxRig.Relationship,
                a.ContactId,
                new InboxHideRequest("service"),
                default
            )
        );
        Assert.True(hidden.Body.GetProperty("hidden").GetBoolean());
        Assert.DoesNotContain(
            (await rig.Contacts.GetCardAsync(InboxRig.Scope, a.ContactId, default)).Fields,
            f => f.Key == "service"
        );
        var invalid = Read(
            await owner.CorrectAsync(
                InboxRig.Relationship,
                a.ContactId,
                new InboxCorrectionRequest("password", "x"),
                default
            )
        );
        Assert.Equal(
            (400, InboxCodes.RequestInvalid),
            (invalid.Status, invalid.Body.GetProperty("code").GetString())
        );
        var unknown = Read(
            await owner.DecideMergeAsync(
                InboxRig.Relationship,
                Guid.NewGuid(),
                new InboxMergeDecisionRequest(false),
                default
            )
        );
        Assert.Equal(400, unknown.Status);
    }

    private sealed class InMemoryFactory(string name)
        : Microsoft.EntityFrameworkCore.IDbContextFactory<Waooaw.BusinessPlatform.Infrastructure.EmploymentRelationshipDbContext>
    {
        private readonly Microsoft.EntityFrameworkCore.DbContextOptions<Waooaw.BusinessPlatform.Infrastructure.EmploymentRelationshipDbContext> _options =
            new Microsoft.EntityFrameworkCore.DbContextOptionsBuilder<Waooaw.BusinessPlatform.Infrastructure.EmploymentRelationshipDbContext>()
                .UseInMemoryDatabase(name)
                .Options;

        public Waooaw.BusinessPlatform.Infrastructure.EmploymentRelationshipDbContext CreateDbContext() =>
            new(_options);
    }

    [Fact]
    public async Task WithoutADatabaseFactoryTheOwnerAccessRefusesAndTheEmploymentAccessReadsTheActiveParticipants()
    {
        Assert.False(
            await new UnavailableInboxOwnerAccess().IsActiveParticipantAsync(
                InboxRig.Tenant,
                Guid.NewGuid(),
                InboxRig.Relationship,
                default
            )
        );

        var factory = new InMemoryFactory($"inbox-{Guid.NewGuid():N}");
        var active = Guid.NewGuid();
        var revoked = Guid.NewGuid();
        await using (var db = factory.CreateDbContext())
        {
            db.RelationshipParticipants.Add(
                new Waooaw.BusinessPlatform.Infrastructure.RelationshipParticipant
                {
                    TenantId = InboxRig.Tenant,
                    RelationshipId = InboxRig.Relationship,
                    ParticipantId = active,
                }
            );
            db.RelationshipParticipants.Add(
                new Waooaw.BusinessPlatform.Infrastructure.RelationshipParticipant
                {
                    TenantId = InboxRig.Tenant,
                    RelationshipId = InboxRig.Relationship,
                    ParticipantId = revoked,
                    Status = "REVOKED",
                }
            );
            await db.SaveChangesAsync();
        }
        var access = new EmploymentInboxOwnerAccess(factory);

        Assert.True(
            await access.IsActiveParticipantAsync(
                InboxRig.Tenant,
                active,
                InboxRig.Relationship,
                default
            )
        );
        Assert.False(
            await access.IsActiveParticipantAsync(
                InboxRig.Tenant,
                revoked,
                InboxRig.Relationship,
                default
            )
        );
        Assert.False(
            await access.IsActiveParticipantAsync(
                InboxRig.Tenant,
                active,
                InboxRig.OtherRelationship,
                default
            )
        );
        Assert.False(
            await access.IsActiveParticipantAsync(
                Guid.NewGuid(),
                active,
                InboxRig.Relationship,
                default
            )
        );
    }
}
