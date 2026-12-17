$ErrorActionPreference = "Stop"
$mc = $env:BULUOTUO_MEMORY_CENTER
if (-not $mc) { $mc = $env:MEMORY_CENTER }
if (-not $mc -and $env:BULUOTUO_RUNTIME_PATHS -and (Test-Path -LiteralPath $env:BULUOTUO_RUNTIME_PATHS)) {
    try {
        $mc = (Get-Content -LiteralPath $env:BULUOTUO_RUNTIME_PATHS -Raw | ConvertFrom-Json).archive_root
    } catch {
        $mc = $null
    }
}
if (-not $mc) {
    Write-Output "spec_gate_stophook: memory center unresolved (set BULUOTUO_MEMORY_CENTER or BULUOTUO_RUNTIME_PATHS)"
    exit 0
}
$spec = Join-Path $mc "记忆蓝图\03_开发规范\Skill架构规范"
$gate = Join-Path $mc "脚本中心\守卫\spec_gate.py"
$stamp = Join-Path $HOME ".cache\spec_gate\last_ok"
# ── 目标存在性守卫（2026-12-17·2.2.39 Loop K6 根治·与 .sh 同源对等）───────
#   装机态默认不存在 03_开发规范/Skill架构规范（安装器只投 04_系统文件设计 两件）：
#   无待闸之物 ⇒ 静默放行，⛔把作者侧规范目录契约判给用户会造成每次 Stop 恒红。
if (-not (Test-Path -LiteralPath $spec) -or -not (Test-Path -LiteralPath $gate)) { exit 0 }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $stamp) | Out-Null
$run = $false
if (-not (Test-Path -LiteralPath $stamp)) {
    $run = $true
} elseif (Test-Path -LiteralPath $spec) {
    $stampTime = (Get-Item -LiteralPath $stamp).LastWriteTime
    $newer = Get-ChildItem -LiteralPath $spec -Recurse -File -Include *.md, *.json |
        Where-Object { $_.LastWriteTime -gt $stampTime } |
        Select-Object -First 1
    if ($newer) { $run = $true }
}
if (-not $run) { exit 0 }
$py = if ($env:PYTHON) { $env:PYTHON } else { "python" }
# ── 页表指纹装机态自愈（2026-12-17·K6 同批·与 .sh 同源对等）──────────────
#   pages/manifest.json 存页体 sha256＝装机态派生件，跨机投影必漂（脱敏改页字节 ⇒
#   作者侧指纹在用户机恒红）⇒ 包面不随包该件；缺失时本机重算一次，在位则不重算。
$mfg = Join-Path $spec "pages\manifest.json"
if (-not (Test-Path -LiteralPath $mfg)) {
    try { & $py $gate --root $spec --write-manifest 2>&1 | Out-Null } catch { }
}
& $py $gate --root $spec --check 2>&1 | Out-String | Write-Output
if ($LASTEXITCODE -eq 0) {
    New-Item -ItemType File -Force -Path $stamp | Out-Null
    $lines = (Get-Content -LiteralPath (Join-Path $spec "Skill架构规范.md") | Measure-Object -Line).Lines
    $pages = @(Get-ChildItem -LiteralPath (Join-Path $spec "pages") -Filter *.md -File).Count
    Write-Output "spec_gate: $lines lines / $pages pages"
} else {
    Write-Output "spec_gate FAILED: run spec_gate.py --write-manifest after fixing the spec"
}
exit 0
