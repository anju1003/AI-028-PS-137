"""Output formatting.  OWNER: Ann Liya Santu
All formats live in this one file so they can be adapted to the official sample outputs
when they are released in Week 2."""
from __future__ import annotations
from .models import Status
from .money import fmt_price, fmt_ts


def trade_log(engine):
    rows = ["trade_id,time,symbol,price,qty,buy_order_id,sell_order_id,buyer_client,seller_client"]
    for t in engine.journal.trades:
        rows.append(f"{t.trade_id},{fmt_ts(t.ts)},{t.symbol},{fmt_price(t.price)},{t.qty},"
                    f"{t.buy_order_id},{t.sell_order_id},{t.buyer},{t.seller}")
    return "\n".join(rows)


def order_status(engine):
    rows = ["order_id,client_id,symbol,side,type,qty,price,filled_qty,cancelled_qty,status,reason"]
    for o in engine.orders.values():
        cancelled = o.qty - o.filled if o.status is Status.CANCELLED else 0
        rows.append(",".join(str(x) for x in (
            o.order_id, o.client_id, o.symbol, o.side.value if o.side else "",
            o.otype.value if o.otype else "", o.qty, fmt_price(o.price), o.filled,
            cancelled, o.status.value, o.reason)))
    return "\n".join(rows)


def ltp_report(engine):
    rows = ["symbol,ltp,state"]
    for sym, st in engine.states.items():
        state = f"HALTED_UNTIL_{fmt_ts(st.halt_until)}" if st.halted else "ACTIVE"
        rows.append(f"{sym},{fmt_price(st.ltp)},{state}")
    return "\n".join(rows)


def depth_text(st, ts):
    state = "HALTED" if st.halted else "ACTIVE"
    lines = [f"=== DEPTH {st.sec.symbol} @ {fmt_ts(ts)} | LTP {fmt_price(st.ltp)} | {state} ===",
             "BIDS (price,qty,orders)"]
    lines += [f"  {fmt_price(p)},{q},{n}" for p, q, n in st.bids.depth()] or ["  (empty)"]
    lines.append("ASKS (price,qty,orders)")
    lines += [f"  {fmt_price(p)},{q},{n}" for p, q, n in st.asks.depth()] or ["  (empty)"]
    return "\n".join(lines)


def event_log(engine):
    return "\n".join(f"[{fmt_ts(ts)}] {txt}" for ts, txt in engine.journal.events)


def depth_snapshots(engine):
    return "\n\n".join(txt for _, txt in engine.journal.snapshots)


def full_report(engine):
    return ("##### TRADE LOG #####\n" + trade_log(engine) +
            "\n\n##### ORDER STATUS #####\n" + order_status(engine) +
            "\n\n##### LAST TRADED PRICE #####\n" + ltp_report(engine) +
            "\n\n##### DEPTH SNAPSHOTS #####\n" + depth_snapshots(engine) +
            "\n\n##### EVENT LOG #####\n" + event_log(engine) + "\n")
