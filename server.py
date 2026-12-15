import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import uuid
import shutil
from typing import Literal
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from core import ROOT, DATA, load_json, save_json, export_session
import psutil

app = FastAPI(title='Singlish Studio')
RECORDINGS = Path(os.environ.get('STUDIO_RECORDINGS_DIR', str(ROOT / 'recordings'))).expanduser().resolve()
EXTENSIONS = {'.m4a','.mp3','.wav','.mp4','.flac','.ogg','.aac','.webm'}
RUNNING = {}
LOCK = threading.RLock()

def job_is_running(folder):
    job = folder / 'job.json'
    if not job.exists():
        return False
    try:
        process = psutil.Process(load_json(job)['pid'])
        args = process.cmdline()
        return process.is_running() and str(ROOT/'worker.py') in args and folder.name in args
    except (psutil.Error, KeyError, ValueError):
        return False


@app.on_event('startup')
def recover_interrupted_jobs():
    for path in DATA.glob('*/session.json'):
        session = load_json(path)
        if session['status'] == 'processing' and not job_is_running(path.parent):
            session.update(status='error', message='Processing was interrupted. Start it again to continue.')
            save_json(path, session)

@app.middleware('http')
async def local_only(request: Request, call_next):
    host = request.headers.get('host', '').split(':')[0]
    if host not in {'127.0.0.1','localhost','testserver'}:
        return Response('This app is available on localhost only.', status_code=403)
    origin = request.headers.get('origin')
    if request.method not in {'GET','HEAD','OPTIONS'} and origin and origin not in {f'http://{request.headers.get("host")}', f'https://{request.headers.get("host")}'}:
        return Response('Cross-origin requests are disabled.', status_code=403)
    return await call_next(request)


def get_session(session_id):
    if not session_id or any(c not in '0123456789abcdef-' for c in session_id):
        raise HTTPException(404, 'Recording not found')
    path = DATA / session_id / 'session.json'
    if not path.is_file():
        raise HTTPException(404, 'Recording not found')
    return path, load_json(path)


def public(session):
    return {k:v for k,v in session.items() if k != 'source'}


def create_session(path, name=None):
    session_id = str(uuid.uuid4())
    folder = DATA/session_id
    folder.mkdir()
    session = {'id':session_id, 'title':name or path.stem, 'filename':path.name,
               'source':str(path.resolve()), 'created':time.time(), 'status':'new',
               'message':'Ready to transcribe', 'segments':[], 'speakers':{}, 'progress':0,
               'language_mode':'multilingual'}
    save_json(folder/'session.json', session)
    return public(session)

@app.get('/api/health')
def health():
    return {'ok':True,'asr':'openai/whisper-large-v3-turbo','diarization':'nvidia/Nemotron-3-Diarization',
            'language_modes':['multilingual','singlish'],'local':True}

@app.get('/api/library')
def library():
    sessions = [public(load_json(p)) for p in DATA.glob('*/session.json')]
    sources = []
    if RECORDINGS.exists():
        for path in sorted(RECORDINGS.iterdir(), key=lambda p:p.stat().st_mtime, reverse=True):
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                sources.append({'key':hashlib.sha256(str(path).encode()).hexdigest()[:16],
                                'name':path.name, 'size':path.stat().st_size})
    return {'sessions': sorted(sessions, key=lambda s:s['created'], reverse=True), 'sources':sources}

class ImportRequest(BaseModel):
    key: str

@app.post('/api/import')
def import_recording(body:ImportRequest):
    for path in RECORDINGS.iterdir():
        if path.is_file() and path.suffix.lower() in EXTENSIONS and hashlib.sha256(str(path).encode()).hexdigest()[:16] == body.key:
            return create_session(path)
    raise HTTPException(404,'Recording not found')

@app.post('/api/upload')
async def upload(file:UploadFile=File(...)):
    name = Path(file.filename or 'recording.wav').name
    if Path(name).suffix.lower() not in EXTENSIONS:
        raise HTTPException(400,'Choose an audio or video file: M4A, MP3, WAV, MP4, FLAC, OGG or WebM.')
    folder=DATA/'uploads'
    folder.mkdir(exist_ok=True)
    path=folder/f'{uuid.uuid4()}-{name}'
    total=0
    try:
        with path.open('wb') as out:
            while chunk:=await file.read(1024*1024):
                total+=len(chunk)
                if total>4*1024**3:
                    raise HTTPException(413,'This file exceeds the 4 GB upload limit.')
                out.write(chunk)
        return create_session(path,Path(name).stem)
    except Exception:
        path.unlink(missing_ok=True)
        raise

@app.get('/api/sessions/{session_id}')
def session_detail(session_id:str):
    _,session=get_session(session_id)
    return public(session)

