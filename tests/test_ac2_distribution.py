"""AC1 分布：3 类原始记录数量与说明一致（速记 10、转写 12、会谈 8）。"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "evals" / "suites" / "biz_ai.visit_notes"


def load_cases():
    text = (SUITE / "cases.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def test_distribution_matches_spec():
    counts = Counter(c["tags"][0] for c in load_cases())
    assert counts == {"shorthand": 10, "transcript": 12, "meeting": 8}


def test_record_type_matches_tag():
    for c in load_cases():
        assert c["input"]["record_type"] == c["tags"][0]


def test_stats_passes():
    proc = subprocess.run([sys.executable, "scripts/stats.py", str(SUITE)],
                          cwd=ROOT, text=True, capture_output=True)
    assert proc.returncode == 0, proc.stdout
    assert "stats: PASS" in proc.stdout
    assert "shorthand：10 条" in proc.stdout
    assert "transcript：12 条" in proc.stdout
    assert "meeting：8 条" in proc.stdout


def test_points_shape():
    for c in load_cases():
        pts = c["expected_points"]
        assert 3 <= len(pts) <= 6
        assert any(p["must"] for p in pts)
        assert len({p["id"] for p in pts}) == len(pts)
