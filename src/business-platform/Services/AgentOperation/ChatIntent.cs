// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009, R015 (a chat message is answered for what it is)
// Constitutional basis: C-048, C-049, C-059, C-063

using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

public enum ChatIntentKind
{
    /// <summary>The message answers the question that was asked; it is saved against that field and the chat moves on.</summary>
    Answer,

    /// <summary>The customer asks about the question: why it is asked, what it means, an example.</summary>
    Question,

    /// <summary>The customer asks for something the Trial chat does not do, such as a theme or a post.</summary>
    Request,

    /// <summary>A greeting or thanks; it is not an answer.</summary>
    Greeting,
}

/// <summary>
/// Tells what a customer message is, by fixed rules and no model. Only an answer is saved and moves the chat on; anything else
/// is answered in words and the same question is asked again. When a rule is unsure the message is taken as an answer, because
/// the customer can always correct a saved line, while a lost answer is worse than a repeated question.
/// </summary>
public static partial class ChatIntent
{
    public const string RequestNote =
        "That is not something I can do in this chat yet. Right now I am learning about your business first.";

    public const string GreetingNote =
        "Hello! I am learning about your business so I can plan well for it.";

    public const string QuestionNote =
        "Good question. Tell me in your own words, or write it into a profile page on this screen.";

    public static ChatIntentKind Classify(string? text)
    {
        var message = (text ?? string.Empty).Trim();
        if (message.Length == 0)
            return ChatIntentKind.Greeting;
        if (message.Length <= 40 && GreetingPattern().IsMatch(message))
            return ChatIntentKind.Greeting;
        if (RequestPattern().IsMatch(message))
            return ChatIntentKind.Request;
        if (message.Length <= 240 && (message.EndsWith('?') || QuestionPattern().IsMatch(message)))
            return ChatIntentKind.Question;
        return ChatIntentKind.Answer;
    }

    /// <summary>
    /// How many questions have really been answered when the customer message at <paramref name="position"/> arrives, and what
    /// that message is. The first message only opens the conversation. Every later message that is an answer counts; one that is
    /// not leaves the count where it was, so the same question is asked again.
    /// </summary>
    public static (int AnsweredTurns, ChatIntentKind Kind) Progress(
        IReadOnlyList<string> customerTexts,
        int position
    )
    {
        if (position <= 0)
            return (0, ChatIntentKind.Answer);
        var earlierAnswers = customerTexts
            .Skip(1)
            .Take(position - 1)
            .Count(text => Classify(text) == ChatIntentKind.Answer);
        // Message 1 opened the conversation and the next message answers the first question, so an answer at this position
        // counts the opening message too.
        var kind = Classify(customerTexts[position]);
        return kind == ChatIntentKind.Answer ? (earlierAnswers + 1, kind) : (earlierAnswers, kind);
    }

    /// <summary>The field a question is about: a field named in the message, else the field the last reply asked about.</summary>
    public static ProfileField? FieldNamedIn(string text)
    {
        var lower = text.ToLowerInvariant();
        return ProfileFieldCatalog
            .Fields.Where(field =>
                lower.Contains(field.Label.ToLowerInvariant(), StringComparison.Ordinal)
                || (
                    field.AgentLabel is not null
                    && lower.Contains(field.AgentLabel, StringComparison.Ordinal)
                )
            )
            .OrderByDescending(field => field.Label.Length)
            .FirstOrDefault();
    }

    /// <summary>The sentence said before the question is asked again, or null when the message was an answer.</summary>
    public static string? NoteFor(ChatIntentKind kind, ProfileField? field) =>
        kind switch
        {
            ChatIntentKind.Answer => null,
            ChatIntentKind.Request => RequestNote,
            ChatIntentKind.Greeting => GreetingNote,
            _ => field is null ? QuestionNote : ProfileFieldGuidance.Spoken(field),
        };

    [GeneratedRegex(
        @"^(hi+|hello+|hey+|namaste|namaskar|good\s+(morning|afternoon|evening)|thanks?|thank\s+you|ok(ay)?|test(ing)?)(\s+(there|team|all|sir|madam|waooaw))?[\s!.,]*$",
        RegexOptions.IgnoreCase
    )]
    private static partial Regex GreetingPattern();

    // A request names something to be made and starts like a request. "Build strong presence" is an answer, so verbs such as
    // build or grow are not here, and the thing asked for must be named.
    [GeneratedRegex(
        @"^(please\s+)?((can|could|would|will)\s+you\s+(please\s+)?|i\s+(want|need)\s+you\s+to\s+)?(generate|create|make|write|draft|prepare|design|schedule|publish|show|give|suggest|run|do)\b.{0,80}\b(themes?|posts?|calendar|captions?|reels?|campaigns?|ads?|strategy|logo|poster|report|audit|content|plan|schedule|assessment)\b",
        RegexOptions.IgnoreCase
    )]
    private static partial Regex RequestPattern();

    [GeneratedRegex(
        @"^(what|why|how|who|which|when|where|can i|do i|should i|is it|are you|do you|does it|explain|help|example|i\s+do(n'?t| not)\s+(understand|get)|what\s+do\s+you\s+mean|not\s+clear)\b",
        RegexOptions.IgnoreCase
    )]
    private static partial Regex QuestionPattern();
}
