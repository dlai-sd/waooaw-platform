// Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md SD-26 (operator turn trace, R059)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.ProfessionalTrace;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc225TurnTraceTests
{
    private static FounderProfessionalTurnsController Controller(
        Wc225TurnStore store,
        ClaimsPrincipal user
    ) =>
        new(
            new ProfessionalTurnTraceService(store),
            NullLogger<FounderProfessionalTurnsController>.Instance
        )
        {
            ControllerContext = new ControllerContext
            {
                HttpContext = new DefaultHttpContext { User = user },
            },
        };

    private static ClaimsPrincipal Person(string? role)
    {
        Claim[] claims = role is null
            ? []
            :
            [
                new Claim("participant_id", Guid.NewGuid().ToString()),
                new Claim(ClaimTypes.Role, role),
            ];
        return new ClaimsPrincipal(new ClaimsIdentity(claims, role is null ? null : "test"));
    }

    private static (Wc225TurnStore Store, Guid Run) Stored(object? record = null)
    {
        var run = Guid.NewGuid();
        var store = new Wc225TurnStore();
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            0,
            record ?? Wc225Kit.TurnRecord("SOME_TYPE_A", Guid.NewGuid().ToString("D"), "fact_abc")
        );
        return (store, run);
    }

    [Fact]
    public async Task TheTraceAnswersTheTenOperatorQuestionsFromTheStoredTurn()
    {
        var (store, run) = Stored();

        var trace = await new ProfessionalTurnTraceService(store).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            default
        );

        Assert.NotNull(trace);
        Assert.Equal("1.0.0", trace.ProfessionalVersion.Version);
        Assert.Equal(Wc225Kit.Digest, trace.AdapterAndSkillVersions.AdapterDigest);
        Assert.Equal(["skill_a@1.0.0"], trace.AdapterAndSkillVersions.SkillVersions);
        Assert.Equal("model_y", trace.ModelRoute.Model);
        Assert.Equal(["fact_abc"], trace.ContextReferences);
        Assert.Equal("RUN_TOOL", trace.ProposedDecision.Action);
        Assert.Equal(Wc225Kit.Digest, trace.ProposedDecision.ProposalDigest);
        Assert.Equal("ALLOW", trace.CeVerdict);
        Assert.Equal(360, trace.WbeReservationAndMetering.EstimatePaise);
        Assert.Equal(120, trace.WbeReservationAndMetering.SettledPaise);
        Assert.Equal(["context.read"], trace.Executed.ToolsCalled);
        Assert.Equal("VERIFIED", trace.Verification);
        Assert.Equal("EXECUTED", trace.Reason.Outcome);
        Assert.True(trace.Reason.GateAccepted);
    }

    [Fact]
    public async Task EveryStepKeepsItsOwnIndexToolsAndOutcomeAndObjectToolRecordsAreRead()
    {
        var run = Guid.NewGuid();
        var store = new Wc225TurnStore();
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            0,
            new
            {
                action = "PROPOSE",
                capability = new { capabilityId = "cap_one" },
                toolsCalled = new object[] { new { tool = "observe.read", outcome = "OK" } },
                ceVerdict = "ALLOW",
                outcome = "EXECUTED",
            }
        );
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            1,
            new
            {
                action = "OBSERVE",
                capability = new { capabilityId = "cap_check" },
                toolsCalled = new[] { "verify.read" },
                outcome = "EMERGENCY_STOP",
                verdict = new
                {
                    verdict = "VERIFIED",
                    evidenceRefs = new[] { "ev_1" },
                    claimRef = "run:0:cap_one",
                    executionRef = "run:0",
                },
            }
        );

        var trace = await new ProfessionalTurnTraceService(store).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            default
        );

        Assert.Equal([0, 1], trace!.ExecutedSteps!.Select(step => step.StepIndex));
        Assert.Equal(["observe.read"], trace.ExecutedSteps![0].ToolsCalled);
        Assert.Equal("cap_check", trace.ExecutedSteps[1].CapabilityId);
        Assert.Equal("EMERGENCY_STOP", trace.ExecutedSteps[1].Outcome);
        Assert.Equal(1, trace.StopBoundaryIndex);
        var verdict = Assert.Single(trace.VerifierVerdicts!);
        Assert.Equal(("run:0:cap_one", "run:0"), (verdict.ClaimRef, verdict.ExecutionRef));
    }

    [Fact]
    public async Task NoFreeTextOrPiiEverReachesTheTrace()
    {
        var (store, run) = Stored(
            new
            {
                typeId = "SOME_TYPE_A",
                action = "Please call Asha Rao on +91 90000 00000 about the invoice",
                ceVerdict = "owner@example.test said hello",
                saw = new[]
                {
                    "fact_ok",
                    "my phone is 9000000000",
                    "asha@example.test",
                    "9000000000",
                },
                toolsCalled = new[] { "context.read", "free text with spaces" },
                gate = new
                {
                    accepted = false,
                    refusals = new[] { "NO_TEXT_ALLOWED", "a long sentence of customer words" },
                },
                reservation = new
                {
                    id = "customer wrote this",
                    estimatePaise = 5,
                    settledPaise = 0,
                },
            }
        );

        var trace = await new ProfessionalTurnTraceService(store).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            default
        );

        var json = JsonSerializer.Serialize(trace);
        Assert.DoesNotContain("Asha", json);
        Assert.DoesNotContain("example.test", json);
        Assert.DoesNotContain("9000000000", json);
        Assert.DoesNotContain("customer", json);
        Assert.Equal(["fact_ok"], trace!.ContextReferences);
        Assert.Equal(["NO_TEXT_ALLOWED"], trace.Reason.Refusals);
        Assert.Null(trace.WbeReservationAndMetering.Id);
        Assert.False(trace.Reason.GateAccepted);
    }

    [Fact]
    public async Task TheTraceCarriesLayerDigestsStepIndicesTheStopBoundaryAndVerdictSlotsAsIdsOnly()
    {
        var run = Guid.NewGuid();
        var store = new Wc225TurnStore();
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            0,
            new
            {
                typeId = "SOME_TYPE_A",
                outcome = "EXECUTED",
                binding = new
                {
                    promptLayerPins = new[]
                    {
                        new
                        {
                            name = "base",
                            version = "1",
                            digest = Wc225Kit.Digest,
                        },
                        new
                        {
                            name = "free text name",
                            version = "1",
                            digest = Wc225Kit.Digest,
                        },
                    },
                },
                verdict = new
                {
                    verdict = "VERIFIED",
                    evidenceRefs = new[] { "ev_1", "customer words here" },
                    noteDigest = Wc225Kit.Digest,
                },
            }
        );
        store.Add(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            1,
            new { typeId = "SOME_TYPE_A", outcome = "EMERGENCY_STOP" }
        );

        var trace = await new ProfessionalTurnTraceService(store).ReadAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            run,
            default
        );

        Assert.NotNull(trace);
        Assert.Equal(2, trace.Steps);
        Assert.Equal(1, trace.StopBoundaryIndex);
        var verdict = Assert.Single(trace.VerifierVerdicts!);
        Assert.Equal((0, "VERIFIED", Wc225Kit.Digest), (verdict.StepIndex, verdict.Verdict, verdict.NoteDigest));
        Assert.Equal(["ev_1"], verdict.EvidenceRefs);
        Assert.Equal("base", Assert.Single(trace.PromptLayers!).Name);
    }

    [Fact]
    public async Task OnlyASignedInFounderReadsTheTraceAndItNeedsItsOwnScope()
    {
        var (store, run) = Stored();
        var query =
            (Func<ClaimsPrincipal, Task<IActionResult>>)(
                user =>
                    Controller(store, user)
                        .GetAsync(run.ToString("D"), Wc225Kit.TenantA, Wc225Kit.Rel1, default)
            );

        Assert.Equal(401, Assert.IsType<ContentResult>(await query(Person(null))).StatusCode);
        Assert.Equal(403, Assert.IsType<ContentResult>(await query(Person("customer"))).StatusCode);
        Assert.IsType<OkObjectResult>(await query(Person(PlatformRoles.Founder)));
        var founder = Person(PlatformRoles.Founder);
        Assert.Equal(
            400,
            Assert
                .IsType<ContentResult>(
                    await Controller(store, founder)
                        .GetAsync(run.ToString("D"), null, Wc225Kit.Rel1, default)
                )
                .StatusCode
        );
        Assert.Equal(
            404,
            Assert
                .IsType<ContentResult>(
                    await Controller(store, founder)
                        .GetAsync(run.ToString("D"), Wc225Kit.TenantB, Wc225Kit.Rel1, default)
                )
                .StatusCode
        );
    }
}
