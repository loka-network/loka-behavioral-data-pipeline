"""Command-line entry point for the Behavioral Data Pipeline."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from src.demo_seed import seed_demo_b001
from src.schemas.validators import validate_run_dir
from src.screener.scanner import DEFAULT_DATASETS_ROOT, write_screening_catalog
from src.stages.stage0_1 import ingest_item_by_id

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _env_path(key: str, default: Path) -> Path:
    val = os.environ.get(key, "").strip()
    return Path(val) if val else default


def main() -> None:
    default_runs = _env_path("RUNS_ROOT", PROJECT_ROOT / "runs")
    default_datasets = _env_path("DATASETS_ROOT", DEFAULT_DATASETS_ROOT)

    parser = argparse.ArgumentParser(description="Behavioral Data Pipeline CLI")
    parser.add_argument("--runs-root", type=Path, default=default_runs)
    parser.add_argument("--datasets-root", type=Path, default=default_datasets)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("seed-demo", help="Seed baseline B001/P001 complete Stage 0-8 demo run")
    sub.add_parser("screen", help="Run Stage 0 screener on local books and interviews")

    p_ingest = sub.add_parser("ingest", help="Run Stage 0-1 parser for a screened item_id")
    p_ingest.add_argument("item_id", type=str)

    p_val = sub.add_parser("validate", help="Validate all Stage 0-8 artifacts in a run directory")
    p_val.add_argument("run_id", type=str)

    p_serve = sub.add_parser("serve", help="Start the Stage 0-8 visualization workbench")
    p_serve.add_argument("--host", default=os.environ.get("WORKBENCH_HOST", "127.0.0.1"))
    p_serve.add_argument("--port", type=int, default=int(os.environ.get("WORKBENCH_PORT", "8000")))
    p_serve.add_argument("--auth-user", default=os.environ.get("WORKBENCH_USER") or None)
    p_serve.add_argument("--auth-password", default=os.environ.get("WORKBENCH_PASSWORD") or None)

    args = parser.parse_args()
    runs_root: Path = args.runs_root
    datasets_root: Path = args.datasets_root

    if args.cmd == "seed-demo":
        rd = seed_demo_b001(runs_root)
        print(f"Seeded demo run at {rd}")
    elif args.cmd == "screen":
        summary = write_screening_catalog(runs_root, datasets_root)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.cmd == "ingest":
        rd = ingest_item_by_id(args.item_id, runs_root)
        report = validate_run_dir(rd)
        print(
            json.dumps(
                {"run_dir": str(rd), "valid": report["valid"], "stage_status": report["stage_status"]},
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.cmd == "validate":
        rd = runs_root / args.run_id
        report = validate_run_dir(rd)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "serve":
        from src.web.server import run_server

        run_server(
            host=args.host,
            port=args.port,
            runs_root=runs_root,
            datasets_root=datasets_root,
            auth_user=args.auth_user,
            auth_password=args.auth_password,
        )


if __name__ == "__main__":
    main()
