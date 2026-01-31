# Cortador de videos sin pérdida de calidad

Este script utiliza **FFmpeg** para cortar videos cada N segundos sin perder calidad perceptible, con soporte para overlays y exportación en formatos vertical/horizontal. Acepta archivos de entrada de cualquier formato soportado por FFmpeg.

## Requisitos

- `ffmpeg` y `ffprobe` instalados y disponibles en el PATH.
- Python 3.10+.

## Instalación (hacerlo ejecutable)

```bash
./install.sh
```

Opcionalmente, crea un comando global:

```bash
./install.sh --symlink
```

## Generar un EXE en Windows (ZIP listo para compartir)

1. Abre PowerShell en Windows dentro de la carpeta del proyecto.
2. Ejecuta:

```powershell
.\build_windows_exe.ps1
```

Esto genera `video_cutter_windows.zip` con `video_cutter.exe` dentro.

## Uso rápido

```bash
./video_cutter.py /ruta/video.mp4 \
  --segment-seconds 59 \
  --output-dir ~/Videos/cortes \
  --orientation both \
  --blur-background \
  --logo /ruta/logo.png \
  --logo-size 200x200 \
  --logo-opacity 0.85 \
  --logo-position 20,20 \
  --overlay-avi /ruta/overlay.avi \
  --encoder nvenc \
  --title "Video especial: ñ/á/漢字"
```

## Características principales

- ✅ Corta cada **N segundos** (59 por defecto).
- ✅ Exporta en orden `Video_001`, `Video_002`… (prefijo configurable).
- ✅ **Vertical / Horizontal / Ambos** (crea subcarpetas `vertical/` y `horizontal/`).
- ✅ **Blur background** (fondo desenfocado cuando hace falta).
- ✅ **Logo PNG** con tamaño, opacidad y posición.
- ✅ **Overlay AVI** con alpha/transparencia.
- ✅ **NVIDIA NVENC o CPU**.
- ✅ **Recuerda la carpeta de salida** en `~/.video_cutter_config.json`.
- ✅ Títulos con cualquier carácter y **auto-corrección** para evitar errores en nombres de archivos.

## Argumentos

| Argumento | Descripción |
| --- | --- |
| `input` | Ruta del video de entrada. |
| `--segment-seconds` | Duración de cada corte (default 59). |
| `--output-dir` | Carpeta de salida (se recuerda si la das). |
| `--prefix` | Prefijo para los archivos (default `Video`). |
| `--output-ext` | Extensión de salida (default `mp4`). |
| `--orientation` | `vertical`, `horizontal` o `both`. |
| `--target-width` | Ancho de salida opcional. |
| `--target-height` | Alto de salida opcional. |
| `--blur-background` | Activa fondo desenfocado al ajustar relación de aspecto. |
| `--logo` | Ruta al logo PNG. |
| `--logo-size` | Tamaño del logo `ANCHOxALTO`. |
| `--logo-opacity` | Opacidad del logo (0.0 a 1.0). |
| `--logo-position` | Posición `X,Y` (default `20,20`). |
| `--overlay-avi` | Ruta a overlay AVI con alpha/transparencia. |
| `--encoder` | `nvenc` o `cpu`. |
| `--title` | Título base con caracteres especiales. |
| `--auto-correct-title` | Autocorrige títulos para evitar caracteres inválidos. |

## Notas de calidad

- Si usas filtros (blur/overlays/orientación), FFmpeg debe recodificar el video. Se configura una calidad alta (`CRF 18` en CPU o `CQ 19` en NVENC).
- Si deseas un tamaño/resolución exacta, usa `--target-width` y `--target-height`.

## Cómo probarlo (guía rápida)

1. Verifica que sea ejecutable:

```bash
./install.sh
./video_cutter.py --help
```

2. Prueba básica de cortes:

```bash
./video_cutter.py /ruta/video.mp4 --segment-seconds 59
```

3. Prueba con orientación y blur:

```bash
./video_cutter.py /ruta/video.mp4 --orientation both --blur-background
```

4. Prueba con logo, overlay y NVENC:

```bash
./video_cutter.py /ruta/video.mp4 \
  --logo /ruta/logo.png \
  --logo-size 200x200 \
  --logo-opacity 0.85 \
  --logo-position 20,20 \
  --overlay-avi /ruta/overlay.avi \
  --encoder nvenc
```

## Ejemplo para solo horizontal

```bash
./video_cutter.py "entrada.mov" --orientation horizontal --encoder cpu --segment-seconds 59
```
