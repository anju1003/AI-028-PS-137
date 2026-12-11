# AI-028-PS-137 — Equity Order Matching Engine with Circuit Limits

**10 SECONDS Capstone Project · BFSI / Capital Markets**  
**Team:** AI-028 · **Section:** 6BTCSAIML A  
**Language:** Python 3.10+

| Team member | Register number | College email |
|---|---:|---|
| Alvin V Tharian | 2462032 | alvin.v@btech.christuniversity.in |
| Anjana Thomas | 2462035 | anjana.thomas@btech.christuniversity.in |
| Ann Liya Santu | 2462038 | ann.liya@btech.christuniversity.in |

## 1. Project overview

This project implements a command-file-driven equity order matching engine. It loads a security master, validates incoming orders, maintains a separate order book for each security, matches compatible buy and sell orders, and produces trade and market-state reports. It has no graphical user interface; commands are read from files and results are printed to the terminal and, optionally, written to output files.

The engine supports:

- **Order types:** LIMIT, MARKET, IOC (immediate-or-cancel), and stop-loss (SL).
- **Matching:** price-time priority, partial fills, and trade prices based on the resting (passive) order.
- **Order management:** new, modify, and cancel commands; disclosed quantity; and order lifecycle tracking.
- **Risk and market controls:** tick-size and market-lot validation, per-security price bands, 2% market-order protection, self-trade prevention, and 15-minute circuit halts.
- **Stop-loss handling:** held SL orders, trigger-time entry into the book, and cascading trigger processing.
- **Reports:** trade log, final order statuses, last traded price (LTP), depth snapshots, and event log.

## 2. Requirements

- Python **3.10 or later**
- `pytest` to run the test suite
- No third-party runtime package is required by the matching engine itself.

Install the test dependency:

```bash
python -m pip install -r requirements.txt
```

## 3. Run the engine

Run commands from the repository root (`AI-028-PS-137/`).

Run the dedicated edge-case demonstration:

```bash
python -m matching_engine --securities data/securities.csv --commands data/demo_edge_cases.txt
```

Run one of the supplied command files:

```bash
python -m matching_engine --securities data/securities.csv --commands data/orders_1.txt
```

Write the reports to a directory as well as printing the terminal report:

```bash
python -m matching_engine \
  --securities data/securities.csv \
  --commands data/orders_3.txt \
  --out out/
```

The output directory contains:

| File | Contents |
|---|---|
| `trades.csv` | Trade ID, timestamp, security, execution price, quantity, buy/sell order IDs and client IDs |
| `orders.csv` | Final order status, filled and remaining quantity, and rejection/cancellation reason where applicable |
| `ltp.csv` | Last traded price by security |
| `depth.txt` | Order-book depth snapshots requested by `DEPTH` commands |
| `events.log` | Events such as rejections, cancellations, circuit halts/resumptions, and SL triggers |

## 4. Input file formats

### Security master — `data/securities.csv`

CSV with a header row:

```csv
symbol,name,prev_close,tick_size,band_pct,market_lot
```

- `prev_close`: previous closing price in rupees.
- `tick_size`: permitted price increment in rupees.
- `band_pct`: price-band percentage for that security (for example, `10` for 10%). A trailing `%` is also accepted by the parser.
- `market_lot`: required quantity multiple.

### Command file

One command per line. Lines beginning with `#` and blank lines are ignored.

**New order** — fields are comma-separated:

```text
NEW,ts,order_id,client_id,symbol,side,type,qty,price,trigger,disclosed_qty
```

**Modify an existing order:**

```text
MODIFY,ts,order_id,new_qty,new_price
```

Leave `new_qty` or `new_price` blank to leave that field unchanged.

**Cancel an order:**

```text
CANCEL,ts,order_id
```

**Request a depth snapshot:**

```text
DEPTH,ts,symbol
```

Field notes:

- `side`: `BUY` / `SELL` (also `B` / `S`).
- `type`: `LIMIT`, `MARKET`, `IOC`, or `SL` (the parser also accepts the documented SL aliases in `matching_engine/parser.py`).
- `price`: limit price; for an SL order this is its limit price.
- `trigger`: stop-loss trigger price; leave blank for non-SL orders.
- `disclosed_qty`: optional visible tranche quantity.
- `ts`: `HH:MM:SS` or a numeric seconds value.

The exact accepted command parsing and output formatting are implemented in `matching_engine/parser.py` and `matching_engine/reports.py`. The command files in `data/` are the project-provided working examples; confirm compatibility with any additional official sample files supplied by the capstone organisers before final evaluation.

## 5. Business-rule coverage

The design document contains the complete **BR-01 to BR-22** business-rule register, implementation references, ownership, and test mapping. The main rule groups are:

