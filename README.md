# Parallelogram

Wallpaper switcher para Hyprland com UI em carrossel, classificacao por cor e suporte a video.

Feito com Quickshell (QML) para integracao nativa com Wayland. Abre com um atalho global, mostra todos os wallpapers em cards com efeito parallelogram, e aplica com transicoes suaves via swww.

---

## Features

- **Carrossel de wallpapers** com cards em formato parallelogram (skew + parallax)
- **Filtro por cor** — 13 buckets de cor detectados automaticamente via ImageMagick
- **Multi-monitor** — detecta o monitor focado e mostra apenas wallpapers compativeis
- **Preview em tempo real** — crossfade do wallpaper selecionado no fundo
- **Suporte a video** — wallpapers animados via mpvpaper (mp4, mkv, webm, gif)
- **Transicoes suaves** via swww (grow, 60fps)
- **Fetcher automatico** — baixa wallpapers do Wallhaven API e repos do GitHub
- **Classificacao por IA** (opcional) — usa Ollama para classificar cor e gerar tags
- **Navegacao** por teclado (setas + Enter), mouse (clique + scroll) e atalho global
- **Indexador** com geracao de thumbnails e cache incremental

---

## Stack

| Componente | Tecnologia |
|---|---|
| UI | Quickshell (QML/Qt6) |
| Wallpaper engine | swww (estatico), mpvpaper (video) |
| Thumbnails | ImageMagick, FFmpeg |
| Fetcher | Python 3 (Wallhaven API, GitHub repos) |
| Classificacao | Deteccao de cor dominante (ImageMagick) ou Ollama (opcional) |
| Compositor | Hyprland (Wayland) |

---

## Dependencias

```bash
# Obrigatorias
sudo pacman -S quickshell swww imagemagick python

# Opcionais
sudo pacman -S mpvpaper ffmpeg ollama
```

---

## Como usar

```bash
git clone https://github.com/enzoofs/parallelogram.git
cd parallelogram

# Configurar API key do Wallhaven (opcional, para o fetcher)
cp .env.example .env
# Editar .env: WALLHAVEN_API_KEY=sua_chave

# Configurar monitores e diretorios
# Editar config.json com seus monitores e pastas de wallpapers

# Indexar wallpapers existentes
python scripts/index_wallpapers.py --scan

# (Opcional) Classificar com IA
python scripts/index_wallpapers.py --scan --ollama

# (Opcional) Baixar wallpapers automaticamente
python scripts/wallpaper-fetcher.py --once --github

# Iniciar o switcher
quickshell -p .
# Ou adicionar ao hyprland.conf:
# exec-once = quickshell -p ~/caminho/para/parallelogram
```

O switcher abre/fecha via atalho global configurado no Quickshell.

---

## Estrutura

```
parallelogram/
├── shell.qml                          # Orquestrador principal (atalho global, deteccao de monitor)
├── config.json                        # Configuracao de monitores e thumbnails
├── components/
│   ├── WallpaperSwitcher.qml          # Carrossel com filtros e navegacao
│   ├── WallpaperCard.qml              # Card individual com skew/parallax
│   └── NavigationArrow.qml            # Setas de navegacao
├── scripts/
│   ├── set_wallpaper.sh               # Aplica wallpaper via swww/mpvpaper
│   ├── index_wallpapers.py            # Indexador com thumbnails e classificacao
│   └── wallpaper-fetcher.py           # Fetcher automatico (Wallhaven + GitHub)
└── data/                              # Gerado automaticamente
    ├── wallpapers.json                # Indice de wallpapers
    └── thumbnails/                    # Thumbnails por monitor
```
