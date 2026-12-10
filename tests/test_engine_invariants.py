"""The silent-result check: for any fact sequence, nothing is dropped, ids are unique, the fold is deterministic and nothing is backdated (LEDGER-10; RES-1; O26)."""

from __future__ import annotations

import json
import random
from collections.abc import Callable
from datetime import timedelta
from fractions import Fraction

from fact_builder import T0, Facts, bu, cc, half, percent, run, signal, third, wire

from analyst.adapters.output.json import project
from analyst.domain.channel import DealEngine, Fact

TAGS = ("a_l_1", "b_s_2", "c_l_3")


def fact_pool(f: Facts) -> list[Callable[[int, str], Fact | None]]:
    """Fact makers over the three tags; each takes the message id and the tag and may decline (``None``)."""
    return [
        lambda m, t: f.announce(m, t, entry_price="1.5", takes=["2"], stop=cc("1"), kind="market", symbol=t[0].upper()),
        lambda m, t: f.announce(m, t, zones=["1.2", "1.0"], size=3, take_deferred=True, symbol=t[0].upper()),
        lambda m, t: f.change(m, t, prices=["1.1"], symbol=t[0].upper()),
        lambda m, t: f.cancel(m, t, symbol=t[0].upper()),
        lambda m, t: f.fill(m, t, price="1.5", symbol=t[0].upper()),
        lambda m, t: f.add(m, t, zones=["1.3"], size=2, symbol=t[0].upper()),
        lambda m, t: f.take(m, t, price="2", symbol=t[0].upper()),
        lambda m, t: f.take(m, t, price="2", share=third(), symbol=t[0].upper()),
        lambda m, t: f.take(m, t, price="2", manual=True, symbol=t[0].upper()),
        lambda m, t: f.plan(m, t, change="split", prices=["2.1", "2.2"], replaces="2", symbol=t[0].upper()),
        lambda m, t: f.plan(m, t, change="equal", prices=["2.3", "2.4"], symbol=t[0].upper()),
        lambda m, t: f.plan(m, t, change="raise", prices=["2.5"], replaces="2", symbol=t[0].upper()),
        lambda m, t: f.plan(m, t, change="cancel", replaces="2", symbol=t[0].upper()),
        lambda m, t: f.stop_set(m, t, stop=bu(), symbol=t[0].upper()),
        lambda m, t: f.stop_set(m, t, stop=cc("0.9"), symbol=t[0].upper()),
        lambda m, t: f.suppress(m, t, symbol=t[0].upper()),
        lambda m, t: f.exit(m, t, symbol=t[0].upper()),
        lambda m, t: f.exit(m, t, share=percent("50"), symbol=t[0].upper()),
        lambda m, t: f.stop_out(m, t, symbol=t[0].upper()),
        lambda m, t: f.commentary(m, t),
        lambda m, t: f.unhandled(m),
        lambda m, t: f.voice(m),
        lambda m, t: f.cancel(m, None, scope=f.scope("all_open_pendings", excludes=("commodities",))),
        lambda m, t: f.exit(m, None, side="long", scope=f.scope("all_open_longs", excludes=("x_l_9",))),
        lambda m, t: f.exit(m, None, scope=f.scope("listed_tags", tags=("a_l_1", "c_l_3"))),
    ]


def sequences(seed_count: int = 12, length: int = 30) -> list[list[Fact]]:
    """Deterministic pseudo-random sequences over the pool, tombstones and retractions included."""
    out: list[list[Fact]] = []
    for seed in range(seed_count):
        rng = random.Random(2026 + seed)
        f = Facts()
        facts: list[Fact] = []
        pool = fact_pool(f)
        for step in range(length):
            message_id = 1000 + step
            tag = TAGS[rng.randrange(len(TAGS))]
            roll = rng.random()
            if roll < 0.08 and facts:
                earlier = rng.choice([fact for fact in facts if fact.source.message_id < message_id])
                facts.append(f.deleted(earlier.source.message_id, minutes=step))
            elif roll < 0.14 and len(facts) > 2 and any(fact.deal for fact in facts):
                withdrawn = next(fact for fact in reversed(facts) if fact.deal)
                assert withdrawn.deal is not None
                facts.append(
                    f.retract(
                        message_id,
                        withdraws=withdrawn.source.message_id,
                        withdraws_deal=withdrawn.deal,
                        deal=withdrawn.deal,
                        minutes=step,
                        replacements=(f.take(message_id, withdrawn.deal, price="2", share=half(), minutes=step),),
                    )
                )
            else:
                made = pool[rng.randrange(len(pool))](message_id, tag)
                if made is not None:
                    facts.append(made)
        out.append(facts)
    return out


