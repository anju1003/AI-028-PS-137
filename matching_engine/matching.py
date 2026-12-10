"""Matching core.  OWNER: Alvin V Tharian
BR-01 price-time priority, BR-02 passive price, BR-08/09 market protection,
BR-16 disclosed tranches, BR-17 self-trade prevention, BR-18 fills/partial fills."""
from __future__ import annotations
from .models import Side, OrderType, Status, Trade

CANCEL_SELF_TRADE = "SELF_TRADE_PREVENTION"
CANCEL_NO_LIQUIDITY = "MARKET_NO_LIQUIDITY"


class Matcher:
    def __init__(self, journal, circuit, stoploss, cfg):
        self.j, self.circuit, self.sl, self.cfg = journal, circuit, stoploss, cfg

    # ------------------------------------------------------------------ incoming order
    def match_incoming(self, o, st, ts):
        if st.halted:                       # BR-06: no matching during cool-off
            return
        opp = st.opposite(o.side)
        ref_ltp = st.ltp                    # protection is anchored on LTP at arrival
        is_market = o.otype is OrderType.MARKET
        if is_market and opp.is_empty():    # BR-09
            o.cancel(CANCEL_NO_LIQUIDITY)
            return
        while o.remaining > 0 and not st.halted:   # halt may start MID-ORDER
            p = opp.best_price()
            if p is None or not self._acceptable(o, p, ref_ltp):
                break
            resting = opp.first_order(p)    # head of queue = earliest time at best price
            if resting.client_id == o.client_id:   # BR-17: cancel-newest
                o.cancel(CANCEL_SELF_TRADE)
                return
            qty = min(o.remaining, resting.visible_rem)
            buy, sell = (o, resting) if o.side is Side.BUY else (resting, o)
            self._fill(buy, sell, p, qty, ts, st)   # BR-02: p is the RESTING order's price

    def _acceptable(self, o, p, ref_ltp):
        if o.otype is OrderType.MARKET:     # BR-08: within +-2% of LTP (integer arithmetic)
            pct = self.cfg.market_protection_pct
            if o.side is Side.BUY:
                return p * 100 <= ref_ltp * (100 + pct)
            return p * 100 >= ref_ltp * (100 - pct)
        return p <= o.price if o.side is Side.BUY else p >= o.price

    # ------------------------------------------------------------------ resumption
    def uncross(self, st, ts):
        """BR-07: after a halt, orders that piled up crossed are matched from the book itself
        (no call auction).  Trade price = price of the OLDER order = the passive one."""
        while True:
            bb, ba = st.bids.best_price(), st.asks.best_price()
            if bb is None or ba is None or bb < ba:
                return
            b, s = st.bids.first_order(bb), st.asks.first_order(ba)
            if b.client_id == s.client_id:               # cancel-newest
                newer = b if b.seq > s.seq else s
                st.book_for(newer.side).remove(newer)
                newer.cancel(CANCEL_SELF_TRADE)
                continue
            passive = b if b.seq < s.seq else s
            self._fill(b, s, passive.price, min(b.visible_rem, s.visible_rem), ts, st,
                       allow_halt=False)

    # ------------------------------------------------------------------ one execution
    def _fill(self, buy, sell, price, qty, ts, st, allow_halt=True):
        for o in (buy, sell):
            o.filled += qty
            if o.in_book:
                o.visible_rem -= qty
        trade = Trade(self.j.next_trade_id(), ts, st.sec.symbol, price, qty,
                      buy.order_id, sell.order_id, buy.client_id, sell.client_id)
        self.j.trades.append(trade)
        st.ltp = price
        for o in (buy, sell):
            self._after_fill(o, st)
        if allow_halt:
            self.circuit.check_trade(st, price, ts)
        self.sl.collect(st, ts)             # stop-loss evaluation on every new LTP

    def _after_fill(self, o, st):
        if o.remaining == 0:
            o.status = Status.FILLED
            if o.in_book:
                st.book_for(o.side).remove(o)
            return
        o.status = Status.PARTIALLY_FILLED
        if o.in_book and o.visible_rem == 0 and o.disclosed is not None:
            # BR-16: tranche exhausted -> next tranche goes to the BACK of the queue
            o.visible_rem = min(o.disclosed, o.remaining)
            o.seq = self.j.next_seq()
            st.book_for(o.side).requeue(o)
