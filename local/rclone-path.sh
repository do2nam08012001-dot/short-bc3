# Make rclone reachable in Git Bash even when winget's PATH change has not reached this shell (same as repo-jp-history-video).
if ! command -v rclone >/dev/null 2>&1; then
  for d in "$LOCALAPPDATA"/Microsoft/WinGet/Links "$LOCALAPPDATA"/Microsoft/WinGet/Packages/Rclone.Rclone_*/rclone-*-windows-amd64; do
    if [ -x "$d/rclone.exe" ] || [ -x "$d/rclone" ]; then export PATH="$PATH:$d"; break; fi
  done
fi
command -v rclone >/dev/null 2>&1 || { echo "rclone chua cai: winget install Rclone.Rclone"; exit 1; }
