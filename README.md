# ComfyUI Chotu TTS

Generate English speech on CPU with [KingNish Chotu TTS v0.3](https://huggingface.co/KingNish/Chotu-TTS-v0.3). Includes eight voices, voice blending, US and UK pronunciation, and three ONNX variants.

[Installation](#installation) · [Example workflow](workflows/chotu-tts.json) · [Audio samples](#compare-audio-quality)

## Nodes Included

Find both nodes under **Wakaura / Chotu TTS**.

### 1. Load Chotu TTS

Select an ONNX variant. On first use, the loader downloads missing model files from Hugging Face. For offline setup, see [Model files and offline use](#model-files-and-offline-use).

### 2. Chotu Text to Speech

Enter English text, choose a voice or blend two voices, and optionally enable live playback. **AUDIO** returns the completed 24 kHz mono recording. **SECONDS** returns its duration.

## Example Usage

Open the [example workflow](workflows/chotu-tts.json) or connect **Load Chotu TTS** to **Chotu Text to Speech**, then connect **AUDIO** to **Preview Audio** or **Save Audio**.

### Live playback

![Load Chotu TTS connected to Chotu Text to Speech with Live playback On, then Preview Audio](docs/live_playback.png)

Turn **Live playback** on and click **Run**. The example enables it. Existing workflows default to off. Each live run streams chunks over ComfyUI's WebSocket to the requesting browser and plays them using Web Audio. A new stream replaces any previous playback in that tab.

Use **Stop Chotu audio** to silence playback while generation continues. If the browser blocks autoplay, click **Play Chotu audio**. Preview Audio keeps the completed recording for replay. API requests without a client ID generate audio silently.

## Installation

Requires ComfyUI 0.12.3 or later and Python 3.11 or later.

### ComfyUI-Manager (recommended)

1. Open [ComfyUI-Manager](https://docs.comfy.org/installation/install_custom_node) and search for `comfyui-chotu-tts` in the custom node list.
2. Select **ComfyUI Chotu TTS** by `wakaura` and click **Install**.
3. Restart ComfyUI, refresh the browser and open the [example workflow](workflows/chotu-tts.json).

Manager lists the pack once it is published on the [Comfy Registry](https://registry.comfy.org/). If it does not appear in search, use the manual steps below.

### Manual Installation

1. Place this folder in `ComfyUI/custom_nodes/comfyui-chotu-tts`.
2. Run `python -m pip install -r requirements.txt` from the pack folder using ComfyUI’s Python environment. For Windows portable, use this command from the portable root instead.

   ```powershell
   .\python_embeded\python.exe -m pip install -r .\ComfyUI\custom_nodes\comfyui-chotu-tts\requirements.txt
   ```

3. Restart ComfyUI, refresh the browser and open [the example workflow](workflows/chotu-tts.json).

## File Structure

- `chotu_tts_nodes.py`, `schema_define_helper.py` and `define.py` define the nodes and their controls.
- `assets.py` and `checksums.json` handle model downloads and verification.
- `web/` provides browser playback.
- `workflows/`, `docs/` and `tests/` contain the example, screenshots, audio samples and tests.

## Usage Tips

### Voice blending and pronunciation

- Enter English text. Voice B weight runs from 0 (only A) to 1 (only B). Use 0.5 for an equal mix.
- Auto pronunciation follows the dominant voice, with A winning ties. Select US or UK to override it independently of the blend. Names start with a for US or b for UK, followed by f or m.

### Which model should I use?

Start with **`int8_mm`** for longer passages. **`int8_all`** has the smallest file and was about 1 ms faster on the short example. Choose **`fp32`** for a full-precision reference.

| ONNX model | File size | ~4.2 s of speech | ~23.6 s of speech | Added RAM (short / long) | Added VRAM |
| --- | ---: | ---: | ---: | ---: | ---: |
| `int8_mm` | 1.19 MiB | 21.1 ms | 73.1 ms | 50.2 / 68.5 MiB | 0 MiB |
| `int8_all` | 0.95 MiB | 20.2 ms | 77.6 ms | 49.4 / 68.0 MiB | 0 MiB |
| `fp32` | 3.52 MiB | 22.4 ms | 81.8 ms | 51.1 / 68.4 MiB | 0 MiB |

Median synthesis time over 30 warm runs per cell on a Ryzen 9 9950X3D, Windows, ComfyUI 0.48.0 and ONNX Runtime 1.24.1. The `af_heart` voice read the [example text](workflows/chotu-tts.json) once or six times in one prompt. Timings exclude model loading, preview encoding and browser playback.

RAM figures are median peak increases in the Windows process working set over idle ComfyUI, measured across three fresh starts per model. Each ran the short prompt first, then the long one, including model loading and Preview Audio. All three added about 68 MiB on the longer run.

All three use CPU inference.

### Compare audio quality

[Listen to all three in sequence (WAV, 13.73 s)](docs/audio/comparison.wav) or open an individual clip below. The combined file follows the table order with half a second of silence between clips.

> The train leaves at nine thirty. Please meet me by the garden gate.

| Model | Sample |
| --- | --- |
| `int8_mm` | [WAV · 4.26 s](docs/audio/int8_mm_af_heart.wav) |
| `int8_all` | [WAV · 4.23 s](docs/audio/int8_all_af_heart.wav) |
| `fp32` | [WAV · 4.24 s](docs/audio/fp32_af_heart.wav) |

All clips use `af_heart`, Auto accent and zero blending in ComfyUI. The 24 kHz mono WAVs retain their original levels. On this sentence, all three sounded clear, with similar pronunciation and a slight difference in pacing. The shortest and longest takes differ by just 38 ms. No version stood out for clarity.

### Model files and offline use

On execution the loader checks `ComfyUI/models/tts/Chotu-TTS-v0.3/` under the configured models directory. With missing files it checks Hugging Face connectivity first, then downloads only missing runtime files from [main](https://huggingface.co/KingNish/Chotu-TTS-v0.3/tree/main). Text and generated audio stay local. Set `HF_HUB_OFFLINE=1` to disable network access by this loader.

For offline use, copy `vocab.json`, the eight `voices/*.bin` files and at least one `chotu_tts_v0_3_*.onnx` file, keeping the voices subdirectory. The loader checks SHA-256 against checksums.json from revision `662392cb74844d8e829ca5a0a444a9cab77346ee`. For a mismatch, move the affected file aside and retry or restore the matching revision. Existing mismatched files are preserved.

## Compatible Versions and Notices

- The benchmarks used ComfyUI 0.48.0 and ONNX Runtime 1.24.1 on Windows.
- If your environment already provides a working `onnxruntime-gpu`, it includes the CPU execution provider. You can omit the `onnxruntime` line when installing dependencies manually.
- The node accepts a complete English prompt. Live token input, voice cloning, PT and CTTS backends are outside this pack.

## Verification

From this directory run `python tests/test_assets.py` in the ComfyUI environment with ComfyUI on PYTHONPATH. With a local server running, run `python tests/smoke.py --url http://127.0.0.1:8188` (requires soundfile). This queues 33 previews and can download all three variants. Add `--save samples` to keep WAV examples.

### Browser playback test

With Playwright and Chrome installed, run `python tests/browser.py --channel chrome` against a local ComfyUI test server. Add `--url http://127.0.0.1:8297` for a different port. This checks chunk timing, replay, stopping and silent mode.

When updating the workflow, include a matching screenshot in docs with straight links. Enable Nodes 2.0 on the test server and add `--screenshot docs/live_playback.png` to the browser test. Check the framing before committing.

## Credits

Node code is MIT licensed. [Chotu TTS](https://github.com/KingNish24/chotu-tts) by KingNish provides the inference engine. The model card lists Apache 2.0 for the separately downloaded weights. No model files are bundled.
