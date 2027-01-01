// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R020 (durable per-relationship message ordering)
// Constitutional basis: C-059 (Implementation Traceability)

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.TrialPlanner;

public enum TurnGate
{
    Granted,
    BusyHolder,
    BusyEarlier,
}

public sealed class TurnLeaseState
{
    public string Holder { get; set; } = string.Empty;
    public long Seq { get; set; }
    public DateTimeOffset Expires { get; set; }
}

public sealed class TurnOrderEntry
{
    public long Seq { get; set; }

    /// <summary>RUN (started, not finished), DONE (finished) or ABANDONED (its lease expired or it never arrived within the grace).</summary>
    public string State { get; set; } = "RUN";
    public string Holder { get; set; } = string.Empty;
}

/// <summary>
/// The order in which the messages of one relationship run, kept in the planner's own state row (key <c>turn_order</c>, no table of its own). The order key is the
/// message's acceptance sequence Business Platform already assigns; each message also names the message accepted just before it. A message starts only when the
/// one before it is DONE or ABANDONED, or when it has waited past the grace since the earlier one last showed any sign of life; a lease gives one message at a
/// time; the same execution asking again (a retry, a restart, a lost response) resumes its own place and never overtakes or repeats.
/// </summary>
public sealed class TurnOrderState
{
    public const int MaximumEntries = 12;
    public TurnLeaseState? Lease { get; set; }
    public List<TurnOrderEntry> Entries { get; set; } = [];
    public Dictionary<string, DateTimeOffset> FirstSeen { get; set; } = [];

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public static TurnOrderState Parse(string? text) =>
        string.IsNullOrWhiteSpace(text)
            ? new TurnOrderState()
            : JsonSerializer.Deserialize<TurnOrderState>(text, Json) ?? new TurnOrderState();

    public string ToJson() => JsonSerializer.Serialize(this, Json);

    private TurnOrderEntry? Find(long seq) => Entries.FirstOrDefault(entry => entry.Seq == seq);

    private bool Terminal(long seq) => Find(seq) is { State: "DONE" or "ABANDONED" };

    private void Mark(long seq, string state, string holder)
    {
        if (seq <= 0)
            return;
        var entry = Find(seq);
        if (entry is null)
            Entries.Add(entry = new TurnOrderEntry { Seq = seq });
        entry.State = state;
        if (holder.Length > 0)
            entry.Holder = holder;
        Entries = Entries.OrderByDescending(item => item.Seq).Take(MaximumEntries).ToList();
        while (FirstSeen.Count > MaximumEntries)
            FirstSeen.Remove(FirstSeen.OrderBy(item => item.Value).First().Key);
    }

    public TurnGate Acquire(
        string holder,
        long? sequence,
        long? previous,
        DateTimeOffset now,
        TimeSpan lifetime,
        TimeSpan grace
    )
    {
        if (Lease is { } current && current.Holder != holder)
        {
            if (current.Expires > now)
                return TurnGate.BusyHolder;
            // The earlier holder's lease ran out without a finish: its turn is recorded as abandoned.
            if (!Terminal(current.Seq))
                Mark(current.Seq, "ABANDONED", current.Holder);
            Lease = null;
        }
        if (Lease is { } mine && mine.Holder == holder)
        {
            mine.Expires = now + lifetime;
            return TurnGate.Granted;
        }
        if (sequence is not { } seq)
        {
            Lease = new TurnLeaseState { Holder = holder, Expires = now + lifetime };
            return TurnGate.Granted;
        }
        // This message's own place: asked again by its own execution, or already finished or abandoned (a replay), it is never held behind the earlier ones.
        var own = Find(seq);
        if (own is not null && (own.Holder == holder || own.State != "RUN"))
        {
            Lease = new TurnLeaseState
            {
                Holder = holder,
                Seq = seq,
                Expires = now + lifetime,
            };
            if (own.State == "RUN")
                Mark(seq, "RUN", holder);
            return TurnGate.Granted;
        }
        if (previous is { } before && !Terminal(before))
        {
            var key = seq.ToString(System.Globalization.CultureInfo.InvariantCulture);
            if (!FirstSeen.TryGetValue(key, out var since))
                FirstSeen[key] = since = now;
            if (now - since < grace)
                return TurnGate.BusyEarlier;
            Mark(before, "ABANDONED", string.Empty);
        }
        FirstSeen.Remove(seq.ToString(System.Globalization.CultureInfo.InvariantCulture));
        Lease = new TurnLeaseState
        {
            Holder = holder,
            Seq = seq,
            Expires = now + lifetime,
        };
        Mark(seq, "RUN", holder);
        return TurnGate.Granted;
    }

    /// <summary>Gives the lease up (only the holder can). A finished turn is DONE; a failed one keeps its place as RUN, for its own retry.</summary>
    public void Release(string holder, bool terminal)
    {
        if (Lease is not { } current || current.Holder != holder)
            return;
        if (terminal)
            Mark(current.Seq, "DONE", holder);
        Lease = null;
    }
}
