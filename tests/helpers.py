from decimal import Decimal
from matching_engine.engine import Engine
from matching_engine.models import Security
from matching_engine.money import to_paise
from matching_engine.parser import parse_commands

def sec(sym, prev="100.00", band="10", lot=1):
    return Security(sym, sym, to_paise(prev), to_paise("0.05"), Decimal(band), lot)

DEFAULT = lambda: [sec("ABC"), sec("LOT", lot=10), sec("TWO", band="2"), sec("WIDE", band="20")]

def run(lines, secs=None):
    e = Engine(secs or DEFAULT())
    e.run(parse_commands(lines))
    return e

def n(ts, oid, cl, side, typ, qty, price="", trig="", disc="", sym="ABC"):
    return f"NEW,{ts},{oid},{cl},{sym},{side},{typ},{qty},{price},{trig},{disc}"

def status(e, oid):
    o = e.orders[oid]
    return o.status.value, o.filled, o.reason

def trades(e):
    return [(t.buy_order_id, t.sell_order_id, t.price, t.qty) for t in e.journal.trades]
