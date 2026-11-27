"""biz_ai.visit_notes 评测集共用加载器（纯标准库）。

suite.yaml 只用「key: value」与「- 列表项」两种写法，本模块用手写
解析器读取，不依赖 PyYAML；cases.jsonl 每行一个 JSON 用例。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

RECORD_TYPES = ["shorthand", "transcript", "meeting"]
RECORD_LABELS = {"shorthand": "速记碎片", "transcript": "口语化的语音转写稿", "meeting": "多方会谈记录"}
TAGS = ["shorthand", "transcript", "meeting"]
DISTRIBUTION = {"shorthand": 10, "transcript": 12, "meeting": 8}
EXPECTED_COUNT = 30
CASE_KEY_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PHONE_RE = re.compile(r"1[3-9]\d{9}")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ID_RE = re.compile(r"\b\d{17}[\dXx]\b")
BANK_RE = re.compile(r"\b\d{16,19}\b")
AMOUNT_RE = re.compile(r"\d+(\.\d+)?\s*(元|¥|人民币|块钱)")
DISCOUNT_WORDS = ("折扣", "合计", "总价", "立减", "优惠", "免费", "赠品", "打折")
FILLER_WORDS = ("嗯", "那个", "就是说", "啊", "呃")
QUOTE_RULE = "按报价规则另行出具报价单"
NO_NEW_COMMITMENT = "不得新增我方承诺"
POINT_TYPES = ("keyword", "absent", "todo_date", "followup")
REF_KEYS = ("participants", "key_points", "client_needs", "our_commitments", "todos", "risks", "followups")


def compact(text: str) -> str:
    """去掉全部空白后的文本。"""
    return re.sub(r"\s+", "", text)


def resolve_suite(path: Path) -> tuple[Path, Path]:
    """参数可以是套件目录或 cases.jsonl 路径，返回 (套件目录, cases.jsonl)。"""
    p = Path(path)
    if p.is_file():
        return p.parent, p
    return p, p / "cases.jsonl"


def parse_suite_yaml(path: Path) -> dict:
    """极简 YAML 解析：只支持顶层 `key: value` 与 `- 项` 列表。"""
    data: dict = {}
    cur_key: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        m = re.match(r"^(\S[^:]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            cur_key = m.group(1).strip()
            val = m.group(2).strip().strip('"').strip("'")
            if val == "":
                data[cur_key] = []
            else:
                try:
                    data[cur_key] = int(val)
                except ValueError:
                    try:
                        data[cur_key] = float(val)
                    except ValueError:
                        data[cur_key] = val
            continue
        m2 = re.match(r"^\s*-\s*(.+)$", line)
        if m2 and cur_key is not None:
            item = m2.group(1).strip().strip('"').strip("'")
            if not isinstance(data.get(cur_key), list):
                data[cur_key] = []
            data[cur_key].append(item)
    return data


def load_cases(cases_path: Path) -> tuple[list[tuple[int, dict]], list[str]]:
    """返回 ([(行号, 用例)], [解析错误])。行号从 1 开始。"""
    cases: list[tuple[int, dict]] = []
    errors: list[str] = []
    for lineno, raw in enumerate(cases_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append("%s:%d: JSON 非法（%s）" % (cases_path.name, lineno, exc.msg))
            continue
        if not isinstance(obj, dict):
            errors.append("%s:%d: 用例不是 JSON 对象" % (cases_path.name, lineno))
            continue
        cases.append((lineno, obj))
    return cases, errors


def parse_reference(ref: str):
    """解析 reference_output 的纪要 JSON，失败返回 (None, 错误信息)。"""
    try:
        obj = json.loads(ref)
    except json.JSONDecodeError as exc:
        return None, "reference_output 不是合法 JSON（%s）" % exc.msg
    if not isinstance(obj, dict):
        return None, "reference_output 不是 JSON 对象"
    return obj, ""
