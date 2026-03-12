# Status

最后更新：2026-03-11

## Goal

构建一个 OpenClaw skill，用于把公众号写作规划维护为飞书文档中的三级结构：
- 一级：系列
- 二级：主题
- 三级：素材

## Source of Truth

- 规格与测试矩阵：`references/feature-matrix.md`
- 当前功能实现状态：本文件

## Current Phase

16 个功能均已完成。当前可进入真实飞书环境验证。

## Feature Status

- F1 Input Type Recognition: `completed`
- F2 Entity Extraction: `completed`
- F3 Intent Classification: `completed`
- F4 Confidence Scoring: `completed`
- F5 Existing Series Matching: `completed`
- F6 Existing Topic Matching: `completed`
- F7 New Entity Decision: `completed`
- F8 Clarification Flow: `completed`
- F9 Local Structured Index: `completed`
- F10 Alias Management: `completed`
- F11 Material Deduplication: `completed`
- F12 Ensure Series Heading in Feishu: `completed`
- F13 Ensure Topic Heading in Feishu: `completed`
- F14 Append Material to Topic: `completed`
- F15 Material Normalization: `completed`
- F16 Query and Maintenance Commands: `completed`

## Files

- `SKILL.md`: skill 说明与执行约束
- `scripts/classify_input.py`: Feature 1 代码
- `tests/test_input_classifier.py`: Feature 1 单测
- `scripts/planner_pipeline.py`: 真实入口脚本
- `scripts/feishu_outline_store.py`: 飞书写入层
- `scripts/index_store.py`: SQLite 索引层
- `references/feature-matrix.md`: 16 功能测试矩阵

## Verification Log

- 2026-03-11 Feature 1
  - 命令：`python3 -m unittest tests.test_input_classifier -v`
  - 结果：`Ran 10 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 2
  - 命令：`python3 -m unittest tests.test_entity_extractor -v`
  - 结果：`Ran 6 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 3
  - 命令：`python3 -m unittest tests.test_intent_classifier -v`
  - 结果：`Ran 7 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 4
  - 命令：`python3 -m unittest tests.test_confidence -v`
  - 结果：`Ran 4 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 5
  - 命令：`python3 -m unittest tests.test_match_series -v`
  - 结果：`Ran 5 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 6
  - 命令：`python3 -m unittest tests.test_match_topic -v`
  - 结果：`Ran 5 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 7
  - 命令：`python3 -m unittest tests.test_decide_new_entity -v`
  - 结果：`Ran 5 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Feature 8
  - 命令：`python3 -m unittest tests.test_clarify -v`
  - 结果：`Ran 5 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Aggregate
  - 命令：`python3 -m unittest discover -s tests -p 'test_*.py' -v`
  - 结果：`Ran 88 tests ... OK`
  - 状态：`passed`
- 2026-03-11 Skill Validation
  - 命令：`python3 .../quick_validate.py /Users/xyangryr/.openclaw/workspace/skills/wechat-writing-planner`
  - 结果：`Skill is valid!`
  - 状态：`passed`
- 2026-03-12 Real Feishu E2E
  - 命令：`python3 scripts/planner_pipeline.py init-doc --db-path data/planner.sqlite --doc-title '公众号写作规划体验' --app-id '<real_app_id>' --app-secret '<real_app_secret>'`
  - 结果：`{"ok": true, "document_id": "TSCddMW6coDbsrxCYwRcfKeMn9r"}`
  - 后续：
    - `process-input ... '我想新建一个系列，叫 AI 产品实战'` -> `ok`
    - `process-input ... '在 AI 产品实战下面加一个主题：冷启动选题'` -> `ok`
    - `process-input ... '这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。'` -> `ok`
  - 备注：首次把三条写入并行执行，素材步骤因时序问题进入待确认；改为顺序执行后通过。
  - 状态：`passed`
