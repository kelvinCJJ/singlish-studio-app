# Singlish Studio

Local meeting transcription and speaker review for Apple Silicon Macs. Import a recording, transcribe Singlish/English or mixed English and Chinese, identify speakers, correct passages, and export TXT, SRT, or JSON.

The backend is **Python/FastAPI**; the interface is plain HTML, CSS, and JavaScript. **pnpm provides convenient setup, launch, and test commands.** There is no frontend build step or Node server.

## Requirements

- An **Apple Silicon Mac** (M1 or newer), running a native arm64 terminal. Intel Macs, Windows, and Linux are not supported by this setup.
- **Python 3.12**.
- **Node.js 22+** and **pnpm 10** for the convenience commands. `.nvmrc` selects Node 24; `package.json` pins pnpm 10.33.2.
- Internet access for the initial package, runtime, and model downloads, and several GB of free disk space. Speech processing runs locally once the models are installed.

If you use Homebrew and need these tools:

```sh
brew install python@3.12 node@24 pnpm
```

Check that `python3.12 --version`, `node --version`, and `pnpm --version` work before continuing. If Homebrew's Node installation is not on your PATH, follow the PATH instructions printed by `brew info node@24`.

## Quick start

```sh
git clone https://github.com/kelvinCJJ/singlish-studio-app.git
cd singlish-studio-app
pnpm install
pnpm run setup
pnpm dev
```

Open **http://127.0.0.1:8765**. Keep the terminal open; press **Ctrl+C** to stop the server. `pnpm start` runs the same server.

`pnpm run setup` creates `.venv/`, installs the pinned Python dependencies and development tools, installs the NeMo speech runtime, downloads both transcription models, and downloads the diarization model. Initial setup can take a while. Rerun it after a failed download; completed model installations are reused. `pnpm install` alone does not install Python packages or speech models.

For subsequent launches, only run:

```sh
cd singlish-studio-app
pnpm dev
```

You can also double-click **start.command** in Finder after setup; it opens the browser and reuses an existing server if one is running.

### Commands

| Command | Purpose |
| --- | --- |
| `pnpm install` | Initialize the pnpm project; there are no JavaScript dependencies |
| `pnpm run setup` | Install Python dependencies, the native runtime, and all speech models |
| `pnpm run setup:models` | Download missing models after the environment and runtime are installed |
| `pnpm dev` / `pnpm start` | Run the app at `127.0.0.1:8765` |
| `pnpm test` | Run the Python/API test suite; no speech-model inference |
| `pnpm check` | Check the browser JavaScript syntax |

You can also run without pnpm:

```sh
bash scripts/setup.sh
bash scripts/run.sh
```

## Use the app

1. Click **Import recording**, or select a file under **From your meeting folder**. Supported extensions: M4A, MP3, WAV, MP4, FLAC, OGG, AAC, and WebM. Uploads are limited to 4 GB.
2. Choose **English + Chinese (auto)** for mixed-language recordings, or **Singlish / English** for English/Singlish. Chinese stays Chinese in multilingual mode.
3. Choose **Try excerpt** to check a short section, or **Transcribe full recording**. One inference job runs at a time.
4. Click a transcript word to play from that word. The play button beside a timestamp plays that passage.
5. In **Speakers**, use **Hear a sample**, enter a person's name, and press Enter or click away. Names save automatically.
6. Click **Edit** on a passage to correct its text, change its speaker, or mark it reviewed. **Needs a listen**, search, and **Show passages** help focus review.
7. **Export** downloads TXT, SRT, or JSON with the current names and corrections.

Space plays/pauses outside controls; left/right arrows skip five seconds; Cmd+K focuses search. Playback speed and **Follow audio** are in the bottom bar.

**Retranscribe** creates a separate review version and keeps previous corrections. Full-recording versions reuse existing speaker timelines and confirmed names; excerpts receive fresh diarization. Speaker labels belong to each recording/run and are not biometric voice profiles. Review flags indicate ambiguity, overlaps, or suspicious repetition; they are not calibrated confidence scores.

### Optional meeting folder

To browse from disk, create a `recordings/` folder inside the app directory and place your recordings there. You can also use **Import recording** with any supported file.

To use a different folder, set an absolute path:

```sh
STUDIO_RECORDINGS_DIR="$HOME/Documents/Meetings" pnpm dev
```

Meeting-folder imports reference the original file, so keep it in place. Uploaded files are copied into the app's local storage.

## Models and runtime

| Component | Local location | Setup behavior |
| --- | --- | --- |
| Singlish ASR: `mjwong/whisper-small-singlish` | `models/whisper-small-singlish-mlx/` | Downloads the pinned Transformers checkpoint and converts it to float16 MLX weights |
| English/Chinese ASR: `openai/whisper-large-v3-turbo` | `models/whisper-large-v3-turbo-mlx/` | Downloads its pinned `mlx-community/whisper-large-v3-turbo` conversion |
| Diarization: `nvidia/Nemotron-3-Diarization` | `models/nemo/` | NeMo downloads and verifies its indexed model |
| Native NeMo-Speech.cpp runtime | `tools/nemo/` | Fresh installs use the macOS arm64 Metal build of v0.2.0 with a pinned SHA-256 |
| Python dependencies and FFmpeg | `.venv/` | Versions are in `requirements.txt`; `imageio-ffmpeg` supplies FFmpeg |
| Fonts | `static/fonts/` | DM Sans and Instrument Serif are included with their license files |

