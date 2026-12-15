"""Explicit transcription profiles; language selection is part of job identity."""
from pathlib import Path
from core import ROOT

PROFILES={
 'singlish':{'label':'Singlish / English','model_id':'mjwong/whisper-small-singlish',
             'path':ROOT/'models/whisper-small-singlish-mlx','language':'en'},
 'multilingual':{'label':'English + Chinese (auto)','model_id':'openai/whisper-large-v3-turbo',
                 'path':ROOT/'models/whisper-large-v3-turbo-mlx','language':None},
}

def settings(mode='singlish'):
    if mode not in PROFILES:raise ValueError('Choose singlish or multilingual transcription')
    return PROFILES[mode]

def has_mlx_weights(profile):
    return any((profile['path']/name).exists() for name in ['weights.safetensors','weights.npz','model.safetensors'])
