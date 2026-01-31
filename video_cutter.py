#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

CONFIG_PATH = Path.home() / ".video_cutter_config.json"
DEFAULT_SEGMENT_SECONDS = 59
DEFAULT_PREFIX = "Video"
DEFAULT_VERTICAL = (1080, 1920)
DEFAULT_HORIZONTAL = (1920, 1080)


@dataclass
class RenderPlan:
    orientation: str
    target_size: Tuple[int, int]
    output_dir: Path


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save_config(config: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(config, indent=2), encoding="utf-8")


def sanitize_title(title: str) -> str:
    safe = re.sub(r"[\\/:*?\"<>|]", "_", title)
    safe = safe.replace("\0", "")
    return safe.strip() or DEFAULT_PREFIX


def resolve_output_dir(output_dir: Optional[str]) -> Path:
    config = load_config()
    if output_dir:
        path = Path(output_dir).expanduser().resolve()
        config["last_output_dir"] = str(path)
        save_config(config)
        return path
    last = config.get("last_output_dir")
    if last:
        return Path(last)
    return Path.cwd() / "output"


def run_ffprobe(input_path: Path) -> Tuple[int, int]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "json",
        str(input_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe fallo: {result.stderr.strip()}")
    payload = json.loads(result.stdout)
    streams = payload.get("streams", [])
    if not streams:
        raise RuntimeError("No se encontró stream de video.")
    width = int(streams[0]["width"])
    height = int(streams[0]["height"])
    return width, height


def build_base_filter(
    input_size: Tuple[int, int],
    target_size: Tuple[int, int],
    blur_background: bool,
) -> Tuple[str, str]:
    src_w, src_h = input_size
    target_w, target_h = target_size
    if (src_w, src_h) == (target_w, target_h):
        return "[0:v]", "[base]"

    if not blur_background:
        return (
            f"[0:v]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
            f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2",
            "[base]",
        )

    filter_chain = (
        f"[0:v]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
        f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2[fg];"
        f"[0:v]scale={target_w}:{target_h},"
        f"boxblur=20:1[bg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
    )
    return filter_chain, "[base]"


def build_overlay_filters(
    base_label: str,
    logo_path: Optional[Path],
    logo_size: Optional[Tuple[int, int]],
    logo_opacity: float,
    logo_position: Tuple[int, int],
    overlay_avi: Optional[Path],
) -> Tuple[str, str, int]:
    filter_parts: List[str] = []
    current_label = base_label
    input_index = 1

    if logo_path:
        logo_scale = ""
        if logo_size:
            logo_scale = f",scale={logo_size[0]}:{logo_size[1]}"
        filter_parts.append(
            f"[{input_index}:v]format=rgba{logo_scale},"
            f"colorchannelmixer=aa={logo_opacity}[logo]"
        )
        filter_parts.append(
            f"{current_label}[logo]overlay={logo_position[0]}:{logo_position[1]}[vlogo]"
        )
        current_label = "[vlogo]"
        input_index += 1

    if overlay_avi:
        filter_parts.append(
            f"[{input_index}:v]format=rgba[ovi]"
        )
        filter_parts.append(
            f"{current_label}[ovi]overlay=0:0[vovr]"
        )
        current_label = "[vovr]"
        input_index += 1

    return ";".join(filter_parts), current_label, input_index


def build_ffmpeg_command(
    input_path: Path,
    output_dir: Path,
    output_prefix: str,
    output_ext: str,
    segment_seconds: int,
    encoder: str,
    target_size: Tuple[int, int],
    blur_background: bool,
    logo_path: Optional[Path],
    logo_size: Optional[Tuple[int, int]],
    logo_opacity: float,
    logo_position: Tuple[int, int],
    overlay_avi: Optional[Path],
    input_size: Tuple[int, int],
) -> List[str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_pattern = output_dir / f"{output_prefix}_%03d.{output_ext}"

    base_filter, base_output = build_base_filter(input_size, target_size, blur_background)
    overlay_filters, final_label, next_index = build_overlay_filters(
        base_output,
        logo_path,
        logo_size,
        logo_opacity,
        logo_position,
        overlay_avi,
    )

    filter_complex = base_filter
    if overlay_filters:
        filter_complex = f"{filter_complex};{overlay_filters}"
    filter_complex = f"{filter_complex}{final_label}"

    cmd = ["ffmpeg", "-y", "-i", str(input_path)]
    if logo_path:
        cmd += ["-i", str(logo_path)]
    if overlay_avi:
        cmd += ["-i", str(overlay_avi)]

    cmd += ["-filter_complex", filter_complex]

    if encoder == "nvenc":
        cmd += ["-c:v", "h264_nvenc", "-preset", "p7", "-cq", "19"]
    elif encoder == "cpu":
        cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "18"]
    else:
        cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "18"]

    cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd += [
        "-f",
        "segment",
        "-segment_time",
        str(segment_seconds),
        "-reset_timestamps",
        "1",
        str(output_pattern),
    ]

    return cmd


