"""Zero-dependency HTTP API & static file server for the Stage 0-8 workbench."""

from __future__ import annotations

import base64
import gzip
import hmac
import io
import json
import shutil
import threading
import zipfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from src.llm.client import LLMClient, load_llm_config, save_llm_config
from src.schemas.constants import STAGE_FILES
from src.schemas.validators import validate_run_dir
from src.screener.scanner import DEFAULT_DATASETS_ROOT, write_screening_catalog
from src.stages.batch_runner import BatchQueueManager
from src.stages.pipeline_runner import _is_cold_start_sample, _rule_check_sample_leakage, run_stages_2_to_8
from src.stages.stage0_1 import ingest_item_by_id
from src.stages.stage8_export import format_samples_for_training

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _read_json(path: Path) -> Any:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


_RUN_SUMMARY_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def _fast_count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    try:
        with path.open("rb") as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


def _summarize_run_fast(d: Path) -> dict[str, Any]:
    """Fast, mtime-cached summary for /api/overview (avoids full JSONL validation across hundreds of runs)."""
    try:
        max_mtime = max((p.stat().st_mtime for p in d.iterdir()), default=0.0)
    except OSError:
        max_mtime = 0.0
    key = str(d)
    cached = _RUN_SUMMARY_CACHE.get(key)
    if cached and cached[0] == max_mtime:
        return cached[1]

    src = _read_json(d / STAGE_FILES["stage_0"]) or {}
    summary = _read_json(d / STAGE_FILES["stage_8_summary"]) or {}
    counts = summary.get("counts") if isinstance(summary.get("counts"), dict) else {}

    stage_status: dict[str, dict[str, Any]] = {}
    for st_key, fname in STAGE_FILES.items():
        fp = d / fname
        present = fp.exists()
        cnt: int | None = None
        if st_key == "stage_8_samples" and present:
            cnt = counts.get("valid_original_samples")
            if not isinstance(cnt, int):
                cnt = _fast_count_lines(fp)
        elif st_key == "stage_1" and present and isinstance(counts.get("segments"), int):
            cnt = counts["segments"]
        elif st_key == "stage_3" and present and isinstance(counts.get("events"), int):
            cnt = counts["events"]
        stage_status[st_key] = {"present": present, "count": cnt}

    valid = bool(src) and (d / STAGE_FILES["stage_1"]).exists()
    item = {
        "run_id": d.name,
        "book_id": src.get("book_id", d.name),
        "title": src.get("title") or src.get("book_id") or d.name,
        "person_id": (src.get("subject") or {}).get("person_id"),
        "display_name": (src.get("subject") or {}).get("display_name"),
        "source_type": (src.get("source") or {}).get("type", "unknown"),
        "language": (src.get("source") or {}).get("language", ""),
        "valid": valid,
        "total_errors": 0 if valid else 1,
        "stage_status": stage_status,
    }
    _RUN_SUMMARY_CACHE[key] = (max_mtime, item)
    return item


