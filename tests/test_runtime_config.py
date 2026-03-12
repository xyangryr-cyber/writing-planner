import json
import tempfile
import unittest
from pathlib import Path

from scripts.runtime_config import RuntimeConfig, load_openclaw_account, load_runtime_config, save_runtime_config


class TestRuntimeConfig(unittest.TestCase):
    def test_load_openclaw_account(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "openclaw.json"
            path.write_text(
                json.dumps(
                    {
                        "channels": {
                            "feishu": {
                                "accounts": {
                                    "writing-planner-bot": {
                                        "appId": "cli_xxx",
                                        "appSecret": "sec_xxx",
                                    }
                                }
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(load_openclaw_account("writing-planner-bot", path), ("cli_xxx", "sec_xxx"))

    def test_save_and_load_runtime_config(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "runtime.json"
            config = RuntimeConfig(
                account_id="writing-planner-bot",
                app_id="cli_xxx",
                app_secret="sec_xxx",
                document_id="doc_xxx",
                db_path="/tmp/planner.sqlite",
            )
            save_runtime_config(path, config)
            loaded = load_runtime_config(path)
            self.assertEqual(loaded.document_id, "doc_xxx")


if __name__ == "__main__":
    unittest.main()
