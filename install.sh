#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

chmod +x "${SCRIPT_DIR}/video_cutter.py"

if [[ "${1:-}" == "--symlink" ]]; then
  TARGET="/usr/local/bin/video_cutter"
  echo "Creando enlace en ${TARGET}"
  sudo ln -sf "${SCRIPT_DIR}/video_cutter.py" "${TARGET}"
  echo "Listo: ejecuta 'video_cutter --help'"
else
  echo "Listo: ejecuta './video_cutter.py --help'"
  echo "Opcional: usa './install.sh --symlink' para crear un comando global."
fi
