#!/usr/bin/env bash
# Owner's PC (Git Bash) <-> Google Drive. Images never go to GitHub.
#   bash local/drive.sh send <slug> <image>     # AI image for a story -> Drive inputs/<slug>/01.<ext>
#   bash local/drive.sh send-dir <slug> <dir> # picked photos (bNN.jpg) -> Drive inputs/<slug>/
#   bash local/drive.sh fetch <slug>          # Drive outputs/<slug>/ -> stories/<slug>/out/drive/
#   bash local/drive.sh ls [inputs|outputs]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
source "$HERE/rclone-path.sh"
R="gdrive:${JP_DRIVE_ROOT:-jp-studio}/short-sport-3"
case "${1:-}" in
  send)  img="$3"; ext="${img##*.}"; ext="${ext,,}"
         rclone copyto "$img" "$R/inputs/$2/01.$ext" && echo "DA LEN DRIVE $R/inputs/$2/01.$ext" ;;
  send-dir) rclone copy "$3" "$R/inputs/$2" && echo "DA LEN DRIVE $R/inputs/$2/ ($(ls "$3" | wc -l) files)" ;;
  fetch) mkdir -p "$ROOT/stories/$2/out/drive"; rclone copy "$R/outputs/$2" "$ROOT/stories/$2/out/drive" && ls "$ROOT/stories/$2/out/drive" ;;
  ls)    rclone lsf -R "$R/${2:-}" ;;
  *)     sed -n '2,6p' "$0"; exit 1 ;;
esac
