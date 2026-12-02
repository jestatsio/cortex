import json, os, urllib.request, urllib.error

s = json.load(open('/Users/erichare/.omlx/settings.json'))
KEY = s['auth']['api_key']
LOCAL = 'http://127.0.0.1:8000'
OUTDIR = '/Users/erichare/.local/share/cortex-page/voices'
os.makedirs(OUTDIR, exist_ok=True)

def call(path, body=None):
    r = urllib.request.Request(LOCAL + path, method='POST' if body is not None else 'GET')
    r.add_header('User-Agent', 'curl/8.7.1')
    r.add_header('Authorization', 'Bearer ' + KEY)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        r.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(r, data=data, timeout=120) as resp:
        return resp.status, resp.read()

try:
    st, payload = call('/v1/audio/voices')
    print('voices endpoint HTTP', st, payload[:400].decode('utf-8', 'replace'))
except Exception as e:
    print('voices endpoint unavailable:', type(e).__name__, str(e)[:120])

SENTENCE = 'Hello, this is Cortex, a local model inference engine running on a Mac Studio.'
CANDIDATES = ['af_heart', 'af_bella', 'af_nicole', 'af_sarah', 'am_adam', 'am_michael',
              'am_liam', 'bf_emma', 'bf_lily', 'bm_daniel', 'bm_george']
for v in CANDIDATES:
    try:
        st, payload = call('/v1/audio/speech', {'model': 'Kokoro-82M-bf16', 'input': SENTENCE, 'voice': v, 'response_format': 'mp3'})
        if st == 200 and len(payload) > 2000:
            with open(os.path.join(OUTDIR, v + '.mp3'), 'wb') as f:
                f.write(payload)
            print(v, 'OK', len(payload), 'bytes')
        else:
            print(v, 'HTTP', st, 'size', len(payload))
    except urllib.error.HTTPError as e:
        print(v, 'HTTP', e.code, e.read()[:140].decode('utf-8', 'replace').replace('\n', ' '))
    except Exception as e:
        print(v, 'ERROR', type(e).__name__, str(e)[:120])
print('done')