def run_command(cmd: List[str]) -> None:
    print("Ejecutando:", " ".join(cmd))
    result = subprocess.run(cmd)
    if result.returncode != 0:
        raise RuntimeError("ffmpeg falló.")


def parse_logo_size(value: Optional[str]) -> Optional[Tuple[int, int]]:
    if not value:
        return None
    parts = value.lower().split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("Usa el formato ANCHOxALTO para el logo.")
    return int(parts[0]), int(parts[1])


def parse_position(value: str) -> Tuple[int, int]:
    parts = value.split(",")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("Usa el formato X,Y para la posición.")
    return int(parts[0]), int(parts[1])


def build_plans(
    orientation: str,
    target_width: Optional[int],
    target_height: Optional[int],
    output_dir: Path,
) -> List[RenderPlan]:
    plans: List[RenderPlan] = []
    if orientation in {"vertical", "both"}:
        size = (target_width or DEFAULT_VERTICAL[0], target_height or DEFAULT_VERTICAL[1])
        plans.append(RenderPlan("vertical", size, output_dir / "vertical"))
    if orientation in {"horizontal", "both"}:
        size = (target_width or DEFAULT_HORIZONTAL[0], target_height or DEFAULT_HORIZONTAL[1])
        plans.append(RenderPlan("horizontal", size, output_dir / "horizontal"))
    return plans


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Corta videos sin perder calidad con overlays y opciones de formato.")
    parser.add_argument("input", help="Ruta del video de entrada (cualquier formato).")
    parser.add_argument("--segment-seconds", type=int, default=DEFAULT_SEGMENT_SECONDS)
    parser.add_argument("--output-dir", help="Carpeta de salida (se recuerda).")
    parser.add_argument("--prefix", default=DEFAULT_PREFIX)
    parser.add_argument("--output-ext", default="mp4")
    parser.add_argument(
        "--orientation",
        choices=["vertical", "horizontal", "both"],
        default="both",
        help="Salida vertical, horizontal o ambas.",
    )
    parser.add_argument("--target-width", type=int)
    parser.add_argument("--target-height", type=int)
    parser.add_argument("--blur-background", action="store_true")
    parser.add_argument("--logo", help="Logo PNG para superponer.")
    parser.add_argument("--logo-size", help="ANCHOxALTO para el logo.")
    parser.add_argument("--logo-opacity", type=float, default=1.0)
    parser.add_argument("--logo-position", default="20,20")
    parser.add_argument("--overlay-avi", help="Overlay AVI con alpha.")
    parser.add_argument("--encoder", choices=["nvenc", "cpu"], default="cpu")
    parser.add_argument("--title", help="Título base (acepta caracteres especiales).")
    parser.add_argument("--auto-correct-title", action="store_true", default=True)

    args = parser.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise SystemExit("El archivo de entrada no existe.")

    output_dir = resolve_output_dir(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.title:
        prefix = args.title
        if args.auto_correct_title:
            prefix = sanitize_title(prefix)
    else:
        prefix = sanitize_title(args.prefix)

    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg no está instalado.")
    if shutil.which("ffprobe") is None:
        raise SystemExit("ffprobe no está instalado.")

    input_size = run_ffprobe(input_path)
    logo_size = parse_logo_size(args.logo_size)
    logo_position = parse_position(args.logo_position)

    logo_path = Path(args.logo).expanduser().resolve() if args.logo else None
    if logo_path and not logo_path.exists():
        raise SystemExit("El logo PNG no existe.")

    overlay_path = Path(args.overlay_avi).expanduser().resolve() if args.overlay_avi else None
    if overlay_path and not overlay_path.exists():
        raise SystemExit("El overlay AVI no existe.")

    plans = build_plans(args.orientation, args.target_width, args.target_height, output_dir)
    if not plans:
        raise SystemExit("No hay planes de exportación.")

    for plan in plans:
        cmd = build_ffmpeg_command(
            input_path=input_path,
            output_dir=plan.output_dir,
            output_prefix=prefix,
            output_ext=args.output_ext,
            segment_seconds=args.segment_seconds,
            encoder=args.encoder,
            target_size=plan.target_size,
            blur_background=args.blur_background,
            logo_path=logo_path,
            logo_size=logo_size,
            logo_opacity=args.logo_opacity,
            logo_position=logo_position,
            overlay_avi=overlay_path,
            input_size=input_size,
        )
        run_command(cmd)


if __name__ == "__main__":
    main()
