"""Command line entry point.  OWNER: Ann Liya Santu
  python -m matching_engine --securities data/securities.csv --commands data/orders_1.txt [--out out/]
"""
from __future__ import annotations
import argparse
import os

from . import reports
from .engine import Engine
from .parser import load_commands, load_securities


def main(argv=None):
    ap = argparse.ArgumentParser(prog="matching_engine", description="PS-137 equity matching engine")
    ap.add_argument("--securities", required=True)
    ap.add_argument("--commands", required=True)
    ap.add_argument("--out", help="directory to also write trades/orders/ltp/depth/events files")
    args = ap.parse_args(argv)

    engine = Engine(load_securities(args.securities))
    engine.run(load_commands(args.commands))
    print(reports.full_report(engine))
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        for name, text in (("trades.csv", reports.trade_log(engine)),
                           ("orders.csv", reports.order_status(engine)),
                           ("ltp.csv", reports.ltp_report(engine)),
                           ("depth.txt", reports.depth_snapshots(engine)),
                           ("events.log", reports.event_log(engine))):
            with open(os.path.join(args.out, name), "w") as fh:
                fh.write(text + "\n")
    return engine


if __name__ == "__main__":
    main()
