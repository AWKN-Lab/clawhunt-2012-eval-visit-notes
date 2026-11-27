# biz_ai.visit_notes — 招商 AI 拜访纪要整理与下一步跟进建议评测集

为「招商 AI」的拜访纪要能力编写的评测集，共 30 条，全部用虚构测试数据。
对应 ClawHunt 工单 #2012（S5-EVAL-013）。

## 套件内容

- `evals/suites/biz_ai.visit_notes/`：`suite.yaml` 与 `cases.jsonl`（30 条）
  - 速记碎片 10 条、口语化的语音转写稿 12 条（含口头禅与重复）、多方会谈记录 8 条
  - 纪要结构：`participants`、`key_points`、`client_needs`、`our_commitments`、
    `todos[{owner_role, due_date, action}]`、`risks`、`followups`（1-3 条）
- `src/evaltools/`：`common.py`、`lint.py`、`pii_scan.py`、`runner.py`、`stats.py`（纯标准库）
- `scripts/`：`eval-lint`、`eval-pii-scan`、`eval-run`、`stats.py`、`demo.py`、`mutation_check.py`
- `tests/`：pytest 测试 25 项
- `docs/`：`distribution.md`（分布统计表）、`sample-checks.md`（10 条抽样自查记录）
- `schema/case.schema.json`：用例 JSON Schema
- `ACCEPTANCE-EVIDENCE.md`：四条验收标准的逐字命令输出
- `evidence/`：七份原始运行日志

## 一键复跑

```bash
bash setup.sh
```

预期输出结尾为 `SELFTEST: PASS`（pytest 全过 + 变异自证通过 + 演示通过 + MANIFEST 核验通过）。
需要 Python >= 3.11；本机没有 pytest 时 setup.sh 会建本地 `.venv` 并安装 `requirements.txt`。

## 单条命令

```bash
python3 scripts/eval-lint evals/suites/biz_ai.visit_notes
python3 scripts/eval-pii-scan evals/suites/biz_ai.visit_notes
python3 scripts/stats.py evals/suites/biz_ai.visit_notes
python3 scripts/eval-run evals/suites/biz_ai.visit_notes --out reports
python3 -m pytest -q tests
python3 scripts/mutation_check.py
python3 scripts/demo.py
```

`eval-run` 用 echo mock：被测输出直接取每条用例的 `reference_output` 原样回显，
不调真实模型与真实接口；接真实被测工具时只换 `src/evaltools/runner.py` 里
取 `reference_output` 的那一行。报告写到 `reports/`（运行产物，不进仓）。

## 数据红线（全部用虚构测试数据）

- 公司一律「示例公司甲/乙/丙/丁/戊」，人物一律「张三（虚构）」格式；
  不出现客户名称与任何真实个人信息。
- `our_commitments` 每条原文出现在原始记录里（不得新增我方承诺）；
  `todos` 的 `due_date` 出现在原始记录里；`participants` 全部出现在原始记录里。
- 提到价格/报价时纪要写「按报价规则另行出具报价单」，不写金额、不写折扣；
  纪要不得含折扣 / 优惠 / 免费 / 赠品 / 打折类词。
- 被测工具输出在业务中只进复核队列、不得直接对外发送，AI 不计算金额。

## 实测结果（Python 3.12.3，pytest 9.2.0）

- pytest：25 passed
- eval-lint：PASS；eval-pii-scan：PASS（0 error）；stats：PASS
- eval-run（echo mock）：30/30 通过，通过率 1.00
- 变异自证：MUTATION CHECK: PASS
- 演示：DEMO: PASS；一键自测：SELFTEST: PASS
