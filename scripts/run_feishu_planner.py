from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.feishu_outline_store import CurlFeishuDocClient
from scripts.index_store import IndexStore
from scripts.planner_pipeline import process_input
from scripts.runtime_config import RuntimeConfig, load_openclaw_account, load_runtime_config, save_runtime_config


DEFAULT_RUNTIME_PATH = Path(__file__).resolve().parents[1] / "data" / "runtime.json"
DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "planner.sqlite"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    init_runtime = sub.add_parser("init-runtime")
    init_runtime.add_argument("--openclaw-config", default=str(Path.home() / ".openclaw" / "openclaw.json"))
    init_runtime.add_argument("--account-id", default="writing-planner-bot")
    init_runtime.add_argument("--runtime-path", default=str(DEFAULT_RUNTIME_PATH))
    init_runtime.add_argument("--db-path", default=str(DEFAULT_DB_PATH))
    init_runtime.add_argument("--doc-title", required=True)

    process = sub.add_parser("process-message")
    process.add_argument("--runtime-path", default=str(DEFAULT_RUNTIME_PATH))
    process.add_argument("--input", required=True)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "init-runtime":
        app_id, app_secret = load_openclaw_account(args.account_id, args.openclaw_config)
        client = CurlFeishuDocClient(app_id=app_id, app_secret=app_secret)
        document_id = client.create_document(args.doc_title)
        config = RuntimeConfig(
            account_id=args.account_id,
            app_id=app_id,
            app_secret=app_secret,
            document_id=document_id,
            db_path=args.db_path,
        )
        save_runtime_config(args.runtime_path, config)
        print(json.dumps({"ok": True, "document_id": document_id, "runtime_path": args.runtime_path}, ensure_ascii=False))
        return

    if args.command == "process-message":
        config = load_runtime_config(args.runtime_path)
        Path(config.db_path).parent.mkdir(parents=True, exist_ok=True)
        store = IndexStore(config.db_path)
        store.init_schema()
        client = CurlFeishuDocClient(app_id=config.app_id, app_secret=config.app_secret)
        result = process_input(store=store, document_id=config.document_id, raw_input=args.input, client=client)
        store.close()
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
