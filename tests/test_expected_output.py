"""Golden-file regression tests.
data/expected/* was produced by THIS engine after the rules were verified by hand and by the
rule-level tests. It guards against accidental behaviour changes.  When the official
visible expected outputs arrive in Week 2, add them here the same way (compare trades.csv /
orders.csv / depth.txt byte for byte)."""
import os, pytest
from matching_engine import reports
from matching_engine.engine import Engine
from matching_engine.parser import load_commands, load_securities

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = ["demo_edge_cases", "orders_1", "orders_2", "orders_3", "orders_4"]

@pytest.mark.parametrize("case", CASES)
def test_matches_expected_files(case):
    e = Engine(load_securities(os.path.join(ROOT, "data", "securities.csv")))
    e.run(load_commands(os.path.join(ROOT, "data", f"{case}.txt")))
    exp = os.path.join(ROOT, "data", "expected", case)
    for fname, text in (("trades.csv", reports.trade_log(e)), ("orders.csv", reports.order_status(e)),
                        ("ltp.csv", reports.ltp_report(e)), ("depth.txt", reports.depth_snapshots(e)),
                        ("events.log", reports.event_log(e))):
        assert open(os.path.join(exp, fname)).read() == text + "\n", f"{case}/{fname} changed"
