// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009, R015
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

public sealed class ChatIntentTests
{
    [Theory]
    [InlineData("hi there", ChatIntentKind.Greeting)]
    [InlineData("Hello!", ChatIntentKind.Greeting)]
    [InlineData("thanks", ChatIntentKind.Greeting)]
    [InlineData("generate theme for my trial period", ChatIntentKind.Request)]
    [InlineData("Can you create a content calendar for me?", ChatIntentKind.Request)]
    [InlineData("please write 3 posts for diwali", ChatIntentKind.Request)]
    [InlineData("why do you need this?", ChatIntentKind.Question)]
    [InlineData("what do you mean by domain", ChatIntentKind.Question)]
    [InlineData("Can you give an example?", ChatIntentKind.Question)]
    [InlineData(
        "20+ age ladies - especially working professional and college students.",
        ChatIntentKind.Answer
    )]
    [InlineData("build strong digital presence with consistency", ChatIntentKind.Answer)]
    [InlineData("Viman Nagar, Pune", ChatIntentKind.Answer)]
    [InlineData("plan to open a second branch next year", ChatIntentKind.Answer)]
    public void ATypicalMessageIsTakenForWhatItIs(string text, ChatIntentKind expected) =>
        ChatIntent.Classify(text).Should().Be(expected);

    [Fact]
    public void AMessageThatIsNotAnAnswerLeavesTheCountWhereItWasSoTheSameQuestionIsAskedAgain()
    {
        // The first message opens; then an answer, a greeting, a request, and an answer.
        string[] texts =
        [
            "start",
            "Beauty artist in Pune",
            "hi there",
            "generate theme for my trial period",
            "Working women aged 25 to 40",
        ];

        ChatIntent.Progress(texts, 0).Should().Be((0, ChatIntentKind.Answer));
        ChatIntent.Progress(texts, 1).Should().Be((1, ChatIntentKind.Answer));
        ChatIntent.Progress(texts, 2).Should().Be((1, ChatIntentKind.Greeting));
        ChatIntent.Progress(texts, 3).Should().Be((1, ChatIntentKind.Request));
        ChatIntent.Progress(texts, 4).Should().Be((2, ChatIntentKind.Answer));
    }

    [Fact]
    public void AGreetingRightAfterTheOpeningAsksTheFirstQuestionAgain() =>
        ChatIntent.Progress(["start", "hello"], 1).Should().Be((0, ChatIntentKind.Greeting));

    [Fact]
    public void AQuestionIsAnsweredWithThatFieldsReasonAndExample()
    {
        var field = ChatIntent.FieldNamedIn("What do you mean by Primary location?");

        field!.FieldId.Should().Be("location");
        ChatIntent
            .NoteFor(ChatIntentKind.Question, field)
            .Should()
            .Contain("For example: Viman Nagar, Pune.");
        ChatIntent.NoteFor(ChatIntentKind.Answer, field).Should().BeNull();
        ChatIntent.NoteFor(ChatIntentKind.Request, null).Should().Contain("not something I can do");
        ChatIntent.NoteFor(ChatIntentKind.Question, null).Should().Contain("Good question");
    }

    [Fact]
    public void EveryProfileFieldHasAReasonAndAnExampleThatFitASpokenReply()
    {
        foreach (var field in ProfileFieldCatalog.Fields)
        {
            var guidance = ProfileFieldGuidance.Of(field.FieldId);
            guidance.Should().NotBeNull($"{field.FieldId} needs guidance");
            guidance!.Why.Should().NotBeNullOrWhiteSpace();
            guidance.Example.Should().NotBeNullOrWhiteSpace();
            ProfileFieldGuidance.Spoken(field).Length.Should().BeLessThanOrEqualTo(400);
        }
    }
}
