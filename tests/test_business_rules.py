"""One test group per business rule ID (see docs/design_document.pdf, BR register)."""
from decimal import Decimal
from matching_engine.models import Security
from matching_engine.money import to_paise
from .helpers import n, run, sec, status, trades

P = to_paise


# ---------------------------------------------------------------- BR-01 price-time priority
def test_br01_best_price_first():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "101.00"),
             n("09:15:01", "S2", "C2", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:02", "B1", "C3", "BUY", "LIMIT", 10, "101.00")])
    assert trades(e) == [("B1", "S2", P("100.50"), 10)]

def test_br01_earliest_timestamp_first_at_equal_price():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "S2", "C2", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:02", "B1", "C3", "BUY", "LIMIT", 10, "100.50")])
    assert trades(e) == [("B1", "S1", P("100.50"), 10)]

def test_br01_buy_side_priority():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 10, "99.00"),
             n("09:15:01", "B2", "C2", "BUY", "LIMIT", 10, "99.50"),
             n("09:15:02", "S1", "C3", "SELL", "LIMIT", 10, "99.00")])
    assert trades(e) == [("B2", "S1", P("99.50"), 10)]

# ---------------------------------------------------------------- BR-02 passive price
def test_br02_trade_price_is_resting_order_price_buyer_aggressive():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 10, "102.00")])
    assert trades(e)[0][2] == P("100.50")

def test_br02_trade_price_is_resting_order_price_seller_aggressive():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 10, "103.00"),
             n("09:15:01", "S1", "C2", "SELL", "LIMIT", 10, "101.00")])
    assert trades(e)[0][2] == P("103.00")

def test_br02_multiple_levels_each_at_own_price():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 5, "100.50"),
             n("09:15:01", "S2", "C2", "SELL", "LIMIT", 5, "100.75"),
             n("09:15:02", "B1", "C3", "BUY", "LIMIT", 10, "101.00")])
    assert trades(e) == [("B1", "S1", P("100.50"), 5), ("B1", "S2", P("100.75"), 5)]

# ---------------------------------------------------------------- BR-03 tick
def test_br03_tick_rejected():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 10, "100.03")])
    assert status(e, "B1") == ("REJECTED", 0, "R02_INVALID_TICK")
    assert e.states["ABC"].bids.is_empty()

def test_br03_subpaise_price_rejected():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 10, "100.025")])
    assert status(e, "B1")[2] == "R02_INVALID_TICK"

def test_br03_valid_tick_accepted():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 10, "100.05")])
    assert status(e, "B1")[0] == "NEW"

# ---------------------------------------------------------------- BR-04 lot
def test_br04_lot_rejected_and_accepted():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 15, "100.00", sym="LOT"),
             n("09:15:01", "B2", "C1", "BUY", "LIMIT", 20, "100.00", sym="LOT")])
    assert status(e, "B1")[2] == "R03_INVALID_LOT"
    assert status(e, "B2")[0] == "NEW"

# ---------------------------------------------------------------- BR-05 price band
def test_br05_band_boundaries_inclusive():
    e = run([n("09:15:00", "U", "C1", "BUY", "LIMIT", 1, "110.00"),     # exactly upper
             n("09:15:01", "U2", "C1", "BUY", "LIMIT", 1, "110.05"),
             n("09:15:02", "L", "C2", "SELL", "LIMIT", 1, "90.00", sym="TWO"),  # outside TWO band (98-102)
             n("09:15:03", "L2", "C2", "SELL", "LIMIT", 1, "89.95")])
    assert status(e, "U")[0] == "NEW"
    assert status(e, "U2") == ("REJECTED", 0, "R04_OUTSIDE_PRICE_BAND")
    assert status(e, "L")[2] == "R04_OUTSIDE_PRICE_BAND"
    assert status(e, "L2")[2] == "R04_OUTSIDE_PRICE_BAND"

def test_br05_lower_band_inclusive():
    e = run([n("09:15:02", "L", "C2", "SELL", "LIMIT", 1, "90.00"),
             n("09:15:03", "L2", "C2", "SELL", "LIMIT", 1, "89.95")])
    assert status(e, "L")[0] == "NEW" and status(e, "L2")[2] == "R04_OUTSIDE_PRICE_BAND"

