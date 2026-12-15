"""Download the local speech models; safe to rerun after an interrupted setup."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
os.environ['HF_HOME'] = str(ROOT / 'models/huggingface')
os.environ['NEMO_SPEECH_MODEL_DIR'] = str(ROOT / 'models/nemo')


def main():
    from huggingface_hub import snapshot_download

    singlish = ROOT / 'models/whisper-small-singlish-mlx'
    if not ((singlish / 'config.json').is_file() and any(
        (singlish / name).is_file() for name in ('weights.safetensors', 'model.safetensors')
    )):
        print('Downloading and converting the Singlish model…', flush=True)
        source = snapshot_download(
            'mjwong/whisper-small-singlish',
            revision='048604a6731fa71b08895a3dd13fb12436381824',
            allow_patterns=['*.json', '*.txt', 'model.safetensors', 'pytorch_model.bin'],
        )
        subprocess.run([
            sys.executable, str(ROOT / 'tools/convert_mlx.py'),
            '--torch-name-or-path', source, '--mlx-path', str(singlish),
            '--dtype', 'float16',
        ], check=True)
    # mlx-whisper expects this filename; the upstream converter writes model.safetensors.
    if (singlish / 'model.safetensors').is_file() and not (singlish / 'weights.safetensors').exists():
        (singlish / 'weights.safetensors').symlink_to('model.safetensors')

    multilingual = ROOT / 'models/whisper-large-v3-turbo-mlx'
    if not all((multilingual / name).is_file() for name in ('config.json', 'weights.safetensors')):
        print('Downloading the English/Chinese model…', flush=True)
        snapshot_download(
            'mlx-community/whisper-large-v3-turbo',
            revision='a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb',
            local_dir=multilingual,
            allow_patterns=['config.json', 'weights.safetensors', 'README.md'],
        )
    print('Checking the diarization model…', flush=True)
    subprocess.run([
        str(ROOT / 'tools/nemo/bin/nemo-speech'), 'pull', 'nvidia/Nemotron-3-Diarization',
    ], check=True)
    print('All speech models are ready.', flush=True)


if __name__ == '__main__':
    main()
