# Wechat Writing Planner

An OpenClaw skill for maintaining a WeChat public account writing plan in Feishu Docx.

The document structure is:

- H1: series
- H2: topic
- Body: materials under the topic

## Install

Clone this repository into your OpenClaw skills directory:

```bash
git clone <repo-url> ~/.openclaw/workspace/skills/wechat-writing-planner
```

After cloning, restart OpenClaw or reload the agent so the new `SKILL.md` is discovered.

## Quick Start

Initialize a Feishu document and local index:

```bash
python3 scripts/planner_pipeline.py init-doc \
  --db-path data/planner.sqlite \
  --doc-title "公众号写作规划" \
  --app-id "<app_id>" \
  --app-secret "<app_secret>"
```

Then process user input:

```bash
python3 scripts/planner_pipeline.py process-input \
  --db-path data/planner.sqlite \
  --document-id "<document_id>" \
  --app-id "<app_id>" \
  --app-secret "<app_secret>" \
  --input "我想新建一个系列，叫 AI 产品实战"
```

## Runtime Files

These files are generated locally and should not be committed:

- `data/planner.sqlite`
- `data/runtime.json`

## Validation

Run from the repository root:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 /Users/xyangryr/.openclaw-getaclaw/lib/node_modules/openclaw/skills/skill-creator/scripts/quick_validate.py .
```
