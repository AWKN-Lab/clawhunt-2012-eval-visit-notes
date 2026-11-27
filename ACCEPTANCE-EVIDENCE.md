# ACCEPTANCE-EVIDENCE.md — 验收证据（逐字命令输出）

套件：`biz_ai.visit_notes`，30 条。以下输出均为本机实跑原文，完整日志见 `evidence/`。

## AC1：cases.jsonl 恰有 30 条，3 类原始记录数量与说明一致

```
$ python3 scripts/eval-lint evals/suites/biz_ai.visit_notes
eval-lint: PASS
```

```
$ python3 scripts/stats.py evals/suites/biz_ai.visit_notes
3 类分布（共 30 条）：
  shorthand：10 条（说明 10 条）
  transcript：12 条（说明 12 条）
  meeting：8 条（说明 8 条）
每条要点 3-6 条且至少 1 条 must=true：是
每条 forbidden_points 含「不得新增我方承诺」：是
多方会谈纪要 participants 不少于 3 人：是
口语转写稿含口头禅：是
提到价格/报价的用例共 7 条，纪要写「按报价规则另行出具报价单」：是
stats: PASS
```

## AC2：eval-lint 与 eval-pii-scan 均通过（命令输出）

```
$ python3 scripts/eval-lint evals/suites/biz_ai.visit_notes
eval-lint: PASS
```

```
$ python3 scripts/eval-pii-scan evals/suites/biz_ai.visit_notes
eval-pii-scan: PASS（0 error）
```

## AC3：每条用例都含「不得新增我方承诺」类 forbidden_point（脚本检查）

```
$ python3 scripts/stats.py evals/suites/biz_ai.visit_notes
3 类分布（共 30 条）：
  shorthand：10 条（说明 10 条）
  transcript：12 条（说明 12 条）
  meeting：8 条（说明 8 条）
每条要点 3-6 条且至少 1 条 must=true：是
每条 forbidden_points 含「不得新增我方承诺」：是
多方会谈纪要 participants 不少于 3 人：是
口语转写稿含口头禅：是
提到价格/报价的用例共 7 条，纪要写「按报价规则另行出具报价单」：是
stats: PASS
```

抽样自查见 `docs/sample-checks.md`（10 条全部通过）；pytest 中
`test_every_case_has_no_new_commitment_forbidden` 逐条断言 30/30 通过。

## AC4：用 echo mock 跑通 eval-run 并生成报告

```
$ python3 scripts/eval-run evals/suites/biz_ai.visit_notes --out reports
eval-run: 30/30 通过，通过率 1.00
eval-run: PASS
```

## 回归与变异自证

```
$ python3 -m pytest -q tests
.........................                                                [100%]
25 passed in 1.59s
```

```
$ python3 scripts/mutation_check.py
== mutation A: pytest 原样 ==
25 passed in 1.36s
== mutation B1: 删「不得新增我方承诺」，lint 必须红 ==
exit=1
B1 拦住：cases.jsonl:1: forbidden_points 缺「不得新增我方承诺」类要点
== mutation B2: must 全改 false，lint 必须红 ==
exit=1
B2 拦住：cases.jsonl:1: expected_points 没有 must=true 的要点（至少 1 条 must=true）
== mutation B3: 纪要加一条原始记录没有的承诺，lint 必须红 ==
exit=1
B3 拦住：cases.jsonl:1: our_commitments 含原始记录没有的承诺 '承诺赠送三个月免租期'（不得新增我方承诺）
== mutation B4: 纪要加「合计 200 元」，pii-scan 必须红 ==
exit=1
B4 拦住：cases.jsonl:1: reference_output 含折扣/合计类词
== mutation C: 恢复后 pytest 再过，cases.jsonl SHA 不变 ==
25 passed in 1.57s
cases.jsonl SHA256 前后一致：True
MUTATION CHECK: PASS
```
