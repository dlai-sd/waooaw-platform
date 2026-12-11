// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R008, WC216-R013 (GI-R027)
// Constitutional basis: C-041, C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class ActionOptInCheckTests
{
    private const string Reply = "GOOGLE_REVIEW_REPLY";

    private static Task<CheckOutcome> Run(
        FakeActionPermissionReader reader,
        string? operation = Reply
    ) =>
        new ActionOptInCheck(reader).CheckAsync(
            PolicyFixtures.Request(
                channel: "google",
                contactId: null,
                kind: "REVIEW_REPLY",
                operation: operation
            ),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task AnOperationTheOwnerNeverOptedIntoIsBlockedWithActionOptInMissing()
    {
        var outcome = await Run(new FakeActionPermissionReader());

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("ACTION_OPT_IN_MISSING");
        outcome.CheckId.Should().Be("action.optin");
    }

    [Fact]
    public async Task AnOperationTheOwnerGrantedPasses()
    {
        var reader = new FakeActionPermissionReader();
        reader.Grant(Reply);

        var outcome = await Run(reader);

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ARevokeAfterTheGrantBlocksTheOperationAndAFreshGrantRestoresIt()
    {
        var reader = new FakeActionPermissionReader();
        reader.Grant(Reply);
        reader.Revoke(Reply);

        var revoked = await Run(reader);
        reader.Grant(Reply);
        var granted = await Run(reader);

        revoked.Verdict.Should().Be(PolicyVerdict.Block);
        revoked.Findings.Single().Code.Should().Be("ACTION_OPT_IN_MISSING");
        granted.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AGrantOfAnotherOperationIsNotAGrantOfThisOne()
    {
        var reader = new FakeActionPermissionReader();
        reader.Grant("GOOGLE_PROFILE_EDIT");

        var outcome = await Run(reader);

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task EvidenceThatCannotBeReadHoldsTheItem()
    {
        var outcome = await Run(new FakeActionPermissionReader(available: false));

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        outcome.Findings.Single().Result.Should().Be("unavailable");
    }

    [Fact]
    public async Task ARequestThatNamesNoOperationHasNothingToOptInto()
    {
        var outcome = await Run(new FakeActionPermissionReader(), operation: null);

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public void TheCheckIsDynamicSoItRunsAgainAtDispatch()
    {
        var check = new ActionOptInCheck(new FakeActionPermissionReader());

        check.Id.Should().Be("action.optin");
        check.Dynamic.Should().BeTrue();
    }
}