def test_br05_rejected_order_is_never_queued():
    e = run([n("09:15:00", "U2", "C1", "BUY", "LIMIT", 1, "111.00")])
    assert e.states["ABC"].bids.is_empty()

def test_br05_per_security_band_pct():
    e = run([n("09:15:00", "A", "C1", "BUY", "LIMIT", 1, "102.00", sym="TWO"),
             n("09:15:01", "B", "C1", "BUY", "LIMIT", 1, "102.05", sym="TWO"),
             n("09:15:02", "C", "C1", "BUY", "LIMIT", 1, "120.00", sym="WIDE")])
    assert status(e, "A")[0] == "NEW" and status(e, "B")[2].startswith("R04")
    assert status(e, "C")[0] == "NEW"

def test_br05_band_rounded_inward_to_tick():
    s = Security("X", "X", P("33.33"), P("0.05"), Decimal("10"), 1)   # 36.663 / 29.997
    assert s.upper == P("36.65") and s.lower == P("30.00")

# ---------------------------------------------------------------- BR-06 circuit halt
def _upper_circuit():
    return run([n("09:30:00", "S1", "C1", "SELL", "LIMIT", 10, "110.00"),
                n("09:30:05", "B1", "C2", "BUY", "LIMIT", 20, "110.00")])

def test_br06_trade_at_upper_band_halts_and_remainder_rests():
    e = _upper_circuit()
    st = e.states["ABC"]
    assert trades(e) == [("B1", "S1", P("110.00"), 10)]
    assert st.halted and st.halt_until == 9 * 3600 + 30 * 60 + 5 + 900
    assert status(e, "B1") == ("PARTIALLY_FILLED", 10, "")
    assert st.bids.depth() == [(P("110.00"), 10, 1)]          # remainder rests

def test_br06_midorder_halt_stops_further_matching():
    e = run([n("09:30:00", "S1", "C1", "SELL", "LIMIT", 10, "110.00"),
             n("09:30:01", "S2", "C2", "SELL", "LIMIT", 10, "110.00"),
             n("09:30:05", "B1", "C3", "BUY", "LIMIT", 20, "110.00")])
    # first fill is at the band -> halt; second resting sell must NOT be consumed
    assert len(e.journal.trades) == 1 and status(e, "S2")[1] == 0

def test_br06_lower_band_also_halts():
    e = run([n("09:30:00", "B1", "C1", "BUY", "LIMIT", 5, "90.00"),
             n("09:30:01", "S1", "C2", "SELL", "LIMIT", 5, "90.00")])
    assert e.states["ABC"].halted

def test_br06_no_matching_during_halt():
    e = _upper_circuit()
    e.run(__import__("matching_engine.parser", fromlist=["x"]).parse_commands(
        [n("09:31:00", "S2", "C3", "SELL", "LIMIT", 5, "109.00")]))
    assert len(e.journal.trades) == 1                           # S2 rests against crossing bid
    assert status(e, "S2")[0] == "NEW"

def test_br06_market_and_ioc_cancelled_during_halt():
    e = _upper_circuit()
    from matching_engine.parser import parse_commands
    e.run(parse_commands([n("09:31:00", "M1", "C3", "SELL", "MARKET", 5),
                          n("09:31:01", "I1", "C4", "SELL", "IOC", 5, "105.00")]))
    assert status(e, "M1") == ("CANCELLED", 0, "SECURITY_HALTED")
    assert status(e, "I1") == ("CANCELLED", 0, "SECURITY_HALTED")

def test_br06_orders_outside_band_still_rejected_in_halt():
    e = _upper_circuit()
    from matching_engine.parser import parse_commands
    e.run(parse_commands([n("09:31:00", "X", "C3", "BUY", "LIMIT", 5, "111.00")]))
    assert status(e, "X")[2] == "R04_OUTSIDE_PRICE_BAND"

# ---------------------------------------------------------------- BR-07 resumption
def test_br07_resume_after_15_min_uncrosses_from_book():
    from matching_engine.parser import parse_commands
    e = _upper_circuit()
    e.run(parse_commands([n("09:31:00", "S2", "C3", "SELL", "LIMIT", 5, "109.00"),
                          "DEPTH,09:44:59,ABC", "DEPTH,09:45:05,ABC"]))
    # at 09:44:59 still halted; at 09:45:05 (>= 09:45:05 resume) trade happened
    assert "HALTED" in e.journal.snapshots[0][1]
    assert trades(e)[1] == ("B1", "S2", P("110.00"), 5)          # older order (B1) is passive
    assert not e.states["ABC"].halted
    assert e.journal.trades[1].ts == 9 * 3600 + 45 * 60 + 5

