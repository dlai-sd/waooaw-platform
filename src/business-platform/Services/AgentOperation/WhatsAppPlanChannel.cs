// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R003, R004, R007, R008, R009, R010
// Constitutional basis: C-023, C-042, C-048, C-049, C-059, C-063, ADR-023, ADR-052

using System.Text.RegularExpressions;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Workbench;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

public enum PlanCommandKind
{
    Show,
    Approve,
    Confirm,
    SecureOnly,
    EmploymentControl,
    Escalate,
}

/// <summary>What a customer asked for on WhatsApp about the plan. A decision always names the item number and its version.</summary>
public sealed record PlanCommand(
    PlanCommandKind Kind,
    string Language,
    int Number = 0,
    int? Version = null
);

public sealed record PlanChannelRequest(
    Guid TenantId,
    Guid RelationshipId,
    Guid ParticipantId,
    RelationshipParticipantRole Role,
    PlanCommand Command,
    string ProviderMessageId,
    bool ConfirmationPending,
    string CorrelationId
);

/// <summary>The words sent back, the journey status they carry and whether the customer now owes a YES.</summary>
public sealed record PlanChannelReply(string Text, string Status, bool AwaitingConfirmation);

public interface IWhatsAppPlanChannel
{
    /// <summary>The reply for a plan command, or null when the plan is not available for this relationship (the older progress reply then answers).</summary>
    Task<PlanChannelReply?> HandleAsync(PlanChannelRequest request, CancellationToken ct);
}

/// <summary>What the WhatsApp plan reply needs from the workbench: the narrowed customer context and a one-time web link to the plan.</summary>
public interface IPlanChannelEnvironment
{
    Task<WorkbenchContext> NarrowAsync(WorkbenchContext context, CancellationToken ct);

    Task<string?> LinkAsync(WorkbenchContext context, Guid? itemId, CancellationToken ct);
}

public sealed class WorkbenchPlanChannelEnvironment(
    WorkbenchProjectionService projection,
    WorkbenchHandoffService handoffs
) : IPlanChannelEnvironment
{
    public Task<WorkbenchContext> NarrowAsync(WorkbenchContext context, CancellationToken ct) =>
        projection.NarrowAsync(context, ct);

    public async Task<string?> LinkAsync(
        WorkbenchContext context,
        Guid? itemId,
        CancellationToken ct
    )
    {
        var handoff = await handoffs.CreateAsync(
            context,
            "WEB_WORKBENCH",
            itemId is null ? "plan" : $"plan:{itemId:D}",
            ct
        );
        return handoffs.UrlFor(handoff, context.RelationshipId);
    }
}

