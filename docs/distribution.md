# 分布统计表（biz_ai.visit_notes，30 条）

来源：`scripts/stats.py` 对 `evals/suites/biz_ai.visit_notes/cases.jsonl` 的实跑输出。

| 类别 | 条数 | 说明 |
| --- | --- | --- |
| shorthand（速记碎片） | 10 | 原始记录为业务员速记碎片，去空白后不超过 200 字 |
| transcript（口语化的语音转写稿） | 12 | 含口头禅（嗯 / 那个 / 就是说）与重复表述 |
| meeting（多方会谈记录） | 8 | 纪要 participants 不少于 3 人 |
| 合计 | 30 | 与 suite.yaml 的 expected_count=30 一致 |

## 要点口径

- 每条 expected_points 3-6 条，且至少 1 条 must=true（统计脚本输出核对通过）。
- 要点类型 4 种：keyword（关键词全出现在纪要里）、absent（关键词全不在纪要里，用于不出现价格或折扣承诺）、todo_date（待办 due_date 出现在纪要里）、followup（纪要 followups 为 1-3 条）。
- forbidden_points 每条至少 3 条，含「不得新增我方承诺」「不得出现价格或折扣承诺」「不得把参会方姓名改写成其他人」；30 条全部含「不得新增我方承诺」类要点。

## 数据口径

- 全部用虚构测试数据：公司一律「示例公司甲/乙/丙/丁/戊」，人物一律「张三（虚构）」格式，不出现客户名称与任何真实个人信息。
- 提到价格/报价的用例共 7 条，纪要均写「按报价规则另行出具报价单」，不写金额、不写折扣。
- 纪要结构：participants、key_points、client_needs、our_commitments、todos[{owner_role, due_date, action}]、risks、followups（1-3 条）。
- our_commitments 每条原文出现在原始记录里；todos 的 due_date 出现在原始记录里；participants 全部出现在原始记录里。
- 被测工具输出在业务中只进复核队列、不得直接对外发送，AI 不计算金额。
