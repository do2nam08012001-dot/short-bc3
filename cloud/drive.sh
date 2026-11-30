#!/usr/bin/env bash
# Cloud side of the Drive hand-off (env jp-video provides RCLONE_CONFIG_GDRIVE_TYPE/_SCOPE/_TOKEN).
#   bash cloud/drive.sh pending           # slugs that have an AI image on Drive and no stories/<slug>/published.json
#   bash cloud/drive.sh pull <slug>       # Drive inputs/<slug>/* -> stories/<slug>/ai/
#   bash cloud/drive.sh push <slug>       # short.mp4, thumbnail.jpg, preview.jpg -> Drive outputs/<slug>/
#   bash cloud/drive.sh push-file <file> <dest-subpath>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
R="gdrive:${JP_DRIVE_ROOT:-jp-studio}/short-sport-3"
case "${1:-}" in
  pending) for s in $(rclone lsf --dirs-only "$R/inputs/" 2>/dev/null | tr -d '/'); do
             [ -f "$ROOT/stories/$s/published.json" ] || echo "$s"; done ;;
  pull)    mkdir -p "$ROOT/stories/$2/ai"; rclone copy "$R/inputs/$2" "$ROOT/stories/$2/ai" && ls "$ROOT/stories/$2/ai" ;;
  push)    for f in short.mp4 thumbnail.jpg preview.jpg; do
             [ -f "$ROOT/stories/$2/out/$f" ] && rclone copyto "$ROOT/stories/$2/out/$f" "$R/outputs/$2/$f"; done; echo "pushed $2" ;;
  push-file) rclone copyto "$2" "$R/$3" && echo "pushed $3" ;;
  doctor)  rclone lsd gdrive: >/dev/null && echo "DRIVE OK $R" ;;
  *)       sed -n '2,6p' "$0"; exit 1 ;;
esac
