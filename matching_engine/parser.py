"""Input parsing.  OWNER: Anjana Thomas
Security master (CSV, header row):  symbol,name,prev_close,tick_size,band_pct,market_lot
Command file (one command per line, '#' comments allowed):
  NEW,ts,order_id,client_id,symbol,side,type,qty,price,trigger,disclosed_qty
  MODIFY,ts,order_id,new_qty,new_price        (blank = unchanged)
  CANCEL,ts,order_id
  DEPTH,ts,symbol                              (print order-book depth snapshot)
"""
from __future__ import annotations
import csv
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from .models import OrderType, Security, Side
from .money import parse_ts, to_paise

SIDES = {"BUY": Side.BUY, "B": Side.BUY, "SELL": Side.SELL, "S": Side.SELL}
TYPES = {"LIMIT": OrderType.LIMIT, "L": OrderType.LIMIT, "MARKET": OrderType.MARKET,
         "M": OrderType.MARKET, "IOC": OrderType.IOC, "SL": OrderType.SL,
         "SL-LIMIT": OrderType.SL, "STOP_LOSS": OrderType.SL, "STOPLOSS": OrderType.SL}


@dataclass
class Command:
    kind: str
    ts: float = 0.0
    order_id: Optional[str] = None
    client: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[Side] = None
    otype: Optional[OrderType] = None
    qty: Optional[int] = None
    price: object = None
    trigger: object = None
    disclosed: Optional[int] = None
    raw: str = ""
    error: Optional[str] = None


def load_securities(path):
    secs = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
            band = row["band_pct"].rstrip("%")
            secs.append(Security(
                symbol=row["symbol"], name=row.get("name", row["symbol"]),
                prev_close=to_paise(row["prev_close"]), tick=to_paise(row["tick_size"]),
                band_pct=Decimal(band), lot=int(row.get("market_lot") or row["lot"])))
    return secs


def _g(parts, i):
    return parts[i] if i < len(parts) and parts[i] != "" else None


def parse_line(line):
    raw = line
    parts = [p.strip() for p in line.split(",")]
    kind = parts[0].upper()
    try:
        if kind == "NEW":
            qty = _g(parts, 7)
            price, trig, disc = _g(parts, 8), _g(parts, 9), _g(parts, 10)
            return Command("NEW", parse_ts(parts[1]), _g(parts, 2), _g(parts, 3), _g(parts, 4),
                           SIDES.get((_g(parts, 5) or "").upper()),
                           TYPES.get((_g(parts, 6) or "").upper()),
                           int(qty) if qty else None,
                           to_paise(price) if price else None,
                           to_paise(trig) if trig else None,
                           int(disc) if disc else None, raw)
        if kind == "MODIFY":
            q, p = _g(parts, 3), _g(parts, 4)
            return Command("MODIFY", parse_ts(parts[1]), _g(parts, 2),
                           qty=int(q) if q else None, price=to_paise(p) if p else None, raw=raw)
        if kind == "CANCEL":
            return Command("CANCEL", parse_ts(parts[1]), _g(parts, 2), raw=raw)
        if kind == "DEPTH":
            return Command("DEPTH", parse_ts(parts[1]), symbol=_g(parts, 2), raw=raw)
        if kind in ("TRADES", "ORDERS", "LTP", "STATUS", "PRINT"):
            return Command("PRINT", raw=raw)
        return Command("ERROR", raw=raw, error="UNKNOWN_COMMAND")
    except (ValueError, IndexError, ArithmeticError) as exc:
        return Command("ERROR", raw=raw, error=f"PARSE_ERROR:{exc}")


def parse_commands(lines):
    out = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") or s.lower().startswith("command"):
            continue
        out.append(parse_line(s))
    return out


def load_commands(path):
    with open(path) as fh:
        return parse_commands(fh.readlines())