def test_br07_no_rehalt_during_resume_uncross():
    from matching_engine.parser import parse_commands
    e = _upper_circuit()
    e.run(parse_commands([n("09:31:00", "S2", "C3", "SELL", "LIMIT", 5, "109.00"),
                          "DEPTH,09:46:00,ABC"]))
    assert not e.states["ABC"].halted and e.states["ABC"].halt_count == 1

# ---------------------------------------------------------------- BR-08 market protection
def _ladder():
    return [n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "101.00"),
            n("09:15:01", "S2", "C1", "SELL", "LIMIT", 10, "101.50"),
            n("09:15:02", "S3", "C1", "SELL", "LIMIT", 10, "102.05"),
            n("09:15:03", "S4", "C1", "SELL", "LIMIT", 10, "102.00")]

def test_br08_third_level_breaches_protection():
    e = run(_ladder()[:3] + [n("09:16:00", "M1", "C2", "BUY", "MARKET", 30)])
    assert trades(e) == [("M1", "S1", P("101.00"), 10), ("M1", "S2", P("101.50"), 10)]
    assert status(e, "M1") == ("CANCELLED", 20, "MARKET_REMAINDER_CANCELLED")

def test_br08_exactly_two_percent_is_allowed():
    e = run(_ladder() + [n("09:16:00", "M1", "C2", "BUY", "MARKET", 40)])
    assert status(e, "M1")[1] == 30                     # 102.00 allowed, 102.05 not
    assert ("M1", "S4", P("102.00"), 10) in trades(e)

def test_br08_sell_side_protection():
    e = run([n("09:15:00", "B1", "C1", "BUY", "LIMIT", 10, "99.00"),
             n("09:15:01", "B2", "C1", "BUY", "LIMIT", 10, "97.90"),
             n("09:16:00", "M1", "C2", "SELL", "MARKET", 20)])
    assert trades(e) == [("B1", "M1", P("99.00"), 10)]
    assert status(e, "M1")[0] == "CANCELLED"

# ---------------------------------------------------------------- BR-09 market, empty book
def test_br09_market_empty_book_cancelled_immediately():
    e = run([n("09:15:00", "M1", "C1", "BUY", "MARKET", 10)])
    assert status(e, "M1") == ("CANCELLED", 0, "MARKET_NO_LIQUIDITY")
    assert e.states["ABC"].bids.is_empty()

def test_br09_market_never_rests():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 5, "100.50"),
             n("09:15:01", "M1", "C2", "BUY", "MARKET", 10)])
    assert status(e, "M1") == ("CANCELLED", 5, "MARKET_REMAINDER_CANCELLED")
    assert e.states["ABC"].bids.is_empty()

# ---------------------------------------------------------------- BR-10 IOC
def test_br10_ioc_partial_then_cancel_never_rests():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "I1", "C2", "BUY", "IOC", 25, "100.50")])
    assert trades(e) == [("I1", "S1", P("100.50"), 10)]
    assert status(e, "I1") == ("CANCELLED", 10, "IOC_REMAINDER_CANCELLED")
    assert e.states["ABC"].bids.is_empty()

def test_br10_ioc_respects_limit():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "101.00"),
             n("09:15:01", "I1", "C2", "BUY", "IOC", 10, "100.50")])
    assert trades(e) == [] and status(e, "I1")[0] == "CANCELLED"

# ---------------------------------------------------------------- BR-11 / 12 / 13 stop loss
def test_br11_sl_trigger_relation_validated():
    e = run([n("09:15:00", "A", "C1", "BUY", "SL", 5, "100.00", "101.00"),
             n("09:15:01", "B", "C1", "SELL", "SL", 5, "100.00", "99.00"),
             n("09:15:02", "C", "C1", "BUY", "SL", 5, "101.00", "101.00"),
             n("09:15:03", "D", "C1", "SELL", "SL", 5, "99.00", "99.00")])
    assert status(e, "A")[2] == "R06_INVALID_SL_TRIGGER"
    assert status(e, "B")[2] == "R06_INVALID_SL_TRIGGER"
    assert status(e, "C")[0] == "NEW" and status(e, "D")[0] == "NEW"   # equality allowed

