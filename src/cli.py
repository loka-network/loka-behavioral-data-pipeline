"""Command-line entry point for the Behavioral Data Pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.demo_seed import seed_demo_b001
from src.schemas.validators import validate_run_dir
from src.screener.scanner import DEFAULT_DATASETS_ROOT, write_screening_catalog
from src.stages.stage0_1 import ingest_item_by_id

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_ROOT = PROJECT_ROOT / "runs"


def main() -> None:
    parser = argparse.ArgumentParser(description="Behavioral Data Pipeline CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("seed-demo", help="Seed baseline B001/P001 complete Stage 0-8 demo run")

    p_screen = sub.add_parser("screen", help="Run Stage 0 screener on local books and interviews")
    p_screen.add_argument("--datasets-root", type=Path, default=DEFAULT_DATASETS_ROOT)

    p_ingest = sub.add_parser("ingest", help="Run Stage 0-1 parser for a screened item_id")
    p_ingest.add_argument("item_id", type=str)

    p_val = sub.add_parser("validate", help="Validate all Stage 0-8 artifacts in a run directory")
    p_val.add_argument("run_id", type=str)

    p_serve = sub.add_parser("serve", help="Start the local Stage 0-8 visualization workbench")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args()

    if args.cmd == "seed-demo":
        rd = seed_demo_b001(DEFAULT_RUNS_ROOT)
        print(f"Seeded demo run at {rd}")
    elif args.cmd == "screen":
        summary = write_screening_catalog(DEFAULT_RUNS_ROOT, args.datasets_root)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.cmd == "ingest":
        rd = ingest_item_by_id(args.item_id, DEFAULT_RUNS_ROOT)
        report = validate_run_dir(rd)
        print(json.dumps({"run_dir": str(rd), "valid": report["valid"], "stage_status": report["stage_status"]}, ensure_ascii=False, indent=2))
    elif args.cmd == "validate":
        rd = DEFAULT_RUNS_ROOT / args.run_id
        report = validate_run_dir(rd)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "serve":
        from src.web.server import run_server

        run_server(host=args.host, port=args.port, runs_root=DEFAULT_RUNS_ROOT)


if __name__ == "__main__":
    main()
