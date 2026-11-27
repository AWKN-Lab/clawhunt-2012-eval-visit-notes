"""AC4：用 echo mock 跑通一次 eval-run 并生成报告。"""
import json
from pathlib import Path

from evaltools.runner import run_suite, score_point

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "evals" / "suites" / "biz_ai.visit_notes"


def test_eval_run_all_pass(tmp_path):
    report, code = run_suite(str(SUITE), tmp_path)
    assert code == 0
    assert report["total"] == 30
    assert report["passed"] == 30
    assert report["pass_rate"] == 1.0
    assert report["overall_pass"] is True
    assert (tmp_path / "eval-report.json").is_file()
    assert (tmp_path / "eval-report.md").is_file()
    saved = json.loads((tmp_path / "eval-report.json").read_text(encoding="utf-8"))
    assert saved["passed"] == 30
    assert all(c["passed"] for c in saved["cases"])


def test_score_point_types():
    assert score_point({"type": "keyword", "keywords": ["20个开放工位"]},
                       '{"client_needs": ["20个开放工位"]}') is True
    assert score_point({"type": "keyword", "keywords": ["20个开放工位"]},
                       '{"client_needs": []}') is False
    assert score_point({"type": "absent", "keywords": ["折扣"]}, "纪要无承诺") is True
    assert score_point({"type": "absent", "keywords": ["折扣"]}, "折扣五折") is False
    assert score_point({"type": "todo_date", "due_date": "2026-12-08"},
                       "截止2026-12-08前回复") is True
    assert score_point({"type": "todo_date", "due_date": "2026-12-08"},
                       "截止2026-12-09前回复") is False
    assert score_point({"type": "followup"},
                       '{"followups": ["电话确认"]}') is True
    assert score_point({"type": "followup"},
                       '{"followups": []}') is False
    assert score_point({"type": "followup"},
                       '{"followups": ["一", "二", "三", "四"]}') is False