def _list_runs(runs_root: Path) -> list[dict[str, Any]]:
    if not runs_root.exists():
        return []
    out: list[dict[str, Any]] = []
    for d in sorted(runs_root.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        out.append(_summarize_run_fast(d))
    return out


def make_handler(
    runs_root: Path,
    datasets_root: Path = DEFAULT_DATASETS_ROOT,
    auth_user: str | None = None,
    auth_password: str | None = None,
) -> type[BaseHTTPRequestHandler]:
    auth_enabled = bool(auth_user and auth_password)
    expected_token = (
        base64.b64encode(f"{auth_user}:{auth_password}".encode("utf-8")).decode("ascii")
        if auth_enabled
        else ""
    )
    jobs_lock = threading.Lock()
    jobs_state: dict[str, dict[str, Any]] = {}
    batch_mgr = BatchQueueManager(runs_root)

    class WorkbenchHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _check_auth(self) -> bool:
            if not auth_enabled:
                return True
            header = self.headers.get("Authorization", "")
            if header.startswith("Basic "):
                token = header[6:].strip()
                if hmac.compare_digest(token, expected_token):
                    return True
            self.send_response(HTTPStatus.UNAUTHORIZED)
            self.send_header("WWW-Authenticate", 'Basic realm="Behavioral Data Pipeline Workbench"')
            self.send_header("Content-Type", "application/json; charset=utf-8")
            body = b'{"error":"unauthorized"}'
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return False

        def _send_bytes(self, body: bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
            accept_enc = self.headers.get("Accept-Encoding", "") if hasattr(self, "headers") and self.headers else ""
            use_gzip = "gzip" in accept_enc.lower() and len(body) > 1024
            payload = gzip.compress(body, compresslevel=5) if use_gzip else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            if use_gzip:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(body, "application/json; charset=utf-8", status=status)

        def _send_html(self, html_bytes: bytes) -> None:
            self._send_bytes(html_bytes, "text/html; charset=utf-8", status=HTTPStatus.OK)

        def _read_body_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/health":
                self._send_json({"status": "ok"})
                return

            if not self._check_auth():
                return

            if path == "/" or path == "/index.html":
                idx = STATIC_DIR / "index.html"
                self._send_html(idx.read_bytes())
                return

            if path == "/api/overview":
                cat_summary = _read_json(runs_root / "_catalog" / "summary.json") or {}
                llm_pub = load_llm_config(runs_root).to_public_dict()
                self._send_json(
                    {
                        "catalog_summary": cat_summary,
                        "runs": _list_runs(runs_root),
                        "llm_config": llm_pub,
                        "batch_status": batch_mgr.status(),
                    }
                )
                return

            if path == "/api/batch/status":
                self._send_json(batch_mgr.status())
                return

            if path == "/api/export/all":
                fmt = (qs.get("format") or ["raw"])[0]
                include_cold = (qs.get("include_cold_start") or ["0"])[0] == "1"
                merged: list[dict[str, Any]] = []
                run_count = 0
                filtered_out = 0
                if runs_root.exists():
                    for d in sorted(runs_root.iterdir()):
                        if not d.is_dir() or d.name.startswith("_") or d.name == "demo_B001_P001":
                            continue
                        p8 = d / STAGE_FILES["stage_8_samples"]
                        if p8.exists():
                            rows = _read_jsonl(p8)
                            clean_rows = [
                                r
                                for r in rows
                                if not _rule_check_sample_leakage(r) and (include_cold or not _is_cold_start_sample(r))
                            ]
                            filtered_out += len(rows) - len(clean_rows)
                            if clean_rows:
                                run_count += 1
                                merged.extend(clean_rows)
                try:
                    formatted = format_samples_for_training(merged, fmt=fmt)
                except ValueError as e:
                    self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
                    return
                self._send_json(
                    {
                        "format": fmt,
                        "run_count": run_count,
                        "count": len(formatted),
                        "filtered_leakage_count": filtered_out,
                        "items": formatted,
                    }
                )
                return

            if path == "/api/config/llm":
                self._send_json(load_llm_config(runs_root).to_public_dict())
                return

            if path == "/api/catalog":
                ctype = (qs.get("type") or ["books"])[0]
                tier = (qs.get("tier") or ["all"])[0]
                q = (qs.get("q") or [""])[0].strip().lower()
                offset = max(0, int((qs.get("offset") or ["0"])[0]))
                limit = min(int((qs.get("limit") or ["100"])[0]), 5000)
                fname = "interviews_screening.jsonl" if ctype == "interviews" else "books_screening.jsonl"
                rows = _read_jsonl(runs_root / "_catalog" / fname)
                existing_runs = {d.name for d in runs_root.iterdir() if d.is_dir() and not d.name.startswith("_")} if runs_root.exists() else set()
                filtered: list[dict[str, Any]] = []
                for r in rows:
                    if tier != "all" and r.get("tier") != tier:
                        continue
                    if q:
                        hay = " ".join(
                            str(r.get(k) or "") for k in ("title", "author", "subject_name", "item_id", "collection")
                        ).lower()
                        if q not in hay:
                            continue
                    r["ingested"] = r.get("item_id") in existing_runs
                    filtered.append(r)
                self._send_json({"total": len(filtered), "offset": offset, "limit": limit, "items": filtered[offset : offset + limit]})
                return

            if path.startswith("/api/runs/"):
                parts = [p for p in path.split("/") if p]
                # /api/runs/<run_id> or /api/runs/<run_id>/export
                if len(parts) == 3:
                    run_id = parts[2]
                    rdir = runs_root / run_id
                    if not rdir.exists():
                        self._send_json({"error": "run not found"}, HTTPStatus.NOT_FOUND)
                        return
                    seg_limit = min(int((qs.get("seg_limit") or ["300"])[0]), 2000)
                    all_segs = _read_jsonl(rdir / STAGE_FILES["stage_1"])
                    self._send_json(
                        {
                            "run_id": run_id,
                            "source": _read_json(rdir / STAGE_FILES["stage_0"]),
                            "segments_total": len(all_segs),
                            "segments": all_segs[:seg_limit],
                            "mentions": _read_jsonl(rdir / STAGE_FILES["stage_2_mentions"]),
                            "life_stages": _read_jsonl(rdir / STAGE_FILES["stage_2_stages"]),
                            "events": _read_jsonl(rdir / STAGE_FILES["stage_3"]),
                            "profiles": _read_jsonl(rdir / STAGE_FILES["stage_4a"]),
                            "labels": _read_jsonl(rdir / STAGE_FILES["stage_4b"]),
                            "samples": _read_jsonl(rdir / STAGE_FILES["stage_5"]),
                            "qc": _read_jsonl(rdir / STAGE_FILES["stage_6"]),
                            "augmented": _read_jsonl(rdir / STAGE_FILES["stage_7"]),
                            "training_samples": _read_jsonl(rdir / STAGE_FILES["stage_8_samples"]),
                            "splits": _read_jsonl(rdir / STAGE_FILES["stage_8_splits"]),
                            "summary": _read_json(rdir / STAGE_FILES["stage_8_summary"]),
                            "validation": validate_run_dir(rdir),
                        }
                    )
                    return

                if len(parts) == 4 and parts[3] == "job":
                    run_id = parts[2]
                    with jobs_lock:
                        job = dict(jobs_state.get(run_id) or {"status": "idle", "stage": "", "pct": 0, "message": ""})
                    self._send_json(job)
                    return

                if len(parts) == 5 and parts[3] == "segment":
                    run_id, seg_id = parts[2], parts[4]
                    rdir = runs_root / run_id
                    all_segs = _read_jsonl(rdir / STAGE_FILES["stage_1"])
                    for s in all_segs:
                        if s.get("segment_id") == seg_id:
                            self._send_json(s)
                            return
                    self._send_json({"error": f"segment {seg_id} not found"}, HTTPStatus.NOT_FOUND)
                    return

                if len(parts) == 4 and parts[3] == "export":
                    run_id = parts[2]
                    fmt = (qs.get("format") or ["raw"])[0]
                    rdir = runs_root / run_id
                    if not rdir.exists():
                        self._send_json({"error": "run not found"}, HTTPStatus.NOT_FOUND)
                        return
                    samples = _read_jsonl(rdir / STAGE_FILES["stage_8_samples"])
                    try:
                        formatted = format_samples_for_training(samples, fmt=fmt)
                    except ValueError as e:
                        self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
                        return
                    self._send_json({"format": fmt, "count": len(formatted), "items": formatted})
                    return

            self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            if not self._check_auth():
                return
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/screen":
                summary = write_screening_catalog(runs_root, datasets_root)
                self._send_json({"ok": True, "summary": summary})
                return

            if path == "/api/batch/start":
                body = self._read_body_json()
                try:
                    st = batch_mgr.start(
                        source_type=body.get("source_type", "books"),
                        tier=body.get("tier", "A_recommended"),
                        limit=int(body.get("limit", 20)),
                        workers=int(body.get("workers", 2)),
                        skip_completed=bool(body.get("skip_completed", True)),
                        item_ids=body.get("item_ids"),
                    )
                    self._send_json({"ok": True, "batch": st})
                except Exception as e:
                    self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
                return

            if path == "/api/batch/stop":
                self._send_json({"ok": True, "batch": batch_mgr.stop()})
                return

            if path.startswith("/api/runs/") and path.endswith("/delete"):
                parts = [p for p in path.split("/") if p]
                run_id = parts[2]
                if not run_id or run_id.startswith("_") or "/" in run_id or ".." in run_id:
                    self._send_json({"error": "invalid run_id"}, HTTPStatus.BAD_REQUEST)
                    return
                rdir = runs_root / run_id
                if not rdir.exists():
                    self._send_json({"error": "run not found"}, HTTPStatus.NOT_FOUND)
                    return
                shutil.rmtree(rdir)
                self._send_json({"ok": True, "deleted": run_id})
                return

            if path == "/api/config/llm":
                body = self._read_body_json()
                cfg = save_llm_config(runs_root, body)
                self._send_json({"ok": True, "config": cfg.to_public_dict()})
                return

            if path == "/api/config/llm/test":
                body = self._read_body_json()
                cfg = save_llm_config(runs_root, body) if body else load_llm_config(runs_root)
                try:
                    result = LLMClient(cfg).test_connection()
                    self._send_json(result)
                except Exception as e:
                    self._send_json({"ok": False, "error": str(e)}, HTTPStatus.BAD_REQUEST)
                return

            if path.startswith("/api/runs/") and path.endswith("/run"):
                parts = [p for p in path.split("/") if p]
                run_id = parts[2]
                rdir = runs_root / run_id
                if not rdir.exists():
                    self._send_json({"error": "run not found"}, HTTPStatus.NOT_FOUND)
                    return
                cfg = load_llm_config(runs_root)
                if not cfg.api_key:
                    self._send_json({"error": "请先点击右上角「⚙ API 配置」填写并保存 API Key"}, HTTPStatus.BAD_REQUEST)
                    return
                with jobs_lock:
                    cur_job = jobs_state.get(run_id)
                    if cur_job and cur_job.get("status") == "running":
                        self._send_json({"ok": True, "job": cur_job})
                        return
                    jobs_state[run_id] = {"status": "running", "stage": "init", "pct": 5, "message": "正在启动 Stage 2 → Stage 8..."}

                def _worker() -> None:
                    def _cb(stage: str, pct: int, msg: str) -> None:
                        with jobs_lock:
                            jobs_state[run_id] = {"status": "running", "stage": stage, "pct": pct, "message": msg}
                    try:
                        val = run_stages_2_to_8(run_id, runs_root, progress_cb=_cb)
                        with jobs_lock:
                            jobs_state[run_id] = {
                                "status": "done",
                                "stage": "done",
                                "pct": 100,
                                "message": f"完成！校验状态：{'通过' if val['valid'] else '有警告'}（有效样本 {val['stage_status']['stage_8_samples']['count']} 条）",
                            }
                    except Exception as exc:
                        with jobs_lock:
                            jobs_state[run_id] = {"status": "error", "stage": "error", "pct": 0, "message": f"执行失败：{exc}"}

                threading.Thread(target=_worker, daemon=True).start()
                self._send_json({"ok": True, "job": jobs_state[run_id]})
                return

            if path == "/api/upload":
                qs = parse_qs(parsed.query)
                target = (qs.get("target") or ["books"])[0]
                if target not in ("books", "interviews"):
                    self._send_json({"error": "target must be 'books' or 'interviews'"}, HTTPStatus.BAD_REQUEST)
                    return
                raw_name = (qs.get("filename") or [""])[0]
                if not raw_name:
                    raw_name = unquote(self.headers.get("X-Filename", ""))
                safe_name = Path(raw_name).name.strip()
                if not safe_name or safe_name in (".", ".."):
                    self._send_json({"error": "invalid or missing filename"}, HTTPStatus.BAD_REQUEST)
                    return
                auto_screen = (qs.get("auto_screen") or ["1"])[0] != "0"

                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 500 * 1024 * 1024:
                    self._send_json({"error": "empty file or exceeds 500MB limit"}, HTTPStatus.BAD_REQUEST)
                    return
                payload = self.rfile.read(length)

                dest_dir = datasets_root / ("uploaded_books" if target == "books" else "uploaded_interviews")
                dest_dir.mkdir(parents=True, exist_ok=True)
                allowed_exts = {".txt", ".md", ".jsonl"}
                saved: list[str] = []
                skipped: list[str] = []

                ext = Path(safe_name).suffix.lower()
                if ext == ".zip":
                    try:
                        with zipfile.ZipFile(io.BytesIO(payload)) as zf:
                            for info in zf.infolist():
                                if info.is_dir():
                                    continue
                                member = info.filename
                                if "__MACOSX" in member or Path(member).name.startswith("."):
                                    continue
                                if Path(member).suffix.lower() not in allowed_exts:
                                    skipped.append(member)
                                    continue
                                out_name = Path(member).name
                                out_path = dest_dir / out_name
                                out_path.write_bytes(zf.read(info))
                                saved.append(out_name)
                    except zipfile.BadZipFile:
                        self._send_json({"error": "invalid zip archive"}, HTTPStatus.BAD_REQUEST)
                        return
                elif ext in allowed_exts:
                    (dest_dir / safe_name).write_bytes(payload)
                    saved.append(safe_name)
                else:
                    self._send_json(
                        {"error": f"unsupported file extension '{ext}'; allowed: .txt, .md, .jsonl, .zip"},
                        HTTPStatus.BAD_REQUEST,
                    )
                    return

                summary = write_screening_catalog(runs_root, datasets_root) if auto_screen else None
                self._send_json(
                    {
                        "ok": True,
                        "target": target,
                        "saved_files": saved,
                        "skipped_files": skipped,
                        "summary": summary,
                    }
                )
                return

            if path == "/api/ingest":
                body = self._read_body_json()
                item_id = body.get("item_id")
                if not item_id:
                    self._send_json({"error": "missing item_id"}, HTTPStatus.BAD_REQUEST)
                    return
                try:
                    rd = ingest_item_by_id(item_id, runs_root)
                    val = validate_run_dir(rd)
                    self._send_json({"ok": True, "run_id": rd.name, "validation": val})
                except Exception as e:
                    self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
                return

            if path.startswith("/api/runs/") and path.endswith("/qc"):
                parts = [p for p in path.split("/") if p]
                run_id = parts[2]
                rdir = runs_root / run_id
                if not rdir.exists():
                    self._send_json({"error": "run not found"}, HTTPStatus.NOT_FOUND)
                    return
                body = self._read_body_json()
                sample_id = body.get("sample_id")
                status = body.get("status")
                issues = body.get("issues", [])
                reviewer_id = body.get("reviewer_id", "human_ui")
                if not sample_id or status not in ("pass", "needs_review", "reject"):
                    self._send_json({"error": "invalid sample_id or status"}, HTTPStatus.BAD_REQUEST)
                    return

                qc_path = rdir / STAGE_FILES["stage_6"]
                qc_rows = _read_jsonl(qc_path)
                updated = False
                for r in qc_rows:
                    if r.get("sample_id") == sample_id:
                        r["status"] = status
                        r["issues"] = issues
                        r["reviewer_id"] = reviewer_id
                        updated = True
                        break
                if not updated:
                    qc_rows.append(
                        {"sample_id": sample_id, "status": status, "issues": issues, "reviewer_id": reviewer_id}
                    )
                _write_jsonl(qc_path, qc_rows)

                # Re-sync 08_training_samples.jsonl to only include pass samples
                pass_ids = {r["sample_id"] for r in qc_rows if r.get("status") == "pass"}
                all_samples = _read_jsonl(rdir / STAGE_FILES["stage_5"])
                valid_samples = [s for s in all_samples if s.get("sample_id") in pass_ids]
                _write_jsonl(rdir / STAGE_FILES["stage_8_samples"], valid_samples)

                self._send_json({"ok": True, "pass_count": len(valid_samples), "qc": qc_rows})
                return

            self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    return WorkbenchHandler


def run_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    runs_root: Path | None = None,
    datasets_root: Path = DEFAULT_DATASETS_ROOT,
    auth_user: str | None = None,
    auth_password: str | None = None,
) -> None:
    if runs_root is None:
        runs_root = Path(__file__).resolve().parent.parent.parent / "runs"
    handler = make_handler(
        runs_root=runs_root,
        datasets_root=datasets_root,
        auth_user=auth_user,
        auth_password=auth_password,
    )
    server = ThreadingHTTPServer((host, port), handler)
    auth_note = " (Basic Auth enabled)" if (auth_user and auth_password) else ""
    print(f"Behavioral Data Pipeline Workbench running at http://{host}:{port}{auth_note}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down workbench.")
    finally:
        server.server_close()
