// Implements: WC-134 R006/R007; runtime event payload boundary.
// constitutional_basis: C-023, C-059, C-063
using System.Text.Json;
using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class RuntimeEventPayloadTests
{
    private static RuntimeExecutionEventV1 Event(string type, JsonNode data) =>
        new(
            "1.0",
            "test",
            type,
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid(),
            1,
            DateTimeOffset.UtcNow,
            JsonSerializer.SerializeToElement(data)
        );

    public static IEnumerable<object[]> ValidPayloads()
    {
        foreach (var type in new[] { "execution.accepted", "processing.started", "heartbeat" })
            yield return [type, """{"serverTime":"2026-01-01T00:00:00Z"}"""];
        yield return ["response.delta", """{"contentIndex":0,"appendText":"","partial":true}"""];
        yield return ["response.system", """{"text":"Unavailable","code":"MODEL_UNAVAILABLE"}"""];
        yield return
        [
            "card.proposed",
            """{"schemaVersion":"1.0","cardType":"ACTION","cardId":"00000000-0000-0000-0000-000000000001","owner":"CUSTOMER","state":"DRAFT","effect":"review","data":{}}""",
        ];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_1","componentId":"induction.puzzle","componentKind":"PUZZLE","kindVersion":1,"data":{"phase":"OPEN"}},"fallback":[{"type":"TEXT","data":{"text":"2 of 12 pieces are in place."}}]}""",
        ];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_1","componentId":"induction.puzzle","componentKind":"PUZZLE","kindVersion":1,"data":{"phase":"OPEN"}},"fallback":[{"type":"TEXT","data":{"text":"2 of 12 pieces are in place."}}],"pieceStates":{"fee":{"state":"CONFIRMED","value":"About 800 rupees","basis":"STATED","evidenceRef":"turn_1:0","sourceKey":"STATED","pending":null,"asked":false},"site":{"state":"CHECK","value":"salon.example","basis":"STATED","evidenceRef":"turn_1:1","sourceKey":"CONFLICT","pending":{"value":"salon.example.in","evidenceRef":"obs_1","basis":"OBSERVED"},"asked":false},"name":"WAIT"}}""",
        ];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_goals_2","componentId":"OUR_GOALS","componentKind":"GOALS","kindVersion":1,"state":"DRAFT","data":{"stage":"CONFIRMED","goals":[{"goalId":"g_enquiries","locked":false}]}},"fallback":[{"type":"TEXT","data":{"text":"1 goal is confirmed."}}],"goalState":{"schemaVersion":"1.0","goals":{"g_enquiries":{"goalId":"g_enquiries","status":"CONFIRMED","amount":100}},"baselines":{},"awaiting":"PROFILE_AGREEMENT","profile":"OFFERED","reframed":[],"saidOnce":["ask:ask.profile"],"learned":[],"calibrationLog":[],"previewDrafts":{}}}""",
        ];
        yield return ["evidence.pending", """{"state":"PENDING"}"""];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_goals_1","componentId":"OUR_GOALS","componentKind":"GOALS","kindVersion":1,"state":"DRAFT","data":{"stage":"PROPOSED","goals":[{"goalId":"g_enquiries","locked":false}]}},"fallback":[{"type":"TEXT","data":{"text":"1 goal is proposed. Nothing is locked until we confirm."}}]}""",
        ];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_profile_1","componentId":"OUR_BUSINESS_PROFILE","componentKind":"PROFILE","kindVersion":1,"state":"WAITING_ON_YOU","data":{"state":"NOT_READY"}},"fallback":[{"type":"TEXT","data":{"text":"Our profile opens when it has what it needs."}}]}""",
        ];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_plan_1","componentId":"OUR_90_DAYS","componentKind":"PLAN","kindVersion":1,"state":"DRAFT","data":{"locked":false,"tracks":[]}},"fallback":[{"type":"TEXT","data":{"text":"A proposal, nothing is locked."}}]}""",
        ];
        yield return
        [
            "output.declared",
            """{"declaration":{"outputId":"out_preview_1","componentId":"OUR_FIRST_WEEK","componentKind":"PREVIEW","kindVersion":1,"state":"PREVIEW","data":{"published":false,"consumesUnit":false,"drafts":[]}},"fallback":[{"type":"TEXT","data":{"text":"Our first week is drafted as a preview."}}]}""",
        ];
        yield return
        [
            "evidence.recorded",
            """{"state":"RECORDED","evidenceRecordId":"00000000-0000-0000-0000-000000000001"}""",
        ];
        yield return ["reconciliation.required", """{"reason":"EVENT_GAP"}"""];
        yield return
        [
            "execution.completed",
            """{"state":"COMPLETED","completionReason":"COMPLETE","partial":false}""",
        ];
        yield return
        [
            "execution.failed",
            """{"state":"FAILED","completionReason":"PARTIAL_FAILURE","partial":true,"errorCode":null}""",
        ];
        yield return
        [
            "execution.cancelled",
            """{"state":"CANCELLED","completionReason":"CANCELLED","partial":false,"errorCode":"cancelled"}""",
        ];
        yield return
        [
            "execution.stopped",
            """{"state":"STOPPED","completionReason":"EMERGENCY_STOPPED","partial":false}""",
        ];
    }

    [Theory]
    [MemberData(nameof(ValidPayloads))]
    public void ValidPayloadIsAcceptedAndMissingFieldsAreRejected(string type, string json)
    {
        var data = JsonNode.Parse(json)!.AsObject();
        RuntimeEventStreamReader.ValidatePayload(Event(type, data));
        foreach (
            var field in data
                .Select(pair => pair.Key)
                .Where(key => key is not ("errorCode" or "pieceStates" or "goalState"))
                .ToArray()
        )
        {
            var changed = JsonNode.Parse(json)!.AsObject();
            changed.Remove(field);
            Assert.Throws<JsonException>(() =>
                RuntimeEventStreamReader.ValidatePayload(Event(type, changed))
            );
        }
    }

    [Theory]
    [InlineData("response.delta", """{"contentIndex":-1,"appendText":"x","partial":true}""")]
    [InlineData("response.delta", """{"contentIndex":0,"appendText":"x","partial":false}""")]
    [InlineData("response.system", """{"text":"","code":"MODEL_UNAVAILABLE"}""")]
    [InlineData("response.system", """{"text":"x","code":"OTHER"}""")]
    [InlineData(
        "card.proposed",
        """{"schemaVersion":"1.0","cardType":"ACTION","cardId":"00000000-0000-0000-0000-000000000000","owner":"CUSTOMER","state":"DRAFT","effect":"review","data":{}}"""
    )]
    [InlineData(
        "card.proposed",
        """{"schemaVersion":"1.0","cardType":"ACTION","cardId":"00000000-0000-0000-0000-000000000001","owner":"OTHER","state":"DRAFT","effect":"review","data":{}}"""
    )]
    [InlineData(
        "evidence.recorded",
        """{"state":"RECORDED","evidenceRecordId":"00000000-0000-0000-0000-000000000000"}"""
    )]
    [InlineData("reconciliation.required", """{"reason":"OTHER"}""")]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1,"actions":[]},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"OUR_GOALS","componentKind":"GOALS","kindVersion":1,"state":"DRAFT","data":{"goals":[{"goalId":"g_enquiries","locked":true}]}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"OUR_GOALS","componentKind":"GOALS","kindVersion":1,"state":"PREVIEW","data":{"goals":[]}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"OUR_GOALS","componentKind":"GOALS","kindVersion":1,"data":{"goals":[]}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_p","componentId":"OUR_90_DAYS","componentKind":"PLAN","kindVersion":1,"state":"DRAFT","data":{"locked":true}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_p","componentId":"OUR_90_DAYS","componentKind":"PLAN","kindVersion":1,"state":"DRAFT","data":{"locked":false,"actions":[]}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_v","componentId":"OUR_FIRST_WEEK","componentKind":"PREVIEW","kindVersion":1,"state":"PREVIEW","data":{"published":true,"consumesUnit":false}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_v","componentId":"OUR_FIRST_WEEK","componentKind":"PREVIEW","kindVersion":1,"state":"PREVIEW","data":{"published":false,"consumesUnit":true}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_v","componentId":"OUR_FIRST_WEEK","componentKind":"PREVIEW","kindVersion":1,"state":"DRAFT","data":{"published":false,"consumesUnit":false}},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_f","componentId":"OUR_BUSINESS_PROFILE","componentKind":"PROFILE","kindVersion":1,"state":"DRAFT","data":"not an object"},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"goalState":{"awaiting":"EVERYTHING"}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"goalState":{"profile":"DONE"}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"goalState":{"unexpected":1}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"goalState":{"saidOnce":["a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x","y"]}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_g","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"goalState":"not an object"}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"puzzle","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"BUTTON","data":{}}]}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"pieceStates":{"fee":{"state":"TOLD","basis":"GUESSED"}}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"pieceStates":{"fee":{"state":"TOLD","price":"1"}}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"pieceStates":{"fee":"a state word that is far too long"}}"""
    )]
    [InlineData(
        "output.declared",
        """{"declaration":{"outputId":"out_1","componentId":"c","componentKind":"PUZZLE","kindVersion":1},"fallback":[{"type":"TEXT","data":{"text":"x"}}],"pieceStates":{"bad id":"TOLD"}}"""
    )]
    [InlineData(
        "execution.completed",
        """{"state":"COMPLETED","completionReason":"COMPLETE","partial":false,"errorCode":123}"""
    )]
    [InlineData("heartbeat", """{"serverTime":"not-a-time"}""")]
    [InlineData("unknown", "{}")]
    public void RejectsWrongValuesAndUnknownEventTypes(string type, string json) =>
        Assert.Throws<JsonException>(() =>
            RuntimeEventStreamReader.ValidatePayload(Event(type, JsonNode.Parse(json)!))
        );

    [Fact]
    public void RejectsOversizedAndNullContainingText()
    {
        var oversized = new JsonObject
        {
            ["text"] = new string('x', 8001),
            ["code"] = "MODEL_UNAVAILABLE",
        };
        var embeddedNull = new JsonObject { ["text"] = "a\0b", ["code"] = "MODEL_UNAVAILABLE" };
        Assert.Throws<JsonException>(() =>
            RuntimeEventStreamReader.ValidatePayload(Event("response.system", oversized))
        );
        Assert.Throws<JsonException>(() =>
            RuntimeEventStreamReader.ValidatePayload(Event("response.system", embeddedNull))
        );
    }
}
