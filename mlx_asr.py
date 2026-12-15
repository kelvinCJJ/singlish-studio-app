"""Local Apple MLX speech recognition with explicit multilingual support."""
import json
import numpy as np
import mlx.core as mx
from mlx_whisper.transcribe import ModelHolder, transcribe
from core import ROOT
from asr_settings import settings

# Kept for existing conversion/benchmark scripts.
MODEL_PATH=settings('singlish')['path']

def prepare(mode='singlish'):
    profile=settings(mode)
    path=profile['path']
    if (path/'model.safetensors').exists() and not (path/'weights.safetensors').exists():
        (path/'weights.safetensors').symlink_to('model.safetensors')
    model=ModelHolder.get_model(str(path),mx.float16)
    cache_name='models--'+profile['model_id'].replace('/','--')
    configs=list((ROOT/'models/huggingface/hub'/cache_name/'snapshots').glob('*/generation_config.json'))
    if configs:
        heads=json.loads(configs[0].read_text()).get('alignment_heads')
        if heads:model.set_alignment_heads(np.asarray(heads,dtype=np.int32))

def recognize(audio,sampling_rate,mode='singlish'):
    if sampling_rate!=16000:raise ValueError('MLX input must be16kHz')
    profile=settings(mode)
    options={'language':profile['language'],'task':'transcribe'}
    result=transcribe(audio,path_or_hf_repo=str(profile['path']),
                      word_timestamps=True,temperature=(0.0,0.2,0.4,0.6),
                      condition_on_previous_text=False,verbose=None,**options)
    return {'text':result['text'],'chunks':[{'text':w['word'],'timestamp':(float(w['start']),float(w['end']))}
        for s in result['segments'] for w in s.get('words',[])]}
