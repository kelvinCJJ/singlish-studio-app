"""Timestamp alignment and durable local session storage."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)


def save_json(path, value):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2))
    os.replace(temporary, path)


def load_json(path):
    return json.loads(Path(path).read_text())


def read_rttm(path, offset=0):
    turns = []
    for line in Path(path).read_text().splitlines():
        fields = line.split()
        if len(fields) < 8 or fields[0] != 'SPEAKER':
            continue
        start, duration = float(fields[3]), float(fields[4])
        turns.append({'start': start + offset, 'end': start + duration + offset,
                      'speaker': fields[7]})
    return sorted(turns, key=lambda t: t['start'])


def assign_words(chunks, turns, offset=0):
    """Assign by total intersecting duration, retain uncertainty and overlaps."""
    words = []
    for item in chunks:
        start, end = item.get('timestamp', (None, None))
        if start is None:
            continue
        start = float(start) + offset
        end = float(end) + offset if end is not None else start + .15
        if end <= start:
            end = start + .01
        weights = {}
        for turn in turns:
            overlap = max(0., min(end, turn['end']) - max(start, turn['start']))
            if overlap:
                weights[turn['speaker']] = weights.get(turn['speaker'], 0) + overlap
        ranked = sorted(weights, key=weights.get, reverse=True)
        speaker = ranked[0] if ranked else 'unassigned'
        ambiguous = bool(len(ranked) > 1 and weights[ranked[1]] >= weights[speaker] * .5)
        words.append({'start': round(start, 3), 'end': round(end, 3),
                      'text': item['text'], 'speaker': speaker,
                      'review': not ranked or ambiguous,
                      'overlap': len(ranked) > 1})
    return words


def group_words(words):
    segments = []
    for word in words:
        previous = segments[-1] if segments else None
        if (previous and previous['speaker'] == word['speaker']
            and word['start'] - previous['end'] < 1.2
            and len(previous['words']) < 36
            and not (len(previous['words']) > 5 and previous['text'].rstrip().endswith(('.', '?', '!')))):
            previous['words'].append(word)
            previous['text'] += word['text']
            previous['end'] = word['end']
            previous['review'] |= word['review']
            previous['overlap'] |= word['overlap']
        else:
            segments.append({'id': f'turn-{len(segments)}', 'start': word['start'],
                'end': word['end'], 'speaker': word['speaker'], 'text': word['text'],
                'words': [word], 'review': word['review'], 'overlap': word['overlap']})
    return segments


def timestamp(seconds, srt=False):
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3600000)
    mins, millis = divmod(millis, 60000)
    secs, millis = divmod(millis, 1000)
    return f'{hours:02}:{mins:02}:{secs:02},{millis:03}' if srt else f'{hours:02}:{mins:02}:{secs:02}'


def export_session(session, fmt):
    if fmt == 'json':
        return json.dumps(session, ensure_ascii=False, indent=2)
    lines = []
    for index, segment in enumerate(session.get('segments', []), 1):
        speaker = session.get('speakers', {}).get(segment['speaker'], segment['speaker'])
        text = segment.get('edited_text', segment['text']).strip()
        if fmt == 'srt':
            lines.append(f"{index}\n{timestamp(segment['start'], True)} --> {timestamp(segment['end'], True)}\n{speaker}: {text}\n")
        else:
            lines.append(f"[{timestamp(segment['start'])}] {speaker}: {text}\n")
    return '\n'.join(lines)