def test_br11_sl_held_outside_book():
    e = run([n("09:15:00", "A", "C1", "BUY", "SL", 5, "103.00", "102.00")])
    st = e.states["ABC"]
    assert st.bids.is_empty() and st.asks.is_empty() and len(st.held_sl) == 1

def test_br12_sl_triggers_and_gets_trigger_time():
    e = run([n("09:15:00", "SL1", "C9", "BUY", "SL", 5, "103.00", "101.00"),
             n("09:20:00", "S1", "C1", "SELL", "LIMIT", 1, "101.00"),
             n("09:20:07", "B1", "C2", "BUY", "LIMIT", 1, "101.00")])
    o = e.orders["SL1"]
    assert o.triggered and o.ts == 9 * 3600 + 20 * 60 + 7        # trigger time, NOT 09:15:00
    assert e.states["ABC"].bids.depth() == [(P("103.00"), 5, 1)]  # rests as a limit order

def test_br12_sell_sl_triggers_when_ltp_falls():
    e = run([n("09:15:00", "SL1", "C9", "SELL", "SL", 5, "98.00", "99.00"),
             n("09:16:00", "B1", "C1", "BUY", "LIMIT", 1, "99.00"),
             n("09:16:01", "S1", "C2", "SELL", "LIMIT", 1, "99.00")])
    assert e.orders["SL1"].triggered

def test_br12_sl_not_triggered_if_ltp_not_crossed():
    e = run([n("09:15:00", "SL1", "C9", "BUY", "SL", 5, "103.00", "102.00"),
             n("09:16:00", "S1", "C1", "SELL", "LIMIT", 1, "101.00"),
             n("09:16:01", "B1", "C2", "BUY", "LIMIT", 1, "101.00")])
    assert not e.orders["SL1"].triggered

def test_br13_cascade_order():
    e = run([
        n("09:00:00", "SL1", "X1", "BUY", "SL", 1, "101.50", "101.00"),   # entered first
        n("09:00:01", "SL2", "X2", "BUY", "SL", 1, "101.50", "101.00"),
        n("09:00:02", "SL3", "X3", "BUY", "SL", 1, "102.00", "101.50"),   # fired by SL1's trade
        n("09:01:00", "A1", "Y1", "SELL", "LIMIT", 1, "101.00"),
        n("09:01:01", "A2", "Y2", "SELL", "LIMIT", 1, "101.50"),
        n("09:01:02", "A3", "Y3", "SELL", "LIMIT", 1, "101.50"),
        n("09:01:03", "A4", "Y4", "SELL", "LIMIT", 1, "102.00"),
        n("09:02:00", "B1", "Z1", "BUY", "LIMIT", 1, "101.00")])
    assert trades(e) == [("B1", "A1", P("101.00"), 1),
                         ("SL1", "A2", P("101.50"), 1),      # entry order SL1 before SL2
                         ("SL2", "A3", P("101.50"), 1),      # queued earlier than SL3
                         ("SL3", "A4", P("102.00"), 1)]

# ---------------------------------------------------------------- BR-14 modification priority
def _two_asks():
    return [n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
            n("09:15:01", "S2", "C2", "SELL", "LIMIT", 10, "100.50")]

def test_br14_qty_decrease_keeps_priority():
    e = run(_two_asks() + ["MODIFY,09:15:02,S1,5,", n("09:15:03", "B1", "C3", "BUY", "LIMIT", 5, "100.50")])
    assert trades(e) == [("B1", "S1", P("100.50"), 5)]

def test_br14_qty_increase_loses_priority():
    e = run(_two_asks() + ["MODIFY,09:15:02,S1,20,", n("09:15:03", "B1", "C3", "BUY", "LIMIT", 5, "100.50")])
    assert trades(e) == [("B1", "S2", P("100.50"), 5)]

