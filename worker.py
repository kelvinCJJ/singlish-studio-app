"""One inference process per job; the web server remains responsive."""
import argparse
import os
import subprocess
import time
from pathlib import Path
from core import ROOT, DATA, load_json, save_json, read_rttm, assign_words, group_words
from asr_settings import settings, has_mlx_weights

os.environ.setdefault('HF_HOME', str(ROOT / 'models/huggingface'))
os.environ.setdefault('NEMO_SPEECH_MODEL_DIR', str(ROOT / 'models/nemo'))
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
os.environ.setdefault('NUMBA_CACHE_DIR', str(ROOT / 'models/numba'))


def run(session_id, start=0., duration=None):
    import numpy as np
    import soundfile as sf
    import imageio_ffmpeg
    path = DATA / session_id / 'session.json'
    session = load_json(path)
    folder = path.parent
    begun = time.monotonic()
    mode = session.get('language_mode', 'singlish')
    profile = settings(mode)
    backend = os.environ.get('STUDIO_ASR_BACKEND') or ('mlx' if
        has_mlx_weights(profile)
        and os.environ.get('STUDIO_ASR_DEVICE') != 'cpu' else 'transformers')
    source_stat = Path(session['source']).stat()
    identity = {'source':session['source'], 'size':source_stat.st_size,
                'mtime':source_stat.st_mtime_ns, 'start':start, 'duration':duration,
                'version':2, 'asr_backend':backend, 'model_id':profile['model_id'],
                'language_mode':mode}
    checkpoint_path = folder / 'checkpoint.json'
    checkpoint = load_json(checkpoint_path) if checkpoint_path.exists() else {}
    if checkpoint.get('identity') != identity:
        checkpoint = {'identity':identity, 'chunks':[], 'next_left':0}
    def status(stage, progress, message):
        session.update(status='processing', stage=stage, progress=progress, message=message)
        save_json(path, session)
        print(message, flush=True)
    try:
        status('audio', .03, 'Preparing recording')
        command = [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-y', '-ss', str(start), '-i', session['source']]
        if duration:
            command += ['-t', str(duration)]
        command += ['-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', str(folder / 'audio.wav')]
        subprocess.run(command, check=True, capture_output=True)
        audio, sr = sf.read(folder / 'audio.wav', dtype='float32')
        length = len(audio) / sr
        if length < .5:
            raise ValueError('This excerpt has no audio. Choose an earlier starting time.')
        session.update(clip_start=start, clip_duration=length, sample=bool(duration))
        # Peak envelope is computed from actual decoded audio, not decorative data.
        bins = min(1100, len(audio))
        session['waveform'] = [round(float(np.max(np.abs(part))), 4) for part in np.array_split(audio, bins)]
        status('speakers', .1, 'Finding speaker turns with Nemotron 3')
        diar_start = time.monotonic()
        diar_command = [str(ROOT/'tools/nemo/bin/nemo-speech'), 'diarize', str(folder/'audio.wav'),
                       '--model', 'nvidia/Nemotron-3-Diarization', '--preset', 'v3-offline',
                       '--format', 'rttm', '--output', str(folder/'speakers.rttm'), '--force']
        if os.environ.get('STUDIO_DIAR_DEVICE'):
            diar_command += ['--device', os.environ['STUDIO_DIAR_DEVICE']]
        reuse_diarization = session.get('reuse_diarization', False) and (folder/'speakers.rttm').exists()
        if reuse_diarization:
            checkpoint.update(diarization_complete=True,
                              diarization_seconds=session.get('diarization_seconds',0))
        if not (checkpoint.get('diarization_complete') and (folder/'speakers.rttm').exists()):
            with open(folder/'diarization.log', 'w') as log:
                subprocess.run(diar_command, stdout=log, stderr=log, check=True)
            checkpoint.update(diarization_complete=True,
                              diarization_seconds=round(time.monotonic()-diar_start,2))
            save_json(checkpoint_path, checkpoint)
        turns = read_rttm(folder/'speakers.rttm', start)
        session['diarization_seconds'] = checkpoint['diarization_seconds']
        session['speaker_turns'] = turns
        # Speaker numbering follows first appearance, rather than backend label conventions.
        keys = list(dict.fromkeys(t['speaker'] for t in turns))
        confirmed = session.get('speakers', {}) if reuse_diarization else {}
        session['speakers'] = {key: confirmed.get(key, f'Speaker {i+1}') for i, key in enumerate(keys)}
        if 'unassigned' in confirmed:session['speakers']['unassigned']=confirmed['unassigned']
        session['models'] = {'asr':profile['model_id'],'diarization':'nvidia/Nemotron-3-Diarization'}
        status('model', .22, 'Loading multilingual Whisper on this Mac' if mode=='multilingual' else 'Loading Singlish Whisper on this Mac')
        session['asr_backend'] = backend
        if backend == 'mlx':
            from mlx_asr import prepare, recognize
            prepare(mode)
            session['asr_device'] = 'mlx-metal'
        else:
            import torch
            from transformers import pipeline
            device = os.environ.get('STUDIO_ASR_DEVICE') or ('mps' if torch.backends.mps.is_available() else 'cpu')
            session['asr_device'] = device
            asr = pipeline('automatic-speech-recognition', model=profile['model_id'],
                           device=device, torch_dtype=torch.float32, model_kwargs={'attn_implementation': 'eager'})
        # Overlapped windows retain context. Keep only each window's central words.
        chunks = checkpoint['chunks']
        review_windows = checkpoint.get('review_windows', [])
        from quality import repeated
        window = 20
        context = 3
        for left in range(checkpoint['next_left'], int(np.ceil(length)), window):
            a = max(0, left - context)
            b = min(length, left + window + context)
            status('transcript', .25 + .68*(left/length), f'Transcribing {min(left+window, int(length))} of {int(length)} seconds')
            window_audio = audio[int(a*sr):int(b*sr)]
            if backend == 'mlx':
                result = recognize(window_audio, sr, mode)
            else:
                generation = {'task':'transcribe', 'num_beams':1}
                if profile['language'] is not None:generation['language']=profile['language']
                result = asr({'raw': window_audio, 'sampling_rate': sr},
                             return_timestamps='word',
                             generate_kwargs=generation)
            central_words = []
            for word in result.get('chunks', []):
                ws, we = word['timestamp']
                if ws is None:
                    continue
                ws += a
                we = (we+a) if we is not None else min(b, ws+.2)
                midpoint = (ws+we)/2
                if left <= midpoint < min(length, left+window):
                    chunks.append({'text':word['text'], 'timestamp':(ws,we)})
                    central_words.append(word['text'])
            if repeated(''.join(central_words)) and left not in review_windows:
                review_windows.append(left)
            if (left//window+1)%5 == 0 or left+window >= length:
                checkpoint.update(chunks=chunks, next_left=left+window, review_windows=review_windows)
                save_json(checkpoint_path, checkpoint)
        save_json(folder/'whisper.json', chunks)
        status('align', .96, 'Matching words to speaker turns')
        words = assign_words(chunks, turns, start)
        for word in words:
            if any(left+start <= word['start'] < left+start+window for left in review_windows):
                word['review'] = True
        session['asr_review_windows'] = review_windows
        session['segments'] = group_words(words)
        if not words:
            raise RuntimeError('No words were returned. Try an excerpt containing clear speech.')
        if any(w['speaker'] == 'unassigned' for w in words):
            session['speakers'].setdefault('unassigned', 'Unassigned')
        session.update(status='ready', stage='ready', progress=1, message='Ready to review',
                       elapsed_seconds=round(time.monotonic()-begun, 1),
                       models={'asr':profile['model_id'],'diarization':'nvidia/Nemotron-3-Diarization'},
                       word_count=len(words))
        save_json(path, session)
        from core import export_session
        (folder/'transcript.txt').write_text(export_session(session,'txt'))
        (folder/'transcript.srt').write_text(export_session(session,'srt'))
        print(f"Ready: {len(words)} words, {len(keys)} speakers, {session['elapsed_seconds']} seconds", flush=True)
    except Exception as error:
        import traceback
        traceback.print_exc()
        session.update(status='error', message=f'{type(error).__name__}: {error}', stage='error')
        save_json(path, session)
        raise

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('session_id')
    parser.add_argument('--start', type=float, default=0)
    parser.add_argument('--duration', type=float)
    args = parser.parse_args()
    import fcntl
    with open(DATA/'inference.lock','w') as inference_lock:
        fcntl.flock(inference_lock, fcntl.LOCK_EX)
        run(args.session_id, args.start, args.duration)
