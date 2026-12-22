# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md
# Constitutional basis: C-059 (Implementation Traceability)
import pytest
from professional_evaluation.budget import OpeningBalanceUnconfirmed, SpendLedger
from professional_evaluation.cache import CacheKey, CacheRefusedError, ResultCache, is_final_evidence


def _key(**changes):
    fields = {
        "scenario_set_version": "v1",
        "scenario_digest": "s1",
        "input_digest": "i1",
        "prompt_digest": "p1",
        "model_id": "m",
        "provider": "prov",
        "seed": 7,
        "threshold_snapshot_digest": "t1",
        "chain_head": "h1",
        "binding": {"candidateCommit": "abc", "professionalId": "x"},
    }
    return CacheKey(**{**fields, **changes})


def _ledger(tmp_path):
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-22", statement="s")
    return ledger


def test_a_hit_needs_every_element_and_records_the_key_digest(tmp_path):
    cache, ledger, calls = ResultCache(), _ledger(tmp_path), []

    def run():
        calls.append(1)
        return {"passed": True}

    first = cache.get_or_run(_key(), "baselines", ledger, run)
    second = cache.get_or_run(_key(), "baselines", ledger, run)
    assert first["cacheHit"] is False and second["cacheHit"] is True and len(calls) == 1
    assert second["cacheKeyDigest"] == _key().digest()
    for change in ({"seed": 8}, {"chain_head": "h2"}, {"binding": {"candidateCommit": "abc", "professionalId": "y"}}):
        cache.get_or_run(_key(**change), "baselines", ledger, run)
    assert len(calls) == 4


def test_candidate_bound_stages_never_cross_candidates(tmp_path):
    cache = ResultCache()
    cache.put(_key(), "cd", {"passed": True})
    assert cache.lookup(_key(), "cd")["cacheHit"] is True
    other = _key(binding={"candidateCommit": "def"})
    assert cache.lookup(other, "cd") is None
    cache.put(_key(binding={}), "cd", {"passed": True})
    with pytest.raises(CacheRefusedError):
        cache.lookup(_key(binding={}), "cd")


def test_final_evidence_is_never_taken_from_an_interim_entry():
    cache = ResultCache()
    cache.put(_key(), "cd", {"passed": True})
    with pytest.raises(CacheRefusedError):
        cache.lookup(_key(), "cf")
    assert not is_final_evidence("cd", "INTERIM") and not is_final_evidence("cf", "INTERIM")
    assert is_final_evidence("cf", "FULL")


def test_a_miss_is_a_live_call_and_is_refused_without_an_opening_balance(tmp_path):
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    with pytest.raises(OpeningBalanceUnconfirmed):
        ResultCache().get_or_run(_key(), "baselines", ledger, lambda: {"passed": True})
