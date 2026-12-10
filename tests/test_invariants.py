"""Property-style checks over the generated command files: whatever the input,
these must always hold."""
import os, glob
import pytest
from matching_engine.engine import Engine
from matching_engine.models import Status
from matching_engine.parser import load_commands, load_securities

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(os.path.join(ROOT, "data", "orders_*.txt")))


@pytest.mark.parametrize("path", FILES)
def test_invariants(path):
    e = Engine(load_securities(os.path.join(ROOT, "data", "securities.csv")))
    e.run(load_commands(path))
    j = e.journal
    assert j.trades, "generator should produce trades"
    ids = [t.trade_id for t in j.trades]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
    # every trade is inside the band, and fills add up on both sides
    for t in j.trades:
        s = e.states[t.symbol].sec
        assert s.lower <= t.price <= s.upper and t.qty > 0 and t.qty % s.lot == 0
        assert t.buyer != t.seller                             # BR-17 never violated
    by_order = {}
    for t in j.trades:
        by_order[t.buy_order_id] = by_order.get(t.buy_order_id, 0) + t.qty
        by_order[t.sell_order_id] = by_order.get(t.sell_order_id, 0) + t.qty
    for oid, o in e.orders.items():
        assert o.filled == by_order.get(oid, 0)
        assert 0 <= o.filled <= o.qty or o.status is Status.REJECTED
        if o.status is Status.FILLED:
            assert o.filled == o.qty
        if o.status in (Status.CANCELLED, Status.REJECTED, Status.FILLED):
            assert not o.in_book
        assert o.otype is None or o.otype.value not in ("MARKET", "IOC") or not o.in_book
    # per-security book hygiene
    for st in e.states.values():
        bb, ba = st.bids.best_price(), st.asks.best_price()
        if not st.halted and bb is not None and ba is not None:
            assert bb < ba, f"crossed book on {st.sec.symbol}"
        for book in (st.bids, st.asks):
            for price, level in book.levels.items():
                assert st.sec.lower <= price <= st.sec.upper
                for o in level.values():
                    assert o.active and o.in_book and 0 < o.visible_rem <= o.remaining
        for o in st.held_sl:
            assert not o.in_book and o.active
    # buy qty == sell qty overall
    assert sum(t.qty for t in j.trades) == sum(by_order.values()) // 2


def test_generated_files_exercise_the_hard_rules():
    e = Engine(load_securities(os.path.join(ROOT, "data", "securities.csv")))
    for p in FILES:
        e.run(load_commands(p))
    text = " ".join(t for _, t in e.journal.events)
    for marker in ("CIRCUIT HALT", "SL TRIGGERED", "priority lost", "priority kept", "REJECTED R02"):
        assert marker in text, marker
    assert any(o.reason == "SELF_TRADE_PREVENTION" for o in e.orders.values())
