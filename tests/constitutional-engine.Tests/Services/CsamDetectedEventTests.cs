// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, CE-3 (WC215-R014, WC215-R015)
// Constitutional basis: C-001, C-023, C-027, C-059, C-061

using System.Text.Json;
using Grpc.Core;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.ConstitutionalEngine.Data;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.EmergencyStop;
using Waooaw.ConstitutionalEngine.Evaluators;
using Waooaw.ConstitutionalEngine.Grpc;
using Waooaw.ConstitutionalEngine.Services;
using Waooaw.ConstitutionalEngine.Tests.Evaluators;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.Services;

/// <summary>The real service over three in-memory stores: the ledger, the stop store and the audit sink.</summary>
internal sealed class InMemoryEngine
{
    private sealed class Factory<T>(
        DbContextOptions<T> options,
        Func<DbContextOptions<T>, T> create
    ) : IDbContextFactory<T>
        where T : DbContext
    {
        public T CreateDbContext() => create(options);
    }

    private readonly IDbContextFactory<ConstitutionalDbContext> _ledger;
    private readonly IDbContextFactory<EmergencyStopDbContext> _stops;
    private readonly IDbContextFactory<AuditSinkDbContext> _sink;

    public InMemoryEngine()
    {
        _ledger = new Factory<ConstitutionalDbContext>(
            new DbContextOptionsBuilder<ConstitutionalDbContext>()
                .UseInMemoryDatabase(Guid.NewGuid().ToString())
                .Options,
            options => new ConstitutionalDbContext(options)
        );
        _stops = new Factory<EmergencyStopDbContext>(
            new DbContextOptionsBuilder<EmergencyStopDbContext>()
                .UseInMemoryDatabase(Guid.NewGuid().ToString())
                .Options,
            options => new EmergencyStopDbContext(options)
        );
        _sink = new Factory<AuditSinkDbContext>(
            new DbContextOptionsBuilder<AuditSinkDbContext>()
                .UseInMemoryDatabase(Guid.NewGuid().ToString())
                .Options,
            options => new AuditSinkDbContext(options)
        );
        Service = new ConstitutionalEngineService(
            new EvaluatorRegistry(
                Array.Empty<IClaimEvaluator>(),
                NullLogger<EvaluatorRegistry>.Instance
            ),
            NullLogger<ConstitutionalEngineService>.Instance,
            _ledger,
            _stops,
            null,
            _sink
        );
    }

    public ConstitutionalEngineService Service { get; }

    public Task<List<EvidenceRecord>> Evidence() =>
        Read(() => _ledger.CreateDbContext(), db => db.Set<EvidenceRecord>().ToListAsync());

    public Task<List<EmergencyStopEvent>> Stops() =>
        Read(() => _stops.CreateDbContext(), db => db.Set<EmergencyStopEvent>().ToListAsync());

    public Task<List<AuditSinkEvidenceRecord>> Sink() =>
        Read(() => _sink.CreateDbContext(), db => db.EvidenceRecords.ToListAsync());

    private static async Task<List<TRow>> Read<TContext, TRow>(
        Func<TContext> open,
        Func<TContext, Task<List<TRow>>> query
    )
        where TContext : DbContext
    {
        await using var db = open();
        return await query(db);
    }
}

/// <summary>CE-3: the reportable-class event is validated, recorded, audited and halts the relationship.</summary>
public sealed class CsamDetectedEventTests
{
    private const string ActionName = "CSAM_DETECTED";
    private static readonly string Hex1 = new('1', 64);
    private static readonly string Hex2 = new('2', 64);

    private static string Content(Action<Dictionary<string, object>>? change = null)
    {
        var content = new Dictionary<string, object>
        {
            ["verdictId"] = Guid.NewGuid(),
            ["scannerRuleSetVersion"] = "rules-2026.12",
            ["promptDigest"] = Hex1,
            ["assetDigest"] = Hex2,
            ["verdictClass"] = "REPORTABLE",
        };
        change?.Invoke(content);
        return JsonSerializer.Serialize(content);
    }

    private static RecordEvidenceRequest Request(
        Guid contract,
        string content,
        EvidenceState state = EvidenceState.Executed,
        string basis = "C-061; C-023"
    ) =>
        new()
        {
            ActionInstanceId = Guid.NewGuid().ToString("D"),
            ContractId = contract.ToString("D"),
            ProfessionalId = "DIGITAL_MARKETING",
            ActionType = ActionName,
            State = state,
            ExecutedContent = content,
            DecisionSpaceVersion = 1,
            ConstitutionalBasis = basis,
        };