def test_every_fact_of_any_sequence_yields_at_least_one_result_ledger10() -> None:
    for facts in sequences():
        engine = DealEngine()
        for fact in facts:
            results = engine.apply(fact)
            assert results, f"fact {fact.id} yielded nothing"
            assert all(isinstance(result.event_id, str) and result.event_id for result in results)


def test_event_ids_are_unique_across_the_whole_stream_res1() -> None:
    for facts in sequences():
        engine = DealEngine()
        ids = [result.event_id for fact in facts for result in engine.apply(fact)]
        assert len(ids) == len(set(ids))
        for fact in facts:
            mine = [identifier for identifier in ids if identifier == fact.id or identifier.startswith(fact.id + "/")]
            assert mine, f"the results of {fact.id} carry its id"
        retraction_ids = [identifier for identifier in ids if "." in identifier.split("#", 1)[1]]
        assert all(identifier.count("/") <= 1 for identifier in retraction_ids)


def test_the_same_sequence_on_a_fresh_engine_yields_identical_results() -> None:
    for facts in sequences():
        first = [result for fact in facts for result in DealEngine().apply(fact)]
        second = [result for fact in facts for result in DealEngine().apply(fact)]
        assert first == second
        assert wire(first) == wire(second)
        assert [json.dumps(record, ensure_ascii=False) for record in wire(first)] == [json.dumps(record, ensure_ascii=False) for record in wire(second)]


def test_a_result_never_carries_a_time_later_than_its_facts_observed_time_o26() -> None:
    for facts in sequences():
        engine = DealEngine()
        for fact in facts:
            for result in engine.apply(fact):
                assert result.source.observed_at == fact.source.observed_at
                assert result.source.message_id == fact.source.message_id
                projected = project(result)
                assert projected["observed_at"] == fact.source.observed_at.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_results_are_immutable_values_and_the_engine_holds_the_state() -> None:
    f = Facts()
    engine = DealEngine()
    (result,) = engine.apply(f.announce(8700, "pepe_l_25", entry_price="0.006244", takes=["0.008815"], stop=cc("0.00372")))
    snapshot = engine.deals["pepe_l_25"]
    assert result.ledger_state == "announced" and snapshot.status == "announced"
    run(engine, f.cancel(8701, "pepe_l_25", minutes=1))
    assert result.ledger_state == "announced" and snapshot.status == "announced", "an emitted result and a taken snapshot are not retro-patched (RES-10)"
    assert engine.deals["pepe_l_25"].status == "withdrawn"


def test_a_message_may_yield_several_facts_whose_results_keep_the_messages_time_fact17() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8713, "xmr_l_2", entry_price="566.77", takes=["712.30"], stop=cc("400")))
    results = run(
        engine,
        f.take(8723, "xmr_l_2", price="712.30", share=percent("75"), minutes=1),
        f.stop_set(8723, "xmr_l_2", stop=bu(), minutes=1),
        f.announce(8723, "xmr_l_3", entry_price="511.40", takes=["663.90"], stop=cc("354.77"), minutes=1),
    )
    assert [result.event_id for result in results] == ["export:8723#0", "export:8723#1", "export:8723#2"]
    assert {result.source.observed_at for result in results} == {T0 + timedelta(minutes=1)}
    assert [wire([r])[0]["action"] for r in results] == ["take", "stop_set", "entry_deferred"]


def test_sizes_and_shares_are_exact_fractions_all_the_way_through() -> None:
    f = Facts()
    engine = DealEngine()
    run(engine, f.announce(8808, "hype_s_1", entry_price="26.42", takes=["21.17", "16.611", "15"], stop=cc("36.21"), kind="market", side="short", symbol="HYPE", size="1.5"))
    taken = signal(run(engine, f.take(8809, "hype_s_1", price="21.17", minutes=1, origin="text")))
    assert isinstance(taken.size_sp, Fraction) and taken.size_sp == Fraction(3, 2)
    assert taken.share is not None and taken.share.of_free_remaining == Fraction(1, 3)
    deal = engine.deals["hype_s_1"]
    assert deal.allocated == Fraction(3, 2) and deal.remaining == Fraction(2, 3)
    assert deal.position_sp == Fraction(1, 1), "1.5 × 2/3 = 1 exactly"
    assert [take.share for take in deal.takes] == [Fraction(1, 3)] * 3
