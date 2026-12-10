# AI-028-PS-137 - Equity Order Matching Engine with Circuit Limits

Capstone project, 10 SECONDS - Team **AI-028** (6BTCSAIML A)
Alvin V Tharian (2462032) - Anjana Thomas (2462035) - Ann Liya Santu (2462038)

A command-file driven exchange matching engine in **Python 3.10+** (standard library only). It validates and queues
buy/sell orders per security with **price-time priority**, matches them into trades, and supports LIMIT, MARKET, IOC and
stop-loss orders, partial fills, modify/cancel, disclosed quantity, self-trade prevention, price bands, market-order
protection and 15-minute circuit-limit halts. No UI.

## Run

```bash
python -m matching_engine --securities data/securities.csv --commands data/demo_edge_cases.txt
python -m matching_engine --securities data/securities.csv --commands data/orders_3.txt --out out/   # also writes files
```

Prints: trade log, order status, last traded price, depth snapshots (`DEPTH` commands) and an event log
(rejections, cancels, halts, SL triggers). With `--out DIR` it also writes `trades.csv orders.csv ltp.csv depth.txt events.log`.

## Test (single command)

```bash
pip install pytest
python -m pytest            # 69 tests, 96% coverage: per-rule tests + invariants + golden files + CLI
```

## Input formats (assumed until the Week-2 samples arrive; change only `parser.py` / `reports.py`)

```
securities.csv : symbol,name,prev_close,tick_size,band_pct,market_lot
NEW    ,ts,order_id,client_id,symbol,side,type,qty,price,trigger,disclosed_qty
MODIFY ,ts,order_id,new_qty,new_price        (blank = unchanged)
CANCEL ,ts,order_id
DEPTH  ,ts,symbol
```
`side` = BUY/SELL, `type` = LIMIT / MARKET / IOC / SL (price = SL limit price, `trigger` = trigger price).
`ts` = `HH:MM:SS` or seconds. Lines starting with `#` are comments.

## Project layout

| Path | Purpose | Owner |
|------|---------|-------|
| `matching_engine/models.py`, `book.py`, `matching.py` | domain objects, order-book data structure, matching core | Alvin |
| `matching_engine/parser.py`, `validator.py`, `engine.py` | input parsing, validation + reason codes, orchestration/modify/cancel | Anjana |
| `matching_engine/circuit.py`, `stoploss.py`, `reports.py`, `cli.py` | halts, SL manager, output formats, CLI | Ann Liya |
| `tests/` | `test_business_rules.py` (BR-01..BR-22), `test_invariants.py`, `test_expected_output.py`, `test_cli.py` | all (see design doc) |
| `data/` | `securities.csv` (10 securities), `orders_1..4.txt` (generated, 300-1500 cmds), `demo_edge_cases.txt` | Ann Liya |
| `scripts/` | `generate_sample_data.py`, `build_design_doc.py` | Ann Liya |
| `docs/design_document.pdf` | glossary, class + state diagrams, BR register, ownership | all |
| `DECISION_LOG.md`, `VIVA_PREP.md`, `DEMO_SCRIPT.md` | decision log, viva notes, demo-video script | all |

## Business rules

BR-01 ... BR-22 are listed with owner, implementing function and tests in `docs/design_document.pdf` (section 6).
Every rule ID has at least one `test_brNN_*` test.

## Demo video

`docs/demo_video.mp4` (5:00, captioned, generated from real engine output by `scripts/make_demo_video.py`).
Hosted link for submission: **<PASTE YOUR GOOGLE DRIVE / YOUTUBE (unlisted) LINK HERE>**

## Status

All core requirements and all 7 edge cases from the brief are implemented and tested. Not implemented
(optional stretch): pre-open call auction, GTD orders.
