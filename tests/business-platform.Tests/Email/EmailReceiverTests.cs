// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028, WC219-R031, WC219-R034
// Constitutional basis: C-023, C-026, C-041, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using FluentAssertions;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

public sealed class EmailReceiverTests
{
    private static readonly Guid Tenant = PublicationKit.Tenant;
    private static readonly Guid Relationship = PublicationKit.Relationship;

    private sealed class Rig
    {
        public EmailClock Clock { get; } = new(EmailKit.Now);
        public InMemoryPublicationIntentStore Store { get; }
        public TestSigner Signer { get; } = new();
        public EmailUnsubscribeTokens Tokens { get; }
        public FakeLedger Ledger { get; } = new();
        public EmailUnsubscribeReceiver Unsubscribe { get; }
        public EmailEventReceiver Events { get; }
        public byte[] EventKey { get; } = RandomNumberGenerator.GetBytes(32);
        public bool Enabled { get; set; } = true;

        public Rig(bool enabled = true)
        {
            Store = new InMemoryPublicationIntentStore(Clock);
            Tokens = new EmailUnsubscribeTokens(Signer);
            Unsubscribe = new EmailUnsubscribeReceiver(Tokens, Ledger, Store, Clock);
            Events = new EmailEventReceiver(
                new KeyedVerifier(EventKey),
                Store,
                Ledger,
                new EmailOptions(
                    enabled,
                    TimeSpan.FromHours(24),
                    TimeSpan.FromHours(24),
                    TimeSpan.FromMinutes(1),
                    null
                ),
                Clock
            );
        }

        public string Token(string contact = "c1") => Tokens.Issue(Tenant, Relationship, contact)!;

        /// <summary>A message of ours, as the executor leaves it, so an event can find it again.</summary>
        public async Task<string> MessageAsync(string contact = "c1")
        {
            var key = EmailDigests.IdempotencyKey(new string('a', 64), $"hash-{contact}");
            var (intent, _) = await Store.BeginAsync(
                Tenant,
                Relationship,
                SandboxFamilies.Email,
                ExecutorOperations.EmailSend,
                key,
                new string('3', 64),
                CancellationToken.None
            );
            await Store.SaveAsync(
                intent with
                {
                    State = PublicationStates.Published,
                },
                CancellationToken.None
            );
            return EmailEventParser.TagFor(Tenant, Relationship, contact, key);
        }

        public static (byte[] Body, string Signature) Sign(byte[] key, byte[] body) =>
            (body, Convert.ToHexStringLower(HMACSHA256.HashData(key, body)));

        public (byte[] Body, string Signature) Event(
            string id,
            string type,
            string tag,
            string? bounceKind = null,
            string messageRef = "msg-1"
        )
        {
            var body = Encoding.UTF8.GetBytes(
                System.Text.Json.JsonSerializer.Serialize(
                    new
                    {
                        id,
                        type,
                        messageRef,
                        tag,
                        bounceKind,
                        occurredAt = EmailKit.Now,
                    }
                )
            );
            return (body, Convert.ToHexStringLower(HMACSHA256.HashData(EventKey, body)));
        }
    }

    private sealed class KeyedVerifier(byte[] key) : IEmailEventVerifier
    {
        public bool Verify(byte[] rawBody, string? signature) =>
            signature == Convert.ToHexStringLower(HMACSHA256.HashData(key, rawBody));
    }

    [Fact]
    public void EveryTokenIsSignedPerRecipientAndCarriesReferencesOnly()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig();

        var first = rig.Token("c1");
        var second = rig.Token("c2");

