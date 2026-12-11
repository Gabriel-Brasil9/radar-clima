# Radar Clima

Site estático protegido por senha. O conteúdo (relatório, dados e classificações) fica em `d/app.bin`, criptografado com AES-256-GCM e uma chave derivada da senha (PBKDF2-SHA256, 600 mil iterações). Só aparece em claro no navegador de quem digita a senha.

As miniaturas dos posts ficam abertas em `img/`. São imagens de posts públicos do Instagram, baixadas pelo GitHub Actions a partir de `img_urls.txt` (os links do Fanpage Karma expiram em poucos dias).

## Estrutura

- `index.html`: tela de senha; abre o site depois de decifrar `d/app.bin`
- `d/meta.json`: parâmetros públicos da criptografia (sal e iterações)
- `d/app.bin`: o site inteiro, criptografado
- `img/`: miniaturas dos posts
- `img_urls.txt`: código do post e link da imagem, para o download
- `tools/build.py`: monta e criptografa o site a partir das páginas do relatório
- `tools/runtime.js`: o mini-motor das páginas interativas (Mapa digital, Posts)
- `tools/fetch_images.py` e `.github/workflows/imagens.yml`: download das miniaturas

## Atualização semanal

```bash
pip install cryptography
SITE_SENHA='...' python3 tools/build.py <pasta com as páginas> <export do Fanpage Karma .csv>
git add d img_urls.txt && git commit -m "Edição da semana" && git push
```

O push de `img_urls.txt` dispara o download das miniaturas novas. O GitHub Pages publica em cerca de um minuto.
