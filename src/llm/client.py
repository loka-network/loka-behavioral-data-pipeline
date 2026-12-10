"""Zero-dependency OpenAI-compatible LLM client and hot-reloadable config store."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class LLMConfig:
    base_url: str = "https://api.deepseek.com"
    api_key: str = ""
    extractor_model: str = "deepseek-v4-flash"
    verifier_model: str = "deepseek-v4-pro"
    temperature: float = 0.1
    timeout_seconds: int = 180
    chunk_size: int = 20
    max_chunks: int = 12

    def to_public_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["has_api_key"] = bool(self.api_key)
        d["api_key_masked"] = mask_api_key(self.api_key)
        d.pop("api_key", None)
        return d


def mask_api_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return "*" * len(key)
    return f"{key[:6]}...{key[-4:]}"


def _config_path(runs_root: Path) -> Path:
    return runs_root / "_config" / "llm_config.json"


def load_llm_config(runs_root: Path) -> LLMConfig:
    """Load config from runs/_config/llm_config.json with env var fallbacks."""
    cfg = LLMConfig(
        base_url=os.environ.get("LLM_BASE_URL", "https://api.deepseek.com").strip() or "https://api.deepseek.com",
        api_key=os.environ.get("LLM_API_KEY", os.environ.get("DEEPSEEK_API_KEY", "")).strip(),
        extractor_model=os.environ.get("LLM_EXTRACTOR_MODEL", "deepseek-v4-flash").strip() or "deepseek-v4-flash",
        verifier_model=os.environ.get("LLM_VERIFIER_MODEL", "deepseek-v4-pro").strip() or "deepseek-v4-pro",
    )
    p = _config_path(runs_root)
    if p.exists():
        try:
            saved = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                if saved.get("base_url"):
                    cfg.base_url = str(saved["base_url"]).strip().rstrip("/")
                if saved.get("api_key"):
                    cfg.api_key = str(saved["api_key"]).strip()
                if saved.get("extractor_model"):
                    cfg.extractor_model = str(saved["extractor_model"]).strip()
                if saved.get("verifier_model"):
                    cfg.verifier_model = str(saved["verifier_model"]).strip()
                if saved.get("temperature") is not None:
                    cfg.temperature = float(saved["temperature"])
                if saved.get("timeout_seconds") is not None:
                    cfg.timeout_seconds = int(saved["timeout_seconds"])
                if saved.get("chunk_size") is not None:
                    cfg.chunk_size = max(5, min(80, int(saved["chunk_size"])))
                if saved.get("max_chunks") is not None:
                    cfg.max_chunks = max(1, min(100, int(saved["max_chunks"])))
        except Exception:
            pass
    return cfg


def save_llm_config(runs_root: Path, updates: dict[str, Any]) -> LLMConfig:
    """Persist updated LLM config without restarting server. Blank api_key preserves existing key."""
    cur = load_llm_config(runs_root)
    if updates.get("base_url"):
        cur.base_url = str(updates["base_url"]).strip().rstrip("/")
    if updates.get("api_key"):
        cur.api_key = str(updates["api_key"]).strip()
    if updates.get("extractor_model"):
        cur.extractor_model = str(updates["extractor_model"]).strip()
    if updates.get("verifier_model"):
        cur.verifier_model = str(updates["verifier_model"]).strip()
    if updates.get("temperature") is not None:
        cur.temperature = float(updates["temperature"])
    if updates.get("chunk_size") is not None:
        cur.chunk_size = max(5, min(80, int(updates["chunk_size"])))
    if updates.get("max_chunks") is not None:
        cur.max_chunks = max(1, min(100, int(updates["max_chunks"])))

    p = _config_path(runs_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(asdict(cur), ensure_ascii=False, indent=2), encoding="utf-8")
    return cur


def _extract_json_block(text: str) -> Any:
    text = text.strip()
    # Strip markdown code fences if present
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try finding outermost {...} or [...]
        m = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
        if m:
            return json.loads(m.group(1))
        raise


class LLMClient:
    """Lightweight OpenAI-compatible chat completions client."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def _endpoint(self) -> str:
        base = self.config.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def chat_text(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        max_tokens: int = 8192,
        retries: int = 2,
        json_mode: bool = False,
    ) -> dict[str, Any]:
        if not self.config.api_key:
            raise ValueError("未配置 API Key，请先点击右上角「⚙ API 配置」填写并保存。")
        model_name = model or self.config.extractor_model
        payload: dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        last_err: Exception | None = None
        for attempt in range(retries + 1):
            try:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(self._endpoint(), data=data, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                    raw = json.loads(resp.read().decode("utf-8"))
                msg = raw["choices"][0]["message"]
                return {
                    "content": msg.get("content") or "",
                    "model": raw.get("model", model_name),
                    "usage": raw.get("usage") or {},
                }
            except urllib.error.HTTPError as e:
                err_body = ""
                try:
                    err_body = e.read().decode("utf-8", errors="ignore")[:300]
                except Exception:
                    pass
                # If provider rejects response_format, retry without it
                if json_mode and e.code == 400 and "response_format" in payload:
                    payload.pop("response_format", None)
                    json_mode = False
                    continue
                last_err = RuntimeError(f"HTTP {e.code}: {err_body or e.reason}")
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError, KeyError) as e:
                last_err = e
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"LLM API call failed ({model_name}): {last_err}")

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 8192,
    ) -> Any:
        last_err: Exception | None = None
        for attempt in range(2):
            sys_p = (
                system_prompt
                if attempt == 0
                else system_prompt + " IMPORTANT: Escape all double quotes inside JSON string values as \\\" and return valid JSON."
            )
            res = self.chat_text(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": user_prompt},
                ],
                model=model,
                max_tokens=max_tokens,
                json_mode=True,
            )
            try:
                return _extract_json_block(res["content"])
            except Exception as e:
                last_err = e
        raise last_err if last_err else RuntimeError("chat_json failed")

    def test_connection(self) -> dict[str, Any]:
        ext = self.chat_text(
            messages=[{"role": "user", "content": "Reply with OK"}],
            model=self.config.extractor_model,
            max_tokens=16,
            retries=0,
        )
        ver = self.chat_text(
            messages=[{"role": "user", "content": "Reply with OK"}],
            model=self.config.verifier_model,
            max_tokens=16,
            retries=0,
        )
        return {
            "ok": True,
            "extractor": {"requested": self.config.extractor_model, "returned": ext["model"], "reply": ext["content"].strip()},
            "verifier": {"requested": self.config.verifier_model, "returned": ver["model"], "reply": ver["content"].strip()},
        }
