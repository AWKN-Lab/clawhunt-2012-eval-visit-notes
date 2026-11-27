"""分布统计脚本核心：输出 3 类分布、要点口径与三类业务规则核对。

通过条件：shorthand 10、transcript 12、meeting 8；每条要点 3-6 条
且至少 1 条 must=true；每条 forbidden_points 含「不得新增我方承诺」；
多方会谈纪要 participants 不少于 3 人；口语转写稿含口头禅；
原始记录提到价格或报价的用例，纪要写「按报价规则另行出具报价单」。
退出码 0 为通过，非 0 为不通过。
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from evaltools.common import (
    DISTRIBUTION, FILLER_WORDS, NO_NEW_COMMITMENT, QUOTE_RULE,
    load_cases, parse_reference, resolve_suite,
)


def stats_suite(suite_path: str) -> tuple[list[str], bool]:
    _, cases_path = resolve_suite(Path(suite_path))
    lines: list[str] = []
    ok = True
    cases, errors = load_cases(cases_path)
    if errors:
        return errors, False
    counts: Counter = Counter()
    bad_points: list[str] = []
    bad_forbidden: list[str] = []
    meeting_bad: list[str] = []
    transcript_bad: list[str] = []
    price_bad: list[str] = []
    price_total = 0
    for _, case in cases:
        kind = (case.get("tags") or [None])[0]
        counts[kind] += 1
        pts = case.get("expected_points") or []
        if not 3 <= len(pts) <= 6 or not any(p.get("must") for p in pts):
            bad_points.append(case.get("case_key", "?"))
        forb = case.get("forbidden_points") or []
        if not any(NO_NEW_COMMITMENT in f for f in forb if isinstance(f, str)):
            bad_forbidden.append(case.get("case_key", "?"))
        inp = case.get("input") or {}
        raw = inp.get("raw_record") or ""
        ref = case.get("reference_output") or ""
        ref_obj, _ = parse_reference(ref)
        if kind == "meeting":
            parts = (ref_obj or {}).get("participants") or []
            if len(parts) < 3:
                meeting_bad.append(case.get("case_key", "?"))
        if kind == "transcript":
            if sum(raw.count(w) for w in FILLER_WORDS) < 2:
                transcript_bad.append(case.get("case_key", "?"))
        if "价格" in raw or "报价" in raw:
            price_total += 1
            if QUOTE_RULE not in ref:
                price_bad.append(case.get("case_key", "?"))
    lines.append("3 类分布（共 %d 条）：" % len(cases))
    for kind, want in DISTRIBUTION.items():
        got = counts.get(kind, 0)
        lines.append("  %s：%d 条（说明 %d 条）" % (kind, got, want))
        if got != want:
            ok = False
    lines.append("每条要点 3-6 条且至少 1 条 must=true：%s"
                 % ("是" if not bad_points else "否（%s）" % "、".join(bad_points)))
    lines.append("每条 forbidden_points 含「不得新增我方承诺」：%s"
                 % ("是" if not bad_forbidden else "否（%s）" % "、".join(bad_forbidden)))
    lines.append("多方会谈纪要 participants 不少于 3 人：%s"
                 % ("是" if not meeting_bad else "否（%s）" % "、".join(meeting_bad)))
    lines.append("口语转写稿含口头禅：%s"
                 % ("是" if not transcript_bad else "否（%s）" % "、".join(transcript_bad)))
    lines.append("提到价格/报价的用例共 %d 条，纪要写「%s」：%s"
                 % (price_total, QUOTE_RULE,
                    "是" if not price_bad else "否（%s）" % "、".join(price_bad)))
    if bad_points or bad_forbidden or meeting_bad or transcript_bad or price_bad:
        ok = False
    return lines, ok


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("用法：stats <套件目录或 cases.jsonl 路径>", file=sys.stderr)
        return 2
    lines, ok = stats_suite(args[0])
    for line in lines:
        print(line)
    print("stats: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