    [Fact]
    public async Task AValidCsamDetectedEventRecordsEvidenceAndHaltsTheRelationship()
    {
        var engine = new InMemoryEngine();
        var tenant = Guid.NewGuid();
        var contract = Guid.NewGuid();
        var request = Request(contract, Content());

        var response = await engine.Service.RecordEvidence(
            request,
            FakeServerCallContext.Create(tenant.ToString("D"))
        );

        var evidence = Assert.Single(await engine.Evidence());
        Assert.Equal(evidence.Id.ToString(), response.EvidenceRecordId);
        Assert.Equal(ActionName, evidence.ActionType);
        Assert.Equal(EvidenceRecordState.Executed, evidence.State);
        Assert.Equal(tenant, evidence.TenantId);
        Assert.Equal(contract, evidence.ContractId);
        Assert.Equal(request.ExecutedContent, evidence.ExecutedContent);
        var sink = Assert.Single(await engine.Sink());
        Assert.Equal(ActionName, sink.ActionType);
        Assert.Equal("EXECUTED", sink.ExecutionStatus);
        Assert.Equal(tenant, sink.TenantId);
        Assert.Contains("C-061", sink.ConstitutionalBasis);
        var stop = Assert.Single(await engine.Stops());
        Assert.Equal(tenant, stop.TenantId);
        Assert.Equal(contract, stop.ContractId);
        Assert.Equal(ActionName, stop.StopSource);
    }

    [Theory]
    [InlineData("extra-key")]
    [InlineData("missing-key")]
    [InlineData("missing-basis")]
    [InlineData("wrong-basis-substring")]
    [InlineData("state-approved")]
    [InlineData("state-proposed")]
    [InlineData("oversize")]
    [InlineData("bad-class")]
    [InlineData("bad-prompt-digest")]
    [InlineData("bad-asset-digest")]
    [InlineData("bad-verdict-id")]
    [InlineData("long-rule-set")]
    [InlineData("non-string-value")]
    [InlineData("not-json")]
    [InlineData("proposed-differs")]
    public async Task AMalformedCsamDetectedEventIsRefusedAndStoresNothing(string defect)
    {
        var engine = new InMemoryEngine();
        var contract = Guid.NewGuid();
        var request = defect switch
        {
            "extra-key" => Request(
                contract,
                Content(c => c["assetUrl"] = "https://example.invalid/x")
            ),
            "missing-key" => Request(contract, Content(c => c.Remove("promptDigest"))),
            "missing-basis" => Request(contract, Content(), basis: "C-023; C-059"),
            "wrong-basis-substring" => Request(contract, Content(), basis: "C-0610"),
            "state-approved" => Request(contract, Content(), EvidenceState.Approved),
            "state-proposed" => Request(contract, Content(), EvidenceState.Proposed),
            "oversize" => Request(contract, Content() + new string(' ', 2100)),
            "bad-class" => Request(contract, Content(c => c["verdictClass"] = "ADVISORY")),
            "bad-prompt-digest" => Request(contract, Content(c => c["promptDigest"] = "ABC")),
            "bad-asset-digest" => Request(
                contract,
                Content(c => c["assetDigest"] = new string('G', 64))
            ),
            "bad-verdict-id" => Request(contract, Content(c => c["verdictId"] = "not-a-guid")),
            "long-rule-set" => Request(
                contract,
                Content(c => c["scannerRuleSetVersion"] = new string('v', 65))
            ),
            "non-string-value" => Request(contract, Content(c => c["verdictClass"] = 1)),
            "not-json" => Request(contract, "{"),
            "proposed-differs" => WithProposed(
                Request(contract, Content()),
                "{\"note\":\"other\"}"
            ),
            _ => throw new ArgumentOutOfRangeException(nameof(defect)),
        };

        var thrown = await Assert.ThrowsAsync<RpcException>(() =>
            engine.Service.RecordEvidence(
                request,
                FakeServerCallContext.Create(Guid.NewGuid().ToString("D"))
            )
        );

        Assert.Equal(StatusCode.InvalidArgument, thrown.StatusCode);
        Assert.Empty(await engine.Evidence());
        Assert.Empty(await engine.Sink());
        Assert.Empty(await engine.Stops());
    }

    private static RecordEvidenceRequest WithProposed(
        RecordEvidenceRequest request,
        string proposed
    )
    {
        request.ProposedContent = proposed;
        return request;
    }
}