/// <summary>Reads what the customer typed. Words in English, Hindi and Marathi; the decision words also work in Latin letters.</summary>
public static partial class WhatsAppPlanCommands
{
    private static readonly IReadOnlySet<string> MarathiWords = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        "स्थिती",
        "पुढे",
        "पुढचे",
        "प्रलंबित",
        "होय",
        "मंजूर",
    };

    private static readonly IReadOnlySet<string> ShowWords = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        "PLAN",
        "MY PLAN",
        "NEXT",
        "WHATS NEXT",
        "WHAT IS NEXT",
        "PENDING",
        "योजना",
        "स्थिति",
        "स्थिती",
        "अगला",
        "लंबित",
        "पुढे",
        "पुढचे",
        "प्रलंबित",
    };

    [GeneratedRegex(
        @"^(APPROVE|मंजूर|मंज़ूर|स्वीकृत|अप्रूव)\s+#?([0-9]{1,4})(?:\s+V(?:ERSION)?\s*([0-9]{1,4}))?$",
        RegexOptions.CultureInvariant
    )]
    private static partial Regex ApprovePattern();

    [GeneratedRegex(
        @"^(YES|हाँ|हां|होय)\s+#?([0-9]{1,4})(?:\s+V(?:ERSION)?\s*([0-9]{1,4}))?$",
        RegexOptions.CultureInvariant
    )]
    private static partial Regex ConfirmPattern();

    // A contract or a payment is Tier 4 (ADR-023): never decided on WhatsApp, so these exact short requests get the secure link.
    [GeneratedRegex(
        @"^(?:(?:APPROVE|ACCEPT|SIGN|CONFIRM)\s+(?:THE\s+|MY\s+|THIS\s+)?(?:CONTRACT|PAYMENT)|PAY(?:\s+NOW)?|PAYMENT|MAKE\s+(?:A\s+)?PAYMENT)$",
        RegexOptions.CultureInvariant
    )]
    private static partial Regex SecureOnlyPattern();

    // Pausing, resuming and ending the employment change what the customer owes or is owed, so they are decided in the secure portal; the request is still answered at once.
    [GeneratedRegex(
        @"^(?:PAUSE|PAUSE\s+(?:THE\s+|MY\s+)?(?:HIRE|EMPLOYMENT)|RESUME|RESUME\s+(?:THE\s+|MY\s+)?(?:HIRE|EMPLOYMENT)|END\s+(?:THE\s+|MY\s+)?(?:HIRE|EMPLOYMENT)|TERMINATE|CANCEL\s+(?:THE\s+|MY\s+)?(?:HIRE|EMPLOYMENT))$",
        RegexOptions.CultureInvariant
    )]
    private static partial Regex EmploymentControlPattern();

    // The documented control word for asking for help, like STOP and EMERGENCY STOP: that exact word and nothing else. It is a control the customer invokes, never an interpretation of what a
    // free-text message means (that is the professional's judgement, through the intelligence mesh).
    [GeneratedRegex(@"^ESCALATE$", RegexOptions.CultureInvariant)]
    private static partial Regex EscalatePattern();

    public static string LanguageOf(string text)
    {
        var devanagari = text.Any(character => character is >= '\u0900' and <= '\u097F');
        if (!devanagari)
            return "en";
        return MarathiWords.Any(word => text.Contains(word, StringComparison.Ordinal))
            ? "mr"
            : "hi";
    }

    private static string Normalize(string text) =>
        Regex
            .Replace(
                text.Trim()
                    .ToUpperInvariant()
                    .Replace("'", string.Empty)
                    .Replace("’", string.Empty),
                @"\s+",
                " "
            )
            .TrimEnd('?', '.', '!', ' ');

    /// <summary>A plan command, or null when the message is ordinary conversation or another command.</summary>
    public static PlanCommand? Parse(string text)
    {
        var normalized = Normalize(text);
        if (normalized.Length == 0 || normalized.Length > 40)
            return null;
        var language = LanguageOf(normalized);
        if (ApprovePattern().Match(normalized) is { Success: true } approve)
            return new PlanCommand(
                PlanCommandKind.Approve,
                language,
                int.Parse(approve.Groups[2].Value),
                approve.Groups[3].Success ? int.Parse(approve.Groups[3].Value) : null
            );
        if (ConfirmPattern().Match(normalized) is { Success: true } confirm)
            return new PlanCommand(
                PlanCommandKind.Confirm,
                language,
                int.Parse(confirm.Groups[2].Value),
                confirm.Groups[3].Success ? int.Parse(confirm.Groups[3].Value) : null
            );
        if (EmploymentControlPattern().IsMatch(normalized))
            return new PlanCommand(PlanCommandKind.EmploymentControl, language);
        if (EscalatePattern().IsMatch(normalized))
            return new PlanCommand(PlanCommandKind.Escalate, language);
        if (SecureOnlyPattern().IsMatch(normalized))
            return new PlanCommand(PlanCommandKind.SecureOnly, language);
        if (
            ShowWords.Contains(normalized)
            || normalized.Contains("STATUS", StringComparison.Ordinal)
            || normalized.Contains("PROGRESS", StringComparison.Ordinal)
            || normalized.Contains("NEXT ACTION", StringComparison.Ordinal)
        )
            return new PlanCommand(PlanCommandKind.Show, language);
        return null;
    }
}