@app.post('/api/sessions/{session_id}/duplicate')
def duplicate_session(session_id:str):
    _, session = get_session(session_id)
    created=create_session(Path(session['source']), session['title'])
    path,new=get_session(created['id'])
    new['language_mode']=session.get('language_mode','singlish')
    new['cloned_from']=session_id
    source_rttm=DATA/session_id/'speakers.rttm'
    if not session.get('sample',True) and source_rttm.exists():
        shutil.copy2(source_rttm,path.parent/'speakers.rttm')
        new.update(speakers=session.get('speakers',{}),reuse_diarization=True,
                   diarization_seconds=session.get('diarization_seconds',0))
    save_json(path,new)
    return public(new)

class ProcessRequest(BaseModel):
    start: float = Field(0, ge=0)
    duration: float | None = Field(None, gt=0, le=3600*24)
    language_mode: Literal['singlish','multilingual'] | None = None

@app.post('/api/sessions/{session_id}/process')
def process(session_id:str,body:ProcessRequest):
    with LOCK:
        path,session=get_session(session_id)
        if any(p.poll() is None for p in RUNNING.values()) or any(job_is_running(p.parent) for p in DATA.glob('*/session.json')):
            raise HTTPException(409,'A recording is processing. Wait for it to finish before starting another.')
        if session['status']=='processing':
            raise HTTPException(409,'This recording is already processing.')
        session['language_mode']=body.language_mode or session.get('language_mode','multilingual')
        if body.start or body.duration:
            session['reuse_diarization']=False
        session.update(status='processing',stage='queued',message='Starting local engines',progress=0)
        save_json(path,session)
        command=[sys.executable,str(ROOT/'worker.py'),session_id,'--start',str(body.start)]
        if body.duration:
            command+=['--duration',str(body.duration)]
        log=(path.parent/'worker.log').open('w')
        try:
            child=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=log)
        except Exception as error:
            session.update(status='error',message=f'Could not start processing: {error}')
            save_json(path,session)
            raise HTTPException(500,session['message'])
        finally:
            log.close()
        RUNNING[session_id]=child
        save_json(path.parent/'job.json', {'pid':child.pid})
        def monitor():
            result=child.wait()
            with LOCK:
                _,latest=get_session(session_id)
                if latest['status']=='processing':
                    latest.update(status='error',message=f'Engine stopped unexpectedly (exit {result}). Open the job log for details.')
                    save_json(path,latest)
        threading.Thread(target=monitor,daemon=True).start()
        return public(session)

class SpeakerPatch(BaseModel):
    name: str = Field(min_length=1,max_length=80)

@app.patch('/api/sessions/{session_id}/speakers/{speaker_id}')
def rename_speaker(session_id:str,speaker_id:str,body:SpeakerPatch):
    with LOCK:
        path,session=get_session(session_id)
        if session['status']!='ready':
            raise HTTPException(409,'Wait for transcription to finish before editing.')
        if speaker_id not in session['speakers']:
            raise HTTPException(404,'Speaker not found')
        name=body.name.strip()
        if not name:
            raise HTTPException(400,'Enter a name for this speaker.')
        session['speakers'][speaker_id]=name
        save_json(path,session)
        return public(session)

class SegmentPatch(BaseModel):
    text: str | None = Field(None,max_length=10000)
    speaker: str | None = None
    reviewed: bool | None = None

@app.patch('/api/sessions/{session_id}/segments/{segment_id}')
def edit_segment(session_id:str,segment_id:str,body:SegmentPatch):
    with LOCK:
        path,session=get_session(session_id)
        if session['status']!='ready':
            raise HTTPException(409,'Wait for transcription to finish before editing.')
        segment=next((s for s in session['segments'] if s['id']==segment_id),None)
        if segment is None:
            raise HTTPException(404,'Passage not found')
        if body.speaker is not None:
            if body.speaker not in session['speakers']:
                raise HTTPException(400,'Choose an existing speaker')
            segment['speaker']=body.speaker
        if body.text is not None:
            segment['edited_text']=body.text.strip()
        if body.reviewed:
            segment['review']=False
        save_json(path,session)
        return public(session)

@app.get('/api/sessions/{session_id}/audio')
def audio(session_id:str):
    _,session=get_session(session_id)
    path=Path(session['source'])
    if not path.is_file():
        raise HTTPException(404,'The source recording has moved. Import it again.')
    return FileResponse(path)

@app.get('/api/sessions/{session_id}/export/{fmt}')
def export(session_id:str,fmt:str):
    if fmt not in {'txt','srt','json'}:
        raise HTTPException(400,'Choose TXT, SRT or JSON')
    _,session=get_session(session_id)
    return Response(export_session(session,fmt),media_type='application/json' if fmt=='json' else 'text/plain',
                    headers={'Content-Disposition':f'attachment; filename="transcript.{fmt}"'})

@app.get('/api/sessions/{session_id}/log')
def job_log(session_id:str):
    path,_=get_session(session_id)
    logs=[]
    for name in ['worker.log','diarization.log']:
        log=path.parent/name
        if log.exists():
            logs.append(f'{name}\n{log.read_text(errors="replace")[-12000:]}')
    return Response('\n\n'.join(logs),media_type='text/plain')

app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='static')
