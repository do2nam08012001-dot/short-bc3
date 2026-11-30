#!/usr/bin/env bash
# One-shot setup for the Linux cloud sandbox: ffmpeg, Japanese font, Python deps.
set -e
if ! command -v ffmpeg >/dev/null || ! command -v rclone >/dev/null || ! fc-list 2>/dev/null | grep -qi "Noto Sans CJK"; then
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO="sudo"
  $SUDO apt-get update -qq && $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg fonts-noto-cjk rclone >/dev/null || true
fi
command -v rclone >/dev/null || curl -fsSL https://rclone.org/install.sh | ${SUDO:-} bash >/dev/null
bash cloud/drive.sh doctor   # needs env jp-video (RCLONE_CONFIG_GDRIVE_*)
# the sandbox has several Pythons: install for the one `python` runs (2026-11-20: pip went to 3.13, python was 3.11)
python -m pip install -q -r requirements.txt 2>/dev/null || python -m pip install -q --break-system-packages -r requirements.txt
python -c "import requests, numpy, PIL, cv2, edge_tts" || { echo "python deps missing for $(python --version)"; exit 1; }
if ! command -v ffmpeg >/dev/null; then  # no apt: use a static ffmpeg from pip
  python -m pip install -q imageio-ffmpeg
  mkdir -p "$HOME/.local/bin"; ln -sf "$(python -c 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())')" "$HOME/.local/bin/ffmpeg"
  export PATH="$HOME/.local/bin:$PATH"
fi
if ! ls /usr/share/fonts/*/noto*/NotoSansCJK-Bold.ttc /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc >/dev/null 2>&1; then
  mkdir -p pipeline/fonts  # no apt: fetch Noto Sans JP Bold (OFL) from the official Google Fonts repo
  curl -fsSL -o pipeline/fonts/NotoSansJP-Bold.ttf "https://github.com/google/fonts/raw/main/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf"
fi
ffmpeg -version | head -1
echo "setup ok"