def test_br14_price_change_loses_priority_even_when_returning_to_same_price():
    e = run(_two_asks() + ["MODIFY,09:15:02,S1,,100.55", "MODIFY,09:15:03,S1,,100.50",
                           n("09:15:04", "B1", "C3", "BUY", "LIMIT", 5, "100.50")])
    assert trades(e) == [("B1", "S2", P("100.50"), 5)]

def test_br14_modify_to_marketable_price_matches():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 10, "100.00"),
             "MODIFY,09:15:02,B1,,100.50"])
    assert trades(e) == [("B1", "S1", P("100.50"), 10)]

def test_br14_modify_partially_filled_qty_decrease():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 4, "100.50"),
             "MODIFY,09:15:02,S1,6,"])
    assert e.orders["S1"].remaining == 2
    assert e.states["ABC"].asks.depth() == [(P("100.50"), 2, 1)]

def test_br14_modify_validates_tick_and_band():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             "MODIFY,09:15:01,S1,,100.53", "MODIFY,09:15:02,S1,,120.00"])
    reasons = [t for _, t in e.journal.events]
    assert any("R02" in r for r in reasons) and any("R04" in r for r in reasons)
    assert e.orders["S1"].price == P("100.50")

# ---------------------------------------------------------------- BR-15 modify rejects
def test_br15_modify_filled_or_cancelled_rejected():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 10, "100.50"),
             n("09:15:02", "S2", "C1", "SELL", "LIMIT", 10, "105.00"),
             "CANCEL,09:15:03,S2", "MODIFY,09:15:04,S1,20,", "MODIFY,09:15:05,S2,20,"])
    assert sum("MODIFY REJECTED R10" in t for _, t in e.journal.events) == 2

def test_br15_modify_qty_not_above_filled_rejected():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 4, "100.50"),
             "MODIFY,09:15:02,S1,3,", "MODIFY,09:15:03,S1,4,"])
    assert sum("R11_QTY_BELOW_FILLED" in t for _, t in e.journal.events) == 2
    assert e.orders["S1"].qty == 10

def test_br15_modify_unknown_order():
    e = run(["MODIFY,09:15:00,NOPE,5,"])
    assert "R09_ORDER_NOT_FOUND" in e.journal.events[0][1]

# ---------------------------------------------------------------- BR-16 disclosed quantity
def test_br16_exactly_ten_percent_accepted_nine_rejected():
    e = run([n("09:15:00", "A", "C1", "SELL", "LIMIT", 100, "100.50", disc=10),
             n("09:15:01", "B", "C1", "SELL", "LIMIT", 100, "100.50", disc=9),
             n("09:15:02", "C", "C1", "SELL", "LIMIT", 100, "100.50", disc=101)])
    assert status(e, "A")[0] == "NEW"
    assert status(e, "B")[2] == "R07_INVALID_DISCLOSED_QTY"
    assert status(e, "C")[2] == "R07_INVALID_DISCLOSED_QTY"

def test_br16_depth_shows_only_disclosed_tranche():
    e = run([n("09:15:00", "A", "C1", "SELL", "LIMIT", 100, "100.50", disc=10)])
    assert e.states["ABC"].asks.depth() == [(P("100.50"), 10, 1)]

def test_br16_next_tranche_goes_to_back_of_queue():
    e = run([n("09:15:00", "ICE", "C1", "SELL", "LIMIT", 100, "100.50", disc=10),
             n("09:15:01", "S2", "C2", "SELL", "LIMIT", 5, "100.50"),
             n("09:15:02", "B1", "C3", "BUY", "LIMIT", 10, "100.50"),    # eats tranche 1
             n("09:15:03", "B2", "C4", "BUY", "LIMIT", 5, "100.50")])    # must hit S2 now
    assert trades(e) == [("B1", "ICE", P("100.50"), 10), ("B2", "S2", P("100.50"), 5)]
    assert status(e, "ICE") == ("PARTIALLY_FILLED", 10, "")

def test_br16_aggressor_consumes_multiple_tranches():
    e = run([n("09:15:00", "ICE", "C1", "SELL", "LIMIT", 100, "100.50", disc=10),
             n("09:15:01", "B1", "C3", "BUY", "LIMIT", 100, "100.50")])
    assert status(e, "B1")[0] == "FILLED" and status(e, "ICE")[0] == "FILLED"