        first.Should().NotBe(second);
        rig.Tokens.Read(first).Should().Be(new EmailUnsubscribeClaim(Tenant, Relationship, "c1"));
        rig.Tokens.Read(second)!.ContactId.Should().Be("c2");
        first.Should().NotContain("@");
        rig.Tokens.Issue(Tenant, Relationship, "bad id").Should().BeNull();
    }

    [Theory]
    [InlineData("tamper-signature")]
    [InlineData("tamper-payload")]
    [InlineData("no-dot")]
    [InlineData("not base64.sig")]
    [InlineData("")]
    [InlineData(null)]
    public void ATokenThatFailsItsSignatureOrIsMalformedReadsAsNothing(string? kind)
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig();
        var good = rig.Token();
        var dot = good.IndexOf('.');
        var token = kind switch
        {
            "tamper-signature" => good[..(dot + 1)] + new string('0', good.Length - dot - 1),
            "tamper-payload" => Convert
                .ToBase64String(Encoding.UTF8.GetBytes("u1|x|y|c9"))
                .TrimEnd('=') + good[dot..],
            "no-dot" => good[..dot],
            _ => kind,
        };

        rig.Tokens.Read(token).Should().BeNull();
        rig.Tokens.Read(new string('a', 600) + ".x").Should().BeNull();
        rig.Signer.Absent = true;
        rig.Tokens.Issue(Tenant, Relationship, "c1").Should().BeNull();
    }

    [Fact]
    public async Task AValidPayloadOfTheWrongShapeIsRefusedEvenWhenSigned()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig();
        string Signed(string payload) =>
            Convert.ToBase64String(Encoding.UTF8.GetBytes(payload)).TrimEnd('=')
            + "."
            + rig.Signer.Sign(payload);

        foreach (
            var payload in new[]
            {
                $"u2|{Tenant:N}|{Relationship:N}|c1",
                $"u1|not-a-guid|{Relationship:N}|c1",
                $"u1|{Tenant:N}|not-a-guid|c1",
                $"u1|{Tenant:N}|{Relationship:N}|bad id",
                $"u1|{Tenant:N}|{Relationship:N}",
            }
        )
            rig.Tokens.Read(Signed(payload)).Should().BeNull();
        (await rig.Unsubscribe.UnsubscribeAsync(Signed("u2|x|y|z"), default))
            .Status.Should()
            .Be(EmailReceiverStatuses.Refused);
    }

    [Fact]
    public async Task AClickRecordsStopOnceAndARepeatChangesNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig();

        var first = await rig.Unsubscribe.UnsubscribeAsync(rig.Token(), default);
        var second = await rig.Unsubscribe.UnsubscribeAsync(rig.Token(), default);
        var other = await rig.Unsubscribe.UnsubscribeAsync(rig.Token("c2"), default);

        first.Status.Should().Be(EmailReceiverStatuses.Applied);
        second.Status.Should().Be(EmailReceiverStatuses.Duplicate);
        other.Status.Should().Be(EmailReceiverStatuses.Applied);
        rig.Ledger.Stops.Should().Equal(("c1", "UNSUBSCRIBE_LINK"), ("c2", "UNSUBSCRIBE_LINK"));
    }

    [Fact]
    public async Task ABadTokenChangesNothingAndALedgerThatIsDownIsRetriedByTheNextClick()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig();

        var bad = await rig.Unsubscribe.UnsubscribeAsync("garbage", default);
        rig.Ledger.Throws = true;
        var down = await rig.Unsubscribe.UnsubscribeAsync(rig.Token(), default);
        rig.Ledger.Throws = false;
        var retried = await rig.Unsubscribe.UnsubscribeAsync(rig.Token(), default);

        bad.Status.Should().Be(EmailReceiverStatuses.Refused);
        down.Status.Should().Be(EmailReceiverStatuses.Unavailable);
        retried.Status.Should().Be(EmailReceiverStatuses.Applied);
        rig.Ledger.Stops.Should().ContainSingle();
    }

    [Fact]
    public async Task AClickStillWorksWhileTheExecutorIsOffBecauseAStopIsNeverRefused()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig(enabled: false);

        (await rig.Unsubscribe.UnsubscribeAsync(rig.Token(), default))
            .Status.Should()
            .Be(EmailReceiverStatuses.Applied);
    }

    [Fact]
    public async Task TheUnsubscribeRouteMapsEachOutcomeToItsAnswer()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new Rig();
        var controller = new EmailUnsubscribeController(rig.Unsubscribe);

        var applied = await controller.UnsubscribeAsync(rig.Token(), default);
        var duplicate = await controller.UnsubscribeAsync(rig.Token(), default);
        var refused = await controller.UnsubscribeAsync("garbage", default);
        rig.Ledger.Throws = true;
        var down = await controller.UnsubscribeAsync(rig.Token("c9"), default);

        applied.Should().BeOfType<OkObjectResult>();
        duplicate.Should().BeOfType<OkObjectResult>();
        refused.Should().BeOfType<NotFoundResult>();
        ((ObjectResult)down).StatusCode.Should().Be(503);
    }

    [Fact]
    public async Task ABounceIsRecordedOnceAsAnObservationAndAddsTheContactToSuppression()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();
        var (body, signature) = rig.Event("evt-1", EmailEventParser.Bounced, tag, "hard");

        var first = await rig.Events.ReceiveAsync(body, signature, default);
        var second = await rig.Events.ReceiveAsync(body, signature, default);

        first.Status.Should().Be(EmailReceiverStatuses.Applied);
        second.Status.Should().Be(EmailReceiverStatuses.Duplicate);
        rig.Ledger.Suppressed.Should().Equal(("c1", "BOUNCE"));
        var observation = await rig.Store.FindAsync(
            Tenant,
            $"email-event:{EmailDigests.Sha256Hex("evt-1")}",
            default
        );
        observation!.State.Should().Be(PublicationStates.Published);
        observation.StepRef.Should().Be(EmailEventParser.Bounced);
        observation.ProviderCorrelation.Should().Be("msg-1");
    }

    [Fact]
    public async Task AComplaintRecordsStopAndASoftBounceOrADeliveryOnlyObserves()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();

        var complaint = rig.Event("evt-c", EmailEventParser.Complained, tag);
        var soft = rig.Event("evt-s", EmailEventParser.Bounced, tag, "soft");
        var delivered = rig.Event(
            "evt-d",
            EmailEventParser.Delivered,
            tag,
            messageRef: new string('x', 200)
        );
        await rig.Events.ReceiveAsync(complaint.Body, complaint.Signature, default);
        await rig.Events.ReceiveAsync(soft.Body, soft.Signature, default);
        var outcome = await rig.Events.ReceiveAsync(delivered.Body, delivered.Signature, default);

        outcome.Status.Should().Be(EmailReceiverStatuses.Applied);
        rig.Ledger.Stops.Should().Equal(("c1", "COMPLAINT"));
        rig.Ledger.Suppressed.Should().BeEmpty();
        (
            await rig.Store.FindAsync(
                Tenant,
                $"email-event:{EmailDigests.Sha256Hex("evt-d")}",
                default
            )
        )!
            .ProviderCorrelation.Should()
            .BeNull();
    }

    [Fact]
    public async Task EventsNeverRewriteTheStateOfTheSendIntent()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();
        var key = EmailEventParser.ReadTag(tag)!.Value.Key;
        var before = (await rig.Store.FindAsync(Tenant, key, default))!;

        foreach (
            var type in new[]
            {
                EmailEventParser.Delivered,
                EmailEventParser.Bounced,
                EmailEventParser.Complained,
            }
        )
        {
            var (body, signature) = rig.Event($"evt-{type}", type, tag, "hard");
            await rig.Events.ReceiveAsync(body, signature, default);
        }

        (await rig.Store.FindAsync(Tenant, key, default)).Should().Be(before);
    }

    [Fact]
    public async Task AnUnsignedOrBadlySignedEventChangesNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();
        var (body, signature) = rig.Event("evt-1", EmailEventParser.Bounced, tag, "hard");

        var none = await rig.Events.ReceiveAsync(body, null, default);
        var wrong = await rig.Events.ReceiveAsync(body, new string('0', 64), default);
        var tampered = await rig.Events.ReceiveAsync(
            Encoding.UTF8.GetBytes("{}"),
            signature,
            default
        );

        none.Status.Should().Be(EmailReceiverStatuses.Refused);
        wrong.Status.Should().Be(EmailReceiverStatuses.Refused);
        tampered.Status.Should().Be(EmailReceiverStatuses.Refused);
        rig.Ledger.Suppressed.Should().BeEmpty();
        (
            await rig.Store.FindAsync(
                Tenant,
                $"email-event:{EmailDigests.Sha256Hex("evt-1")}",
                default
            )
        )
            .Should()
            .BeNull();
    }

    [Fact]
    public async Task AnEventThatCannotBeUnderstoodOrIsNotOursIsInvalidOrIgnored()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();
        var unknownTag = EmailEventParser.TagFor(Tenant, Relationship, "c1", "email:not-ours-0000");
        var otherRelationship = EmailEventParser.TagFor(
            Tenant,
            Guid.NewGuid(),
            "c1",
            EmailEventParser.ReadTag(tag)!.Value.Key
        );
        (byte[] Body, string Signature) Sign(byte[] body) =>
            (body, Convert.ToHexStringLower(HMACSHA256.HashData(rig.EventKey, body)));

        var notJson = Sign(Encoding.UTF8.GetBytes("not json"));
        var noFields = Sign(Encoding.UTF8.GetBytes("{\"id\":\"e\"}"));
        var array = Sign(Encoding.UTF8.GetBytes("[]"));
        var badTag = Sign(
            Encoding.UTF8.GetBytes("{\"id\":\"e\",\"type\":\"email.bounced\",\"tag\":\"x|y\"}")
        );
        var other = rig.Event("evt-o", "email.opened", tag);
        var stranger = rig.Event("evt-u", EmailEventParser.Bounced, unknownTag);
        var foreignRelationship = rig.Event("evt-r", EmailEventParser.Bounced, otherRelationship);

        foreach (var invalid in new[] { notJson, noFields, array, badTag })
            (await rig.Events.ReceiveAsync(invalid.Body, invalid.Signature, default))
                .Status.Should()
                .Be(EmailReceiverStatuses.Invalid);
        (await rig.Events.ReceiveAsync(other.Body, other.Signature, default))
            .Status.Should()
            .Be(EmailReceiverStatuses.Ignored);
        (await rig.Events.ReceiveAsync(stranger.Body, stranger.Signature, default))
            .Code.Should()
            .Be("unknown_message");
        (
            await rig.Events.ReceiveAsync(
                foreignRelationship.Body,
                foreignRelationship.Signature,
                default
            )
        )
            .Status.Should()
            .Be(EmailReceiverStatuses.Ignored);
        rig.Ledger.Suppressed.Should().BeEmpty();
    }

    [Fact]
    public async Task TheSameEventIdWithAnotherBodyIsAConflictAndALedgerThatIsDownKeepsTheEventOpen()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();
        var first = rig.Event("evt-1", EmailEventParser.Delivered, tag);
        var changed = rig.Event("evt-1", EmailEventParser.Delivered, tag, messageRef: "msg-2");
        await rig.Events.ReceiveAsync(first.Body, first.Signature, default);

        var conflict = await rig.Events.ReceiveAsync(changed.Body, changed.Signature, default);

        conflict.Status.Should().Be(EmailReceiverStatuses.Conflict);

        var bounce = rig.Event("evt-2", EmailEventParser.Bounced, tag, "hard");
        rig.Ledger.Throws = true;
        var down = await rig.Events.ReceiveAsync(bounce.Body, bounce.Signature, default);
        rig.Ledger.Throws = false;
        var retried = await rig.Events.ReceiveAsync(bounce.Body, bounce.Signature, default);

        down.Status.Should().Be(EmailReceiverStatuses.Unavailable);
        retried.Status.Should().Be(EmailReceiverStatuses.Applied);
        rig.Ledger.Suppressed.Should().ContainSingle();
    }

    [Fact]
    public async Task WhileTheExecutorIsOffNoProviderEventIsTaken()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig(enabled: false);
        var tag = await rig.MessageAsync();
        var (body, signature) = rig.Event("evt-1", EmailEventParser.Bounced, tag, "hard");

        var outcome = await rig.Events.ReceiveAsync(body, signature, default);

        outcome.Status.Should().Be(EmailReceiverStatuses.Refused);
        outcome.Code.Should().Be(PublicationCodes.NotConfigured);
    }

    [Fact]
    public async Task AVerifierThatFailsRefusesTheEvent()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var events = new EmailEventReceiver(
            new ThrowingVerifier(),
            new InMemoryPublicationIntentStore(),
            new FakeLedger(),
            new EmailOptions(
                true,
                TimeSpan.FromHours(24),
                TimeSpan.FromHours(24),
                TimeSpan.FromMinutes(1),
                null
            ),
            TimeProvider.System
        );

        (await events.ReceiveAsync([1], "x", default))
            .Status.Should()
            .Be(EmailReceiverStatuses.Refused);
    }

    private sealed class ThrowingVerifier : IEmailEventVerifier
    {
        public bool Verify(byte[] rawBody, string? signature) =>
            throw new InvalidOperationException("secret store down");
    }

    [Fact]
    public async Task TheWebhookRouteMapsEachOutcomeAndReadsOnlyABoundedBody()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R031
        var rig = new Rig();
        var tag = await rig.MessageAsync();
        var (body, signature) = rig.Event("evt-1", EmailEventParser.Bounced, tag, "hard");

        async Task<IActionResult> Post(byte[] content, string? sign)
        {
            var http = new DefaultHttpContext();
            http.Request.Body = new MemoryStream(content);
            if (sign is not null)
                http.Request.Headers[EmailWebhookController.SignatureHeader] = sign;
            var controller = new EmailWebhookController(rig.Events)
            {
                ControllerContext = new ControllerContext { HttpContext = http },
            };
            return await controller.ReceiveAsync(default);
        }

        (await Post(body, signature)).Should().BeOfType<OkObjectResult>();
        (await Post(body, signature)).Should().BeOfType<OkObjectResult>();
        (await Post(body, "0000")).Should().BeOfType<UnauthorizedObjectResult>();
        var invalid = Rig.Sign(rig.EventKey, "not json"u8.ToArray());
        (await Post(invalid.Body, invalid.Signature)).Should().BeOfType<BadRequestObjectResult>();
        var conflict = rig.Event(
            "evt-1",
            EmailEventParser.Bounced,
            tag,
            "hard",
            messageRef: "msg-9"
        );
        (await Post(conflict.Body, conflict.Signature)).Should().BeOfType<ConflictObjectResult>();
        ((StatusCodeResult)await Post(new byte[EmailWebhookController.MaxBodyBytes + 1], signature))
            .StatusCode.Should()
            .Be(413);
        var other = rig.Event("evt-2", "email.opened", tag);
        (await Post(other.Body, other.Signature)).Should().BeOfType<OkObjectResult>();

        var off = new Rig(enabled: false);
        var offController = new EmailWebhookController(off.Events)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        offController.ControllerContext.HttpContext.Request.Body = new MemoryStream([1]);
        (await offController.ReceiveAsync(default)).Should().BeOfType<NotFoundResult>();

        var down = new Rig();
        var downTag = await down.MessageAsync();
        down.Ledger.Throws = true;
        var bounce = down.Event("evt-3", EmailEventParser.Bounced, downTag, "hard");
        var downContext = new DefaultHttpContext();
        downContext.Request.Body = new MemoryStream(bounce.Body);
        downContext.Request.Headers[EmailWebhookController.SignatureHeader] = bounce.Signature;
        var downController = new EmailWebhookController(down.Events)
        {
            ControllerContext = new ControllerContext { HttpContext = downContext },
        };
        ((ObjectResult)await downController.ReceiveAsync(default)).StatusCode.Should().Be(503);
    }

    [Fact]
    public void TheConfiguredSignersReadTheirSecretAtTheMomentOfUseAndRefuseWithoutOne()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R034
        var secret = Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(16));
        var configured = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [ConfiguredEmailLinkSigner.SecretSetting] = secret,
                    [ConfiguredEmailEventVerifier.SecretSetting] = secret,
                }
            )
            .Build();
        var empty = new ConfigurationBuilder().Build();
        var body = Encoding.UTF8.GetBytes("{}");
        var mac = Convert.ToHexStringLower(
            HMACSHA256.HashData(Encoding.UTF8.GetBytes(secret), body)
        );

        var signer = new ConfiguredEmailLinkSigner(configured);
        var signature = signer.Sign("payload")!;
        signer.Verify("payload", signature).Should().BeTrue();
        signer.Verify("payload", signature.ToUpperInvariant()).Should().BeTrue();
        signer.Verify("other", signature).Should().BeFalse();
        signer.Verify("payload", null).Should().BeFalse();
        new ConfiguredEmailLinkSigner(empty).Sign("payload").Should().BeNull();
        new ConfiguredEmailLinkSigner(empty).Verify("payload", signature).Should().BeFalse();
        new ConfiguredEmailEventVerifier(configured).Verify(body, mac).Should().BeTrue();
        new ConfiguredEmailEventVerifier(configured).Verify(body, "  ").Should().BeFalse();
        new ConfiguredEmailEventVerifier(empty).Verify(body, mac).Should().BeFalse();
        EmailOptions.From(empty).Enabled.Should().BeFalse();
        EmailOptions
            .From(
                new ConfigurationBuilder()
                    .AddInMemoryCollection(
                        new Dictionary<string, string?> { [EmailOptions.EnabledKey] = "true" }
                    )
                    .Build()
            )
            .Enabled.Should()
            .BeTrue();
    }
}
