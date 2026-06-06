# Opus 评审回执 - amara-research/toon

日期：2026-06-06

对应评审报告：`claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package.md`

## 结论

Opus 的打回点不是方案方向问题，而是一个已定位的证据一致性缺陷：S19 PNG 的叙述文档 hash 曾停留在旧值。该必修项已在提交 `05f65d6` 修复；本回执继续把评审建议中的 validator 增强落成自动检查。

## 处理明细

| 评审项 | 处理状态 | 处理方式 |
| --- | --- | --- |
| S19 PNG SHA-256 文档漂移 | 已修复 | `README.md`、`12-local-environment-probe.md`、`15-production-vfx-landing-priority-stack.md`、`17-2026-market-pipeline-addendum.md`、`source-registry.md` 已统一为 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`。 |
| 旧 hash 残留 | 已核验 | 旧值 `4dbde373838c0c2d7844eb2e4727d297a878fc8c93915c025f53f502f412deb3` 只保留在 Opus 评审报告的历史问题描述中，不再出现在 `amara-research/toon/` 方案正文或 evidence report 中。 |
| validator 不能发现输出文件 hash 漂移 | 已增强 | `validate_toon_package.py` 新增 `check_output_file_hashes()`，在 S17/S19 有输出文件的 gate 中对 `latest.json` 记录的 `sha256`、`size_bytes` 与本地 PNG 实际值做一致性校验；若输出目录不在当前评审环境可见，则只跳过文件级校验，不影响静态包评审。 |
| validator 不能发现叙述文档 hash 漂移 | 已增强 | `validate_toon_package.py` 新增 `check_documented_output_hashes()`，要求 README、12、15、17、source-registry 中记录的 S17/S19 hash 与对应 `latest.json` 当前输出 hash 一致。 |
| 文档中残留未登记 SHA-256 | 已增强 | `validate_toon_package.py` 新增 `check_documented_sha256_values_are_registered()`，要求 `toon/` markdown 中出现的 64 位 SHA-256 都能在本包 JSON 证据的 `sha256` 字段中找到，防止旧 hash 与新 hash 同时残留。 |
| 复评入口本地链接漂移 | 已增强 | `validate_toon_package.py` 新增 `markdown_link_validation_root()` 与 `check_markdown_local_links()`，扫描整个 `amara-research/` 包的本地相对链接，确保 root handoff、toon handoff、closure、source registry 等复评链路不会指向缺失文件。 |
| validator 增强测试 | 已补充 | `toon/test_validate_toon_package.py` 覆盖正确文件 hash 通过、错误文件 hash 失败、文档 current hash 通过、文档 stale hash 失败、文档 registered SHA 通过、文档 unregistered SHA 失败、本地链接存在通过、本地链接缺失失败、Markdown 链接验证根包含 root handoff 九个路径。 |

## 复验命令

```powershell
python -m pytest amara-research\toon\test_validate_toon_package.py -q
python amara-research\toon\validate_toon_package.py
python -m json.tool amara-research\toon\ue_two_card_fx_library.latest.json
python -m json.tool amara-research\toon\ue_mrq_commandline_preview_hash.latest.json
```

## 复验结果

- `python -m pytest amara-research\toon\test_validate_toon_package.py -q`：9 passed。
- `python amara-research\toon\validate_toon_package.py`：`TOON PACKAGE VALID`。
- `python amara-research\toon\validate_toon_package.py` 输出包含 `MARKDOWN LOCAL LINKS OK count=224`。
- `python amara-research\toon\validate_toon_package.py` 输出包含 `DOCUMENTED OUTPUT HASHES OK count=2`。
- `python amara-research\toon\validate_toon_package.py` 输出包含 `DOCUMENTED SHA-256 REGISTRY OK count=3`。
- S17/S19 hash report JSON 均可解析。

## 当前可提交给 Opus 的入口

继续从 `amara-research/OPUS_REVIEW_HANDOFF.md` 开始；若只复评 toon 包，直接读 `amara-research/toon/OPUS_REVIEW_HANDOFF.md` 和本回执。