/// <summary>
/// The plan on WhatsApp: read the same snapshot the web reads, and send the customer's decision back through the one
/// approve command with the version they were shown. WhatsApp phone identity is Tier 1 (a content item) or Tier 2 (a
/// month plan or campaign brief, after an explicit YES); everything higher stays on the web with a secure link.
/// </summary>
public sealed class WhatsAppPlanChannel(
    IOptions<WorkbenchOptions> options,
    AgentOperationService operation,
    IPlanChannelEnvironment environment,
    ILogger<WhatsAppPlanChannel> logger
) : IWhatsAppPlanChannel
{
    public const int MaximumReplyLength = 700;
    private const int ListLimit = 3;

    public async Task<PlanChannelReply?> HandleAsync(
        PlanChannelRequest request,
        CancellationToken ct
    )
    {
        if (!options.Value.Enabled)
            return null;
        WorkbenchContext? context = null;
        try
        {
            context = await environment.NarrowAsync(
                new WorkbenchContext(
                    request.TenantId,
                    request.RelationshipId,
                    request.ParticipantId.ToString("D"),
                    request.ParticipantId,
                    request.Role,
                    WorkbenchAudiences.FromRole(request.Role),
                    request.CorrelationId
                ),
                ct
            );
            var caller = new OperationCaller(
                request.TenantId,
                request.RelationshipId,
                request.ParticipantId,
                request.ParticipantId.ToString("D"),
                context.Audience,
                context
            );
            var language = request.Command.Language;
            // Employment control is answered before anything else and never depends on the plan snapshot, a model or professional work capacity.
            if (request.Command.Kind == PlanCommandKind.EmploymentControl)
                return Reply(
                    PlanText.EmploymentControl(language),
                    await LinkAsync(context, null, ct),
                    "SECURE_PORTAL_REQUIRED",
                    false
                );
            // Without the escalation service configured the request is still answered at once: it points to the portal and says nothing was raised.
            if (request.Command.Kind == PlanCommandKind.Escalate)
                return Reply(
                    PlanText.EscalationUnavailable(language),
                    await LinkAsync(context, null, ct),
                    "SECURE_PORTAL_REQUIRED",
                    false
                );
            var snapshot = await operation.GetPlanSnapshotAsync(caller, ct);
            if (!snapshot.Available)
                return null;
            return request.Command.Kind switch
            {
                PlanCommandKind.Show => await ShowAsync(context, snapshot, language, ct),
                PlanCommandKind.SecureOnly => Reply(
                    PlanText.SecureOnly(language),
                    await LinkAsync(context, null, ct),
                    "SECURE_PORTAL_REQUIRED",
                    false
                ),
                _ => await DecideAsync(request, caller, context, snapshot, ct),
            };
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger.LogWarning(
                "plan_whatsapp_unavailable relationship={RelationshipHash} reason={Reason}",
                OperationMetrics.RefOf(request.RelationshipId),
                exception.GetType().Name
            );
            var link = context is null ? null : await LinkAsync(context, null, ct);
            return Reply(PlanText.Unreadable(request.Command.Language), link, "ACCEPTED", false);
        }
    }

    private async Task<PlanChannelReply> ShowAsync(
        WorkbenchContext context,
        OperationPlanSnapshot snapshot,
        string language,
        CancellationToken ct
    )
    {
        var first = snapshot.Waiting.FirstOrDefault();
        var link = await LinkAsync(context, first?.ItemId, ct);
        if (snapshot.Stopped)
            return Reply(PlanText.Stopped(language), link, "SECURE_PORTAL_REQUIRED", false);
        if (!snapshot.ProfileReady)
            return Reply(PlanText.ProfileNeeded(language), link, "ACCEPTED", false);
        if (first is null)
            return Reply(PlanText.NothingWaiting(language), link, "ACCEPTED", false);
        var lines = snapshot
            .Waiting.Take(ListLimit)
            .Select(item => PlanText.Line(language, item))
            .ToList();
        var more = snapshot.WaitingCount - lines.Count;
        var text = string.Join(
            "\n",
            new[]
            {
                PlanText.Header(language, snapshot.WaitingCount),
                string.Join("\n", lines),
                more > 0 ? PlanText.More(language, more) : string.Empty,
                PlanText.ApproveHint(language, first.Number, first.VersionNo),
            }.Where(part => part.Length > 0)
        );
        return Reply(text, link, "ACCEPTED", false);
    }

    private async Task<PlanChannelReply> DecideAsync(
        PlanChannelRequest request,
        OperationCaller caller,
        WorkbenchContext context,
        OperationPlanSnapshot snapshot,
        CancellationToken ct
    )
    {
        var command = request.Command;
        var language = command.Language;
        var item = await operation.FindPlanItemAsync(caller, command.Number, ct);
        var link = await LinkAsync(context, item?.ItemId, ct);
        if (snapshot.Stopped)
            return Reply(PlanText.Stopped(language), link, "SECURE_PORTAL_REQUIRED", false);
        if (item is null)
            return Reply(PlanText.NotFound(language, command.Number), link, "ACCEPTED", false);
        if (item.State == OperationVocabulary.States.Approved)
            return Reply(PlanText.AlreadyApproved(language, item), link, "ACCEPTED", false);
        if (!item.NeedsApproval)
            return Reply(
                PlanText.NotWaiting(language, item),
                link,
                "SECURE_PORTAL_REQUIRED",
                false
            );
        if (command.Version is null)
            return Reply(PlanText.NameVersion(language, item), link, "ACCEPTED", false);
        if (command.Version != item.VersionNo)
            return Reply(PlanText.Stale(language, item), link, "ACCEPTED", false);
        var tier2 = item.Kind == OperationVocabulary.Kinds.PlanNode;
        if (tier2 && command.Kind == PlanCommandKind.Approve)
            return Reply(PlanText.AskYes(language, item), link, "CONFIRMATION_REQUIRED", true);
        if (tier2 && !request.ConfirmationPending)
            return Reply(PlanText.NoYesWaiting(language), link, "ACCEPTED", false);
        try
        {
            var decider = caller with
            {
                Actor = OperationPlanRules.Actor(
                    request.ParticipantId,
                    OperationPlanRules.WhatsAppChannel,
                    request.ProviderMessageId
                ),
            };
            var approved = await operation.ApproveAsync(
                decider,
                item.ItemId,
                item.VersionNo,
                null,
                ct
            );
            return Reply(
                PlanText.Approved(language, item.Number, item.Title, approved.ApprovedVersionNo),
                link,
                "ACCEPTED",
                false
            );
        }
        catch (AgentOperationException failure)
        {
            var current = await operation.FindPlanItemAsync(caller, command.Number, ct) ?? item;
            return failure.Code switch
            {
                AgentOperationCodes.Conflict => Reply(
                    PlanText.Stale(language, current),
                    link,
                    "ACCEPTED",
                    false
                ),
                AgentOperationCodes.Stopped => Reply(
                    PlanText.Stopped(language),
                    link,
                    "SECURE_PORTAL_REQUIRED",
                    false
                ),
                AgentOperationCodes.NotApproved => Reply(
                    PlanText.ChecksOpen(language),
                    link,
                    "SECURE_PORTAL_REQUIRED",
                    false
                ),
                _ => Reply(PlanText.NotAllowed(language), link, "SECURE_PORTAL_REQUIRED", false),
            };
        }
    }

    private async Task<string?> LinkAsync(
        WorkbenchContext context,
        Guid? itemId,
        CancellationToken ct
    )
    {
        try
        {
            return await environment.LinkAsync(context, itemId, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return null;
        }
    }

    private static PlanChannelReply Reply(
        string body,
        string? link,
        string status,
        bool awaitingConfirmation
    )
    {
        var tail = link is null ? string.Empty : $"\n{link}";
        var room = Math.Max(0, MaximumReplyLength - tail.Length);
        var text =
            (body.Length <= room ? body : body[..Math.Max(0, room - 1)].TrimEnd() + "…") + tail;
        return new PlanChannelReply(text, status, awaitingConfirmation);
    }
}

/// <summary>The words of every plan reply, in the three languages of the customer base. The keyword to type is always the Latin APPROVE.</summary>
internal static class PlanText
{
    private static string Pick(string language, string en, string hi, string mr) =>
        language switch
        {
            "hi" => hi,
            "mr" => mr,
            _ => en,
        };

    public static string Header(string language, int count) =>
        Pick(
            language,
            $"Your plan: {count} waiting for you.",
            $"आपकी योजना: {count} आपकी मंज़ूरी का इंतज़ार कर रहे हैं।",
            $"तुमची योजना: {count} तुमच्या मंजुरीची वाट पाहत आहेत."
        );

    public static string Line(string language, PlanSnapshotItem item) =>
        $"{item.Number}. {item.Title} (v{item.VersionNo}) - "
        + Pick(language, "needs approval", "मंज़ूरी चाहिए", "मंजुरी हवी");

    public static string More(string language, int count) =>
        Pick(language, $"and {count} more.", $"और {count} बाकी।", $"आणि {count} अजून.");

    public static string ApproveHint(string language, int number, int version) =>
        Pick(
            language,
            $"To approve, reply APPROVE {number} V{version}.",
            $"मंज़ूर करने के लिए लिखें: APPROVE {number} V{version}",
            $"मंजूर करण्यासाठी लिहा: APPROVE {number} V{version}"
        );

    public static string NothingWaiting(string language) =>
        Pick(
            language,
            "Nothing is waiting for your approval right now.",
            "अभी आपकी मंज़ूरी के लिए कुछ भी बाकी नहीं है।",
            "सध्या तुमच्या मंजुरीसाठी काहीही प्रलंबित नाही."
        );

    public static string ProfileNeeded(string language) =>
        Pick(
            language,
            "I need you to confirm your business profile before I can plan. Please do it in the workbench.",
            "योजना बनाने से पहले मुझे आपके व्यवसाय की प्रोफ़ाइल की पुष्टि चाहिए। कृपया वर्कबेंच में करें।",
            "योजना करण्यापूर्वी मला तुमच्या व्यवसाय प्रोफाइलची पुष्टी हवी आहे. कृपया वर्कबेंचमध्ये करा."
        );

    public static string Escalated(string language) =>
        Pick(
            language,
            "Your request for help is recorded and raised as an urgent alert in your account. It does not change any limit or approval, and no work is started by it. To stop all work at once, reply EMERGENCY STOP.",
            "आपकी मदद की माँग दर्ज हो गई है और आपके खाते में ज़रूरी अलर्ट के रूप में उठाई गई है। इससे कोई सीमा या मंज़ूरी नहीं बदलती और कोई काम शुरू नहीं होता। सब काम तुरंत रोकने के लिए लिखें: EMERGENCY STOP",
            "तुमची मदतीची विनंती नोंदवली आहे आणि तुमच्या खात्यात तातडीचा अलर्ट म्हणून उठवली आहे. यामुळे कोणतीही मर्यादा किंवा मंजुरी बदलत नाही आणि कोणतेही काम सुरू होत नाही. सर्व काम लगेच थांबवण्यासाठी लिहा: EMERGENCY STOP"
        );

    public static string EscalationUnavailable(string language) =>
        Pick(
            language,
            "Your request for help could not be raised from here. Nothing was changed. Please use the secure portal. To stop all work at once, reply EMERGENCY STOP.",
            "आपकी मदद की माँग यहाँ से दर्ज नहीं हो सकी। कुछ नहीं बदला। कृपया सुरक्षित पोर्टल का उपयोग करें। सब काम तुरंत रोकने के लिए लिखें: EMERGENCY STOP",
            "तुमची मदतीची विनंती येथून नोंदवता आली नाही. काहीही बदललेले नाही. कृपया सुरक्षित पोर्टल वापरा. सर्व काम लगेच थांबवण्यासाठी लिहा: EMERGENCY STOP"
        );

    public static string EmploymentControl(string language) =>
        Pick(
            language,
            "Pausing, resuming or ending the employment changes what you owe or are owed, so it is decided in the secure portal. Nothing was changed. To stop all work at once, reply EMERGENCY STOP; to stop messages from us, reply STOP.",
            "रोजगार को रोकना, फिर शुरू करना या ख़त्म करना आपके लेन-देन को बदलता है, इसलिए यह सुरक्षित पोर्टल में तय होता है। कुछ नहीं बदला। सब काम तुरंत रोकने के लिए लिखें: EMERGENCY STOP",
            "रोजगार थांबवणे, पुन्हा सुरू करणे किंवा संपवणे यामुळे देणे-घेणे बदलते, म्हणून ते सुरक्षित पोर्टलमध्ये ठरते. काहीही बदललेले नाही. सर्व काम लगेच थांबवण्यासाठी लिहा: EMERGENCY STOP"
        );

    public static string SecureOnly(string language) =>
        Pick(
            language,
            "A contract or a payment is never decided on WhatsApp. Nothing was changed. Review it and decide in the secure portal.",
            "अनुबंध या भुगतान का फ़ैसला WhatsApp पर कभी नहीं होता। कुछ भी बदला नहीं गया। सुरक्षित पोर्टल में देखें और तय करें।",
            "करार किंवा पैसे भरण्याचा निर्णय WhatsApp वर कधीही होत नाही. काहीही बदललेले नाही. सुरक्षित पोर्टलमध्ये पाहा आणि ठरवा."
        );

    public static string Stopped(string language) =>
        Pick(
            language,
            "This relationship is stopped, so nothing can be approved. Release it in the secure portal.",
            "यह संबंध रोका गया है, इसलिए कुछ भी मंज़ूर नहीं हो सकता। सुरक्षित पोर्टल में इसे फिर शुरू करें।",
            "हे नाते थांबवले आहे, त्यामुळे काहीही मंजूर करता येत नाही. सुरक्षित पोर्टलमध्ये ते पुन्हा सुरू करा."
        );

    public static string Unreadable(string language) =>
        Pick(
            language,
            "I could not read your plan just now. Nothing was changed. Try again in a minute, or open it here.",
            "मैं अभी आपकी योजना नहीं पढ़ पाया। कुछ भी बदला नहीं गया। एक मिनट बाद फिर कोशिश करें, या यहाँ खोलें।",
            "मला आत्ता तुमची योजना वाचता आली नाही. काहीही बदललेले नाही. एका मिनिटाने पुन्हा प्रयत्न करा, किंवा येथे उघडा."
        );

    public static string NotFound(string language, int number) =>
        Pick(
            language,
            $"I could not find item {number}. Send PLAN to see the numbers.",
            $"मुझे आइटम {number} नहीं मिला। नंबर देखने के लिए PLAN भेजें।",
            $"मला आयटम {number} सापडला नाही. क्रमांक पाहण्यासाठी PLAN पाठवा."
        );

    public static string AlreadyApproved(string language, PlanSnapshotItem item) =>
        Pick(
            language,
            $"{item.Number}. {item.Title} is already approved.",
            $"{item.Number}. {item.Title} पहले से मंज़ूर है।",
            $"{item.Number}. {item.Title} आधीच मंजूर आहे."
        );

    public static string NotWaiting(string language, PlanSnapshotItem item) =>
        Pick(
            language,
            $"{item.Number}. {item.Title} is not waiting for your approval. You can review it here.",
            $"{item.Number}. {item.Title} आपकी मंज़ूरी का इंतज़ार नहीं कर रहा। इसे यहाँ देखें।",
            $"{item.Number}. {item.Title} तुमच्या मंजुरीची वाट पाहत नाही. ते येथे पाहा."
        );

    public static string NameVersion(string language, PlanSnapshotItem item) =>
        Pick(
            language,
            $"Please name the version you approve. Now: {item.Number}. {item.Title} (v{item.VersionNo}) {item.Head} Reply APPROVE {item.Number} V{item.VersionNo}.",
            $"कृपया वह संस्करण बताएँ जिसे आप मंज़ूर करते हैं। अभी: {item.Number}. {item.Title} (v{item.VersionNo}) {item.Head} लिखें: APPROVE {item.Number} V{item.VersionNo}",
            $"कृपया तुम्ही मंजूर करत असलेली आवृत्ती सांगा. आत्ता: {item.Number}. {item.Title} (v{item.VersionNo}) {item.Head} लिहा: APPROVE {item.Number} V{item.VersionNo}"
        );

    public static string Stale(string language, PlanSnapshotItem item) =>
        Pick(
            language,
            $"Nothing was approved: that item changed. Now: {item.Number}. {item.Title} (v{item.VersionNo}) {item.Head} To approve this version reply APPROVE {item.Number} V{item.VersionNo}.",
            $"कुछ भी मंज़ूर नहीं हुआ: वह आइटम बदल गया है। अभी: {item.Number}. {item.Title} (v{item.VersionNo}) {item.Head} इस संस्करण को मंज़ूर करने के लिए लिखें: APPROVE {item.Number} V{item.VersionNo}",
            $"काहीही मंजूर झाले नाही: तो आयटम बदलला आहे. आत्ता: {item.Number}. {item.Title} (v{item.VersionNo}) {item.Head} ही आवृत्ती मंजूर करण्यासाठी लिहा: APPROVE {item.Number} V{item.VersionNo}"
        );

    public static string AskYes(string language, PlanSnapshotItem item) =>
        Pick(
            language,
            $"{item.Number}. {item.Title} (v{item.VersionNo}) is a larger plan item. Reply YES {item.Number} V{item.VersionNo} to confirm. Reply NO or ignore to cancel.",
            $"{item.Number}. {item.Title} (v{item.VersionNo}) एक बड़ा योजना आइटम है। पुष्टि के लिए लिखें: YES {item.Number} V{item.VersionNo}। रद्द करने के लिए NO लिखें या अनदेखा करें।",
            $"{item.Number}. {item.Title} (v{item.VersionNo}) हा मोठा योजना आयटम आहे. पुष्टीसाठी लिहा: YES {item.Number} V{item.VersionNo}. रद्द करण्यासाठी NO लिहा किंवा दुर्लक्ष करा."
        );

    public static string NoYesWaiting(string language) =>
        Pick(
            language,
            "No approval is waiting for a YES. Send PLAN to see what is waiting.",
            "किसी मंज़ूरी को YES का इंतज़ार नहीं है। क्या बाकी है देखने के लिए PLAN भेजें।",
            "कोणतीही मंजुरी YES ची वाट पाहत नाही. काय प्रलंबित आहे ते पाहण्यासाठी PLAN पाठवा."
        );

    public static string Approved(string language, int number, string title, int version) =>
        Pick(
            language,
            $"Approved: {number}. {title} (v{version}).",
            $"मंज़ूर हो गया: {number}. {title} (v{version})।",
            $"मंजूर झाले: {number}. {title} (v{version})."
        );

    public static string ChecksOpen(string language) =>
        Pick(
            language,
            "The checks on that draft have not all passed, so it cannot be approved yet. Open it here.",
            "उस ड्राफ़्ट की जाँच अभी पूरी नहीं हुई, इसलिए उसे अभी मंज़ूर नहीं किया जा सकता। इसे यहाँ खोलें।",
            "त्या मसुद्याच्या तपासण्या अजून पूर्ण झालेल्या नाहीत, त्यामुळे तो आत्ता मंजूर करता येत नाही. तो येथे उघडा."
        );

    public static string NotAllowed(string language) =>
        Pick(
            language,
            "That cannot be approved on WhatsApp. Nothing was changed. Continue in the secure portal.",
            "यह WhatsApp पर मंज़ूर नहीं हो सकता। कुछ भी बदला नहीं गया। सुरक्षित पोर्टल में जारी रखें।",
            "हे WhatsApp वर मंजूर करता येत नाही. काहीही बदललेले नाही. सुरक्षित पोर्टलमध्ये पुढे जा."
        );
}
