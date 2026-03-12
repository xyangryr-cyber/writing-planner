---
name: wechat-writing-planner
description: "规划和维护公众号写作知识库，根据输入判断系列、主题、素材或整理指令，并将内容归档到飞书文档的系列-主题-素材三级结构；当归属不明确时先追问确认。用于用户提供系列想法、主题想法、写作素材、文章链接，或要求查看与调整写作规划时。"
---

# Wechat Writing Planner

## Overview

维护“系列 -> 主题 -> 素材”的公众号写作规划，并把规划同步到飞书文档与本地索引。
优先使用脚本完成判定、索引和飞书写入，避免只依赖模型临场判断。

## Workflow

1. 识别输入类型：系列、主题、素材、整理指令。
2. 匹配已有系列和主题；必要时创建新节点。
3. 当归属不明确时，先发起确认问题，不直接归档。
4. 归档成功后更新本地索引和进度文档。
5. 每开发一个功能后，先跑该功能全部测试，再更新文档状态。

## Implementation Notes

- 规范、测试矩阵、交接状态放在 `references/`。
- 业务逻辑放在 `scripts/`。
- 功能开发顺序和当前进度以 `references/status.md` 为准。
- 未完成的功能不要在 `SKILL.md` 中伪装成已支持。

## Resources

- `scripts/classify_input.py`: 输入类型识别。
- `scripts/index_store.py`: SQLite 索引、系列/主题/素材/待确认持久化。
- `scripts/feishu_outline_store.py`: 飞书 docx 标题创建与素材追加。
- `scripts/planner_pipeline.py`: 可直接运行的入口脚本。
- `scripts/run_feishu_planner.py`: 从 OpenClaw 配置读取飞书账号与默认文档，供长连接 bot 直接调用。
- `README.md`: 独立仓库安装与初始化说明。
- `references/feature-matrix.md`: 16 个功能的测试矩阵和验收标准。
- `references/status.md`: 当前功能进度、最近一次验证命令、下一步。

## Install

作为独立仓库发布时，直接把本目录克隆到 OpenClaw 的 skills 目录：

```bash
git clone <repo-url> ~/.openclaw/workspace/skills/wechat-writing-planner
```

克隆后重启 OpenClaw，或重载对应 agent，让 `SKILL.md` 被重新发现。

## Quick Start

1. 初始化本地索引和飞书文档：
   - `python3 scripts/planner_pipeline.py init-doc --db-path data/planner.sqlite --doc-title "公众号写作规划" --app-id "<app_id>" --app-secret "<app_secret>"`
2. 拿到 `document_id` 后，开始处理输入：
   - `python3 scripts/planner_pipeline.py process-input --db-path data/planner.sqlite --document-id "<doc_id>" --app-id "<app_id>" --app-secret "<app_secret>" --input "我想新建一个系列，叫 AI 产品实战"`
   - `python3 scripts/planner_pipeline.py process-input --db-path data/planner.sqlite --document-id "<doc_id>" --app-id "<app_id>" --app-secret "<app_secret>" --input "在 AI 产品实战下面加一个主题：冷启动选题"`
   - `python3 scripts/planner_pipeline.py process-input --db-path data/planner.sqlite --document-id "<doc_id>" --app-id "<app_id>" --app-secret "<app_secret>" --input "这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。"`

## Long-Connection Runtime

当此 skill 部署在 OpenClaw 的飞书长连接机器人上时，优先使用：

```bash
python3 scripts/run_feishu_planner.py process-message --input "<用户原话>"
```

前提是先初始化一次运行时配置：

```bash
python3 scripts/run_feishu_planner.py init-runtime --doc-title "公众号写作规划"
```

默认行为：
- 从 `~/.openclaw/openclaw.json` 读取 `writing-planner-bot` 账号的 `appId/appSecret`
- 把运行时配置写入 `data/runtime.json`
- 后续消息直接归档到 `data/runtime.json` 对应的默认飞书文档

## Validation

在 skill 根目录执行：

- 单功能测试按 `tests/test_*.py` 执行。
- 全量回归：
  - `python3 -m unittest discover -s tests -p 'test_*.py' -v`
