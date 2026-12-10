import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_cli_runs_end_to_end(tmp_path):
    out = subprocess.run([sys.executable, "-m", "matching_engine",
                          "--securities", os.path.join(ROOT, "data", "securities.csv"),
                          "--commands", os.path.join(ROOT, "data", "orders_1.txt"),
                          "--out", str(tmp_path)], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "##### TRADE LOG #####" in out.stdout
    for f in ("trades.csv", "orders.csv", "ltp.csv", "depth.txt", "events.log"):
        assert (tmp_path / f).exists()

def test_run_is_deterministic():
    from matching_engine import reports
    from matching_engine.engine import Engine
    from matching_engine.parser import load_commands, load_securities
    def once():
        e = Engine(load_securities(os.path.join(ROOT, "data", "securities.csv")))
        e.run(load_commands(os.path.join(ROOT, "data", "orders_2.txt")))
        return reports.full_report(e)
    assert once() == once()
