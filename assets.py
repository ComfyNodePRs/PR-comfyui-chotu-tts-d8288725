import hashlib
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests

from .define import define

BASE = f"https://huggingface.co/{define.repo}/resolve/main/"
logger = logging.getLogger(__name__)


def verify(data: bytes, name: str) -> None:
    if hashlib.sha256(data).hexdigest() != define.checksums[name]:
        raise ValueError(
            f"Checksum mismatch for {name}. Check the v0.3 files in {define.root}."
        )


def download(session: requests.Session, name: str, path: Path) -> None:
    logger.info("Downloading %s from %s", name, define.repo)
    with session.get(BASE + name, timeout=(5, 45)) as response:
        response.raise_for_status()
        data = response.content
    verify(data, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temp = Path(file.name)
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def ensure_assets(variant: str) -> Path:
    if variant not in define.variants:
        raise ValueError(f"Unknown Chotu TTS variant: {variant}")
    model = f"chotu_tts_v0_3_{variant}.onnx"
    missing = {}
    for name in define.checksums:
        if name.endswith(".onnx") and name != model:
            continue
        path = define.root / name
        if path.is_file():
            verify(path.read_bytes(), name)
        else:
            missing[name] = path
    if missing:
        hint = f"Install {', '.join(missing)} in {define.root} from https://huggingface.co/{define.repo}."
        if os.getenv("HF_HUB_OFFLINE", "").upper() in {"1", "TRUE", "YES", "ON"}:
            raise RuntimeError(f"HF_HUB_OFFLINE is set. {hint}")
        try:
            with requests.Session() as session:
                with session.head(
                    BASE + "vocab.json", allow_redirects=True, timeout=5
                ) as probe:
                    probe.raise_for_status()
                for name, path in missing.items():
                    download(session, name, path)
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Cannot fetch Chotu TTS from Hugging Face. {hint}"
            ) from exc
    return define.root / model
