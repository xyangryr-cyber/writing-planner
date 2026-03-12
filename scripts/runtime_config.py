from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class RuntimeConfig:
    account_id: str
    app_id: str
    app_secret: str
    document_id: str
    db_path: str


def load_openclaw_account(account_id: str, openclaw_config_path: str | Path) -> tuple[str, str]:
    config = json.loads(Path(openclaw_config_path).read_text(encoding="utf-8"))
    account = (((config.get("channels") or {}).get("feishu") or {}).get("accounts") or {}).get(account_id) or {}
    app_id = str(account.get("appId") or "").strip()
    app_secret = str(account.get("appSecret") or "").strip()
    if not app_id or not app_secret:
        raise RuntimeError(f"feishu_account_missing_or_incomplete: {account_id}")
    return app_id, app_secret


def load_runtime_config(runtime_path: str | Path) -> RuntimeConfig:
    data = json.loads(Path(runtime_path).read_text(encoding="utf-8"))
    return RuntimeConfig(
        account_id=str(data["account_id"]),
        app_id=str(data["app_id"]),
        app_secret=str(data["app_secret"]),
        document_id=str(data["document_id"]),
        db_path=str(data["db_path"]),
    )


def save_runtime_config(runtime_path: str | Path, config: RuntimeConfig) -> None:
    payload = {
        "account_id": config.account_id,
        "app_id": config.app_id,
        "app_secret": config.app_secret,
        "document_id": config.document_id,
        "db_path": config.db_path,
    }
    Path(runtime_path).parent.mkdir(parents=True, exist_ok=True)
    Path(runtime_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
