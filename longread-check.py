import json, random, time, urllib.request
rnd = random.Random(time.time())
WORDS = '倉庫 記録 点検 青い 箱 三番 棚 朝 雨 係員 数えた 運んだ 印 帳面 北側 扉 静か 予定 変更 確認'.split()
bad = 0
for n in (100, 138, 146, 180, 280, 500, 800, 1050):
    res = []
    for _ in range(3):
        codes = [str(rnd.randint(100000, 999999)) for _ in range(3)]
        lines = [f'{i}行目: ' + ' '.join(rnd.choices(WORDS, k=9)) for i in range(n)]
        for name, pos, c in zip('ABC', (0, n // 2, n - 1), codes):
            lines[pos] += f' 合言葉{name}は{c}。'
        text = ('次の記録の中に「合言葉Aは…」「合言葉Bは…」「合言葉Cは…」と書かれた数字があります。他の語に意味はありません。数字を書き写すだけです。\n\n'
                + '\n'.join(lines) + '\n\n合言葉A、B、Cの数字を、カンマ区切りで書き写してください。')
        body = {'model': 'deepseek-v4.1-flash-lite', 'temperature': 0, 'max_tokens': 1000, 'messages': [{'role': 'user', 'content': text}]}
        req = urllib.request.Request('http://127.0.0.1:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=120))
            t = d['choices'][0]['message'].get('content') or ''
            r = ''.join('o' if k in t else 'x' for k in codes)
            res.append((d['usage']['prompt_tokens'], r))
        except Exception as e:
            r = type(e).__name__
            res.append((n, r))
        bad += r != 'ooo'
    print(res, flush=True)
print('合格 PASS' if not bad else f'不合格 FAIL {bad}')
