from base64 import b64encode
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np
import torch
from chotu_tts import OnnxBackend
from chotu_tts.cli.voices import blend_voices
from comfy.model_management import throw_exception_if_processing_interrupted
from comfy_api.latest import io

from .assets import ensure_assets
from .define import define
from .schema_define_helper import SchemaDefineHelper

Model = io.Custom("CHOTU_TTS_MODEL")


@contextmanager
def voice_file(a: str, b: str, weight: float) -> Iterator[Path]:
    if a not in define.voices or b not in define.voices or not 0 <= weight <= 1:
        raise ValueError("Invalid Chotu TTS voice or blend weight.")
    paths = [define.root / "voices" / f"{name}.bin" for name in (a, b)]
    if a == b or weight in (0, 1):
        yield paths[int(weight)]
        return
    with TemporaryDirectory() as directory:
        path = Path(directory) / "blend.bin"
        blend_voices(paths, [1 - weight, weight]).tofile(path)
        yield path


class ChotuTTSLoader(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="ChotuTTSLoader",
            display_name="Load Chotu TTS",
            category=define.category,
            description="Load v0.3 on CPU. Missing files download from Hugging Face.",
            inputs=[
                io.Combo.Input(
                    id="variant",
                    display_name="ONNX model",
                    options=define.variants,
                    default="int8_mm",
                )
            ],
            outputs=[Model.Output(id="model", display_name="CHOTU_TTS_MODEL")],
        )

    @classmethod
    def execute(cls, variant: str) -> io.NodeOutput:
        return io.NodeOutput(
            OnnxBackend(ensure_assets(variant), define.root / "vocab.json")
        )


class ChotuTTSSynthesize(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="ChotuTTSSynthesize",
            display_name="Chotu Text to Speech",
            category=define.category,
            description="Generate 24 kHz mono English speech with one or two voices.",
            inputs=[
                Model.Input(id="model"),
                SchemaDefineHelper.text_input(),
                SchemaDefineHelper.voice_input("voice_a", "Voice A", "af_heart"),
                SchemaDefineHelper.voice_input("voice_b", "Voice B", "am_michael"),
                SchemaDefineHelper.blend_input(),
                io.Combo.Input(
                    id="accent",
                    display_name="Accent",
                    options=list(define.accents),
                    default="Auto",
                    tooltip="Auto follows the higher-weight voice. Ties use A.",
                ),
                io.Boolean.Input(
                    id="live_playback",
                    display_name="Live playback",
                    optional=True,
                    default=False,
                    label_on="On",
                    label_off="Off",
                    tooltip="Stream speech to the browser running this prompt. Each run plays again.",
                ),
            ],
            outputs=[
                io.Audio.Output(id="audio", display_name="AUDIO"),
                io.Float.Output(id="seconds", display_name="SECONDS"),
            ],
        )

    @classmethod
    def fingerprint_inputs(cls, live_playback: bool = False, **kwargs: Any) -> float:
        return float("nan") if live_playback else 0.0

    @classmethod
    def execute(
        cls,
        model: OnnxBackend,
        text: str,
        voice_a: str,
        voice_b: str,
        blend: float,
        accent: str,
        live_playback: bool = False,
    ) -> io.NodeOutput:
        if not text.strip():
            raise ValueError("Enter English text for Chotu TTS.")
        voice = define.accents[accent] or (voice_b if blend > 0.5 else voice_a)
        client = None
        if live_playback:
            from server import PromptServer

            server = PromptServer.instance
            client = server.client_id
        chunks = []
        with voice_file(voice_a, voice_b, blend) as path:
            for chunk in model.stream(text, voice=voice, voice_path=path):
                throw_exception_if_processing_interrupted()
                if not np.isfinite(chunk).all():
                    raise RuntimeError("Chotu TTS produced invalid audio.")
                chunk = chunk.clip(-1, 1)
                if client:
                    server.send_sync(
                        "chotu.audio",
                        {
                            "first": not chunks,
                            "rate": model.sample_rate,
                            "pcm": b64encode(chunk.astype("<f4", copy=False)).decode(
                                "ascii"
                            ),
                        },
                        sid=client,
                    )
                chunks.append(chunk)
        if not chunks:
            raise RuntimeError("Chotu TTS returned no audio.")
        samples = np.concatenate(chunks)
        if not samples.any():
            raise RuntimeError("Chotu TTS produced invalid or silent audio.")
        waveform = torch.from_numpy(samples).reshape(1, 1, -1)
        return io.NodeOutput(
            {"waveform": waveform, "sample_rate": model.sample_rate},
            samples.size / model.sample_rate,
        )
