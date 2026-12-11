#!/usr/bin/env python3
"""Baixa as miniaturas listadas em img_urls.txt para img/<código>.jpg (roda no GitHub Actions)."""
import io, os, sys, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ok = fail = skip = 0
for line in open(os.path.join(ROOT, 'img_urls.txt'), encoding='utf-8'):
    line = line.strip()
    if ' ' not in line:
        continue
    code, url = line.split(' ', 1)
    out = os.path.join(ROOT, 'img', code + '.jpg')
    if os.path.exists(out):
        skip += 1
        continue
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=30).read()
        im = Image.open(io.BytesIO(data)).convert('RGB')
        im.thumbnail((640, 640))
        im.save(out, 'JPEG', quality=80)
        ok += 1
    except Exception as e:
        fail += 1
        print('falhou', code, str(e)[:80], file=sys.stderr)
print(f'baixadas {ok}, já existiam {skip}, falharam {fail}')
