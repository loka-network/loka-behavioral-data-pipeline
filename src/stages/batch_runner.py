"""Background multi-book/interview batch queue with skip-completed, concurrency, and graceful stop."""

from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from src.llm.client import load_llm_config
from src.schemas.constants import STAGE_FILES
from src.stages.pipeline_runner import run_stages_2_to_8
from src.stages.stage0_1 import ingest_item_by_id


def _load_catalog_items(runs_root: Path, source_type: str, tier: str) -> list[dict[str, Any]]:
    fname = "interviews_screening.jsonl" if source_type == "interviews" else "books_screening.jsonl"
    p = runs_root / "_catalog" / fname
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    if tier != "all":
        rows = [r for r in rows if r.get("tier") == tier]
    return rows


def is_run_completed(run_dir: Path) -> bool:
    """Consider a run completed if Stage 8 training samples file exists and has >= 1 line."""
    p = run_dir / STAGE_FILES["stage_8_samples"]
    if not p.exists():
        return False
    return bool(p.read_text(encoding="utf-8").strip())


class BatchQueueManager:
    """Thread-safe background batch queue for running Stage 0-8 unattended."""

    def __init__(self, runs_root: Path) -> None:
        self.runs_root = runs_root
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._state: dict[str, Any] = {
            "status": "idle",  # idle | running | stopping | done | stopped | error
            "source_type": "books",
            "tier": "A_recommended",
            "workers": 2,
            "total": 0,
            "completed": 0,
            "skipped": 0,
            "failed": 0,
            "total_samples": 0,
            "active_items": [],
            "recent_logs": [],
            "started_at": None,
            "finished_at": None,
        }

    def status(self) -> dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self._state))

    def stop(self) -> dict[str, Any]:
        self._stop_event.set()
        with self._lock:
            if self._state["status"] == "running":
                self._state["status"] = "stopping"
                self._append_log("收到停止指令，等待当前运行中的条目收尾后停止...")
            return json.loads(json.dumps(self._state))

    def _append_log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self._state["recent_logs"].insert(0, f"[{ts}] {msg}")
        self._state["recent_logs"] = self._state["recent_logs"][:30]

    def start(
        self,
        source_type: str = "books",
        tier: str = "A_recommended",
        limit: int = 20,
        workers: int = 2,
        skip_completed: bool = True,
        item_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        cfg = load_llm_config(self.runs_root)
        if not cfg.api_key:
            raise ValueError("请先点击右上角「⚙ API 配置」填写并保存 API Key，再启动批量处理。")

        with self._lock:
            if self._state["status"] in ("running", "stopping"):
                return json.loads(json.dumps(self._state))

        if item_ids:
            targets = [{"item_id": iid, "title": iid} for iid in item_ids]
        else:
            all_items = _load_catalog_items(self.runs_root, source_type=source_type, tier=tier)
            targets = all_items[: max(1, limit)]

        if not targets:
            raise ValueError("当前筛选条件下没有可处理的条目，请先上传或调整筛选等级。")

        workers = max(1, min(4, int(workers)))
        self._stop_event.clear()

        with self._lock:
            self._state = {
                "status": "running",
                "source_type": source_type,
                "tier": tier,
                "workers": workers,
                "total": len(targets),
                "completed": 0,
                "skipped": 0,
                "failed": 0,
                "total_samples": 0,
                "active_items": [],
                "recent_logs": [],
                "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "finished_at": None,
            }
            self._append_log(f"批量队列启动：共 {len(targets)} 条（{source_type}/{tier}），并发 {workers} 个")

        def _process_one(item: dict[str, Any]) -> None:
            iid = item["item_id"]
            title = item.get("title") or iid
            if self._stop_event.is_set():
                return

            run_dir = self.runs_root / iid
            if skip_completed and is_run_completed(run_dir):
                cnt = sum(1 for l in (run_dir / STAGE_FILES["stage_8_samples"]).read_text(encoding="utf-8").splitlines() if l.strip())
                with self._lock:
                    self._state["skipped"] += 1
                    self._state["total_samples"] += cnt
                    self._append_log(f"↷ 跳过已完成：{title}（已有 {cnt} 条样本）")
                return

            with self._lock:
                self._state["active_items"].append({"item_id": iid, "title": title, "msg": "Stage 0–1 切分中..."})
            try:
                if not (run_dir / STAGE_FILES["stage_1"]).exists():
                    ingest_item_by_id(iid, self.runs_root)

                def _cb(_stage: str, pct: int, msg: str) -> None:
                    with self._lock:
                        for act in self._state["active_items"]:
                            if act["item_id"] == iid:
                                act["msg"] = f"{pct}% {msg}"
                                break

                val = run_stages_2_to_8(iid, self.runs_root, progress_cb=_cb)
                sample_cnt = val["stage_status"]["stage_8_samples"]["count"]
                with self._lock:
                    self._state["completed"] += 1
                    self._state["total_samples"] += sample_cnt
                    self._append_log(f"✓ 完成：{title} → 合格样本 {sample_cnt} 条")
            except Exception as e:
                with self._lock:
                    self._state["failed"] += 1
                    self._append_log(f"✕ 失败（已跳过）：{title} — {e}")
            finally:
                with self._lock:
                    self._state["active_items"] = [a for a in self._state["active_items"] if a["item_id"] != iid]

        def _coordinator() -> None:
            try:
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futs = [pool.submit(_process_one, it) for it in targets]
                    for fut in as_completed(futs):
                        try:
                            fut.result()
                        except Exception:
                            pass
                with self._lock:
                    was_stopped = self._stop_event.is_set()
                    self._state["status"] = "stopped" if was_stopped else "done"
                    self._state["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    self._append_log(
                        f"{'队列已停止' if was_stopped else '批量队列全部完成'}！完成 {self._state['completed']}，跳过 {self._state['skipped']}，失败 {self._state['failed']}，累计样本 {self._state['total_samples']} 条。"
                    )
            except Exception as e:
                with self._lock:
                    self._state["status"] = "error"
                    self._state["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    self._append_log(f"队列异常终止：{e}")

        threading.Thread(target=_coordinator, daemon=True).start()
        return self.status()
