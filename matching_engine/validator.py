"""Pre-trade validation and reason codes.  OWNER: Anjana Thomas
BR-03 tick, BR-04 lot, BR-05 band, BR-11 SL trigger relation, BR-16 disclosed qty."""
from __future__ import annotations
from .models import OrderType, Side

R01 = "R01_UNKNOWN_SECURITY"
R02 = "R02_INVALID_TICK"
R03 = "R03_INVALID_LOT"
R04 = "R04_OUTSIDE_PRICE_BAND"
R05 = "R05_INVALID_QUANTITY"
R06 = "R06_INVALID_SL_TRIGGER"
R07 = "R07_INVALID_DISCLOSED_QTY"
R08 = "R08_DUPLICATE_ORDER_ID"
R09 = "R09_ORDER_NOT_FOUND"
R10 = "R10_ORDER_ALREADY_TERMINAL"
R11 = "R11_QTY_BELOW_FILLED"
R12 = "R12_MISSING_OR_INVALID_PRICE"
R13 = "R13_INVALID_ORDER_FIELDS"

PRICED = (OrderType.LIMIT, OrderType.IOC, OrderType.SL)


class Validator:
    def __init__(self, cfg):
        self.cfg = cfg

    def check(self, st, side, otype, qty, price, trigger, disclosed):
        """Return a reason code, or None when the order is acceptable.
        Order of checks is fixed so the reported reason is deterministic:
        structural -> tick -> lot -> band -> SL relation -> disclosed qty."""
        sec = st.sec
        if qty is None or qty <= 0:
            return R05
        if otype in PRICED and (price is None or price <= 0):
            return R12
        if otype is OrderType.SL and (trigger is None or trigger <= 0):
            return R06
        if otype in PRICED and price % sec.tick != 0:                    # BR-03
            return R02
        if otype is OrderType.SL and trigger % sec.tick != 0:
            return R02
        if qty % sec.lot != 0:                                           # BR-04
            return R03
        if otype in PRICED and not (sec.lower <= price <= sec.upper):    # BR-05 (inclusive)
            return R04
        if otype is OrderType.SL:
            if not (sec.lower <= trigger <= sec.upper):
                return R04
            if side is Side.BUY and trigger > price:                     # BR-11
                return R06
            if side is Side.SELL and trigger < price:
                return R06
        if disclosed is not None:                                        # BR-16
            if otype not in (OrderType.LIMIT, OrderType.SL):
                return R07
            if disclosed <= 0 or disclosed > qty or disclosed % sec.lot != 0:
                return R07      # tranches must be lot multiples (decision D-12)
            if disclosed * 100 < qty * self.cfg.min_disclosed_pct:       # exactly 10% passes
                return R07
        return None

    def validate_new(self, o, st):
        return self.check(st, o.side, o.otype, o.qty, o.price, o.trigger, o.disclosed)

    def validate_amend(self, o, st, new_qty, new_price):
        """BR-15: cannot modify to qty <= already filled; the rest as for a new order."""
        if new_qty <= o.filled:
            return R11
        disclosed = o.disclosed
        if disclosed is not None:
            disclosed = min(disclosed, new_qty)      # a shrinking order clamps its tranche
        return self.check(st, o.side, o.otype, new_qty, new_price, o.trigger, disclosed)
