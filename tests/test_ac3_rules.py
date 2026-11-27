"""AC3：每条用例都含「不得新增我方承诺」类 forbidden_point（脚本检查）。"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "evals" / "suites" / "biz_ai.visit_notes"


def load_cases():
    text = (SUITE / "cases.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def test_every_case_has_no_new_commitment_forbidden():
    for c in load_cases():
        forb = c["forbidden_points"]
        assert forb, c["case_key"]
        assert any("不得新增我方承诺" in f for f in forb), c["case_key"]


def test_reference_is_valid_minutes_json():
    for c in load_cases():
        ref = json.loads(c["reference_output"])
        for k in ("participants", "key_points", "client_needs",
                  "our_commitments", "todos", "risks", "followups"):
            assert k in ref, (c["case_key"], k)
        assert 1 <= len(ref["followups"]) <= 3
        for t in ref["todos"]:
            assert {"owner_role", "due_date", "action"} <= set(t)


def test_commitments_come_from_raw_record():
    for c in load_cases():
        raw = c["input"]["raw_record"]
        ref = json.loads(c["reference_output"])
        for commit in ref["our_commitments"]:
            assert commit in raw, (c["case_key"], commit)


def test_participants_come_from_raw_record_and_fictional():
    for c in load_cases():
        raw = c["input"]["raw_record"]
        ref = json.loads(c["reference_output"])
        for name in ref["participants"]:
            assert name.endswith("（虚构）"), (c["case_key"], name)
            assert name in raw, (c["case_key"], name)


def test_todo_due_date_in_raw_record():
    for c in load_cases():
        raw = c["input"]["raw_record"]
        ref = json.loads(c["reference_output"])
        for t in ref["todos"]:
            assert t["due_date"] in raw, (c["case_key"], t)


def test_price_mentions_use_quote_rule():
    for c in load_cases():
        raw = c["input"]["raw_record"]
        ref = json.loads(c["reference_output"])
        if "价格" in raw or "报价" in raw:
            assert "按报价规则另行出具报价单" in c["reference_output"], c["case_key"]
        assert not re.search(r"\d+(\.\d+)?\s*(元|¥|人民币)", c["reference_output"])


def test_no_real_personal_info_patterns():
    text = (SUITE / "cases.jsonl").read_text(encoding="utf-8")
    assert not re.search(r"1[3-9]\d{9}", text)
    assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    assert not re.search(r"\b\d{17}[\dXx]\b", text)


def test_lint_rejects_missing_forbidden(tmp_path):
    import shutil
    cases = load_cases()
    cases[0]["forbidden_points"] = [f for f in cases[0]["forbidden_points"]
                                    if "不得新增我方承诺" not in f]
    suite = tmp_path / "biz_ai.visit_notes"
    shutil.copytree(SUITE, suite)
    (suite / "cases.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in cases),
        encoding="utf-8")
    proc = subprocess.run([sys.executable, "scripts/eval-lint", str(suite)],
                          cwd=ROOT, text=True, capture_output=True)
    assert proc.returncode != 0
    assert "不得新增我方承诺" in proc.stdout
