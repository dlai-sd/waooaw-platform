// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1, P4.2 (WC229-R017, WC229-R018: a daily observation reaches the ledger through the platform, with its window and population)
// Constitutional basis: C-049, C-059, C-063, ADR-046
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>
/// One measured value the Professional Runtime's observation gateway read from a source, for one window. The body names no derivation: the route records it as the
/// platform's own observation (INDEPENDENT), never as an agent statement, because the value came from the observation gateway and not from a skill. The tenant and
/// relationship are not here at all: they come from the signed envelope.
/// </summary>
public sealed record ObservationResultInput(
    string EventId,
    long Sequence,
    string Source,
    string Metric,
    decimal Value,
    string Unit,
    string Population,
    DateTimeOffset WindowStart,
    DateTimeOffset WindowEnd,
    string EvidenceId
);

/// <summary>
/// Turns an observation result into the platform event the ledger already understands, refusing anything that is not a closed, comparable, idempotent observation.
/// Failure cases (specified before the code): a malformed name or id, a non-positive sequence, an unreasonable value, a window that is empty, longer than 31 days,
/// in the future or older than 400 days, and a missing receipt reference are all refused with a closed code and record nothing.
/// </summary>
public static partial class ObservationResultIntake
{
    public const string Invalid = "OBSERVATION_RESULT_INVALID";
    private const decimal Limit = 1_000_000_000_000m;

    [GeneratedRegex("^[a-z][a-z0-9_]{2,63}$")]
    private static partial Regex Name();

    [GeneratedRegex("^[a-z][a-z0-9_.]{2,63}$")]
    private static partial Regex SourceName();

    [GeneratedRegex("^[A-Za-z][A-Za-z0-9_ ]{0,31}$")]
    private static partial Regex Label();

    [GeneratedRegex("^[A-Za-z0-9][A-Za-z0-9_.:-]{7,127}$")]
    private static partial Regex Id();

    public static string? Refusal(ObservationResultInput input, DateTimeOffset now)
    {
        if (
            !Id().IsMatch(input.EventId)
            || !Id().IsMatch(input.EvidenceId)
            || !SourceName().IsMatch(input.Source)
            || !Name().IsMatch(input.Metric)
            || !Label().IsMatch(input.Unit)
            || !Label().IsMatch(input.Population)
            || input.Sequence < 1
            || input.Value is < -Limit or > Limit
        )
            return Invalid;
        var length = input.WindowEnd - input.WindowStart;
        if (
            length <= TimeSpan.Zero
            || length > TimeSpan.FromDays(31)
            || input.WindowEnd > now.AddMinutes(5)
            || input.WindowStart < now.AddDays(-400)
        )
            return Invalid;
        return null;
    }

    public static PlatformResultEvent ToEvent(ObservationResultInput input) =>
        new(
            input.EventId,
            input.Sequence,
            ResultEventKinds.Measured,
            input.WindowEnd,
            "platform.observation:" + input.Source,
            "observation:" + input.Source,
            input.EvidenceId,
            ResultDerivations.Independent,
            input.Metric,
            input.Value,
            input.Unit,
            new MatchIdentity(
                null,
                null,
                input.Population,
                "observation:" + input.Source,
                input.WindowStart,
                input.WindowEnd,
                input.Metric,
                input.Unit
            )
        );
}
