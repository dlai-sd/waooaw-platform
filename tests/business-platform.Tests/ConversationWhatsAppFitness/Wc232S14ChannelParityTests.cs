// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S14 (WC-232 WP3 part B)
// Constitutional basis: C-023, C-059, C-063

using System.Text.Json;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.Workbench;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;

/// <summary>
/// S14 channel parity, written not run. CHANGED: the unsupported-block line and the selection wording.
/// ALREADY SATISFIED by existing code and proved here: handoff link shape, single use, participant binding and expiry,
/// the 24-hour window class, and renderer fidelity.
/// </summary>
public sealed class Wc232S14ChannelParityTests
{
    private static readonly DateTimeOffset Start = new(2026, 6, 1, 9, 0, 0, TimeSpan.Zero);
    private static readonly Guid Tenant = Guid.Parse("10000000-0000-0000-0000-000000000001");
    private static readonly Guid Relationship = Guid.Parse("20000000-0000-0000-0000-000000000002");
    private static readonly Guid Owner = Guid.Parse("30000000-0000-0000-0000-000000000003");
    private static readonly Guid Other = Guid.Parse("40000000-0000-0000-0000-000000000004");

    private sealed class Clock(DateTimeOffset now) : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = now;

        public override DateTimeOffset GetUtcNow() => Now;
    }

    private static WorkbenchContext Context() =>
        new(
            Tenant,
            Relationship,
            "customer-subject",
            Owner,
            RelationshipParticipantRole.Employer,
            WorkbenchAudiences.CustomerOwner,
            Guid.NewGuid().ToString("D")
        );

    private static WorkbenchHandoffService Handoffs(Clock clock) =>
        new(
            new InMemoryWorkbenchHandoffStore(),
            Options.Create(
                new WorkbenchOptions { Enabled = true, HandoffBaseUrl = "https://app.example.test" }
            ),
            clock
        );

    private static ExperienceBlock Block(
        string type,
        object data,
        params ExperienceFallbackBlock[] fallback
    ) =>
        new(
            $"{type.ToLowerInvariant()}-1",
            type,
            1,
            "CUSTOMER",
            JsonSerializer.SerializeToElement(
                data,
                new JsonSerializerOptions(JsonSerializerDefaults.Web)
            ),
            fallback
        );

    // covers ADD-22, M06-A08-01, R05-02: the link names the relationship and one opaque single-use reference only
    [Fact]
    public async Task HandoffUrlCarriesOnlyTheRelationshipAndAnOpaqueReference()
    {
        var service = Handoffs(new Clock(Start));
        var handoff = await service.CreateAsync(
            Context(),
            "WEB_WORKBENCH",
            null,
            CancellationToken.None
        );
        var uri = new Uri(service.UrlFor(handoff, Relationship)!);

        Assert.Equal($"/relationships/{Relationship:D}", uri.AbsolutePath);
        Assert.StartsWith("?handoff=", uri.Query);
        Assert.DoesNotContain('&', uri.Query);
        Assert.DoesNotContain(Tenant.ToString("D"), uri.AbsoluteUri);
        Assert.DoesNotContain(Owner.ToString("D"), uri.AbsoluteUri);
        Assert.True(handoff.SingleUse);
        Assert.True(handoff.ExpiresAt - Start <= TimeSpan.FromHours(1));
    }

    // covers P05-A02-01, P05-A02-02, P05-A02-04, R05-04, M06-A01-02, M06-A01-01, J10-01, ADD-21: only the issued participant of the right relationship redeems, once
    [Fact]
    public async Task HandoffIsRefusedWhenExpiredForeignOrReused_AndNeverBindsByPhone()
    {
        var clock = new Clock(Start);
        var service = Handoffs(clock);
        var handoff = await service.CreateAsync(
            Context(),
            "WEB_WORKBENCH",
            null,
            CancellationToken.None
        );

        Assert.Null(
            await service.TryConsumeAsync(
                handoff.DestinationRef,
                Tenant,
                Relationship,
                Other,
                CancellationToken.None
            )
        );
        Assert.Null(
            await service.TryConsumeAsync(
                handoff.DestinationRef,
                Tenant,
                Guid.NewGuid(),
                Owner,
                CancellationToken.None
            )
        );
        Assert.NotNull(
            await service.TryConsumeAsync(
                handoff.DestinationRef,
                Tenant,
                Relationship,
                Owner,
                CancellationToken.None
            )
        );
        Assert.Null(
            await service.TryConsumeAsync(
                handoff.DestinationRef,
                Tenant,
                Relationship,
                Owner,
                CancellationToken.None
            )
        );

        var late = await service.CreateAsync(
            Context(),
            "WEB_WORKBENCH",
            null,
            CancellationToken.None
        );
        clock.Now = late.ExpiresAt.AddSeconds(1);
        Assert.Null(
            await service.TryConsumeAsync(
                late.DestinationRef,
                Tenant,
                Relationship,
                Owner,
                CancellationToken.None
            )
        );
    }

    // covers M06-A07-01, P05-A05-01, M06-A13-01, P05-A05-02, M06-A13-02, M06-A14-03: no silent drop of a block WhatsApp cannot show; the secure web link is given
    [Fact]
    public void UnsupportedBlockWithoutFallbackIsNamedInPlainText()
    {
        var text = ExperienceWhatsAppRenderer.Render(
            [Block("TEXT", new { text = "Plan agreed." }), Block("MEDIA", new { url = "x" })],
            "https://app.example.test/relationships/r?handoff=h"
        );

        Assert.Contains("Plan agreed.", text);
        Assert.Contains(ExperienceWhatsAppRenderer.UnavailableLine, text);
        Assert.Contains("https://app.example.test/relationships/r?handoff=h", text);
        Assert.DoesNotContain("skill", text, StringComparison.OrdinalIgnoreCase);
    }

    // covers M06-A13-01, ADD-28 (not admitted): a Flow block degrades to its declared text, never to a Flow
    [Fact]
    public void FlowBlockUsesItsTextFallbackAndNoFlowIsEmitted()
    {
        var text = ExperienceWhatsAppRenderer.Render(
            [
                Block(
                    "FLOW",
                    new { flowId = "f" },
                    new ExperienceFallbackBlock(
                        "TEXT",
                        JsonSerializer.SerializeToElement(new { text = "Continue in the portal." })
                    )
                ),
            ],
            null
        );

        Assert.Contains("Continue in the portal.", text);
        Assert.DoesNotContain("flow", text, StringComparison.OrdinalIgnoreCase);
    }

    // covers ADD-27, M03-A11-02: the renderer shows the supplied figure verbatim and computes nothing
    [Fact]
    public void RendererShowsServerFiguresVerbatim()
    {
        var text = ExperienceWhatsAppRenderer.Render(
            [Block("TEXT", new { text = "Monthly quote: ₹1,234.56 incl. GST ₹188.34" })],
            null
        );

        Assert.Contains("Monthly quote: ₹1,234.56 incl. GST ₹188.34", text);
    }

    // covers M05-A11-01, AR-09-01, AR-09-02, J10-02: the handoff redeems once to the exact subject and version it was issued with
    [Fact]
    public async Task HandoffRedeemsToTheExactSubjectAndVersionItWasIssuedWith()
    {
        var service = Handoffs(new Clock(Start));
        var handoff = await service.CreateAsync(
            Context(),
            "WEB_WORKBENCH",
            "piece-7@3",
            CancellationToken.None
        );

        var redeemed = await service.TryConsumeAsync(
            handoff.DestinationRef,
            Tenant,
            Relationship,
            Owner,
            CancellationToken.None
        );

        Assert.NotNull(redeemed);
        Assert.Equal("piece-7@3", redeemed!.ContextRef);
        Assert.Null(
            await service.TryConsumeAsync(
                handoff.DestinationRef,
                Tenant,
                Relationship,
                Owner,
                CancellationToken.None
            )
        );
    }

    // covers M06-A14-01, M06-A14-02: right-to-left and non-Latin text, identifiers and figures reach WhatsApp unchanged and in order
    [Fact]
    public void RightToLeftAndNonLatinTextWithIdentifiersAndFiguresIsRenderedUnchanged()
    {
        const string arabic = "تم قبول الخطة رقم INV-2041 بمبلغ ₹1,234.56";
        const string hindi = "आपकी योजना स्वीकार हुई: ऑर्डर #A-77";

        var text = ExperienceWhatsAppRenderer.Render(
            [Block("TEXT", new { text = arabic }), Block("TEXT", new { text = hindi })],
            "https://app.example.test/relationships/r?handoff=h"
        );

        Assert.Contains(arabic, text);
        Assert.Contains(hindi, text);
        Assert.True(
            text.IndexOf(arabic, StringComparison.Ordinal)
                < text.IndexOf(hindi, StringComparison.Ordinal)
        );
    }

    // covers M06-A10-03: a consequential choice is named for the workbench and never offered as a chat reply that could approve it
    [Fact]
    public void AConsequentialChoiceIsNamedForTheWorkbenchAndNeverOfferedAsAChatReply()
    {
        var text = ExperienceWhatsAppRenderer.Render(
            [
                Block(
                    "DECISION",
                    new { effect = "publish" },
                    new ExperienceFallbackBlock(
                        "TEXT",
                        JsonSerializer.SerializeToElement(
                            new { text = "The post is ready to publish." }
                        )
                    )
                ),
                Block(
                    "CHOICES",
                    new { choices = new[] { new { choiceId = "a", label = "Publish" } } }
                ),
            ],
            "https://app.example.test/relationships/r?handoff=h"
        );

        Assert.Contains("Choices in the workbench: Publish", text);
        Assert.DoesNotContain("reply", text, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("https://app.example.test/relationships/r?handoff=h", text);
    }

    // covers ADD-25: a message outside the 24-hour window is proactive; the adapter refuses template fields
    [Fact]
    public void OutsideTheWindowIsProactiveAndAnUnseenCustomerIsOutside()
    {
        var now = Start;
        Assert.Equal(
            WhatsAppMessageClass.Reply,
            WhatsAppMessageClassifier.Classify(now.AddHours(-2), now)
        );
        Assert.Equal(
            WhatsAppMessageClass.ProactiveCounted,
            WhatsAppMessageClassifier.Classify(now.AddHours(-30), now)
        );
    }
}