Setup pins the Singlish model to revision `048604a6731fa71b08895a3dd13fb12436381824` and the multilingual MLX conversion to `a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb`. The NeMo v0.2.0 model index pins Nemotron to `f667ed73aee57d40cc39428eb768b4fd87a0a29e`. The runtime archive SHA-256 is `5cb02ba7c04f0b5585ce5cde9c830be5f0b7dfb4c83083c500109c381b4f2da9`.

Setup reuses a runtime that is already installed.

Workers automatically use MLX when the selected profile has local MLX weights. To use the original Transformers backend:

```sh
STUDIO_ASR_BACKEND=transformers pnpm dev
```

To use CPU for both engines on this supported Mac:

```sh
STUDIO_ASR_DEVICE=cpu STUDIO_DIAR_DEVICE=cpu pnpm dev
```

The Transformers backend may download the selected original model on first use, even if its MLX conversion is already present. Changing the model, language mode, or backend changes checkpoint identity and restarts an incomplete transcription.

## Storage and privacy

Audio processing and storage stay on this computer. The app makes no cloud inference or remote font requests. Package/model installation and missing-model downloads require internet access.

Each `data/<session-id>/` stores the session, normalized audio, timestamps, speaker turns, checkpoints, exports, and job logs. Uploads live under `data/uploads/`. Workers save checkpoints approximately every 100 seconds of processed audio; compatible interrupted jobs resume when restarted. Back up `data/` and any referenced originals separately if you need to preserve recordings and review work.

Git excludes recordings, transcripts, model weights, the virtual environment, downloaded runtime/binary archives, logs, environment files, and local review screenshots. A fresh clone starts with an empty library.

The server binds to `127.0.0.1` and rejects external Host headers and cross-origin writes. It is a personal localhost app with no multi-user authentication; keep it on localhost.

## Development

| Path | Responsibility |
| --- | --- |
| `server.py` | Local API, imports, uploads, edits, exports, and job management |
| `worker.py` | Audio conversion, speaker diarization, ASR, and checkpoints |
| `core.py` | Storage, word/speaker alignment, grouping, and export formatting |
| `asr_settings.py`, `mlx_asr.py` | Language profiles and MLX inference |
| `quality.py` | Repetition detection and review flags |
| `static/` | Browser interface and self-hosted fonts |
| `scripts/` | Reproducible setup and launch commands |
| `test_core.py` | Alignment, API persistence, export, and version-preservation tests |
| `DESIGN.md` | Interface design notes |

After changing backend code, stop and restart the server. Refresh the browser after frontend changes.

```sh
pnpm test
pnpm check
```

## Troubleshooting

- **Missing `.venv`, Python packages, runtime, or models:** run `pnpm run setup` from the project directory. To select a specific Python 3.12 executable for a new environment, use `STUDIO_PYTHON=/path/to/python3.12 pnpm run setup`.
- **Port 8765 is already in use:** open `http://127.0.0.1:8765` if the app is already running, or stop the process using that port before launching. The Finder launcher can reuse an existing app server.
- **Empty meeting-folder list:** use **Import recording**, or set `STUDIO_RECORDINGS_DIR` to an existing folder.
- **Processing failed:** open **View job log**, or inspect `data/<session-id>/worker.log` and `diarization.log`.
- **Chinese appears as English:** use **English + Chinese (auto)** and create a new transcription version.
- **Missing source recording:** restore the original path or import the file again.
- **Interrupted processing:** restarting the server detects interrupted jobs; restart the transcription to resume a compatible checkpoint. Closing the browser does not cancel a worker.
- **Slow processing or memory pressure:** try a short excerpt first, close other large applications, or use the smaller Singlish model for English-only recordings.

## Upstream projects and licenses

Third-party models and code retain their own licenses:

- [Singlish Whisper](https://huggingface.co/mjwong/whisper-small-singlish): Apache-2.0.
- [Whisper](https://github.com/openai/whisper) and its [MLX conversion](https://huggingface.co/mlx-community/whisper-large-v3-turbo): see the upstream model and code licenses.
- [Apple MLX examples](https://github.com/ml-explore/mlx-examples): the retained `tools/convert_mlx.py` keeps its upstream copyright header; the MIT license is included in `tools/MLX-EXAMPLES-LICENSE`.
- [Nemotron 3 Diarization](https://huggingface.co/nvidia/Nemotron-3-Diarization): OpenMDW-1.1.
- [NVIDIA NeMo-Speech.cpp](https://github.com/NVIDIA/NeMo-Speech.cpp/releases/tag/v0.2.0): Apache-2.0; runtime third-party notices remain in the downloaded `tools/nemo/share/licenses/`.
- DM Sans and Instrument Serif: license files in `static/fonts/`.
