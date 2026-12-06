// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R015 (guidance on every profile field)
// Constitutional basis: C-048, C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>Why a field is asked and one example answer, in plain words. The same text is shown beside the field and said in the chat.</summary>
public sealed record FieldGuidance(string Why, string Example);

public static class ProfileFieldGuidance
{
    // Authored by the platform, not by a model, so it is the same everywhere and can be reviewed. Why and Example together stay
    // within the 400 characters a spoken reply may carry.
    private static readonly IReadOnlyDictionary<string, FieldGuidance> ByField = new Dictionary<
        string,
        FieldGuidance
    >
    {
        ["outcomes"] = new(
            "It tells me what success means for you, so every plan aims at it.",
            "More enquiries from my website, and 20 bookings a month."
        ),
        ["accountmode"] = new(
            "It tells me how your marketing accounts are set up, so I know who owns and runs them.",
            "WAOOAW-managed accounts, or my own existing accounts."
        ),
        ["identity"] = new(
            "It is the name and kind of business I speak for, so posts sound like you.",
            "Sunrise Bakery, a family bakery."
        ),
        ["domain"] = new(
            "It tells me your line of work, so I study the right market and customers.",
            "Beauty artist, specialising in bridal makeup."
        ),
        ["location"] = new(
            "It tells me where your customers are, so plans suit your area, language and local events.",
            "Viman Nagar, Pune."
        ),
        ["customers"] = new(
            "It tells me who we are trying to reach, so content speaks to them and not to everyone.",
            "Working women aged 25 to 40 within 10 km of the studio."
        ),
        ["aspiration"] = new(
            "It is where you want the business to be in three months, so I can plan the steps to get there.",
            "Fifty new followers a week and ten new bookings a month."
        ),
        ["offering"] = new(
            "It tells me what you sell and for how much, so posts can name real services and prices.",
            "Bridal makeup from 8,000 rupees, party makeup from 3,000 rupees."
        ),
        ["legal"] = new(
            "It keeps claims and offers lawful, and it stays private: only you and the agent see it.",
            "A registered LLP, with PAN and GST numbers on file."
        ),
        ["competition"] = new(
            "It shows me who your customers compare you with, so I can help you stand out.",
            "Two other studios nearby, and a well-known salon chain."
        ),
        ["financials"] = new(
            "It helps me keep plans within what the business can afford. It stays private.",
            "Monthly earnings of about 50,000 rupees."
        ),
        ["website"] = new(
            "It lets me read your public pages to learn about the business, so you type less.",
            "https://www.example.com, or I do not have a website yet."
        ),
        ["frequency"] = new(
            "It tells me how often you can keep up posting, so the calendar is one you can sustain.",
            "Three posts a week."
        ),
        ["adbudget"] = new(
            "It tells me what you can spend on advertising, if anything. Zero is a fine answer.",
            "2,000 rupees a month, or no advertising."
        ),
        ["measurement"] = new(
            "It tells me which results matter to you and where they show up, so I report on those.",
            "Enquiries on WhatsApp, and bookings in my notebook."
        ),
        ["brand"] = new(
            "It tells me what I may say about you and what I must never say, so nothing misleads customers.",
            "Friendly and simple tone. Never promise guaranteed results."
        ),
        ["assets"] = new(
            "It tells me which photos, videos and logos I may use, so I never use something you do not own.",
            "My own studio photos and logo; no stock images."
        ),
        ["language"] = new(
            "It tells me which languages your customers read, so posts and replies are in their language.",
            "Marathi, Hindi and English."
        ),
    };

    public static FieldGuidance? Of(string fieldId) =>
        ByField.TryGetValue(fieldId, out var guidance) ? guidance : null;

    /// <summary>The words said in the chat when the customer asks about this field.</summary>
    public static string Spoken(ProfileField field)
    {
        var guidance = Of(field.FieldId);
        return guidance is null
            ? $"{field.Label} helps me plan well for your business."
            : $"{guidance.Why} For example: {guidance.Example}";
    }
}