- 2026-03-12 Deploy to 118
  - 服务器：`118.145.116.119`
  - skill 路径：`/home/ubuntu/.openclaw/workspace/skills/wechat-writing-planner`
  - 新增 agent：`wechat-writing-planner`
  - 新增飞书账号：`writing-planner-bot`
  - gateway：`systemctl --user enable --now openclaw-gateway.service`
  - gateway health：`Feishu: ok`
  - 运行时文档：
    - `document_id`: `VCbvdm7PhoNJ2sxBWAqcE368nHf`
    - `runtime_path`: `/home/ubuntu/.openclaw/workspace/skills/wechat-writing-planner/data/runtime.json`
  - 服务器端验证：
    - `python3 scripts/run_feishu_planner.py process-message --input "我想新建一个系列，叫 AI 产品实战"` -> `ok`
    - `python3 scripts/run_feishu_planner.py process-message --input "在 AI 产品实战下面加一个主题：冷启动选题"` -> `ok`
    - `python3 scripts/run_feishu_planner.py process-message --input "这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。"` -> `ok`
  - 备注：与本地相同，三条输入并发时素材步骤会因时序进入待确认；生产上应串行处理同一会话消息。
  - 状态：`passed`
- 2026-03-12 GitHub Packaging
  - 新增：`.gitignore`, `README.md`
  - 更新：`SKILL.md`
  - 目的：将 skill 目录整理为可独立建仓、可直接 `git clone` 到 `~/.openclaw/workspace/skills/wechat-writing-planner` 的安装形态
  - 备注：`python3 -m unittest discover ...` 需要在 skill 根目录执行，直接对绝对测试目录做 discover 会导致 `scripts` 包导入失败
  - 状态：`completed`

## Handoff Notes

- 继续开发前，先查看本文件和 `references/feature-matrix.md`。
- 只能在当前功能全部测试通过后，才把下一个功能状态改为 `in_progress`。
- 每完成一个功能后，必须更新：
  - 本文件的 `Current Phase`
  - `Feature Status`
  - `Verification Log`
- 当前已完成 Feature 1，实现文件：`scripts/classify_input.py`
- 当前已完成 Feature 2，实现文件：`scripts/extract_entities.py`
- 当前已完成 Feature 3，实现文件：`scripts/classify_intent.py`
- 当前已完成 Feature 4，实现文件：`scripts/confidence.py`
- 当前已完成 Feature 5，实现文件：`scripts/match_series.py`
- 当前已完成 Feature 6，实现文件：`scripts/match_topic.py`
- 当前已完成 Feature 7，实现文件：`scripts/decide_new_entity.py`
- 当前已完成 Feature 8，实现文件：`scripts/clarify.py`
- 当前已完成 Feature 9，实现文件：`scripts/index_store.py`
- 当前已完成 Feature 10，实现文件：`scripts/alias_manager.py`
- 当前已完成 Feature 11，实现文件：`scripts/dedup.py`
- 当前已完成 Feature 12-14，实现文件：`scripts/feishu_outline_store.py`
- 当前已完成 Feature 15，实现文件：`scripts/material_normalize.py`
- 当前已完成 Feature 16，实现文件：`scripts/query_commands.py`, `scripts/planner_pipeline.py`
- 当前仓库化说明：
  - 推荐将本目录单独推送到 GitHub
  - 安装方式：`git clone <repo-url> ~/.openclaw/workspace/skills/wechat-writing-planner`
  - 不应入库的运行文件：`data/planner.sqlite`, `data/runtime.json`
- 真实体验前置条件：
  - 已有飞书自建应用 `app_id/app_secret`
  - 应用具备 docx 写入权限
  - 本地可访问 `https://open.feishu.cn`
- 已验证真实文档：
  - `document_id`: `TSCddMW6coDbsrxCYwRcfKeMn9r`
- 已验证 118 部署文档：
  - `document_id`: `VCbvdm7PhoNJ2sxBWAqcE368nHf`
