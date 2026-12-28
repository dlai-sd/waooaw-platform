// Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §5 N3, N4 (WC213-R054, WC213-R055)
// Constitutional basis: C-049, C-059, C-063

using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Alerts;

public sealed record AlertBodyItem(string Title, Guid? ItemId = null);

/// <summary>Counts and titles only. No customer message text and no contact detail ever enters the composer.</summary>
public sealed record AlertBodyInput(
    string Signal,
    string? Language,
    int Count = 0,
    int EstimatedMinutes = 0,
    IReadOnlyList<AlertBodyItem>? Items = null,
    Ledger.CorrectionDisclosure? Correction = null
);

public sealed record AlertBody(
    string Text,
    IReadOnlyList<string> Actions,
    string NextStep,
    string Language,
    bool FellBackToEnglish
);

/// <summary>
/// Composes the owner-facing alert text in the owner's language when it is known and enabled, English otherwise. Every body
/// ends in one clear next step. The only actions are <c>review_all</c>, per-item <c>open_item</c> and <c>open</c>: a routine is
/// never approved from an alert (REQ-10 stays deferred).
/// </summary>
public static partial class AlertBodyComposer
{
    public const string English = "en-IN";
    public const string Hindi = "hi-IN";
    public const string Marathi = "mr-IN";
    public const int MaximumLength = 240;
    private const int MaximumTitles = 3;
    private const int MaximumTitleLength = 40;

    public static readonly IReadOnlyList<string> SupportedLanguages = [English, Hindi, Marathi];

    [GeneratedRegex(@"(@|https?:|www\.|\d{6,}|\+\d)", RegexOptions.IgnoreCase)]
    private static partial Regex ContactDetailPattern();

    [GeneratedRegex(@"\s+")]
    private static partial Regex Whitespace();

    /// <summary>The owner's language tag mapped onto a supported language, or English (and a flag) when it is unknown.</summary>
    public static (string Language, bool FellBack) Resolve(string? requested)
    {
        if (string.IsNullOrWhiteSpace(requested))
            return (English, false);
        var primary = requested.Trim().Split('-', '_')[0].ToLowerInvariant();
        return primary switch
        {
            "en" => (English, false),
            "hi" => (Hindi, false),
            "mr" => (Marathi, false),
            _ => (English, true),
        };
    }

    public static AlertBody Compose(AlertBodyInput input)
    {
        if (!AlertPolicy.DeclaredSignals.ContainsKey(input.Signal))
            throw new ArgumentException("Unknown alert signal.", nameof(input));
        var (language, fellBack) = Resolve(input.Language);
        var items = (input.Items ?? []).Select(item => ScrubTitle(item.Title, language)).ToList();
        var text = "";
        for (var shown = Math.Min(MaximumTitles, items.Count); shown >= 0; shown--)
        {
            text = Render(input, language, items, shown);
            if (text.Length <= MaximumLength)
                break;
        }
        if (text.Length > MaximumLength)
            text = text[..(MaximumLength - 1)] + "…";
        var digest = input.Signal == AlertSignals.ApprovalsWaiting;
        var actions = new List<string> { digest ? "review_all" : "open" };
        if (digest)
            actions.AddRange(
                (input.Items ?? [])
                    .Where(item => item.ItemId is not null)
                    .Take(MaximumTitles)
                    .Select(item => $"open_item:{item.ItemId:N}")
            );
        return new AlertBody(text, actions, actions[0], language, fellBack);
    }

    /// <summary>A title that could carry a customer's words or contact detail is replaced, never forwarded.</summary>
    internal static string ScrubTitle(string title, string language)
    {
        var clean = Whitespace().Replace(title ?? "", " ").Trim();
        if (clean.Length == 0 || ContactDetailPattern().IsMatch(clean))
            return Generic(language);
        return clean.Length > MaximumTitleLength ? clean[..(MaximumTitleLength - 1)] + "…" : clean;
    }

    private static string Generic(string language) =>
        language switch
        {
            Hindi => "एक आइटम",
            Marathi => "एक गोष्ट",
            _ => "an item",
        };

