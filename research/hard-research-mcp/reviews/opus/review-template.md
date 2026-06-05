# Opus Review Template: Hard Research MCP

评审日期：
评审人：
评审范围：

## Verdict

| Result | Meaning |
| --- | --- |
| Pass | 可作为当前研究结论引用，但不等于可执行后端已落地 |
| Pass with Changes | 修正列出问题后可引用 |
| Fail | 证据链不足或推理错误，不能进入 PRD/路线图 |

Verdict:

## Critical Findings

Critical = 会导致 PRD/DoD 写入错误事实、安全边界绕过、商业/license 误判、或把未实测后端放入 execute。

| ID | Claim ID | Finding | Evidence | Required Fix |
| --- | --- | --- | --- | --- |
| C-001 | CLM- |  |  |  |

## Important Findings

Important = 影响选型取舍、spike 范围、证据等级或 Opus 复核准确性，但不立即造成安全/PRD 硬错误。

| ID | Claim ID | Finding | Evidence | Required Fix |
| --- | --- | --- | --- | --- |
| I-001 | CLM- |  |  |  |

## Minor Findings

Minor = 表述、引用、路径、格式、可读性问题。

| ID | Claim ID | Finding | Evidence | Required Fix |
| --- | --- | --- | --- | --- |
| M-001 | CLM- |  |  |  |

## Evidence Grade Audit

| Claim ID | Current Grade | Correct Grade | Reason |
| --- | --- | --- | --- |
| CLM- | E | E |  |

## Backend Gate Audit

| Backend | Inventory | Safety Class | License | Network | UE Version | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| official_ue58_mcp |  |  |  |  |  |  |
| VibeUE |  |  |  |  |  |  |
| StraySpark |  |  |  |  |  |  |
| Monolith |  |  |  |  |  |  |
| UE-MCP |  |  |  |  |  |  |
| context_mcp |  |  |  |  |  |  |

## Required Follow-Up

- [ ] Claim register updated.
- [ ] Source registry updated.
- [ ] Backend inventory schema or seed data updated.
- [ ] PRD wording blocked or approved.
- [ ] Spike plan adjusted.

