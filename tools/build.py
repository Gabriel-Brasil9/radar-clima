#!/usr/bin/env python3
"""Monta o site do Radar Clima a partir das páginas do canvas e criptografa.

Uso:
  SITE_SENHA='...' python3 tools/build.py <pasta com os .dc.html> <export do Fanpage Karma .csv>

Gera:
  d/meta.json   parâmetros públicos (sal, iterações)
  d/app.bin     o site inteiro (HTML, dados e scripts), comprimido e criptografado
  img_urls.txt  lista código-do-post -> link da imagem, para o GitHub baixar as miniaturas
"""
import base64, csv, gzip, json, os, re, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITER = 600_000
PAGES = [('resumo', 'Clareira.dc.html'), ('mapa', 'MapaDigital.dc.html'),
         ('posts', 'PostsClareira.dc.html'), ('metodologia', 'Metodologia.dc.html')]
HREF = {f: '#' + k for k, f in PAGES}
POST = re.compile(r'https://www\.instagram\.com/(?:p|reel)/([^/"?#]+)/?')
IMG = ('<img src="{src}" alt="" loading="lazy" decoding="async" '
       'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover" '
       'onerror="this.remove()">')


def parts(html):
    helmet = re.search(r'<helmet>(.*?)</helmet>', html, re.S).group(1)
    a = html.index('</helmet>') + 9
    b = html.index('</x-dc>')
    body = html[a:b].strip()
    m = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', html, re.S)
    return helmet, body, (m.group(1) if m else '')


def add_images(body):
    """Põe a miniatura dentro de cada link de post que hoje mostra o ícone do Instagram."""
    body = re.sub(r'<span style="position:absolute;inset:0;background:url\(\'[^\']*\'\) center/cover no-repeat"></span>', '', body)

    def fix(m):
        href, inner = m.group(2), m.group(3)
        if '<svg' not in inner:
            return m.group(0)
        if href.startswith('{{'):
            src = '{{img:' + href[2:-2].strip() + '}}'
        else:
            c = POST.search(href)
            if not c:
                return m.group(0)
            src = 'img/' + c.group(1) + '.jpg'
        open_tag = m.group(1)
        if 'position:' not in open_tag:
            open_tag = open_tag.replace('style="', 'style="position:relative;overflow:hidden;', 1)
        elif 'overflow:hidden' not in open_tag:
            open_tag = open_tag.replace('style="', 'style="overflow:hidden;', 1)
        return open_tag + inner + IMG.format(src=src) + '</a>'

    return re.sub(r'(<a href="((?:https://www\.instagram\.com/(?:p|reel)/[^"]+)|\{\{\s*q\.link\s*\}\})"[^>]*>)(.*?)</a>',
                  fix, body, flags=re.S)


def links(body):
    for f, h in HREF.items():
        body = body.replace(f'href="{f}"', f'href="{h}"')
    return body


def build(src_dir):
    helmets, sections, scripts = [], [], []
    for key, f in PAGES:
        helmet, body, script = parts(open(os.path.join(src_dir, f), encoding='utf-8').read())
        helmets.append(helmet)
        body = links(add_images(body))
        interactive = '{{' in body
        if interactive:
            tpl = body.replace('</script', '<\\/script')
            sections.append(f'<section data-page="{key}" hidden><script type="text/x-tpl">{tpl}</script></section>')
            js = script.replace('class Component extends DCLogic', f'const Comp_{key} = class extends DCLogic')
            scripts.append('{\n' + js + f'\nmountDC(document.querySelector(\'[data-page="{key}"]\'), Comp_{key});\n}}')
        else:
            sections.append(f'<section data-page="{key}" hidden>{body}</section>')
    head = '\n'.join(dict.fromkeys(h.strip() for h in helmets))
    runtime = open(os.path.join(ROOT, 'tools', 'runtime.js'), encoding='utf-8').read()
    app = f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><meta name="referrer" content="no-referrer">
<title>Radar Clima</title>
{head}
<style>
html{{scroll-behavior:smooth}}
@media print{{
  *{{-webkit-print-color-adjust:exact!important;print-color-adjust:exact!important}}
  header{{display:none!important}}
  section[data-page]:not([data-page="resumo"]){{display:none!important}}
  section{{break-inside:auto}}
}}
</style>
</head><body>
{''.join(sections)}
<script>{runtime}</script>
<script>
function show(){{
  const k=(location.hash||'#resumo').slice(1);
  const ok=document.querySelector('[data-page="'+k+'"]')?k:'resumo';
  document.querySelectorAll('[data-page]').forEach(s=>s.hidden=s.dataset.page!==ok);
  window.scrollTo(0,0);
}}
addEventListener('hashchange',show);show();
document.addEventListener('click',e=>{{
  const b=e.target.closest('button');
  if(b&&/Baixar PDF/.test(b.textContent)){{location.hash='#resumo';show();setTimeout(()=>window.print(),300);}}
  const a=e.target.closest('a[href^="http"]');if(a){{a.target='_blank';a.rel='noopener';}}
}});
</script>
{''.join('<script>' + s + '</script>' for s in scripts)}
</body></html>'''
    return app


def derive(password, salt):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(password.encode())


def main():
    src_dir, export = sys.argv[1], sys.argv[2]
    password = os.environ['SITE_SENHA']
    app = build(src_dir)
    meta_p = os.path.join(ROOT, 'd', 'meta.json')
    if os.path.exists(meta_p):
        meta = json.load(open(meta_p))
        salt = base64.b64decode(meta['salt'])
    else:
        salt = os.urandom(16)
        json.dump({'salt': base64.b64encode(salt).decode(), 'iter': ITER, 'v': 1}, open(meta_p, 'w'))
    key = derive(password, salt)
    iv = os.urandom(12)
    open(os.path.join(ROOT, 'd', 'app.bin'), 'wb').write(iv + AESGCM(key).encrypt(iv, gzip.compress(app.encode(), 9, mtime=0), None))
    # links de imagem dos posts usados no site
    used = set(re.findall(r'instagram\.com/(?:p|reel)/([^/"?#]+)', app))
    rows = []
    with open(export, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh, delimiter=';'):
            c = POST.search(r.get('Link', '') or '')
            if c and c.group(1) in used and r.get('Image Link'):
                rows.append(c.group(1) + ' ' + r['Image Link'].strip())
    old = {}
    p = os.path.join(ROOT, 'img_urls.txt')
    if os.path.exists(p):
        for line in open(p):
            if ' ' in line:
                c, u = line.strip().split(' ', 1); old[c] = u
    for line in rows:
        c, u = line.split(' ', 1); old[c] = u
    open(p, 'w').write('\n'.join(f'{c} {u}' for c, u in sorted(old.items())) + '\n')
    print(f'app.bin: {len(app)//1024} KB de HTML; {len(rows)} imagens listadas')


if __name__ == '__main__':
    main()
