# Decision Log - Team AI-028, PS-137

One line per decision: what we chose and why. (Brief asks for 10-20 entries.)

| ID | Decision | Why |
|----|----------|-----|
| D-01 | Language is **Python 3.10+**, standard library only (pytest for tests). | Fastest to iterate; no dependencies makes the single-command run/test trivial. |
| D-02 | All prices are stored as **integer paise**, parsed with `Decimal`, never `float`. | Tick/band/2% checks must be exact; `100.05` as a float is not exactly representable. |
| D-03 | Price band = prev close +/- band%, **rounded inwards to a valid tick**; both edges are inclusive. | Exchanges only allow tick-valid prices; the brief asks for "limit price exactly at upper band" to be accepted. |
| D-04 | Book side = `dict[price -> OrderedDict[order_id -> Order]]` + lazy-delete heap for best price. | OrderedDict order *is* time priority; remove + re-add = loss of priority in O(1); heap gives O(log n) best price. |
| D-05 | A global `seq` counter breaks ties between equal timestamps. | The file may contain several commands with the same timestamp; arrival order must stay deterministic. |
| D-06 | A trade exactly at the upper/lower band starts the halt **immediately after that fill**; the rest of that order stops matching and a LIMIT remainder rests. | Matches the brief's edge case "trade at upper band triggers halt mid-order (remaining quantity rests)". |
| D-07 | MARKET and IOC orders arriving **during a halt** are cancelled (reason `SECURITY_HALTED`). | They can never rest and no matching is allowed, so cancelling is the only consistent outcome. |
| D-08 | Resumption is checked on every command timestamp (`ts >= halt start + 900 s`); resume trades are stamped with the exact resume time. | Deterministic and independent of which command happens to arrive first after the halt. |
| D-09 | An SL whose trigger is **already breached at entry** is held and fires on the next LTP (config flag `sl_reject_if_breached` can reject instead). | Brief says SL is evaluated "on every new LTP"; the flag lets us switch if the Week-2 samples show otherwise. |
| D-10 | Triggered SLs go into a FIFO queue processed **after** the order that caused the LTP change finishes; cascades append to the queue. | Gives exactly "trigger time order, then SL entry order" and avoids mutating the book while a match loop is running. |
| D-11 | Market protection is anchored on the **LTP at order arrival** (initial LTP = previous close) and is inclusive at exactly 2%. | Protection must not drift while the order itself moves the price; integer arithmetic keeps the boundary exact. |
| D-12 | Disclosed quantity must be >= 10% (exactly 10% passes), <= total, and a **lot multiple**. | Found by our invariant test: a non-lot tranche produced a non-lot trade quantity. |
| D-13 | Self-trade: cancel the incoming remainder at the first same-client resting order; do not skip it to reach other clients. | Brief says cancel-newest; skipping would let the order jump the queue. During halt uncross the newer of the two orders is cancelled. |
| D-14 | Modify to a marketable price re-enters through the matcher; qty decrease clamps disclosed qty to the new total. | Modification is economically a cancel/replace; clamping keeps iceberg orders valid after shrinking. |
| D-15 | Rejected orders appear in the status report as REJECTED with a reason code but never touch the book; a duplicate order id is rejected without overwriting the original. | Needed for "validate and reject with reason code" and protects state integrity. |
| D-16 | No new halt is triggered while uncrossing the book at resumption; later trades at the band halt again. | Otherwise a resting book at the band would cause an endless halt loop. |
| D-17 | Validation order is fixed: structure -> tick -> lot -> band -> SL relation -> disclosed qty. | The reported reason code must be deterministic when several rules fail. |
| D-18 | Input/output formats are assumptions isolated in `parser.py` and `reports.py`. | Official samples arrive in Week 2; only these two files change. |
