"""Stop-loss manager.  OWNER: Ann Liya Santu   (BR-11, BR-12, BR-13)
SL orders live in `held_sl`, OUTSIDE the order book, until the LTP crosses their trigger."""
from __future__ import annotations
from .models import Side
from .money import fmt_price


class StopLossManager:
    def __init__(self, cfg, journal):
        self.cfg, self.journal = cfg, journal

    def add(self, o, st, ts):
        st.held_sl.append(o)                      # list order == SL entry order
        self.journal.log(ts, f"{o.order_id} SL HELD trigger={fmt_price(o.trigger)} limit={fmt_price(o.price)}")

    def remove(self, o, st):
        st.held_sl = [x for x in st.held_sl if x is not o]

    def breached(self, o, ltp):
        return ltp >= o.trigger if o.side is Side.BUY else ltp <= o.trigger

    def collect(self, st, ts):
        """Called on EVERY new LTP.  Triggered orders are appended to the cascade queue
        in (trigger time, SL entry order).  Several SLs fired by the same trade share the
        same trigger time, so they leave in entry order; SLs fired by a later LTP queue behind."""
        still_held = []
        for o in st.held_sl:
            if self.breached(o, st.ltp):
                o.trigger_ts = ts
                self.journal.log(ts, f"{o.order_id} SL TRIGGERED at LTP {fmt_price(st.ltp)}")
                st.trigger_queue.append(o)
            else:
                still_held.append(o)
        st.held_sl = still_held
