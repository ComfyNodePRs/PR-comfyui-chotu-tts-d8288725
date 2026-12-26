import importlib
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import requests

pack = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pack.parent))
assets = importlib.import_module(f"{pack.name}.assets")


class AssetTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(assets.define, "root", self.root))
        self.enterContext(patch.dict(os.environ, {"HF_HUB_OFFLINE": "0"}))
        self.session = self.enterContext(
            patch.object(requests, "Session")
        ).return_value.__enter__.return_value

    def test_probe_failure(self) -> None:
        self.session.head.side_effect = requests.ConnectionError()
        with self.assertRaisesRegex(RuntimeError, "Hugging Face"):
            assets.ensure_assets("int8_mm")
        self.session.get.assert_not_called()

    def test_offline(self) -> None:
        os.environ["HF_HUB_OFFLINE"] = "1"
        with self.assertRaisesRegex(RuntimeError, "HF_HUB_OFFLINE"):
            assets.ensure_assets("fp32")
        self.session.head.assert_not_called()

    def test_reject_corrupt(self) -> None:
        self.session.get.return_value.__enter__.return_value.content = b"broken"
        with self.assertRaisesRegex(ValueError, "Checksum"):
            assets.ensure_assets("int8_all")
        self.assertFalse(list(self.root.iterdir()))

    def test_local(self) -> None:
        with patch.object(assets, "verify"):
            for name in assets.define.checksums:
                path = self.root / name
                path.parent.mkdir(exist_ok=True)
                path.touch()
            assets.ensure_assets("fp32")
        self.session.head.assert_not_called()


if __name__ == "__main__":
    unittest.main()
