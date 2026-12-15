from core import assign_words, group_words, read_rttm, export_session
from fastapi.testclient import TestClient
from server import app
import server
import core
import pytest


def test_alignment_uses_total_overlap_and_marks_simultaneous_speech():
    turns=[{'start':10,'end':10.7,'speaker':'A'}, {'start':10.7,'end':11,'speaker':'A'},
           {'start':10.4,'end':11,'speaker':'B'}]
    words=assign_words([{'text':'hello','timestamp':(0,1)}],turns,10)
    assert words[0]['speaker']=='A'
    assert words[0]['review'] and words[0]['overlap']
    assert words[0]['start']==10


def test_silence_is_not_assigned_to_nearest_person():
    words=assign_words([{'text':'unclear','timestamp':(3,4)}],[{'start':0,'end':2,'speaker':'A'}])
    assert words[0]['speaker']=='unassigned' and words[0]['review']


def test_grouping_keeps_speaker_changes_and_long_pauses():
    words=[{'start':0,'end':1,'text':'Hello','speaker':'A','review':False,'overlap':False},
           {'start':1,'end':2,'text':' there','speaker':'A','review':False,'overlap':False},
           {'start':2,'end':3,'text':' yes','speaker':'B','review':False,'overlap':False},
           {'start':5,'end':6,'text':' later','speaker':'B','review':False,'overlap':False}]
    groups=group_words(words)
    assert len(groups)==3
    assert groups[0]['text']=='Hello there'
    assert groups[1]['speaker']=='B'


def test_rttm_offsets_and_export_respect_corrections(tmp_path):
    file=tmp_path/'turns.rttm'
    file.write_text('SPEAKER test 1 0.500 1.250 <NA> <NA> speaker_1 <NA> <NA>\n')
    assert read_rttm(file,120)[0]['end']==121.75
    session={'speakers':{'A':'Alex'},'segments':[{'start':120.5,'end':121.75,'speaker':'A','text':'wrong','edited_text':'correct'}]}
    assert '00:02:00,500 --> 00:02:01,750' in export_session(session,'srt')
    assert 'Alex: correct' in export_session(session,'txt')


def test_api_saves_names_corrections_and_preserves_previous_run(tmp_path,monkeypatch):
    monkeypatch.setattr(server,'DATA',tmp_path)
    audio=tmp_path/'meeting.wav';audio.write_bytes(b'RIFFtest')
    created=server.create_session(audio)
    session_id=created['id'];path=tmp_path/session_id/'session.json'
    session=core.load_json(path)
    session.update(status='ready',speakers={'A':'Speaker 1'},segments=[{'id':'turn-0','start':0,'end':2,'speaker':'A','text':'automatic','words':[],'review':True}])
    core.save_json(path,session)
    with TestClient(app) as client:
        response=client.patch(f'/api/sessions/{session_id}/speakers/A',json={'name':'Alex'})
        assert response.status_code==200
        assert core.load_json(path)['speakers']['A']=='Alex'
        assert 'source' not in response.json()
        edit=client.patch(f'/api/sessions/{session_id}/segments/turn-0',json={'text':'corrected','reviewed':True})
        assert edit.json()['segments'][0]['edited_text']=='corrected'
        duplicate=client.post(f'/api/sessions/{session_id}/duplicate')
        assert duplicate.status_code==200 and duplicate.json()['id']!=session_id
        assert core.load_json(path)['segments'][0]['edited_text']=='corrected'
        assert client.get(f'/api/sessions/{session_id}/export/txt').text.endswith('Alex: corrected\n')
        assert client.patch(f'/api/sessions/{session_id}/speakers/A',json={'name':'   '}).status_code==400
        assert client.patch(f'/api/sessions/{session_id}/segments/turn-0',json={'speaker':'missing'}).status_code==400
        assert client.post('/api/import',json={'key':'fake'},headers={'origin':'https://untrusted.example'}).status_code==403
        assert client.get('/api/health',headers={'host':'untrusted.example'}).status_code==403


def test_numpy_timestamps_produce_json_serializable_review_flags():
    import numpy as np
    import json
    words=assign_words([{'text':'hello','timestamp':(np.float64(0),np.float64(1))}],
                       [{'start':0,'end':1,'speaker':'A'},{'start':.2,'end':1,'speaker':'B'}])
    assert words[0]['review'] is True
    json.dumps(group_words(words))


def test_repetition_check_keeps_normal_disfluencies():
    from quality import repeated
    assert not repeated('yeah yeah yeah okay so the campaign is a workflow and we can go through this tomorrow')
    assert repeated('you want to be patient '*40)
    assert repeated('hahahahahahahahahahahahahahahahahahahahahahahahahahahahahahahahaha')


def test_new_version_keeps_named_speaker_timeline_and_chinese_exports(tmp_path,monkeypatch):
    monkeypatch.setattr(server,'DATA',tmp_path)
    audio=tmp_path/'meeting.wav';audio.write_bytes(b'RIFFtest')
    created=server.create_session(audio);folder=tmp_path/created['id']
    s=core.load_json(folder/'session.json')
    s.update(status='ready',sample=False,language_mode='singlish',speakers={'speaker_1':'Morgan','speaker_2':'Taylor'},
             segments=[{'id':'turn-0','speaker':'speaker_1','start':1,'end':3,'text':'明天见. See you tomorrow.','words':[],'review':False}])
    core.save_json(folder/'session.json',s)
    (folder/'speakers.rttm').write_text('SPEAKER test 1 1 2 <NA> <NA> speaker_1 <NA> <NA>\n')
    with TestClient(app) as client:
        clone=client.post(f"/api/sessions/{s['id']}/duplicate").json()
        assert clone['speakers']==s['speakers'] and clone['reuse_diarization'] is True
        assert (tmp_path/clone['id']/'speakers.rttm').read_text()==(folder/'speakers.rttm').read_text()
        exported=client.get(f"/api/sessions/{s['id']}/export/txt").text
        assert 'Morgan: 明天见. See you tomorrow.' in exported
        assert client.post(f"/api/sessions/{clone['id']}/process",json={'language_mode':'invalid'}).status_code==422
