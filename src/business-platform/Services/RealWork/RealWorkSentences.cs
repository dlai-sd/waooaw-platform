// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §5 F5, §9 GF-R012 (WC213-R066)
// Constitutional basis: C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.RealWork;

/// <summary>
/// One plain sentence per timeline event in the owner's language. The sentence is built here from the closed state and reason,
/// never from text an agent supplied. English is composed by the timeline service itself; this holds Hindi and Marathi.
/// </summary>
public static class RealWorkSentences
{
    public static string Compose(string language, string state, string? reason)
    {
        var marathi = language == Alerts.AlertBodyComposer.Marathi;
        var what = marathi ? "काम" : "कार्य";
        return (state, reason, marathi) switch
        {
            (_, TimelineReasons.UnknownOutcome, false) =>
                $"इस {what} का नतीजा अभी पता नहीं है। हम जाँच रहे हैं और इसे आँख मूँदकर दोबारा नहीं चलाएँगे।",
            (_, TimelineReasons.UnknownOutcome, true) =>
                $"या {what}चा निकाल अजून कळलेला नाही. आम्ही तपासत आहोत आणि ते आंधळेपणाने पुन्हा चालवणार नाही.",
            (_, TimelineReasons.AwaitingProviderProof, false) =>
                $"{what} स्वीकार हो गया है। यह तभी पूरा माना जाएगा जब प्रदाता पुष्टि करे।",
            (_, TimelineReasons.AwaitingProviderProof, true) =>
                $"{what} स्वीकारले गेले आहे. प्रदात्याने पुष्टी केल्यावरच ते पूर्ण मानले जाईल.",
            (TimelineStates.Halted, TimelineReasons.EmergencyStop, false) =>
                $"{what} को आपातकालीन रोक से रोका गया। बाद में आया कोई भी नतीजा केवल प्रमाण के रूप में रखा गया है।",
            (TimelineStates.Halted, TimelineReasons.EmergencyStop, true) =>
                $"{what} आणीबाणी थांबवण्याने थांबवले गेले. नंतर आलेला कोणताही निकाल फक्त पुरावा म्हणून ठेवला आहे.",
            (TimelineStates.Halted, TimelineReasons.Withdrawn, false) =>
                $"{what} वापस ले लिया गया और अब नहीं चलेगा।",
            (TimelineStates.Halted, TimelineReasons.Withdrawn, true) =>
                $"{what} मागे घेतले गेले आणि आता चालणार नाही.",
            (TimelineStates.Halted, TimelineReasons.ApprovalExpired, false) =>
                $"{what} की मंज़ूरी की अवधि खत्म हो गई, इसलिए कुछ नहीं चला। नई मंज़ूरी चाहिए।",
            (TimelineStates.Halted, TimelineReasons.ApprovalExpired, true) =>
                $"{what} च्या मंजुरीची मुदत संपली, त्यामुळे काहीही चालले नाही. नवी मंजुरी हवी आहे.",
            (TimelineStates.Approved, TimelineReasons.ScheduleMoved, false) =>
                $"{what} अगले अनुमत समय पर खिसका दिया गया। वह मंज़ूर रहता है और तभी चलेगा।",
            (TimelineStates.Approved, TimelineReasons.ScheduleMoved, true) =>
                $"{what} पुढच्या परवानगी असलेल्या वेळेवर हलवले गेले. ते मंजूर राहते आणि तेव्हाच चालेल.",
            (TimelineStates.Failed, TimelineReasons.ExecutionSlipped, false) =>
                $"{what} अपने समय पर नहीं चला और खुद दोबारा नहीं आज़माया जाएगा। कुछ भी दोहराया नहीं गया।",
            (TimelineStates.Failed, TimelineReasons.ExecutionSlipped, true) =>
                $"{what} आपल्या वेळी चालले नाही आणि ते स्वतःहून पुन्हा करून पाहिले जाणार नाही. काहीही पुन्हा केले गेले नाही.",
            (TimelineStates.Completed, TimelineReasons.Reconciled, false) =>
                $"बाद में जाँच हुई और {what} पूरा होने की पुष्टि हुई।",
            (TimelineStates.Completed, TimelineReasons.Reconciled, true) =>
                $"नंतर तपासणी झाली आणि {what} पूर्ण झाल्याची पुष्टी झाली.",
            (TimelineStates.Failed, TimelineReasons.Reconciled, false) =>
                $"बाद में जाँच हुई और {what} नहीं हुआ।",
            (TimelineStates.Failed, TimelineReasons.Reconciled, true) =>
                $"नंतर तपासणी झाली आणि {what} झाले नाही.",
            (TimelineStates.Proposed, _, false) => $"एजेंट ने एक {what} सुझाया।",
            (TimelineStates.Proposed, _, true) => $"एजंटने एक {what} सुचवले.",
            (TimelineStates.Approved, _, false) =>
                $"{what} को मंज़ूरी मिल गई है और वह चलने को तैयार है।",
            (TimelineStates.Approved, _, true) => $"{what} मंजूर झाले आहे आणि चालवायला तयार आहे.",
            (TimelineStates.Executing, _, false) => $"एजेंट {what} पर काम कर रहा है।",
            (TimelineStates.Executing, _, true) => $"एजंट {what} वर काम करत आहे.",
            (TimelineStates.Completed, _, false) => $"{what} पूरा हो गया।",
            (TimelineStates.Completed, _, true) => $"{what} पूर्ण झाले.",
            (TimelineStates.Failed, _, false) => $"{what} पूरा नहीं हो सका।",
            (TimelineStates.Failed, _, true) => $"{what} पूर्ण होऊ शकले नाही.",
            (_, _, false) => $"{what} रोक दिया गया।",
            _ => $"{what} थांबवले गेले.",
        };
    }
}
