# One command per build step for a whole day (fewer agent tool calls = faster, fewer tokens).
#   powershell -File pipeline/day.ps1 fetch  2026-11-26   # photo candidates for every story, in parallel
#   (agent: read out/sheet*.jpg once, then: python pipeline/make_short.py pick stories/<slug> "1=0 2=3 ...")
#   powershell -File pipeline/day.ps1 render 2026-11-26   # render all + one stacked frame strip to check
#   python pipeline/yt_api.py upload-day 2026-11-26       # upload every story at its plan.slot
param([Parameter(Mandatory)][ValidateSet("fetch", "render")]$cmd, [Parameter(Mandatory)]$day)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent; Set-Location $root
$env:PYTHONIOENCODING = "utf-8"
$stories = @(Get-ChildItem stories -Directory -Filter "$day-*")
if (-not $stories) { throw "no stories/$day-*" }
if ($cmd -eq "fetch") {
  foreach ($s in $stories) { if (-not (Get-ChildItem "$($s.FullName)\ai\01.*" -ErrorAction SilentlyContinue)) { Write-Warning "$($s.Name): ai/01.* missing" } }
  $jobs = foreach ($s in $stories) { Start-Job -ArgumentList $root, $s.Name { param($r, $n) Set-Location $r; $env:PYTHONIOENCODING = "utf-8"; python pipeline/make_short.py fetch "stories/$n" 2>&1 | Select-Object -Last 1 } }
  Wait-Job $jobs -Timeout 1800 | Out-Null
  $jobs | ForEach-Object { "$($_.State): $(Receive-Job $_)" }
  exit
}
$strips = @()
foreach ($s in $stories) {
  "== $($s.Name)"
  python pipeline/make_short.py render "stories/$($s.Name)" 2>&1 | Select-String "voice:|total|done|Error" | ForEach-Object { $_.Line.Substring(0, [Math]::Min(80, $_.Line.Length)) }
  $mp4 = "stories/$($s.Name)/out/short.mp4"
  if (Test-Path $mp4) { ffmpeg -v error -y -i $mp4 -vf "fps=1/5,scale=120:213,tile=16x1" -frames:v 1 "stories/$($s.Name)/out/strip.jpg"; $strips += "-i", "stories/$($s.Name)/out/strip.jpg" }
}
if ($strips.Count -eq 2) { Copy-Item $strips[1] "stories/strips-$day.jpg" }
elseif ($strips) { ffmpeg -v error -y @strips -filter_complex "vstack=inputs=$($strips.Count / 2)" "stories/strips-$day.jpg" }
if ($strips) { "frames -> stories/strips-$day.jpg (git-ignored)" }
