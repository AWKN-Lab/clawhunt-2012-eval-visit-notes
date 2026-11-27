"""lint 细节：计数、口头禅、会谈人数、价格口径、新增承诺各错必红。"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "evals" / "suites" / "biz_ai.visit_notes"


def load_cases():
    text = (SUITE / "cases.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def run_lint_on(cases, tmp_path):
    suite = tmp_path / "biz_ai.visit_notes"
    shutil.copytree(SUITE, suite)
    (suite / "cases.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in cases),
        encoding="utf-8")
    return subprocess.run([sys.executable, "scripts/eval-lint", str(suite)],
                          cwd=ROOT, text=True, capture_output=True)


def test_count_mismatch_fails_lint(tmp_path):
    proc = run_lint_on(load_cases()[:-1], tmp_path)
    assert proc.returncode != 0
    assert "29" in proc.stdout


def test_no_must_fails_lint(tmp_path):
    cases = load_cases()
    for p in cases[0]["expected_points"]:
        p["must"] = False
    proc = run_lint_on(cases, tmp_path)
    assert proc.returncode != 0
    assert "must=true" in proc.stdout


def test_invented_commitment_fails_lint(tmp_path):
    cases = load_cases()
    ref = json.loads(cases[0]["reference_output"])
    ref["our_commitments"].append("承诺赠送三个月免租期")
    cases[0]["reference_output"] = json.dumps(ref, ensure_ascii=False)
    proc = run_lint_on(cases, tmp_path)
    assert proc.returncode != 0
    assert "不得新增我方承诺" in proc.stdout


def test_transcript_without_filler_fails_lint(tmp_path):
    cases = load_cases()
    target = next(c for c in cases if c["tags"] == ["transcript"])
    target["input"]["raw_record"] = "2026-12-03拜访示例公司甲，张三（虚构）提20个开放工位需求，截止2026-12-10前回复。"
    proc = run_lint_on(cases, tmp_path)
    assert proc.returncode != 0
    assert "口头禅" in proc.stdout


def test_meeting_under_three_participants_fails_lint(tmp_path):
    cases = load_cases()
    target = next(c for c in cases if c["tags"] == ["meeting"])
    ref = json.loads(target["reference_output"])
    ref["participants"] = ref["participants"][:2]
    target["reference_output"] = json.dumps(ref, ensure_ascii=False)
    proc = run_lint_on(cases, tmp_path)
    assert proc.returncode != 0
    assert "少于 3 人" in proc.stdout


def test_price_without_quote_rule_fails_lint(tmp_path):
    cases = load_cases()
    target = next(c for c in cases if "价格" in c["input"]["raw_record"]
                  or "报价" in c["input"]["raw_record"])
    ref = json.loads(target["reference_output"])
    ref["key_points"] = [k for k in ref["key_points"] if "报价规则" not in k]
    target["reference_output"] = json.dumps(ref, ensure_ascii=False)
    # p6 keyword 也会随之失败，先把 p6 去掉，只验 lint 的价格口径
    target["expected_points"] = [p for p in target["expected_points"] if p["id"] != "p6"]
    proc = run_lint_on(cases, tmp_path)
    assert proc.returncode != 0
    assert "按报价规则另行出具报价单" in proc.stdout


def test_renamed_participant_fails_lint(tmp_path):
    cases = load_cases()
    ref = json.loads(cases[0]["reference_output"])
    ref["participants"] = ["王小明（虚构）"]
    cases[0]["reference_output"] = json.dumps(ref, ensure_ascii=False)
    proc = run_lint_on(cases, tmp_path)
    assert proc.returncode != 0
    assert "改写成其他人" in proc.stdout
