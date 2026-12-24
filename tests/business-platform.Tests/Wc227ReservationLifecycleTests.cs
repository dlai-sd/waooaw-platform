// Implements: architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md (WC227-R010, R025, R028; Founder review finding R01)
// Constitutional basis: C-059, C-063, C-091

using System.Security.Claims;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.ReservationLifecycle;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc227ReservationLifecycleTests
{
    private static readonly Guid TenantA = Guid.NewGuid();
    private static readonly Guid TenantB = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly DateTimeOffset Reserved = new(2026, 12, 25, 9, 0, 0, TimeSpan.Zero);

    private sealed class Store(params ReservationLifecycleRow[] rows) : IReservationLifecycleStore
    {
        public Task<ReservationLifecycleRow?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid reservationId,
            CancellationToken ct
        ) =>
            Task.FromResult(
                rows.FirstOrDefault(row =>
                    row.ReservationId == reservationId
                    && row.TenantId == tenantId
                    && row.RelationshipId == relationshipId
                )
            );
    }

    private static ReservationLifecycleRow Row(
        string state,
        long? actual = null,
        DateTimeOffset? settledAt = null,
        Guid? settlement = null,
        Guid? nonDispatch = null,
        Guid? id = null,
        Guid? tenant = null
    ) =>
        new(
            id ?? Guid.NewGuid(),
            tenant ?? TenantA,
            Relationship,
            "professional_reasoning_turn",
            state,
            70,
            actual,
            Reserved,
            settledAt,
            settlement,
            nonDispatch
        );

    private static ReservationLifecycleService Service(params ReservationLifecycleRow[] rows) =>
        new(new Store(rows));

    private static FounderReservationLifecycleController Controller(
        ReservationLifecycleService service,
        ClaimsPrincipal user
    ) =>
        new(service, NullLogger<FounderReservationLifecycleController>.Instance)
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

    [Fact]
    public async Task ASettledReservationProjectsReserveThenSettleWithTheMarkedUpPaiseAndEvidence()
    {
        var evidence = Guid.NewGuid();
        var row = Row("SETTLED", 60, Reserved.AddSeconds(3), evidence);

        var lifecycle = await Service(row).ReadAsync(TenantA, Relationship, row.ReservationId, default);

        Assert.NotNull(lifecycle);
        Assert.Equal(["RESERVE", "SETTLE"], lifecycle.Events.Select(e => e.Event));
        Assert.Equal(evidence, lifecycle.Events[1].EvidenceId);
        Assert.Equal(70, lifecycle.ReservedPaise);
        Assert.Equal(60, lifecycle.SettledPaise);
    }

    [Fact]
    public async Task AReleasedReservationProjectsReserveThenReleaseAndSettlesNothing()
    {
        var row = Row("RELEASED", 0, Reserved.AddSeconds(2), nonDispatch: Guid.NewGuid());

        var lifecycle = await Service(row).ReadAsync(TenantA, Relationship, row.ReservationId, default);

        Assert.Equal(["RESERVE", "RELEASE"], lifecycle!.Events.Select(e => e.Event));
        Assert.Equal(0, lifecycle.SettledPaise);
    }

    [Fact]
    public async Task AHeldReservationShowsOnlyReserve()
    {
        var row = Row("RESERVED");

        var lifecycle = await Service(row).ReadAsync(TenantA, Relationship, row.ReservationId, default);

        Assert.Equal(["RESERVE"], lifecycle!.Events.Select(e => e.Event));
    }

    [Theory]
    [InlineData("SETTLED", null, null, null)]
    [InlineData("SETTLED", 60L, null, null)]
    [InlineData("RELEASED", 0L, 2, null)]
    [InlineData("RESERVED", 5L, null, null)]
    [InlineData("OTHER", null, null, null)]
    public async Task ARowThatContradictsItsStateIsNeverProjected(
        string state,
        long? actual,
        int? settledAfterSeconds,
        long? ignored
    )
    {
        _ = ignored;
        var row = Row(
            state,
            actual,
            settledAfterSeconds is { } s ? Reserved.AddSeconds(s) : null,
            state == "SETTLED" && actual is not null ? Guid.NewGuid() : null
        );

        await Assert.ThrowsAsync<ReservationLifecycleContradictionException>(() =>
            Service(row).ReadAsync(TenantA, Relationship, row.ReservationId, default)
        );
    }

    [Fact]
    public async Task AnotherTenantsReservationAndAnUnknownIdAreBothNotFound()
    {
        var row = Row("RESERVED");
        var service = Service(row);

        Assert.Null(await service.ReadAsync(TenantB, Relationship, row.ReservationId, default));
        Assert.Null(await service.ReadAsync(TenantA, Relationship, Guid.NewGuid(), default));
    }

    [Fact]
    public async Task OnlyASignedInFounderReadsItAndItNeedsItsOwnScope()
    {
        var row = Row("SETTLED", 60, Reserved.AddSeconds(1), Guid.NewGuid());
        var service = Service(row);
        var id = row.ReservationId.ToString("D");

        Assert.Equal(
            401,
            Assert
                .IsType<ContentResult>(
                    await Controller(service, Person(null)).GetAsync(id, TenantA, Relationship, default)
                )
                .StatusCode
        );
        Assert.Equal(
            403,
            Assert
                .IsType<ContentResult>(
                    await Controller(service, Person("customer")).GetAsync(id, TenantA, Relationship, default)
                )
                .StatusCode
        );
        var founder = Person(PlatformRoles.Founder);
        Assert.IsType<OkObjectResult>(
            await Controller(service, founder).GetAsync(id, TenantA, Relationship, default)
        );
        Assert.Equal(
            400,
            Assert
                .IsType<ContentResult>(
                    await Controller(service, founder).GetAsync(id, null, Relationship, default)
                )
                .StatusCode
        );
        Assert.Equal(
            404,
            Assert
                .IsType<ContentResult>(
                    await Controller(service, founder).GetAsync(id, TenantB, Relationship, default)
                )
                .StatusCode
        );
    }

    [Fact]
    public async Task AContradictoryRowAnswersAFixedFiveHundredAndNoProjection()
    {
        var row = Row("SETTLED");
        var result = await Controller(Service(row), Person(PlatformRoles.Founder))
            .GetAsync(row.ReservationId.ToString("D"), TenantA, Relationship, default);

        Assert.Equal(500, Assert.IsType<ContentResult>(result).StatusCode);
    }
}