# ---------------------------------------------------------------- BR-17 self trade prevention
def test_br17_incoming_cancelled_other_clients_untouched():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "S2", "C2", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:02", "B1", "C1", "BUY", "LIMIT", 10, "100.50")])
    assert trades(e) == []
    assert status(e, "B1") == ("CANCELLED", 0, "SELF_TRADE_PREVENTION")
    assert status(e, "S1")[0] == "NEW" and status(e, "S2")[0] == "NEW"

def test_br17_partial_fill_then_self_trade_cancels_remainder():
    e = run([n("09:15:00", "S2", "C2", "SELL", "LIMIT", 4, "100.50"),
             n("09:15:01", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:02", "B1", "C1", "BUY", "LIMIT", 10, "100.50")])
    assert trades(e) == [("B1", "S2", P("100.50"), 4)]
    assert status(e, "B1") == ("CANCELLED", 4, "SELF_TRADE_PREVENTION")

# ---------------------------------------------------------------- BR-18 / BR-19 lifecycle
def test_br18_state_machine():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50")])
    assert status(e, "S1")[0] == "NEW"
    from matching_engine.parser import parse_commands
    e.run(parse_commands([n("09:15:01", "B1", "C2", "BUY", "LIMIT", 4, "100.50")]))
    assert status(e, "S1")[0] == "PARTIALLY_FILLED"
    e.run(parse_commands([n("09:15:02", "B2", "C2", "BUY", "LIMIT", 6, "100.50")]))
    assert status(e, "S1")[0] == "FILLED"

def test_br19_cancel_partially_filled_cancels_only_remainder():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 4, "100.50"),
             "CANCEL,09:15:02,S1"])
    assert status(e, "S1") == ("CANCELLED", 4, "USER_CANCEL")
    assert e.states["ABC"].asks.is_empty()
    assert len(e.journal.trades) == 1

def test_br19_cancel_terminal_rejected_and_held_sl_cancel():
    e = run([n("09:15:00", "SL1", "C1", "BUY", "SL", 5, "103.00", "102.00"),
             "CANCEL,09:15:01,SL1", "CANCEL,09:15:02,SL1"])
    assert status(e, "SL1")[0] == "CANCELLED" and e.states["ABC"].held_sl == []
    assert "CANCEL REJECTED R10" in e.journal.events[-1][1]

# ---------------------------------------------------------------- BR-20 / BR-21 misc
def test_br20_validation_precedes_self_trade_and_matching():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C1", "BUY", "LIMIT", 10, "100.53")])
    assert status(e, "B1")[2] == "R02_INVALID_TICK"      # not SELF_TRADE

def test_br21_unknown_security_duplicate_and_bad_fields():
    e = run([n("09:15:00", "A", "C1", "BUY", "LIMIT", 10, "100.00", sym="NOPE"),
             n("09:15:01", "B", "C1", "BUY", "LIMIT", 10, "100.00"),
             n("09:15:02", "B", "C1", "BUY", "LIMIT", 10, "100.00"),
             n("09:15:03", "C", "C1", "HOLD", "LIMIT", 10, "100.00"),
             n("09:15:04", "D", "C1", "BUY", "LIMIT", 0, "100.00"),
             n("09:15:05", "E", "C1", "BUY", "LIMIT", 10, "")])
    assert status(e, "A")[2] == "R01_UNKNOWN_SECURITY"
    assert status(e, "C")[2] == "R13_INVALID_ORDER_FIELDS"
    assert status(e, "D")[2] == "R05_INVALID_QUANTITY"
    assert status(e, "E")[2] == "R12_MISSING_OR_INVALID_PRICE"
    assert any("R08_DUPLICATE_ORDER_ID" in t for _, t in e.journal.events)
    assert status(e, "B")[0] == "NEW"                    # original untouched

def test_trade_ids_sequential_and_counterparties():
    e = run([n("09:15:00", "S1", "C1", "SELL", "LIMIT", 10, "100.50"),
             n("09:15:01", "B1", "C2", "BUY", "LIMIT", 5, "100.50"),
             n("09:15:02", "B2", "C3", "BUY", "LIMIT", 5, "100.50")])
    t = e.journal.trades
    assert [x.trade_id for x in t] == ["T000001", "T000002"]
    assert (t[0].buyer, t[0].seller) == ("C2", "C1")
