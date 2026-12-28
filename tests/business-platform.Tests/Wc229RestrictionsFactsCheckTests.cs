// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (professional restrictions enforced at approval and at execution)
// Constitutional basis: C-059

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229RestrictionsFactsCheckTests
{
    private static readonly Guid Tenant = Wc225Kit.TenantA;
    private static readonly Guid Relationship = Wc225Kit.Rel1;

    private const string Restrictions = """
        {"restrictions": [
          {"id": "OFFER_EFFECTIVE_CONTRIBUTION_NOT_POSITIVE", "kind": "arithmetic", "payloadType": "OFFER_STRUCTURE",
           "expression": [["+", {"effectivePrice": {"price": {"path": "priceRef.value"}, "discount": {"path": "discountValue"}, "unitFact": "figure.approved_discount"}}],
                          ["-", {"fact": "figure.variable_cost", "unit": "INR"}]],
           "fails": {"op": "<=", "value": 0}, "outcome": "HOLD", "code": "contribution_not_positive", "rule": "The offer does not cover what a sale costs you."},
          {"id": "CAMPAIGN_BUDGET_EXCEEDS_SPEND_CAP", "kind": "arithmetic", "payloadType": "CAMPAIGN_BRIEF_PLAN",
           "expression": [["+", {"path": "budgetFromOwner.value"}], ["-", {"fact": "figure.customer_spend_cap", "unit": "INR"}]],
           "fails": {"op": ">", "value": 0}, "outcome": "REFUSE", "code": "budget_exceeds_spend_cap"},
          {"id": "CUSTOMER_MESSAGE_NEEDS_CONSENT", "kind": "requiresField", "payloadType": "CUSTOMER_MESSAGE_DRAFT",
           "when": {"path": "consentPurpose", "in": ["reminder", "follow_up"]}, "path": "consentRef", "outcome": "REFUSE", "code": "consent_missing"}
        ]}
        """;

    private static (
        RestrictionsFactsCheck Check,
        InMemoryContextFactStore Store,
        ContextFactWriter Writer,
        Wc225Clock Clock
    ) Rig(DateTimeOffset now)
    {
        var store = new InMemoryContextFactStore();
        var clock = new Wc225Clock(now);
        return (
            new RestrictionsFactsCheck(store, clock),
            store,
            new ContextFactWriter(store, clock),
            clock
        );
    }

    private static PolicyRuleSet RuleSet(string body = Restrictions) =>
        new(
            "rules",
            "1",
            CounselStatuses.NotReviewed,
            JsonDocument.Parse(body).RootElement.Clone()
        );

    private static PolicyCheckRequest Request(string content) =>
        new(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            "digest",
            "req",
            "OFFER",
            "none",
            null,
            "en",
            "",
            null,
            null,
            null,
            Wc225Kit.Now,
            JsonDocument.Parse(content).RootElement.Clone()
        );

    private static Task Say(
        ContextFactWriter writer,
        string key,
        double value,
        string unit,
        DateTimeOffset at
    ) =>
        writer.RecordAsync(
            ContextWriter.OwnerChat,
            new ContextScope(Tenant, Relationship),
            key,
            ContextProvenance.Said,
            JsonSerializer.SerializeToElement(
                new
                {
                    value,
                    unit,
                    quote = "the owner's words",
                }
            ),
            $"conversation:{key}:{value}:{at.Ticks}",
            at
        );

    private const string Offer =
        """{"type": "OFFER_STRUCTURE", "priceRef": {"ref": "p", "value": 100}}""";

    [Fact]
    public async Task AnOfferThatDoesNotCoverTheStatedCostIsHeldAndTheSameOfferIsFineOnceTheCostIsLowerSoTheVerdictFollowsTheFacts()
    {
        var (check, _, writer, _) = Rig(Wc225Kit.Now);
        var rules = RuleSet();
        Assert.Equal(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(Offer), rules, default)).Verdict
        ); // no cost stated: unknown, nothing fires

        await Say(writer, "figure.variable_cost", 120, "INR", Wc225Kit.Now.AddHours(-3));
        var held = await check.CheckAsync(Request(Offer), rules, default);
        Assert.Equal(PolicyVerdict.HoldForOwner, held.Verdict);
        Assert.Contains(held.Findings, f => f.Code == "contribution_not_positive");

        await Say(writer, "figure.variable_cost", 40, "INR", Wc225Kit.Now.AddHours(-1)); // the owner later says it is lower: the later statement governs
        Assert.Equal(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(Offer), rules, default)).Verdict
        );

        await Say(writer, "figure.variable_cost", 150, "INR", Wc225Kit.Now.AddMinutes(-5)); // and later higher again: an approved proposal is now held at dispatch
        Assert.Equal(
            PolicyVerdict.HoldForOwner,
            (await check.CheckAsync(Request(Offer), rules, default)).Verdict
        );
    }

    [Fact]
    public async Task APercentageDiscountIsAppliedAsAPercentageAndADiscountWithoutAUnitIsNotEvaluated()
    {
        var (check, _, writer, _) = Rig(Wc225Kit.Now);
        await Say(writer, "figure.variable_cost", 90, "INR", Wc225Kit.Now.AddHours(-2));
        var discounted =
            """{"type": "OFFER_STRUCTURE", "priceRef": {"ref": "p", "value": 100}, "discountValue": 40}""";
        await Say(writer, "figure.approved_discount", 40, "PERCENT", Wc225Kit.Now.AddHours(-1));
        Assert.Equal(
            PolicyVerdict.HoldForOwner,
            (await check.CheckAsync(Request(discounted), RuleSet(), default)).Verdict
        ); // 60 left, cost 90

        var (other, _, otherWriter, _) = Rig(Wc225Kit.Now);
        await Say(otherWriter, "figure.variable_cost", 90, "INR", Wc225Kit.Now.AddHours(-2));
        Assert.Equal(
            PolicyVerdict.Allow,
            (await other.CheckAsync(Request(discounted), RuleSet(), default)).Verdict
        ); // no discount unit stated: not guessed
    }

    [Fact]
    public async Task SpendBeyondTheOwnersCapIsBlockedAndAReminderWithoutConsentIsBlocked()
    {
        var (check, _, writer, _) = Rig(Wc225Kit.Now);
        await Say(writer, "figure.customer_spend_cap", 5000, "INR", Wc225Kit.Now.AddHours(-1));
        var brief =
            """{"type": "CAMPAIGN_BRIEF_PLAN", "budgetFromOwner": {"value": 9000, "evidenceId": "e"}}""";
        Assert.Equal(
            PolicyVerdict.Block,
            (await check.CheckAsync(Request(brief), RuleSet(), default)).Verdict
        );
        var reminder =
            """{"type": "CUSTOMER_MESSAGE_DRAFT", "consentPurpose": "reminder", "consentRef": null}""";
        Assert.Equal(
            PolicyVerdict.Block,
            (await check.CheckAsync(Request(reminder), RuleSet(), default)).Verdict
        );
        var reply =
            """{"type": "CUSTOMER_MESSAGE_DRAFT", "consentPurpose": "reply_to_enquiry", "consentRef": null}""";
        Assert.Equal(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(reply), RuleSet(), default)).Verdict
        );
    }

    [Fact]
    public async Task AMandatoryPrerequisiteHoldsTheWorkUntilTheFactIsKnownAndAContradictoryFactIsAsUnknownAsNone()
    {
        const string rules = """
            {"restrictions": [
              {"id": "DISCOUNT_NEEDS_COST", "kind": "requiresFact", "necessity": "MANDATORY", "payloadType": "OFFER_STRUCTURE",
               "when": {"path": "discountValue", "exists": true}, "fact": "figure.variable_cost", "unit": "INR", "outcome": "HOLD", "code": "discount_without_known_cost"}
            ]}
            """;
        var discounted =
            """{"type": "OFFER_STRUCTURE", "priceRef": {"ref": "p", "value": 100}, "discountValue": 10}""";
        var (check, _, writer, _) = Rig(Wc225Kit.Now);

        Assert.Equal(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(Offer), RuleSet(rules), default)).Verdict
        ); // no discount: not a prerequisite here
        Assert.Equal(
            PolicyVerdict.HoldForOwner,
            (await check.CheckAsync(Request(discounted), RuleSet(rules), default)).Verdict
        );

        await Say(writer, "figure.variable_cost", 40, "INR", Wc225Kit.Now.AddHours(-1));
        Assert.Equal(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(discounted), RuleSet(rules), default)).Verdict
        );

        await Say(writer, "figure.variable_cost", 90, "INR", Wc225Kit.Now.AddHours(-1)); // a different figure at the same moment: contradictory
        Assert.Equal(
            PolicyVerdict.HoldForOwner,
            (await check.CheckAsync(Request(discounted), RuleSet(rules), default)).Verdict
        );

        var optional = rules.Replace("MANDATORY", "OPTIONAL");
        Assert.NotEqual(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(discounted), RuleSet(optional), default)).Verdict
        ); // not read as optional: malformed, so held
    }

    [Fact]
    public async Task ARuleSetWithNoRestrictionsPassesAndAMalformedRestrictionHoldsInsteadOfAllowing()
    {
        var (check, _, _, _) = Rig(Wc225Kit.Now);
        Assert.Equal(
            PolicyVerdict.Allow,
            (await check.CheckAsync(Request(Offer), RuleSet("{}"), default)).Verdict
        );
        var broken = RuleSet(
            """{"restrictions": [{"id": "X", "kind": "arithmetic", "expression": "nope", "fails": {"op": ">", "value": 0}, "outcome": "REFUSE"}]}"""
        );
        var outcome = await check.CheckAsync(Request(Offer), broken, default);
        Assert.NotEqual(PolicyVerdict.Allow, outcome.Verdict);
    }
}
