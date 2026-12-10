"""Orchestrator: command dispatch, order lifecycle, modify/cancel.  OWNER: Anjana Thomas

Precedence for an incoming order (BR-20):
  validation (tick, lot, band) -> self-trade check -> matching -> IOC/market remainder
  handling -> stop-loss trigger evaluation on every new LTP (cascade queue).
"""
from __future__ import annotations
from .circuit import CircuitBreaker
from .matching import Matcher
from .models import (Config, Journal, MarketState, Order, OrderType, Side, Status, TERMINAL)
from .money import fmt_price, fmt_ts
from .stoploss import StopLossManager
from . import validator as V
from .validator import Validator


class Engine:
    def __init__(self, securities, cfg: Config = Config()):
        self.cfg = cfg
        self.journal = Journal()
        self.states = {s.symbol: MarketState(s) for s in securities}
        self.orders: dict = {}
        self.validator = Validator(cfg)
        self.circuit = CircuitBreaker(cfg, self.journal)
        self.stoploss = StopLossManager(cfg, self.journal)
        self.matcher = Matcher(self.journal, self.circuit, self.stoploss, cfg)

    # ------------------------------------------------------------------ driver
    def run(self, commands):
        for c in commands:
            self.process(c)
        return self

    def process(self, c):
        if c.kind == "ERROR":
            self.journal.log(0, f"PARSE ERROR {c.error}: {c.raw}")
            return
        if c.kind == "PRINT":
            return
        self._advance_clock(c.ts)
        if c.kind == "NEW":
            self._on_new(c)
        elif c.kind == "MODIFY":
            self._on_modify(c)
        elif c.kind == "CANCEL":
            self._on_cancel(c)
        elif c.kind == "DEPTH":
            self._on_depth(c)

    def _advance_clock(self, ts):
        """BR-07: a halted security resumes exactly halt_seconds after the halt began."""
        due = sorted((s for s in self.states.values() if s.halted and ts >= s.halt_until),
                     key=lambda s: s.halt_until)
        for st in due:
            at = self.circuit.resume(st)
            self.matcher.uncross(st, at)
            self._drain(st, at)

    # ------------------------------------------------------------------ NEW
    def _on_new(self, c):
        if c.order_id in self.orders or c.order_id is None:
            self.journal.log(c.ts, f"{c.order_id} REJECTED {V.R08}")
            return
        o = Order(c.order_id, c.client or "?", c.symbol or "?", c.side, c.otype,
                  c.qty or 0, c.price, c.trigger, c.disclosed, c.ts, self.journal.next_seq())
        self.orders[o.order_id] = o
        st = self.states.get(c.symbol)
        if st is None:
            return self._reject(o, V.R01, c.ts)
        if c.side is None or c.otype is None:
            return self._reject(o, V.R13, c.ts)
        reason = self.validator.validate_new(o, st)
        if reason:
            return self._reject(o, reason, c.ts)
        if o.otype is OrderType.SL:
            if self.cfg.sl_reject_if_breached and self.stoploss.breached(o, st.ltp):
                return self._reject(o, V.R06, c.ts)
            self.stoploss.add(o, st, c.ts)    # held outside the book
            return
        self._enter(o, st, c.ts)
        self._drain(st, c.ts)

    def _reject(self, o, reason, ts):
        o.reject(reason)
        self.journal.log(ts, f"{o.order_id} REJECTED {reason}")

    def _enter(self, o, st, ts):
        """validation already done -> match -> remainder handling."""
        halted_at_entry = st.halted
        self.matcher.match_incoming(o, st, ts)
        if not o.active:
            if o.status is Status.CANCELLED:
                self.journal.log(ts, f"{o.order_id} CANCELLED {o.reason}")
            return
        if o.otype is OrderType.MARKET:
            o.cancel("SECURITY_HALTED" if halted_at_entry else "MARKET_REMAINDER_CANCELLED")
            self.journal.log(ts, f"{o.order_id} CANCELLED {o.reason}")
        elif o.otype is OrderType.IOC:
            o.cancel("SECURITY_HALTED" if halted_at_entry else "IOC_REMAINDER_CANCELLED")
            self.journal.log(ts, f"{o.order_id} CANCELLED {o.reason}")
        else:
            self._rest(o, st)

    def _rest(self, o, st):
        o.visible_rem = min(o.disclosed, o.remaining) if o.disclosed else o.remaining
        st.book_for(o.side).add(o)

    def _drain(self, st, ts):
        """BR-13: cascading SL triggers, in trigger order then entry order. A triggered
        SL becomes an ordinary limit order stamped with the TRIGGER time."""
        while st.trigger_queue:
            o = st.trigger_queue.popleft()
            o.triggered = True
            o.ts = o.trigger_ts
            o.seq = self.journal.next_seq()
            self._enter(o, st, ts)

    # ------------------------------------------------------------------ MODIFY
    def _on_modify(self, c):
        o = self.orders.get(c.order_id)
        if o is None:
            self.journal.log(c.ts, f"{c.order_id} MODIFY REJECTED {V.R09}")
            return
        if o.status in TERMINAL:                                   # BR-15
            self.journal.log(c.ts, f"{o.order_id} MODIFY REJECTED {V.R10}")
            return
        st = self.states[o.symbol]
        new_qty = c.qty if c.qty is not None else o.qty
        new_price = c.price if c.price is not None else o.price
        reason = self.validator.validate_amend(o, st, new_qty, new_price)
        if reason:
            self.journal.log(c.ts, f"{o.order_id} MODIFY REJECTED {reason}")
            return
        price_changed = new_price != o.price
        qty_up, qty_down = new_qty > o.qty, new_qty < o.qty
        if not (price_changed or qty_up or qty_down):
            self.journal.log(c.ts, f"{o.order_id} MODIFY NO-OP")
            return
        if o.disclosed is not None:
            o.disclosed = min(o.disclosed, new_qty)
        if not o.in_book:                         # held SL: not in the book, nothing to requeue
            o.qty, o.price = new_qty, new_price
            self.journal.log(c.ts, f"{o.order_id} MODIFIED (held SL)")
            return
        if price_changed or qty_up:               # BR-14: LOSES time priority
            st.book_for(o.side).remove(o)         # leave old queue position / level
            o.qty, o.price = new_qty, new_price
            o.ts, o.seq = c.ts, self.journal.next_seq()
            self.journal.log(c.ts, f"{o.order_id} MODIFIED (priority lost)")
            self._enter(o, st, c.ts)              # re-enters at the TAIL; may match
            self._drain(st, c.ts)
        else:                                     # quantity decrease KEEPS priority
            o.qty = new_qty
            o.visible_rem = min(o.visible_rem, o.remaining)
            self.journal.log(c.ts, f"{o.order_id} MODIFIED (priority kept)")

    # ------------------------------------------------------------------ CANCEL
    def _on_cancel(self, c):
        o = self.orders.get(c.order_id)
        if o is None:
            self.journal.log(c.ts, f"{c.order_id} CANCEL REJECTED {V.R09}")
            return
        if o.status in TERMINAL:
            self.journal.log(c.ts, f"{o.order_id} CANCEL REJECTED {V.R10}")
            return
        st = self.states[o.symbol]
        if o.in_book:
            st.book_for(o.side).remove(o)
        else:
            self.stoploss.remove(o, st)
        o.cancel("USER_CANCEL")                   # BR-19: only the REMAINING qty is cancelled
        self.journal.log(c.ts, f"{o.order_id} CANCELLED USER_CANCEL")

    # ------------------------------------------------------------------ DEPTH
    def _on_depth(self, c):
        from .reports import depth_text
        st = self.states.get(c.symbol)
        if st is None:
            self.journal.log(c.ts, f"DEPTH {c.symbol} REJECTED {V.R01}")
            return
        self.journal.snapshots.append((c.ts, depth_text(st, c.ts)))