    private static string Render(
        AlertBodyInput input,
        string language,
        IReadOnlyList<string> titles,
        int shown
    )
    {
        var culture = CultureInfo.InvariantCulture;
        return input.Signal switch
        {
            AlertSignals.ApprovalsWaiting => Digest(input, language, titles, shown, culture),
            AlertSignals.SafetyConcern => language switch
            {
                Hindi =>
                    "कोई ऐसी बात है जो किसी की सुरक्षा पर असर डाल सकती है और आपके तुरंत ध्यान की ज़रूरत है। क्या करना है यह देखने के लिए अलर्ट खोलें।",
                Marathi =>
                    "एखादी गोष्ट कोणाच्या तरी सुरक्षिततेवर परिणाम करू शकते आणि तुमचे लगेच लक्ष हवे आहे. काय करायचे ते पाहण्यासाठी अलर्ट उघडा.",
                _ =>
                    "Something that may affect someone's safety needs your attention now. Open the alert to see what to do.",
            },
            AlertSignals.EscalationRequested => language switch
            {
                Hindi =>
                    "आपने मदद माँगी है। यह अनुरोध आपके खाते में एक ज़रूरी अलर्ट के रूप में दर्ज है। इससे आपकी कोई सीमा या मंज़ूरी नहीं बदली है।",
                Marathi =>
                    "तुम्ही मदत मागितली आहे. ही विनंती तुमच्या खात्यात एक तातडीचा अलर्ट म्हणून नोंदवली आहे. यामुळे तुमची कोणतीही मर्यादा किंवा मंजुरी बदललेली नाही.",
                _ =>
                    "You asked for help. The request is recorded as an urgent alert in your account. It does not change any limit or approval.",
            },
            AlertSignals.ExecutionSlipped => Slipped(language, titles, shown),
            AlertSignals.ConnectionAction => language switch
            {
                Hindi =>
                    "आपके जुड़े हुए खातों में से एक पर आपके ध्यान की ज़रूरत है। दोबारा जोड़ने या अनुमति देने के लिए उसे खोलें।",
                Marathi =>
                    "तुमच्या जोडलेल्या खात्यांपैकी एकाकडे लक्ष देणे आवश्यक आहे. पुन्हा जोडण्यासाठी किंवा परवानगी देण्यासाठी ते उघडा.",
                _ =>
                    "One of your connected accounts needs your attention. Open it to reconnect or approve access.",
            },
            AlertSignals.WeeklyNote => language switch
            {
                Hindi => "आपका साप्ताहिक नोट तैयार है। सप्ताह कैसा रहा यह पढ़ने के लिए खोलें।",
                Marathi => "तुमची साप्ताहिक नोंद तयार आहे. आठवडा कसा गेला ते वाचण्यासाठी उघडा.",
                _ => "Your weekly note is ready. Open it to read how the week went.",
            },
            AlertSignals.FigureCorrected => input.Correction is { } correction
                ? Ledger.CorrectionNotice.Compose(correction, language).Text
                : language switch
                {
                    Hindi =>
                        "पहले दिखाया गया एक आँकड़ा सुधारा गया है। सही आँकड़ा और कारण देखने के लिए खोलें।",
                    Marathi =>
                        "आधी दाखवलेला एक आकडा दुरुस्त केला आहे. बरोबर आकडा आणि कारण पाहण्यासाठी उघडा.",
                    _ =>
                        "A figure I showed you earlier has been corrected. Open it to see the right figure and why.",
                },
            _ => language switch
            {
                Hindi =>
                    "इस हफ़्ते एक छोटा-सा काम है जो चीज़ों को आगे बढ़ाए रखेगा। वह क्या है यह देखने के लिए खोलें।",
                Marathi =>
                    "या आठवड्यात एक छोटी गोष्ट करता येईल ज्यामुळे कामे पुढे जात राहतील. ती काय आहे ते पाहण्यासाठी उघडा.",
                _ =>
                    "There is one small thing you could do this week to keep things moving. Open it to see what it is.",
            },
        };
    }

    private static string Slipped(string language, IReadOnlyList<string> titles, int shown)
    {
        var title = shown > 0 && titles.Count > 0 ? titles[0] : null;
        return language switch
        {
            Hindi =>
                $"एक निर्धारित आइटम अपने समय पर नहीं गया{(title is null ? "" : $" ({title})")}। आगे क्या करना है चुनने के लिए उसे खोलें।",
            Marathi =>
                $"एक नियोजित गोष्ट ठरलेल्या वेळी गेली नाही{(title is null ? "" : $" ({title})")}. पुढे काय करायचे ते निवडण्यासाठी ती उघडा.",
            _ =>
                $"A scheduled item did not go out at its time{(title is null ? "" : $" ({title})")}. Open it to choose what to do next.",
        };
    }

    private static string Digest(
        AlertBodyInput input,
        string language,
        IReadOnlyList<string> titles,
        int shown,
        CultureInfo culture
    )
    {
        var count = Math.Max(input.Count, titles.Count);
        var minutes = input.EstimatedMinutes > 0 ? input.EstimatedMinutes.ToString(culture) : null;
        var more = count - shown;
        var listed = shown == 0 ? "" : string.Join("; ", titles.Take(shown));
        var builder = new StringBuilder();
        switch (language)
        {
            case Hindi:
                builder.Append(
                    CultureInfo.InvariantCulture,
                    $"आपकी मंज़ूरी के लिए {count} आइटम प्रतीक्षा में हैं"
                );
                if (minutes is not null)
                    builder.Append($" (लगभग {minutes} मिनट)");
                if (listed.Length > 0)
                    builder.Append(more > 0 ? $": {listed} और {more} अन्य" : $": {listed}");
                builder.Append(
                    count == 1 ? "। उसे देखने के लिए खोलें।" : "। सभी देखने के लिए खोलें।"
                );
                break;
            case Marathi:
                builder.Append(
                    CultureInfo.InvariantCulture,
                    $"तुमच्या मंजुरीसाठी {count} गोष्टी वाट पाहत आहेत"
                );
                if (minutes is not null)
                    builder.Append($" (सुमारे {minutes} मिनिटे)");
                if (listed.Length > 0)
                    builder.Append(more > 0 ? $": {listed} आणि {more} अधिक" : $": {listed}");
                builder.Append(count == 1 ? ". ती पाहण्यासाठी उघडा." : ". सर्व पाहण्यासाठी उघडा.");
                break;
            default:
                builder.Append(
                    CultureInfo.InvariantCulture,
                    $"{count} {(count == 1 ? "item is" : "items are")} waiting for your approval"
                );
                if (minutes is not null)
                    builder.Append($" (about {minutes} min)");
                if (listed.Length > 0)
                    builder.Append(more > 0 ? $": {listed} and {more} more" : $": {listed}");
                builder.Append(count == 1 ? ". Open it to review." : ". Open them all to review.");
                break;
        }
        return builder.ToString();
    }
}
