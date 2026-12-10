"""Circuit-limit halts.  OWNER: Ann Liya Santu   (BR-06, BR-07)"""
from __future__ import annotations
from .money import fmt_price


class CircuitBreaker:
    def __init__(self, cfg, journal):
        self.cfg, self.journal = cfg, journal

    def check_trade(self, st, price, ts):
        """A trade AT the upper or lower band price starts a cool-off (BR-06)."""
        if st.halted:
            return
        if price == st.sec.upper or price == st.sec.lower:
            st.halted = True
            st.halt_until = ts + self.cfg.halt_seconds
            st.halt_count += 1
            from .money import fmt_ts
            self.journal.log(ts, f"{st.sec.symbol} CIRCUIT HALT at {fmt_price(price)} "
                                 f"until {fmt_ts(st.halt_until)}")

    def resume(self, st):
        at = st.halt_until
        st.halted = False
        st.halt_until = None
        self.journal.log(at, f"{st.sec.symbol} TRADING RESUMED (no call auction; matching from book)")
        return at
