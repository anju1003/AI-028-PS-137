"""Money and time helpers. Prices are held as integer PAISE (Rs 100.05 -> 10005)
so that tick / band / protection checks never suffer from float rounding."""
from __future__ import annotations
from decimal import Decimal


def to_paise(text):
    """'100.05' -> 10005. A value with sub-paise precision (e.g. 100.025) is returned as a
    non-integral Decimal so that the tick-size rule rejects it with a proper reason code."""
    d = Decimal(str(text).strip()) * 100
    return int(d) if d == d.to_integral_value() else d


def fmt_price(p):
    if p is None:
        return ""
    if not isinstance(p, int):
        return str(Decimal(p) / 100)
    sign = "-" if p < 0 else ""
    r, q = divmod(abs(p), 100)
    return f"{sign}{r}.{q:02d}"


def parse_ts(text):
    """'09:15:03', '09:15:03.250' or plain seconds '33303' -> seconds as float."""
    text = text.strip()
    if ":" in text:
        parts = text.split(":")
        if len(parts) == 2:
            parts.append("0")
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + float(s)
    return float(text)


def fmt_ts(sec):
    whole = int(sec)
    frac = sec - whole
    h, rem = divmod(whole, 3600)
    m, s = divmod(rem, 60)
    out = f"{h:02d}:{m:02d}:{s:02d}"
    if frac > 1e-9:
        out += f"{frac:.3f}"[1:]
    return out
