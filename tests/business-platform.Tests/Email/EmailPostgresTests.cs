// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
// Constitutional basis: C-023, C-026, C-059, C-062, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

/// <summary>The same rules on the real intent store and the real WC-217 migration: one PostgreSQL, the application role the services really use.</summary>
public sealed class EmailPostgresTests(Wc217PublicationDatabase database)
    : IClassFixture<Wc217PublicationDatabase>
{
    [Fact]
    public async Task OnPostgresOneEmailGoesToARecipientPerDigestAndARepeatSendsNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var clock = new EmailClock(EmailKit.Now);
        var store = new PostgresPublicationIntentStore(database.App, clock);
        var rig = new EmailRig(
            rendering: EmailKit.Rendering(body: $"A body made for this run {Guid.NewGuid():N}"),
            store: store
        );

        var first = await rig.SendAsync();
        var second = await rig.SendAsync();

        first.Accepted.Should().Be(3);
        second
            .Recipients.Should()
            .OnlyContain(item => item.Status == EmailRecipientStatuses.Duplicate);
        rig.Client.Sent.Should().HaveCount(3);
        rig.Client.Sent.Select(call => call.AddressHash)
            .Should()
            .BeEquivalentTo(["hash-c1", "hash-c2", "hash-c3"]);
        var intent = (await rig.IntentOfAsync("c1"))!;
        intent.State.Should().Be(PublicationStates.Published);
        intent.Operation.Should().Be("email.send");
        intent.Family.Should().Be("EMAIL");
        intent.ProviderCorrelation.Should().Be("msg-1");
    }

    [Fact]
    public async Task OnPostgresATimeoutIsListedForTheWorkerAndNeverSentAgain()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var clock = new EmailClock(EmailKit.Now);
        var store = new PostgresPublicationIntentStore(database.App, clock);
        var rig = new EmailRig(
            rendering: EmailKit.Rendering(body: $"Another body for this run {Guid.NewGuid():N}"),
            store: store
        );
        rig.Client.FailFor["hash-c2"] = EmailClientFailure.Timeout;

        await rig.SendAsync();
        rig.Client.FailFor.Clear();
        var again = await rig.SendAsync();
        var listed = await store.ListReconcilingAsync(SandboxFamilies.Email, default);

        EmailRig.Status(again, "c2").Should().Be(EmailRecipientStatuses.Reconciling);
        rig.Client.Sent.Select(call => call.AddressHash).Should().NotContain("hash-c2");
        listed.Should().Contain(item => item.IdempotencyKey == rig.KeyOf("c2"));
        rig.Client.Lookup = EmailLookupState.Accepted;
        rig.Client.LookupRef = "msg-found";
        (await rig.Reconciler.RunOnceAsync(default)).Should().BeGreaterThanOrEqualTo(1);
        (await rig.IntentOfAsync("c2"))!.State.Should().Be(PublicationStates.Published);
    }
}