| Rule IDs | Behaviour |
|---|---|
| BR-01–02 | Price-time priority and passive/resting-order trade price |
| BR-03–05 | Tick size, market lot, and inclusive per-security price bands |
| BR-06–07 | 15-minute circuit halt and resumption from the existing book without a call auction |
| BR-08–10 | Market-order protection, empty-book handling, and IOC remainder cancellation |
| BR-11–13 | Stop-loss validation, trigger-time entry, and cascading trigger order |
| BR-14–15 | Modification priority rules and rejection of invalid amendments |
| BR-16 | Disclosed quantity and tranche re-queueing |
| BR-17 | Self-trade prevention using cancel-newest |
| BR-18–19 | Order lifecycle and cancellation of remaining quantity |
| BR-20–21 | Processing precedence and rejection reason codes |
| BR-22 | Trade, order-status, LTP, and depth reporting |

### Design decisions worth understanding

**Why does the resting order set the trade price?** The resting order is the standing quote already in the book. An incoming order may accept a better price than its own limit, so the execution uses the resting order's price. For example, if a sell order is resting at ₹100.50 and a buy order arrives with a ₹102.00 limit, the buyer receives execution at ₹100.50.

**How is loss of time priority implemented?** Each price level uses an insertion-ordered queue (`OrderedDict`). Increasing quantity or changing price removes the order and inserts it again, placing it at the back of the relevant queue. A quantity decrease updates the existing order without removing it, so its queue position is retained. The implementation is described in `matching_engine/book.py` and `matching_engine/engine.py`.

## 6. Project structure

```text
AI-028-PS-137/
├── matching_engine/       # Matching engine package
├── tests/                 # Rule, invariant, expected-output and CLI tests
├── data/
│   ├── securities.csv     # Security master
│   ├── orders_1.txt       # Command-file example (300 commands)
│   ├── orders_2.txt       # Command-file example (700 commands)
│   ├── orders_3.txt       # Command-file example (1,100 commands)
│   ├── orders_4.txt       # Command-file example (1,500 commands)
│   ├── demo_edge_cases.txt
│   └── expected/          # Project regression baselines
├── scripts/               # Data and document/demo generation scripts
├── docs/
│   ├── design_document.pdf
│   ├── project_summary.pdf
│   └── demo_video.mp4
├── DECISION_LOG.md
├── DEMO_SCRIPT.md
├── VIVA_PREP.md
├── PROJECT_PLAN.md
├── SUBMISSION_CHECKLIST.md
├── requirements.txt
└── README.md
```

## 7. Module ownership

| Owner | Modules | Main responsibility |
|---|---|---|
| **Alvin V Tharian** | `models.py`, `book.py`, `matching.py` | Domain models, order-book data structures, price-time matching, fills and matching controls |
| **Anjana Thomas** | `parser.py`, `validator.py`, `engine.py` | Input parsing, validation and reason codes, command orchestration, modification and cancellation |
| **Ann Liya Santu** | `circuit.py`, `stoploss.py`, `reports.py`, `cli.py` | Circuit halts, stop-loss management, reports and command-line interface |

The detailed business-rule and test ownership mapping is in `docs/design_document.pdf`.

## 8. Tests

Run the complete test suite from the repository root:

```bash
python -m pytest
```

**Verification performed for this README:** the project test suite was run from a clean extraction of the submitted ZIP and completed with **69 passed**. The suite includes business-rule tests, invariant checks, expected-output regression tests, and CLI tests. This result confirms the supplied tests pass; it is not a claim of equivalence with the organisers' hidden evaluation cases.

## 9. Project documents and demo

| File | Purpose |
|---|---|
| `docs/design_document.pdf` | Glossary, architecture and class/state diagrams, BR-01–BR-22 register, edge-case matrix, and module ownership |
| `docs/project_summary.pdf` | One-page project summary |
| `DECISION_LOG.md` | 18 recorded design and implementation decisions |
| `DEMO_SCRIPT.md` | Suggested five-minute demonstration sequence |
| `VIVA_PREP.md` | Technical viva preparation |
| `PROJECT_PLAN.md` | Four-week project plan |
| `SUBMISSION_CHECKLIST.md` | Capstone submission checklist |
| `docs/demo_video.mp4` | Five-minute, captioned, silent project demonstration |

The video file is included in the repository under `docs/demo_video.mp4`. If the submission portal or email requires a hosted video URL, upload this exact file to an accessible Drive/YouTube (unlisted) location and add that share URL to the submission message.

## 10. Scope and limitations

The required core matching-engine flows and the seven edge cases listed in the assignment brief have corresponding implementation and tests in this project. The optional stretch goals **pre-open call auction** and **good-till-date (GTD) orders** are not implemented.

The project includes its own command files and expected-output regression baselines. These baselines are project test fixtures; do not describe them as organiser-provided expected outputs. Run any official sample files received from the organisers and compare the generated trade log, order statuses, LTP and depth snapshots with the supplied expected results before final evaluation.

---

**Team AI-028 · PS-137 · 10 SECONDS Capstone Project**
