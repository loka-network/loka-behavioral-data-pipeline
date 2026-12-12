"""Unit tests for Stage 0-8 schemas, anti-leakage checks, screener, Stage 0-1 parsers, and export."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.demo_seed import seed_demo_b001
from src.schemas.validators import validate_profile, validate_run_dir, validate_sample
from src.stages.stage0_1 import ingest_autobiography, ingest_interview
from src.stages.stage8_export import format_samples_for_training


class PipelinePhase1Tests(unittest.TestCase):
    def test_demo_b001_validates_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rd = seed_demo_b001(Path(tmp))
            report = validate_run_dir(rd)
            self.assertTrue(report["valid"], msg=f"Unexpected issues: {report['issues']}")
            self.assertEqual(report["stage_status"]["stage_1"]["count"], 5)
            self.assertEqual(report["stage_status"]["stage_3"]["count"], 5)
            self.assertEqual(report["stage_status"]["stage_4a"]["count"], 2)
            self.assertEqual(report["stage_status"]["stage_8_samples"]["count"], 6)
            self.assertGreater(report["profile_fill_stats"]["tier1_avg_filled"], 0)

    def test_future_leakage_in_profile_is_caught(self) -> None:
        bad_profile = {
            "person_id": "P001",
            "profile_id": "P001_BAD",
            "cutoff": {"type": "before_event", "target_event_id": "E028", "time_id": "T028"},
            "history_event_ids": ["E025", "E028"],
            "dimensions": {k: {} for k in [
                "demographics", "personality", "moral_values", "personal_values",
                "cognitive_style", "risk_preferences", "social_preferences", "decision_style",
                "conflict_style", "emotional_patterns", "motivations", "life_goals",
                "socioeconomic_state", "social_relationships", "behavioral_patterns",
            ]},
        }
        issues = validate_profile(bad_profile)
        self.assertTrue(any("future_leakage" in i.message for i in issues))

    def test_motivation_perception_leakage_is_caught(self) -> None:
        bad_sample = {
            "sample_id": "S1",
            "person_id": "P001",
            "target_event_id": "E028",
            "task": "motivation",
            "input": {"scenario": {"description": "x", "perception": "leaked reason"}, "question": "why?"},
            "output": {"value": ["reason"]},
            "metadata": {"group_id": "G1"},
        }
        issues = validate_sample(bad_sample)
        self.assertTrue(any("label_leakage" in i.message for i in issues))

    def test_autobiography_and_interview_stage01_ingestion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            book_txt = tmp_path / "sample_book.txt"
            book_txt.write_text(
                "CHAPTER I Early Years\n\n"
                "In 1890, when I was 20 years old, I decided to leave home and seek work in the city.\n\n"
                "CHAPTER II Turning Point\n\n"
                "My supervisor asked me to sign a false ledger, and I refused because I valued my integrity.\n",
                encoding="utf-8",
            )
            rd = ingest_autobiography(
                {
                    "item_id": "test_book",
                    "title": "My Life",
                    "author": "Test Author",
                    "language": "en",
                    "collection": "test",
                    "license": "Public Domain",
                    "file_path": str(book_txt),
                },
                tmp_path / "runs",
            )
            rep = validate_run_dir(rd)
            self.assertTrue(rep["valid"], msg=rep["issues"])
            self.assertEqual(rep["stage_status"]["stage_1"]["count"], 2)

            iv_txt = tmp_path / "sample_iv_transcript.txt"
            iv_txt.write_text(
                "**Adam Stacoviak:** Welcome to the show! Why did you leave your old company?\n\n"
                "**Jane Doe:** In 2019 I decided to resign because I wanted to build open-source tools.\n",
                encoding="utf-8",
            )
            rd_iv = ingest_interview(
                {
                    "item_id": "test_iv",
                    "title": "[2020] Building OSS",
                    "subject_name": "Jane Doe",
                    "language": "en",
                    "collection": "changelog_interviews_en",
                    "license": "MIT",
                    "file_path": str(iv_txt),
                },
                tmp_path / "runs",
            )
            rep_iv = validate_run_dir(rd_iv)
            self.assertTrue(rep_iv["valid"], msg=rep_iv["issues"])
            self.assertEqual(rep_iv["stage_status"]["stage_1"]["count"], 2)

    def test_stage8_prompt_formatter(self) -> None:
        samples = [
            {
                "sample_id": "S1",
                "task": "action",
                "input": {
                    "temporal_context": {"age": 28, "life_stage": "early"},
                    "profile": {"demographics": {"occupation": "inspector", "location": None}},
                    "history": [{"summary": "Started work at 25."}],
                    "scenario": {
                        "description": "Boss asked to alter report.",
                        "context": {"counterparty_role": "supervisor", "social_pressure": None},
                        "constraints": {"ethical_violation": "falsifying inspection ledger", "safety_risk": None},
                    },
                    "question": "Facing pressure from his supervisor to alter the report, how would he respond?",
                    "options": [],
                },
                "output": {"value": "Refused"},
                "metadata": {"group_id": "G1", "profile_id": "P1"},
            }
        ]
        raw = format_samples_for_training(samples, fmt="raw")
        self.assertNotIn("metadata", raw[0])
        self.assertNotIn("sample_id", raw[0])
        self.assertNotIn("options", raw[0])
        self.assertEqual(raw[0]["profile"], {"demographics": {"occupation": "inspector"}})
        self.assertEqual(raw[0]["context"]["counterparty_role"], "supervisor")
        self.assertNotIn("social_pressure", raw[0]["context"])
        self.assertEqual(raw[0]["output"], "Refused")

        msgs = format_samples_for_training(samples, fmt="messages")
        self.assertEqual(len(msgs[0]["messages"]), 3)
        self.assertNotIn("metadata", msgs[0])
        pp = format_samples_for_training(samples, fmt="paper_prompt")
        self.assertIn("TASK: action", pp[0]["prompt"])
        self.assertNotIn("metadata", pp[0])

        # Verify diverse dialogue & tradeoff tasks validate and export cleanly
        for t_name, q_txt, out_val in [
            ("dialogue", "Your mother asks if taking the Morocco post will hurt your career. How do you reply?", "I will accept the post so you and my brothers are cared for."),
            ("tradeoff", "Between career promotion and supporting his widowed mother, which does he prioritize?", "He prioritizes family financial duty over direct diplomatic promotion."),
        ]:
            s_div = {
                "sample_id": f"S_{t_name}",
                "person_id": "P1",
                "target_event_id": "E1",
                "task": t_name,
                "input": {
                    "temporal_context": {"age": 28, "life_stage": "early"},
                    "profile": {"demographics": {"sex": "male"}, "moral_values": {"loyalty": "high"}},
                    "history": [{"summary": "Prior event."}],
                    "scenario": {"description": "Dilemma."},
                    "question": q_txt,
                    "options": [],
                },
                "output": {"value": out_val},
                "metadata": {"group_id": "G1"},
            }
            self.assertEqual(validate_sample(s_div), [])
            exp = format_samples_for_training([s_div], fmt="raw")[0]
            self.assertEqual(exp["task"], t_name)
            self.assertEqual(exp["output"], out_val)
            self.assertNotIn("metadata", exp)

    def test_workbench_basic_auth_and_health(self) -> None:
        import base64
        import io
        from email.message import Message
        from src.web.server import make_handler

        def dispatch_get(handler_cls: type, path: str, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
            h = handler_cls.__new__(handler_cls)
            h.path = path
            h.headers = Message()
            for k, v in (headers or {}).items():
                h.headers[k] = v
            h.wfile = io.BytesIO()
            captured: list[int] = []
            h.send_response = lambda code, *a, **kw: captured.append(int(code))
            h.send_header = lambda *a, **kw: None
            h.end_headers = lambda: None
            h.do_GET()
            return captured[0], h.wfile.getvalue()

        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"
            seed_demo_b001(runs_root)
            handler_cls = make_handler(runs_root=runs_root, auth_user="admin", auth_password="secret")

            status, body = dispatch_get(handler_cls, "/health")
            self.assertEqual(status, 200)
            self.assertIn(b'"ok"', body)

            status, _ = dispatch_get(handler_cls, "/api/overview")
            self.assertEqual(status, 401)

            tok = base64.b64encode(b"admin:secret").decode("ascii")
            status, body = dispatch_get(handler_cls, "/api/overview", {"Authorization": f"Basic {tok}"})
            self.assertEqual(status, 200)
            self.assertIn(b"demo_B001_P001", body)

    def test_upload_single_book_and_zip_archive(self) -> None:
        import io
        import json
        import zipfile
        from email.message import Message
        from src.web.server import make_handler

        def dispatch_post(handler_cls: type, path: str, payload: bytes) -> tuple[int, dict]:
            h = handler_cls.__new__(handler_cls)
            h.path = path
            h.headers = Message()
            h.headers["Content-Length"] = str(len(payload))
            h.rfile = io.BytesIO(payload)
            h.wfile = io.BytesIO()
            captured: list[int] = []
            h.send_response = lambda code, *a, **kw: captured.append(int(code))
            h.send_header = lambda *a, **kw: None
            h.end_headers = lambda: None
            h.do_POST()
            return captured[0], json.loads(h.wfile.getvalue().decode("utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            runs_root = tmp_path / "runs"
            ds_root = tmp_path / "datasets"
            handler_cls = make_handler(runs_root=runs_root, datasets_root=ds_root)

            # 1. Upload single .txt autobiography
            book_bytes = (
                b"CHAPTER I\n\nIn 1890 when I was 20 years old, I decided to leave home because I wanted to study.\n"
            )
            status, data = dispatch_post(handler_cls, "/api/upload?target=books&filename=My_Autobiography.txt&auto_screen=1", book_bytes)
            self.assertEqual(status, 200)
            self.assertEqual(data["saved_files"], ["My_Autobiography.txt"])
            self.assertEqual(data["summary"]["books_total"], 1)

            # 2. Upload .zip archive containing an interview
            zbuf = io.BytesIO()
            with zipfile.ZipFile(zbuf, "w") as zf:
                zf.writestr("folder/ep1.txt", "**Host:** Why did you resign?\n\n**Alice:** I decided to resign in 2022 because I wanted independence.\n")
                zf.writestr("__MACOSX/._ep1.txt", "junk")
            status, data = dispatch_post(handler_cls, "/api/upload?target=interviews&filename=batch.zip&auto_screen=1", zbuf.getvalue())
            self.assertEqual(status, 200)
            self.assertEqual(data["saved_files"], ["ep1.txt"])
            self.assertEqual(data["summary"]["interviews_total"], 1)

    def test_hot_reload_llm_config_preserves_key_and_masks(self) -> None:
        from src.llm.client import load_llm_config, save_llm_config

        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"
            cfg1 = save_llm_config(
                runs_root,
                {
                    "base_url": "https://api.deepseek.com/",
                    "api_key": "sk-test1234567890abcd",
                    "extractor_model": "deepseek-v4-flash",
                    "verifier_model": "deepseek-v4-pro",
                },
            )
            self.assertEqual(cfg1.base_url, "https://api.deepseek.com")
            pub = cfg1.to_public_dict()
            self.assertTrue(pub["has_api_key"])
            self.assertNotIn("api_key", pub)
            self.assertEqual(pub["api_key_masked"], "sk-tes...abcd")

            # Updating model with blank api_key must preserve existing key
            cfg2 = save_llm_config(runs_root, {"extractor_model": "deepseek-v4-pro", "api_key": ""})
            self.assertEqual(cfg2.api_key, "sk-test1234567890abcd")
            self.assertEqual(load_llm_config(runs_root).extractor_model, "deepseek-v4-pro")

    def test_smart_quote_snapping_recovers_verbatim_substring(self) -> None:
        from src.stages.pipeline_runner import _filter_verbatim_evidence

        seg_map = {"SEG001": "He said, “I won’t go—because it’s wrong.” And left."}
        # LLM returns straight ASCII quotes instead of curly quotes
        ev = [{"segment_id": "SEG001", "quote": 'He said, "I won\'t go-because it\'s wrong."'}]
        cleaned = _filter_verbatim_evidence(ev, seg_map)
        self.assertEqual(len(cleaned), 1)
        self.assertIn(cleaned[0]["quote"], seg_map["SEG001"])
        self.assertEqual(cleaned[0]["quote"], "He said, “I won’t go—because it’s wrong.”")

    def test_age_derivation_and_profile_whitelist(self) -> None:
        from src.stages.pipeline_runner import ALLOWED_PROFILE_KEYS, _derive_age, _empty_dimensions, _set_nested

        derived = _derive_age({"start": "1860-11-06", "end": "1860-11-06"}, None, birth_year=1838)
        self.assertEqual(derived, {"min": 22, "max": 22, "basis": "derived"})

        dims = _empty_dimensions()
        for k in ALLOWED_PROFILE_KEYS:
            self.assertTrue(_set_nested(dims, k, "test_val"), msg=f"Whitelist key not in dimensions: {k}")

    def test_batch_skip_completed_and_export_all(self) -> None:
        import io
        import json
        from email.message import Message
        from src.stages.batch_runner import is_run_completed
        from src.web.server import make_handler

        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"
            # Seed a real run folder (not demo_B001_P001)
            real_run = runs_root / "upb_book_1"
            real_run.mkdir(parents=True)
            self.assertFalse(is_run_completed(real_run))
            (real_run / "08_training_samples.jsonl").write_text(
                json.dumps(
                    {
                        "sample_id": "S1",
                        "task": "action",
                        "input": {
                            "temporal_context": {"age": 30, "life_stage": "early"},
                            "profile": {
                                "demographics": {"sex": "male", "occupation": "teacher"},
                                "moral_values": {"integrity": "high"},
                            },
                            "history": [{"event_id": "E001", "summary": "Taught at a country school."}],
                            "scenario": {"description": "x"},
                            "question": "q",
                            "options": [],
                        },
                        "output": {"value": "did y"},
                        "metadata": {"group_id": "G1"},
                    }
                )
                + "\n"
                + json.dumps(
                    {
                        "sample_id": "S2_COLD",
                        "task": "motivation",
                        "input": {
                            "temporal_context": {"age": None, "life_stage": "early"},
                            "profile": {},
                            "history": [],
                            "scenario": {"description": "cold start"},
                            "question": "why?",
                            "options": [],
                        },
                        "output": {"value": ["reason"]},
                        "metadata": {"group_id": "G2"},
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            self.assertTrue(is_run_completed(real_run))

            handler_cls = make_handler(runs_root=runs_root)
            h = handler_cls.__new__(handler_cls)
            h.path = "/api/export/all?format=messages"
            h.headers = Message()
            h.wfile = io.BytesIO()
            captured: list[int] = []
            h.send_response = lambda code, *a, **kw: captured.append(int(code))
            h.send_header = lambda *a, **kw: None
            h.end_headers = lambda: None
            h.do_GET()
            self.assertEqual(captured[0], 200)
            res = json.loads(h.wfile.getvalue().decode("utf-8"))
            self.assertEqual(res["run_count"], 1)
            self.assertEqual(res["count"], 1)
            self.assertEqual(res["filtered_leakage_count"], 1)

            # include_cold_start=1 returns both samples
            h2 = handler_cls.__new__(handler_cls)
            h2.path = "/api/export/all?format=messages&include_cold_start=1"
            h2.headers = Message()
            h2.wfile = io.BytesIO()
            captured2: list[int] = []
            h2.send_response = lambda code, *a, **kw: captured2.append(int(code))
            h2.send_header = lambda *a, **kw: None
            h2.end_headers = lambda: None
            h2.do_GET()
            self.assertEqual(captured2[0], 200)
            res2 = json.loads(h2.wfile.getvalue().decode("utf-8"))
            self.assertEqual(res2["count"], 2)

    def test_third_person_memoir_and_frontmatter_and_posthumous_guards(self) -> None:
        from src.screener.scanner import _score_book_text
        from src.stages.pipeline_runner import _rule_check_sample_leakage
        from src.stages.stage0_1 import _is_frontmatter_paragraph

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "hay.txt"
            p.write_text("CHAPTER I\n\nIn 1846 he decided to act firmly during the diplomatic mission. " * 400, encoding="utf-8")
            # Daughter-compiled memoir is KEPT in third_person_or_compiled mode with true subject extracted
            res_hay = _score_book_text(
                "hay", "A Memoir of Sir John Drummond Hay", "Louisa Brooks and Alice Drummond-Hay",
                "en", "test", p, "PD",
            )
            self.assertNotEqual(res_hay["tier"], "C_exclude")
            self.assertEqual(res_hay["subject_name"], "Sir John Drummond Hay")
            self.assertEqual(res_hay["narrative_mode"], "third_person_or_compiled")
            self.assertEqual(res_hay["compiler_or_author"], "Louisa Brooks and Alice Drummond-Hay")

            # Genuine personal memoirs by the subject himself stays first_person
            res_sheridan = _score_book_text(
                "sheridan", "Personal Memoirs of P. H. Sheridan", "Philip H. Sheridan",
                "en", "test", p, "PD",
            )
            self.assertNotEqual(res_sheridan["tier"], "C_exclude")
            self.assertEqual(res_sheridan["narrative_mode"], "first_person")

        # Frontmatter detector
        self.assertTrue(_is_frontmatter_paragraph("PREFACE", "After his death we compiled this memoir.", 1, True))
        self.assertTrue(_is_frontmatter_paragraph("Preface / Opening", "Frontispiece ... Table of Contents", 1, False))
        self.assertTrue(_is_frontmatter_paragraph("Preface / Opening", "Written for His Boys", 1, False))
        self.assertFalse(_is_frontmatter_paragraph("Preface / Opening", "I was born March 15th 1838 in Indiana.", 15, False))
        self.assertFalse(_is_frontmatter_paragraph("CHAPTER I", "In 1850 I decided to leave home.", 1, True))

        # Posthumous leakage rule check
        leaky_sample = {
            "sample_id": "S_LEAK",
            "input": {
                "profile": {"demographics": {"occupation": "Co-compiler of father's memoir"}},
                "history": [{"summary": "After his death, the daughters compiled this memoir."}],
            },
            "output": {"value": "refuse"},
        }
        issues = _rule_check_sample_leakage(leaky_sample)
        self.assertTrue(any(i["code"] == "future_leakage" for i in issues))

    def test_cold_start_sample_filter(self) -> None:
        from src.stages.pipeline_runner import _count_profile_fields, _is_cold_start_sample

        self.assertEqual(_count_profile_fields({}), 0)
        self.assertEqual(_count_profile_fields({"demographics": {"sex": "male", "age": None}}), 1)
        self.assertEqual(
            _count_profile_fields(
                {
                    "demographics": {"sex": "male", "occupation": "teacher"},
                    "behavioral_patterns": {"conditional_rules": [{"condition": "c", "response": "r"}]},
                }
            ),
            3,
        )
        # Empty history -> cold start
        self.assertTrue(_is_cold_start_sample({"input": {"history": [], "profile": {"a": {"x": 1, "y": 2}}}}))
        # < 2 profile attributes -> cold start
        self.assertTrue(_is_cold_start_sample({"input": {"history": [{"event_id": "E1"}], "profile": {"demographics": {"sex": "male"}}}}))
        # >= 1 history and >= 2 profile attributes -> valid
        self.assertFalse(
            _is_cold_start_sample(
                {
                    "input": {
                        "history": [{"event_id": "E1"}],
                        "profile": {"demographics": {"sex": "male"}, "moral_values": {"integrity": "high"}},
                    }
                }
            )
        )


if __name__ == "__main__":
    unittest.main()
