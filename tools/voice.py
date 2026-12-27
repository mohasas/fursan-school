#!/usr/bin/env python3
"""يحدّث صوت المرشد من places.json: يولّد المقاطع الجديدة أو اللي تغيّر نصها فقط، ثم يكتب places.js للموقع.

  python tools/voice.py --dry      يعرض وش بيتولد بدون ما يولّد شيء
  python tools/voice.py            يولّد المتغير فقط (يحتاج متغير البيئة ELEVENLABS_API_KEY)
  python tools/voice.py --adopt    يعتمد ملفات audio الموجودة كما هي (لو نزلتها يدويا)

المفتاح يُقرأ من جهازك وقت التشغيل فقط، ولا يُكتب في أي ملف."""
import hashlib, json, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICE = os.environ.get('FURSAN_VOICE', 'YCN2uLvOoKxKJtRmeub3')   # Fahad، صوت سعودي
MODEL = 'eleven_v4'
P = lambda *a: os.path.join(ROOT, *a)
places = json.load(open(P('places.json'), encoding='utf-8'))
man = json.load(open(P('audio', 'manifest.json'))) if os.path.exists(P('audio', 'manifest.json')) else {}
os.makedirs(P('audio'), exist_ok=True)
sig = lambda t: hashlib.sha1((VOICE + MODEL + t).encode()).hexdigest()[:12]
need = [p for p in places if man.get(p['id']) != sig(p['text']) or not os.path.exists(P('audio', p['id'] + '.mp3'))]
if '--adopt' in sys.argv:
    for p in places:
        if os.path.exists(P('audio', p['id'] + '.mp3')): man[p['id']] = sig(p['text'])
elif need:
    print('بيتولد:', '، '.join(p['name'] for p in need), '|', sum(len(p['text']) for p in need), 'حرف')
    if '--dry' not in sys.argv:
        key = os.environ.get('ELEVENLABS_API_KEY') or sys.exit('حط المفتاح في متغير البيئة ELEVENLABS_API_KEY أول.')
        for p in need:
            r = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_64' % VOICE, json.dumps({'text': p['text'], 'model_id': MODEL}).encode(), {'xi-api-key': key, 'Content-Type': 'application/json'})
            data = urllib.request.urlopen(r, timeout=120).read()
            open(P('audio', p['id'] + '.mp3'), 'wb').write(data); man[p['id']] = sig(p['text']); print('تم', p['name'])
            json.dump(man, open(P('audio', 'manifest.json'), 'w'))
else: print('كل الأصوات محدثة')
if '--dry' not in sys.argv:
    json.dump(man, open(P('audio', 'manifest.json'), 'w'))
    tm = json.load(open(P('audio', 'timing.json'), encoding='utf-8')) if os.path.exists(P('audio', 'timing.json')) else {}
    for p in places:   # توقيت الكلمات للتعليق المكتوب، لو كان لنفس النص
        if tm.get(p['id'], {}).get('text') == p['text']: p['tm'] = tm[p['id']]['tm']
    out = [dict(p, src='audio/%s.mp3?v=%s' % (p['id'], man[p['id']])) if man.get(p['id']) == sig(p['text']) and os.path.exists(P('audio', p['id'] + '.mp3')) else p for p in places]
    open(P('places.js'), 'w', encoding='utf-8').write('window.PLACES=' + json.dumps(out, ensure_ascii=False) + ';\n')
