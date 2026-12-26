import json
from pathlib import Path

import folder_paths


class define:
    author = "Wakaura"
    category = f"{author}/Chotu TTS"
    repo = "KingNish/Chotu-TTS-v0.3"
    root = Path(folder_paths.models_dir) / "tts" / repo.split("/")[-1]
    checksums = json.loads(
        Path(__file__).with_name("checksums.json").read_text("utf-8")
    )
    variants = ["int8_mm", "int8_all", "fp32"]
    voices = [Path(name).stem for name in checksums if name.startswith("voices/")]
    accents = {"Auto": None, "US": "af_heart", "UK": "bf_emma"}
