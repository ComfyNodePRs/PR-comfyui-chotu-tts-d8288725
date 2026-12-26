import argparse
import io
import logging
import time
from pathlib import Path

import numpy as np
import requests
import soundfile as sf


def render(url: str, variant: str, voice: str, blend: float, accent: str) -> np.ndarray:
    prompt = {
        "1": {"class_type": "ChotuTTSLoader", "inputs": {"variant": variant}},
        "2": {
            "class_type": "ChotuTTSSynthesize",
            "inputs": {
                "model": ["1", 0],
                "text": "The train leaves at nine thirty. Please meet me by the garden gate.",
                "voice_a": voice,
                "voice_b": "bm_lewis",
                "blend": blend,
                "accent": accent,
            },
        },
        "3": {"class_type": "PreviewAudio", "inputs": {"audio": ["2", 0]}},
    }
    response = requests.post(f"{url}/prompt", json={"prompt": prompt}, timeout=15)
    if not response.ok:
        raise RuntimeError(response.text)
    job = response.json()["prompt_id"]
    for _ in range(600):
        history = requests.get(f"{url}/history/{job}", timeout=10).json()
        if job in history:
            result = history[job]
            if result["status"]["status_str"] != "success":
                raise RuntimeError(result["status"])
            file = result["outputs"]["3"]["audio"][0]
            audio = requests.get(f"{url}/view", params=file, timeout=10)
            audio.raise_for_status()
            samples, rate = sf.read(io.BytesIO(audio.content), dtype="float32")
            assert rate == 24000 and samples.ndim == 1
            assert 1 < samples.size / rate < 15 and np.isfinite(samples).all()
            assert np.sqrt(np.mean(samples**2)) > 0.001
            return samples
        time.sleep(0.1)
    raise TimeoutError(job)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8188")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    info = requests.get(f"{args.url}/object_info/ChotuTTSSynthesize", timeout=10).json()
    voices = info["ChotuTTSSynthesize"]["input"]["required"]["voice_a"][1]["options"]
    assert len(voices) == 8
    for variant in ("int8_mm", "int8_all", "fp32"):
        results = {}
        for voice in voices:
            samples = render(args.url, variant, voice, 0, "Auto")
            results[voice] = samples
            logging.info(
                " %s %s %s seconds, peak %s",
                variant,
                voice,
                round(samples.size / 24000, 3),
                round(float(np.max(np.abs(samples))), 3),
            )
            if args.save:
                args.save.mkdir(parents=True, exist_ok=True)
                sf.write(args.save / f"{variant}_{voice}.wav", samples, 24000)
        assert len({x.tobytes() for x in results.values()}) == 8
        assert np.array_equal(
            render(args.url, variant, "af_heart", 1, "Auto"), results["bm_lewis"]
        )
        mix = render(args.url, variant, "af_heart", 0.5, "US")
        assert all(not np.array_equal(mix, x) for x in results.values())
        assert not np.array_equal(mix, render(args.url, variant, "af_heart", 0.5, "UK"))
        if args.save:
            sf.write(args.save / f"{variant}_blend.wav", mix, 24000)


if __name__ == "__main__":
    main()
