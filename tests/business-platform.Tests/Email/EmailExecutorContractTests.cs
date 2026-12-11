// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023, WC219-R024, WC219-R034
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Reflection;
using System.Text.Json;
using System.Text.RegularExpressions;
using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

public sealed class EmailExecutorContractTests
{
    [Theory]
    [InlineData(null)]
    [InlineData("00000000-0000-0000-0000-000000000000")]
    public async Task NoProviderCallRunsWithoutACeDecisionId(string? decision)
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var rig = new EmailRig();

        var result = await rig.Executor.ExecuteAsync(
            new EmailExecuteCommand(rig.Request, decision is null ? null : Guid.Parse(decision)),
            CancellationToken.None
        );

        result.Summary.State.Should().Be(PublicationStates.Blocked);
        result.Summary.Code.Should().Be(PublicationCodes.NotApproved);
        rig.Client.Sent.Should().BeEmpty();
        rig.Log.Should().NotContain(line => line.StartsWith("send:"));
        rig.Memory.Events.Should().BeEmpty();
    }

    [Theory]
    [InlineData("")]
    [InlineData("email.broadcast")]
    [InlineData(ExecutorOperations.InstagramPostContent)]
    public async Task AMissingOrUnlistedOperationIsDenied(string operation)
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var rig = new EmailRig();

        var result = await rig.SendAsync(request: rig.Request with { Operation = operation });

        result.Summary.Code.Should().Be(PublicationCodes.OperationNotAdmitted);
        rig.Client.Sent.Should().BeEmpty();
        rig.Memory.Events.Should().BeEmpty();
    }

    [Fact]
    public async Task TheEngineIsAskedForTheClosedOperationAndEverySendCitesTheDecision()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var rig = new EmailRig();

        var result = await rig.SendAsync();

        result.Accepted.Should().Be(3);
        rig.Evidence.Operations.Should().OnlyContain(operation => operation == "email.send");
        rig.Evidence.Operations.Should().HaveCount(3);
        rig.Client.Sent.Should().OnlyContain(call => call.CeDecisionId == PublicationKit.Decision);
        ExecutorOperations
            .EffectClassOf[ExecutorOperations.EmailSend]
            .Should()
            .Be(EffectClasses.DirectMessage);
    }

    [Fact]
    public async Task ASendWhileTheExecutorIsOffOrForAnotherFamilyChangesNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var off = new EmailRig(enabled: false);
        var offResult = await off.SendAsync();
        var other = new EmailRig();
        var otherResult = await other.SendAsync(
            request: other.Request with
            {
                Family = SandboxFamilies.MetaPublish,
            }
        );

        offResult.Summary.Code.Should().Be(PublicationCodes.NotConfigured);
        otherResult.Summary.Code.Should().Be(PublicationCodes.InvalidRequest);
        off.Client.Sent.Should().BeEmpty();
        other.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public void EveryClientMethodIsReachableOnlyThroughTheExecutorPath()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var assembly = typeof(EmailExecutor).Assembly;
        const BindingFlags all =
            BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;

        IEnumerable<string> Holders(Type service) =>
            assembly
                .GetTypes()
                .Where(type =>
                    type.GetConstructors(all)
                        .Any(c => c.GetParameters().Any(p => p.ParameterType == service))
                )
                .Select(type => type.Name)
                .Order();

        Holders(typeof(IEmailProviderClient)).Should().Equal(nameof(EmailExecutor));
        // The worker and the sender check hold the read-only side only, so neither can ever send.
        Holders(typeof(IEmailProviderReader))
            .Should()
            .Equal(nameof(EmailReconciler), nameof(ProviderEmailSenderVerifier));
        typeof(IEmailProviderReader)
            .GetMethods()
            .Select(method => method.Name)
            .Should()
            .NotContain(nameof(IEmailProviderClient.SendEmailAsync));
    }

    [Fact]
    public async Task OnlyTheExactApprovedSubjectBodyMediaAndSenderAreSent()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R024
        var rig = new EmailRig();

        await rig.SendAsync(["c1"]);

        var call = rig.Client.Sent.Single();
        call.Subject.Should().Be("Winter offer");
        call.Body.Should().Be("Come in this week for a free check.");
        call.From.Should().Be(EmailKit.From);
        call.SenderIdentityRef.Should().Be(EmailKit.SenderRef);
        call.Media.Should().ContainSingle(media => media.Ref == "m1");
    }

    public static TheoryData<string> Tampered =>
        new() { "subject", "body", "media", "sender", "from", "setDigest" };

    [Theory]
    [MemberData(nameof(Tampered))]
    public async Task AnyDifferenceFromTheApprovedContentIsRefusedBeforeACall(string what)
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R024
        var rig = new EmailRig();
        var changed = new Dictionary<string, JsonElement>();
        foreach (var property in rig.Request.Rendering.EnumerateObject())
            changed[property.Name] = property.Value.Clone();
        static JsonElement Text(string value) => JsonSerializer.SerializeToElement(value);
        switch (what)
        {
            case "subject":
                changed["subject"] = Text("Winter offer, 50 percent more");
                break;
            case "body":
                changed["body"] = Text("A different body.");
                break;
            case "media":
                changed["media"] = JsonSerializer.SerializeToElement(
                    new[] { new { @ref = "m1", digest = new string('e', 64) } }
                );
                break;
            case "sender":
                changed["senderIdentityRef"] = Text("sender-2");
                break;
            case "from":
                changed["from"] = Text("owner@clinic.example");
                break;
            default:
                changed["recipientSetDigest"] = Text(new string('f', 64));
                break;
        }

        var result = await rig.SendAsync(
            request: rig.Request with
            {
                Rendering = JsonSerializer.SerializeToElement(changed),
            }
        );

        result.Summary.Code.Should().Be(PublicationCodes.DigestMismatch);
        rig.Client.Sent.Should().BeEmpty();
        rig.Memory.Events.Should().BeEmpty();
    }

    [Fact]
    public async Task TheRecipientsOfADispatchAreASubsetOfTheApprovedSetNeverASuperset()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R024
        var rig = new EmailRig();

        var extra = await rig.SendAsync(["c1", "c9"]);
        var repeated = await rig.SendAsync(["c1", "c1"]);
        var none = await rig.SendAsync([]);

        extra.Summary.Code.Should().Be(EmailCodes.RecipientSetExceedsApproval);
        repeated.Summary.Code.Should().Be(EmailCodes.RecipientSetExceedsApproval);
        none.Summary.Code.Should().Be(PublicationCodes.InvalidRequest);
        rig.Client.Sent.Should().BeEmpty();
        rig.Memory.Events.Should().BeEmpty();

        var subset = await rig.SendAsync(["c2"]);
        subset.Accepted.Should().Be(1);
        rig.Client.Sent.Single().AddressHash.Should().Be("hash-c2");
    }

    [Fact]
    public async Task ARenderingThatCannotBeReadIsInvalid()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R024
        var good = EmailKit.Rendering();
        JsonElement Without(string name)
        {
            var copy = new Dictionary<string, JsonElement>();
            foreach (var property in good.EnumerateObject().Where(p => p.Name != name))
                copy[property.Name] = property.Value.Clone();
            return JsonSerializer.SerializeToElement(copy);
        }
        static JsonElement Minimal(string name, object value)
        {
            var node = new Dictionary<string, object>
            {
                ["subject"] = "s",
                ["body"] = "b",
                ["senderIdentityRef"] = "x",
                ["from"] = "a@b.example",
                ["recipients"] = new[] { "c1" },
                ["recipientSetDigest"] = "d",
                ["sendWindow"] = new
                {
                    start = "2026-12-11T09:00:00Z",
                    end = "2026-12-11T10:00:00Z",
                },
            };
            node[name] = value;
            return JsonSerializer.SerializeToElement(node);
        }

        var broken = new[]
        {
            Without("subject"),
            Without("body"),
            Without("senderIdentityRef"),
            Without("from"),
            Without("recipients"),
            Without("recipientSetDigest"),
            Without("sendWindow"),
            EmailKit.Rendering(from: "not-an-address"),
            EmailKit.Rendering(purpose: "spam"),
            EmailKit.Rendering(recipients: []),
            EmailKit.Rendering(recipients: ["c1", "c1"]),
            EmailKit.Rendering(recipients: ["bad id"]),
            EmailKit.Rendering(start: EmailKit.Now, end: EmailKit.Now.AddHours(-1)),
            JsonSerializer.SerializeToElement("text"),
            Minimal("sendWindow", new { start = "no", end = "no" }),
            Minimal("media", "none"),
            Minimal("media", new[] { new { @ref = "bad ref", digest = "d" } }),
            Minimal(
                "recipient",
                new
                {
                    contactId = "bad id",
                    addressHash = "h",
                    domain = "d",
                }
            ),
        };

        foreach (var rendering in broken)
            EmailRendering.Parse(rendering).Code.Should().Be(PublicationCodes.InvalidRequest);
        var rig = new EmailRig();
        var result = await rig.SendAsync(request: rig.Request with { Rendering = broken[0] });
        result.Summary.Code.Should().Be(PublicationCodes.InvalidRequest);
        EmailRendering.Parse(good).Rendering!.SenderDomain.Should().Be("clinic.example");
    }

    [Fact]
    public void ARecipientReferenceRidesInTheRenderingOfOneCallAndNothingElseChanges()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R024
        var rendering = EmailKit.Rendering();
        var recipient = EmailKit.Recipient("c1");

        var child = EmailRendering.WithRecipient(rendering, recipient.Reference);
        var again = EmailRendering.WithRecipient(child, recipient.Reference);

        var parsed = EmailRendering.Parse(child).Rendering!;
        parsed.Recipient.Should().Be(new EmailRecipientRef("c1", "hash-c1", "pilot.example"));
        parsed.ComputedArtifactDigest.Should().Be(EmailKit.DigestOf(rendering));
        EmailRendering.Parse(again).Rendering!.Recipient.Should().Be(parsed.Recipient);
        // The address of a recipient is in none of it.
        child.GetRawText().Should().NotContain("person@");
    }

    [Fact]
    public void NoMemberOfTheEmailInterfacesReturnsAKeyOrTakesOne()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R034
        var interfaces = typeof(EmailExecutor)
            .Assembly.GetTypes()
            .Where(type => type.IsInterface && type.Namespace == typeof(EmailExecutor).Namespace)
            .ToArray();
        var keyWords = new Regex("key|secret|password|credential|token", RegexOptions.IgnoreCase);

        interfaces.Should().NotBeEmpty();
        foreach (var contract in interfaces)
        foreach (var member in contract.GetMembers())
        {
            keyWords.IsMatch(member.Name).Should().BeFalse($"{contract.Name}.{member.Name}");
            if (member is not MethodInfo method)
                continue;
            method.ReturnType.Should().NotBe(typeof(byte[]));
            method
                .GetParameters()
                .Should()
                .NotContain(parameter => keyWords.IsMatch(parameter.Name ?? ""));
        }
    }

    [Fact]
    public async Task AddressesAndBodiesAreLoggedByHashAndMaskedFormOnly()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R034
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c2"] = EmailClientFailure.Timeout;

        var result = await rig.SendAsync();

        var everything = string.Join('\n', rig.Logger.Lines);
        everything.Should().Contain("hash-c1").And.Contain("c***@pilot.example");
        everything.Should().NotContain("person@");
        everything.Should().NotContain("Come in this week");
        everything.Should().NotContain("Winter offer");
        everything.Should().NotContain("https://unsubscribe.example");
        var call = rig.Client.Sent[0];
        call.ToString().Should().NotContain("person@").And.NotContain("Come in this week");
        EmailKit.Recipient("c1").ToString().Should().Be("c***@pilot.example");
        // Nothing the executor returns holds an address either.
        JsonSerializer.Serialize(result).Should().NotContain("person@");
    }

    [Fact]
    public void TheEmailSourceCarriesNoSecretPattern()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R034
        var patterns = new[]
        {
            new Regex(@"-----BEGIN [A-Z ]*PRIVATE KEY", RegexOptions.Compiled),
            new Regex(@"AKIA[0-9A-Z]{16}", RegexOptions.Compiled),
            new Regex(@"sk_(live|test)_[0-9A-Za-z]{8,}", RegexOptions.Compiled),
            new Regex(@"xox[bp]-[0-9A-Za-z-]{10,}", RegexOptions.Compiled),
            new Regex(@"eyJ[A-Za-z0-9_-]{20,}\.", RegexOptions.Compiled),
            new Regex(
                @"(api[_-]?key|secret|password|token)\s*[:=]\s*""[^""]{8,}""",
                RegexOptions.IgnoreCase | RegexOptions.Compiled
            ),
        };
        var root = RepositoryPaths.Root();
        var files = Directory
            .GetFiles(Path.Combine(root, "src/business-platform/Services/Email"), "*.cs")
            .Append(
                Path.Combine(root, "src/business-platform/Controllers/EmailWebhookController.cs")
            )
            .ToArray();

        files.Should().NotBeEmpty();
        foreach (var file in files)
        foreach (var pattern in patterns)
            pattern.IsMatch(File.ReadAllText(file)).Should().BeFalse($"{file} {pattern}");
    }
}
