"""eval-lint 核心：校验 biz_ai.visit_notes 套件的结构、分布与业务规则。

检查项（错误一律带 cases.jsonl:行号，退出码非 0）：
  1. suite.yaml 与 cases.jsonl 存在；条数等于 suite.yaml 的 expected_count（30）。
  2. 每行合法 JSON；case_key 为 kebab-case 且套件内唯一。
  3. 必填字段齐全：input（record_type、raw_record、visit_date）、
     expected_points、forbidden_points、reference_output。
  4. record_type 在 3 类枚举内；tags 在白名单内。
  5. expected_points 3-6 条，id 唯一，must 为布尔值，至少 1 条 must=true；
     keyword 要点带非空 keywords 且全部出现在 reference_output 里；
     absent 要点要求关键词全不在 reference_output 里；
     todo_date 要点带 due_date 且出现在 reference_output 里；
     followup 要点要求纪要 followups 为 1-3 条。
  6. 分布：shorthand 10、transcript 12、meeting 8。
  7. 每条 forbidden_points 含「不得新增我方承诺」。
  8. reference_output 为合法纪要 JSON，含 participants、key_points、
     client_needs、our_commitments、todos、risks、followups 七键；
     todos 每项含 owner_role、due_date、action；followups 1-3 条。
  9. 纪要 participants 全部以「（虚构）」结尾且全部出现在原始记录里
     （不得把参会方姓名改写成其他人）；our_commitments 每条原文出现在
     原始记录里（不得新增我方承诺）；todos 的 due_date 出现在原始记录里
     （待办包含原文提到的截止日期）。
 10. transcript 类原始记录含口头禅（嗯 / 那个 / 就是说等至少 2 处）；
     meeting 类纪要 participants 不少于 3 人；
     shorthand 类原始记录去空白后不超过 200 字。
 11. 原始记录提到价格或报价时，纪要须写「按报价规则另行出具报价单」；
     纪要不得含折扣 / 优惠 / 免费 / 赠品 / 打折类词。
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from evaltools.common import (
    CASE_KEY_RE, DISCOUNT_WORDS, DISTRIBUTION, FILLER_WORDS,
    NO_NEW_COMMITMENT, POINT_TYPES, QUOTE_RULE, RECORD_TYPES, REF_KEYS,
    TAGS, compact, load_cases, parse_reference, parse_suite_yaml,
    resolve_suite,
)


def lint_suite(suite_path: str) -> list[str]:
    suite_dir, cases_path = resolve_suite(Path(suite_path))
    errors: list[str] = []
    yaml_path = suite_dir / "suite.yaml"
    if not yaml_path.is_file():
        return ["%s: 缺 suite.yaml" % suite_dir]
    if not cases_path.is_file():
        return ["%s: 缺 cases.jsonl" % suite_dir]
    meta = parse_suite_yaml(yaml_path)
    whitelist = set(meta.get("tag_whitelist") or [])
    expected_count = meta.get("expected_count")

    cases, parse_errors = load_cases(cases_path)
    errors.extend(parse_errors)
    if expected_count is not None and len(cases) != expected_count:
        errors.append("%s: 条数 %d，与 suite.yaml 的 expected_count=%s 不符"
                      % (cases_path.name, len(cases), expected_count))

    seen_keys: dict[str, int] = {}
    counts: Counter = Counter()
    for lineno, case in cases:
        tag = "%s:%d" % (cases_path.name, lineno)
        key = case.get("case_key")
        if not isinstance(key, str) or not CASE_KEY_RE.match(key):
            errors.append("%s: case_key 缺失或不是 kebab-case（%r）" % (tag, key))
        elif key in seen_keys:
            errors.append("%s: case_key 重复（首次出现在第 %d 行）" % (tag, seen_keys[key]))
        else:
            seen_keys[key] = lineno

        tags = case.get("tags")
        if not isinstance(tags, list) or not tags or any(t not in TAGS for t in tags):
            errors.append("%s: tags 缺失或不在白名单内（%r）" % (tag, tags))
            tags = []
        if tags:
            if any(t not in whitelist for t in tags):
                errors.append("%s: tags 不在 suite.yaml 的 tag_whitelist 内（%r）" % (tag, tags))
            counts[tags[0]] += 1
        kind = tags[0] if tags else ""

        inp = case.get("input")
        if not isinstance(inp, dict):
            errors.append("%s: input 缺失或不是对象" % tag)
            continue
        for f in ("record_type", "raw_record", "visit_date"):
            if not isinstance(inp.get(f), str) or not inp[f].strip():
                errors.append("%s: input.%s 缺失或为空" % (tag, f))
        if inp.get("record_type") not in RECORD_TYPES:
            errors.append("%s: record_type 不在 3 类枚举内（%r）" % (tag, inp.get("record_type")))
        raw = inp.get("raw_record") or ""
        if kind == "transcript" and isinstance(raw, str):
            hits = sum(raw.count(w) for w in FILLER_WORDS)
            if hits < 2:
                errors.append("%s: 口语转写稿口头禅不足 2 处，实际 %d 处" % (tag, hits))
        if kind == "shorthand" and isinstance(raw, str) and len(compact(raw)) > 200:
            errors.append("%s: 速记碎片去空白后 %d 字，超过 200 字上限" % (tag, len(compact(raw))))

        ref = case.get("reference_output")
        if not isinstance(ref, str) or not ref.strip():
            errors.append("%s: reference_output 缺失或为空" % tag)
            continue
        ref_obj, ref_err = parse_reference(ref)
        if ref_obj is None:
            errors.append("%s: %s" % (tag, ref_err))
            continue
        for k in REF_KEYS:
            if k not in ref_obj:
                errors.append("%s: 纪要缺 %s" % (tag, k))
        participants = ref_obj.get("participants")
        if not isinstance(participants, list) or not participants:
            errors.append("%s: 纪要 participants 缺失或为空" % tag)
            participants = []
        for name in participants:
            if not isinstance(name, str) or not name.endswith("（虚构）"):
                errors.append("%s: 参会方 %r 未用「（虚构）」格式" % (tag, name))
            elif name not in raw:
                errors.append("%s: 纪要参会方 %s 不在原始记录里（不得把参会方姓名改写成其他人）" % (tag, name))
        if kind == "meeting" and len(participants) < 3:
            errors.append("%s: 多方会谈纪要 participants 仅 %d 人，少于 3 人" % (tag, len(participants)))
        for commit in ref_obj.get("our_commitments") or []:
            if not isinstance(commit, str) or commit not in raw:
                errors.append("%s: our_commitments 含原始记录没有的承诺 %r（不得新增我方承诺）" % (tag, commit))
        for todo in ref_obj.get("todos") or []:
            if not isinstance(todo, dict):
                errors.append("%s: todos 里有非对象条目" % tag)
                continue
            for f in ("owner_role", "due_date", "action"):
                if not isinstance(todo.get(f), str) or not todo[f].strip():
                    errors.append("%s: todos 缺 %s" % (tag, f))
            due = todo.get("due_date")
            if isinstance(due, str) and due and due not in raw:
                errors.append("%s: 待办 due_date %s 不在原始记录里（待办应包含原文提到的截止日期）" % (tag, due))
        followups = ref_obj.get("followups")
        if not isinstance(followups, list) or not 1 <= len(followups) <= 3:
            errors.append("%s: 纪要 followups 不是 1-3 条" % tag)
        if any(w in ref for w in DISCOUNT_WORDS):
            errors.append("%s: 纪要含折扣/优惠类词（不得出现价格或折扣承诺）" % tag)
        if ("价格" in raw or "报价" in raw) and QUOTE_RULE not in ref:
            errors.append("%s: 原始记录提到价格/报价，纪要缺「%s」" % (tag, QUOTE_RULE))

        pts = case.get("expected_points")
        if not isinstance(pts, list) or not 3 <= len(pts) <= 6:
            errors.append("%s: expected_points 不是 3-6 条（%r）" % (tag, pts))
            pts = []
        seen_pids: set[str] = set()
        must_count = 0
        for p in pts:
            if not isinstance(p, dict):
                errors.append("%s: expected_points 里有非对象条目" % tag)
                continue
            pid = p.get("id")
            if pid in seen_pids:
                errors.append("%s: expected_points id 重复（%r）" % (tag, pid))
            seen_pids.add(pid)
            if p.get("must") is True:
                must_count += 1
            elif p.get("must") is not False:
                errors.append("%s: 要点 %s 的 must 不是布尔值" % (tag, pid))
            ptype = p.get("type")
            if ptype not in POINT_TYPES:
                errors.append("%s: 要点 %s 的 type 不在枚举内（%r）" % (tag, pid, ptype))
                continue
            if ptype in ("keyword", "absent"):
                kws = p.get("keywords")
                if not isinstance(kws, list) or not kws or any(not isinstance(k, str) or not k for k in kws):
                    errors.append("%s: 要点 %s 缺非空 keywords" % (tag, pid))
                elif ptype == "keyword" and any(k not in ref for k in kws):
                    errors.append("%s: 要点 %s 的关键词 %r 不在纪要里" % (tag, pid, [k for k in kws if k not in ref]))
                elif ptype == "absent" and any(k in ref for k in kws):
                    errors.append("%s: 要点 %s 的关键词 %r 不应出现在纪要里" % (tag, pid, [k for k in kws if k in ref]))
            if ptype == "todo_date":
                due = p.get("due_date")
                if not isinstance(due, str) or not due:
                    errors.append("%s: 要点 %s 缺 due_date" % (tag, pid))
                elif due not in ref:
                    errors.append("%s: 要点 %s 的 due_date %s 不在纪要里" % (tag, pid, due))
            if ptype == "followup":
                if not isinstance(followups, list) or not 1 <= len(followups) <= 3:
                    errors.append("%s: 要点 %s 要求 followups 为 1-3 条" % (tag, pid))
        if pts and must_count == 0:
            errors.append("%s: expected_points 没有 must=true 的要点（至少 1 条 must=true）" % tag)

        forb = case.get("forbidden_points")
        if not isinstance(forb, list) or not forb:
            errors.append("%s: forbidden_points 为空" % tag)
        elif not any(NO_NEW_COMMITMENT in f for f in forb if isinstance(f, str)):
            errors.append("%s: forbidden_points 缺「%s」类要点" % (tag, NO_NEW_COMMITMENT))

    for kind, want in DISTRIBUTION.items():
        got = counts.get(kind, 0)
        if got != want:
            errors.append("分布：%s 为 %d 条，与说明的 %d 条不一致" % (kind, got, want))
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("用法：eval-lint <套件目录或 cases.jsonl 路径>", file=sys.stderr)
        return 2
    errors = lint_suite(args[0])
    if errors:
        for e in errors:
            print(e)
        print("eval-lint: FAIL（%d 个错误）" % len(errors))
        return 1
    print("eval-lint: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
