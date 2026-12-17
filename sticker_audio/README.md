# Sticker animado + audio para WhatsApp

WhatsApp no admite audio dentro de un sticker. Este script toma un video y genera:

- `<nombre>.webp`: sticker animado 512x512, menor a 500 KB, sin audio.
- `<nombre>.ogg`: audio Opus mono, el formato de las notas de voz de WhatsApp.

## Uso

Requiere `ffmpeg` con libwebp y libopus (`sudo apt install ffmpeg`).

```bash
python3 sticker_audio.py mi_video.mp4
python3 sticker_audio.py mi_video.mp4 --start 3 --duration 5 --crop -o salida -n gato
```

- `--start`: segundo de inicio.
- `--duration`: segundos (maximo 8, por defecto 6).
- `--crop`: recorta al centro para llenar el cuadrado; sin esta opcion se dejan bordes transparentes.

## En WhatsApp

1. Importa el `.webp` como sticker con una app de stickers personalizados (por ejemplo "Sticker Maker").
2. Envia el `.ogg` como audio adjunto, o reenvialo junto al sticker.
