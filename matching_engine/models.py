"""Domain objects shared by every module.  OWNER: Alvin V Tharian"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from enum import Enum
from typing import Optional

from .book import BookSide


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"
    IOC = "IOC"
    SL = "SL"


class Status(str, Enum):
    NEW = "NEW"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


TERMINAL = (Status.FILLED, Status.CANCELLED, Status.REJECTED)


@dataclass(frozen=True)
class Config:
    halt_seconds: int = 900                       # BR-06 : 15 minute cool-off
    market_protection_pct: Decimal = Decimal("2")  # BR-08
    min_disclosed_pct: int = 10                   # BR-16
    sl_reject_if_breached: bool = False           # decision D-09 (see decision log)


@dataclass
class Security:
    symbol: str
    name: str
    prev_close: int          # paise
    tick: int                # paise
    band_pct: Decimal
    lot: int
    upper: int = field(init=False)
    lower: int = field(init=False)

    def __post_init__(self):
        up = Decimal(self.prev_close) * (100 + self.band_pct) / 100
        lo = Decimal(self.prev_close) * (100 - self.band_pct) / 100
        # exchanges round the band INWARDS to a valid tick
        self.upper = int((up / self.tick).to_integral_value(ROUND_FLOOR)) * self.tick
        self.lower = int((lo / self.tick).to_integral_value(ROUND_CEILING)) * self.tick


@dataclass
class Order:
    order_id: str
    client_id: str
    symbol: str
    side: Optional[Side]
    otype: Optional[OrderType]
    qty: int                      # current total quantity (changes on modify)
    price: Optional[int]          # limit price in paise (None for MARKET)
    trigger: Optional[int]
    disclosed: Optional[int]
    ts: float                     # time-priority timestamp (changes on loss of priority)
    seq: int                      # global tie-breaker; strictly increasing
    filled: int = 0
    status: Status = Status.NEW
    reason: str = ""
    visible_rem: int = 0          # quantity of the currently displayed tranche
    in_book: bool = False
    triggered: bool = False
    trigger_ts: Optional[float] = None

    @property
    def remaining(self) -> int:
        return self.qty - self.filled

    @property
    def active(self) -> bool:
        return self.status not in TERMINAL

    def cancel(self, reason: str):
        self.status = Status.CANCELLED
        self.reason = reason

    def reject(self, reason: str):
        self.status = Status.REJECTED
        self.reason = reason


@dataclass
class Trade:
    trade_id: str
    ts: float
    symbol: str
    price: int
    qty: int
    buy_order_id: str
    sell_order_id: str
    buyer: str
    seller: str


class MarketState:
    """Everything the engine knows about ONE security."""

    def __init__(self, sec: Security):
        self.sec = sec
        self.bids = BookSide(True)
        self.asks = BookSide(False)
        self.ltp = sec.prev_close
        self.halted = False
        self.halt_until: Optional[float] = None
        self.halt_count = 0
        self.held_sl: list = []          # SL orders held OUTSIDE the book, in entry order
        self.trigger_queue: deque = deque()

    def book_for(self, side):            # the side an order of `side` rests on
        return self.bids if side is Side.BUY else self.asks

    def opposite(self, side):
        return self.asks if side is Side.BUY else self.bids


class Journal:
    """Append-only outputs + global counters."""

    def __init__(self):
        self.trades: list = []
        self.events: list = []
        self.snapshots: list = []
        self._seq = 0
        self._tid = 0

    def next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def next_trade_id(self) -> str:
        self._tid += 1
        return f"T{self._tid:06d}"

    def log(self, ts, text):
        self.events.append((ts, text))
