#!/usr/bin/env python3
"""Convierte un video en un sticker animado de WhatsApp (WebP) y su audio (OGG/Opus).

WhatsApp no permite audio dentro de un sticker, asi que se generan dos archivos:
  <nombre>.webp  sticker animado 512x512, menor a 500 KB, sin audio
  <nombre>.ogg   audio en Opus mono, el formato de las notas de voz de WhatsApp

Requiere ffmpeg (con libwebp y libopus) en el PATH. No usa librerias de Python externas.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SIZE = 512
MAX_STICKER_BYTES = 500 * 1024
MAX_SECONDS = 8.0

# (fps, calidad) de mayor a menor; se usa el primero que cabe en 500 KB.
QUALITY_LADDER = [
    (15, 70), (15, 55), (12, 50), (12, 40), (10, 35), (10, 25), (8, 20), (8, 10),
]


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"ffmpeg fallo:\n{' '.join(cmd)}\n{result.stderr[-1500:]}")


def has_audio(video):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
         "stream=index", "-of", "csv=p=0", str(video)],
        capture_output=True, text=True,
    )
    return bool(result.stdout.strip())


def timing_args(start, duration):
    args = []
    if start:
        args += ["-ss", str(start)]
    if duration:
        args += ["-t", str(duration)]
    return args


def video_filter(fps, crop):
    if crop:
        fit = f"scale={SIZE}:{SIZE}:force_original_aspect_ratio=increase,crop={SIZE}:{SIZE}"
    else:
        fit = (f"scale={SIZE}:{SIZE}:force_original_aspect_ratio=decrease,"
               f"pad={SIZE}:{SIZE}:(ow-iw)/2:(oh-ih)/2:color=0x00000000")
    return f"fps={fps},{fit},format=yuva420p"


def make_sticker(video, out, start, duration, crop):
    for fps, quality in QUALITY_LADDER:
        run([
            "ffmpeg", "-y", "-v", "error", *timing_args(start, duration), "-i", str(video),
            "-an", "-vf", video_filter(fps, crop),
            "-c:v", "libwebp_anim", "-loop", "0", "-quality", str(quality),
            "-compression_level", "6", "-preset", "default", str(out),
        ])
        size = out.stat().st_size
        if size <= MAX_STICKER_BYTES:
            return fps, quality, size
    sys.exit(
        f"No se logro bajar el sticker de 500 KB (queda en {size // 1024} KB). "
        "Usa --duration mas corto o --crop."
    )


def make_audio(video, out, start, duration):
    run([
        "ffmpeg", "-y", "-v", "error", *timing_args(start, duration), "-i", str(video),
        "-vn", "-c:a", "libopus", "-b:a", "32k", "-ac", "1", "-ar", "48000", str(out),
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", type=Path, help="video de entrada (mp4, mov, webm, ...)")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("salida"),
                        help="carpeta de salida (por defecto: ./salida)")
    parser.add_argument("-n", "--name", help="nombre base de los archivos (por defecto: el del video)")
    parser.add_argument("-s", "--start", type=float, default=0, help="segundo de inicio")
    parser.add_argument("-d", "--duration", type=float, default=6,
                        help=f"duracion en segundos (maximo {MAX_SECONDS:g}, por defecto 6)")
    parser.add_argument("--crop", action="store_true",
                        help="recortar al centro para llenar el cuadrado en vez de dejar bordes transparentes")
    args = parser.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"No se encontro {tool}. Instalalo (por ejemplo: sudo apt install ffmpeg).")
    if not args.video.is_file():
        sys.exit(f"No existe el archivo: {args.video}")
    if not 0 < args.duration <= MAX_SECONDS:
        sys.exit(f"--duration debe estar entre 0 y {MAX_SECONDS:g} segundos")

    name = args.name or args.video.stem
    args.output_dir.mkdir(parents=True, exist_ok=True)
    sticker_path = args.output_dir / f"{name}.webp"
    audio_path = args.output_dir / f"{name}.ogg"

    fps, quality, size = make_sticker(args.video, sticker_path, args.start, args.duration, args.crop)
    print(f"Sticker: {sticker_path} ({size // 1024} KB, {fps} fps, calidad {quality})")

    if has_audio(args.video):
        make_audio(args.video, audio_path, args.start, args.duration)
        print(f"Audio:   {audio_path} ({audio_path.stat().st_size // 1024} KB)")
    else:
        print("El video no tiene pista de audio; solo se genero el sticker.")


if __name__ == "__main__":
    main()
