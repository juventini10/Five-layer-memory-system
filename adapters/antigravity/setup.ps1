# ============================================================
# setup.ps1 — Antigravity 端部署 (Windows PowerShell 5.1 / 7 · 7 步幂等安装)
# 前提：已装布洛陀五层记忆系统（记忆共享中心已就位）+ 已安装 Antigravity
# 用法：powershell -ExecutionPolicy Bypass -File setup.ps1 -MemoryCenter "D:\记忆共享中心"
#       演练（零写入）：powershell -ExecutionPolicy Bypass -File setup.ps1 -DryRun
#       沙盒测试：$env:DOENGLINGZ_CONFIG_DIR="$env:TEMP\agy_cfg"; powershell -File setup.ps1 -MemoryCenter "$env:TEMP\agy_mc"
# 注意：本文件保持单 UTF-8 BOM（PowerShell 5.1 中文兼容）
# ============================================================
param(
  [string]$MemoryCenter = "",
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$AD_DIR  = Split-Path -Parent $MyInvocation.MyCommand.Path
$PKG_DIR = Split-Path -Parent (Split-Path -Parent $AD_DIR)
$AGY_HOME = if ($env:DOENGLINGZ_CONFIG_DIR) { $env:DOENGLINGZ_CONFIG_DIR } elseif ($env:ANTIGRAVITY_CONFIG_DIR) { $env:ANTIGRAVITY_CONFIG_DIR } elseif ($env:ANTIGRAVITY_HOME) { $env:ANTIGRAVITY_HOME } else { Join-Path $HOME ".gemini" }
$AGY_CFG  = Join-Path $AGY_HOME "config"
$script:FAIL = 0

function Write-Step([string]$msg) { Write-Host $msg -ForegroundColor Cyan }
function Write-Ok([string]$msg)   { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Write-Keep([string]$msg) { Write-Host "  [keep] $msg" -ForegroundColor Yellow }
function Write-Err([string]$msg)  { Write-Host "  [X] $msg" -ForegroundColor Red }

# 解析真实 Python 绝对路径：Windows 严禁 Get-Command（真机返畸形前缀且受 Store 别名劫持），只走 where.exe + 跳过 WindowsApps；非 Windows 沙箱保留 Get-Command。
function Find-Python {
  $candidates = New-Object System.Collections.Generic.List[string]
  if ($env:PYTHON) { $candidates.Add($env:PYTHON) }
  foreach ($cand in @("python", "python3", "py")) {
    if ($env:OS -eq "Windows_NT") {
      try {
        foreach ($ln in @(& where.exe $cand 2>$null)) {
          foreach ($m in [regex]::Matches($ln, '[A-Za-z]:\\.*?python\.exe')) {
            $p = $m.Value
            if ($p -match 'WindowsApps\\python') { continue }
            $candidates.Add($p)
          }
        }
      } catch {}
    } else {
      try {
        foreach ($cmd in @(Get-Command $cand -CommandType Application -All -ErrorAction SilentlyContinue)) {
          if ($cmd.Source) { $candidates.Add($cmd.Source) }
        }
      } catch {}
    }
  }
  foreach ($p in @($candidates | Select-Object -Unique)) {
    if ($env:OS -eq "Windows_NT") {
      if ($p -notmatch '(?i)python(?:3)?\.exe$' -or $p -match 'WindowsApps\\python') { continue }
    }
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { continue }
    try {
      $null = & $p --version 2>$null
      if ($LASTEXITCODE -eq 0) { return $p }
    } catch {}
  }
  return $null
}

function Convert-ToForwardPath([string]$p) {
  if ($p -match '^([A-Za-z]):\\(.*)$') {
    $drive = $Matches[1].ToUpper()
    $rest = $Matches[2] -replace '\\', '/'
    return "${drive}:/$rest"
  }
  return ($p -replace '\\', '/')
}

function Test-NonEmptyFile([string]$path) {
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return $false }
  return ((Get-Item -LiteralPath $path).Length -gt 0)
}

function Move-AtomicFile([string]$tmp, [string]$dst) {
  if (Test-Path -LiteralPath $dst) {
    $backup = "$tmp.bak"
    [System.IO.File]::Replace($tmp, $dst, $backup)
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force }
  } else {
    [System.IO.File]::Move($tmp, $dst)
  }
}

function Write-AtomicText([string]$dst, [string]$text) {
  $parent = Split-Path -Parent $dst
  $leaf = Split-Path -Leaf $dst
  $tmp = Join-Path $parent (".$leaf.$PID.$([guid]::NewGuid().ToString('N')).tmp")
  $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
  try {
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    [System.IO.File]::WriteAllText($tmp, $text, $utf8NoBom)
    if ([System.IO.File]::ReadAllText($tmp, $utf8NoBom) -cne $text) { throw "临时文件读回不一致" }
    Move-AtomicFile $tmp $dst
    if ([System.IO.File]::ReadAllText($dst, $utf8NoBom) -cne $text) { throw "目标文件读回不一致" }
    return $true
  } catch {
    Write-Err "$leaf 原子写/读回失败: $($_.Exception.Message)"
    return $false
  } finally {
    foreach ($left in @($tmp, "$tmp.bak")) {
      if (Test-Path -LiteralPath $left) { Remove-Item -LiteralPath $left -Force -ErrorAction SilentlyContinue }
    }
  }
}


function Get-Sha256Hex([string]$p) {
  # 2026-12-12 根修（18 报告）：内置哈希 cmdlet 依赖 PSModulePath 模块解析——pwsh7→python→powershell5.1
  # 委派链继承 pwsh 的 PSModulePath（不含 System32\WindowsPowerShell\v1.0\Modules）⇒ 内置 cmdlet 不识别。
  # 改纯 .NET SHA256：零模块解析依赖，任意宿主/环境下原子复制读回可靠。
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try {
    $fs = [System.IO.File]::OpenRead($p)
    try { return ([System.BitConverter]::ToString($sha.ComputeHash($fs)) -replace '-', '').ToLowerInvariant() }
    finally { $fs.Dispose() }
  } finally { $sha.Dispose() }
}

function Copy-AtomicFile([string]$src, [string]$dst) {
  $parent = Split-Path -Parent $dst
  $leaf = Split-Path -Leaf $dst
  $tmp = Join-Path $parent (".$leaf.$PID.$([guid]::NewGuid().ToString('N')).tmp")
  try {
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    $srcHash = Get-Sha256Hex $src
    Copy-Item -LiteralPath $src -Destination $tmp -Force
    if ((Get-Sha256Hex $tmp) -cne $srcHash) { throw "临时副本读回不一致" }
    Move-AtomicFile $tmp $dst
    if ((Get-Sha256Hex $dst) -cne $srcHash) { throw "目标副本读回不一致" }
    return $true
  } catch {
    Write-Err "$leaf 原子复制/读回失败: $($_.Exception.Message)"
    return $false
  } finally {
    foreach ($left in @($tmp, "$tmp.bak")) {
      if (Test-Path -LiteralPath $left) { Remove-Item -LiteralPath $left -Force -ErrorAction SilentlyContinue }
    }
  }
}

function Test-RuleFiles([string]$rulesDir, [string[]]$requiredFiles) {
  $errors = New-Object System.Collections.Generic.List[string]
  foreach ($rf in $requiredFiles) {
    if (-not (Test-NonEmptyFile (Join-Path $rulesDir $rf))) { $errors.Add("$rf(缺失或空文件)") }
  }
  $files = @(Get-ChildItem -LiteralPath $rulesDir -Filter "*.md" -File -ErrorAction SilentlyContinue | Sort-Object Name)
  if ($files.Count -eq 0) { $errors.Add("rules/*.md 读回为 0 件") }
  $total = [int64]0
  foreach ($f in $files) {
    $total += $f.Length
    if ($f.Length -ge 24000) { $errors.Add("$($f.Name)(单件 $($f.Length)B ≥ 24000B)") }
    try {
      $txt = [System.IO.File]::ReadAllText($f.FullName, (New-Object System.Text.UTF8Encoding($false)))
      $lines = @($txt -split "\r?\n")
      $fm = New-Object System.Collections.Generic.List[string]
      $closed = $false
      if ($lines.Count -gt 0 -and $lines[0].Trim() -eq "---") {
        for ($i = 1; $i -lt $lines.Count; $i++) {
          if ($lines[$i].Trim() -eq "---") { $closed = $true; break }
          $fm.Add($lines[$i])
        }
      }
      if (-not $closed -or $fm.Count -eq 0) {
        $errors.Add("$($f.Name)(frontmatter 缺失或未闭合)")
        continue
      }
      if (@($fm | Where-Object { $_ -match '^\s*alwaysApply\s*:' }).Count -gt 0) {
        $errors.Add("$($f.Name)(非法 alwaysApply)")
      }
      if (@($fm | Where-Object { $_ -match '^\s*trigger\s*:\s*(always_on|model_decision|glob|manual)\b' }).Count -eq 0) {
        $errors.Add("$($f.Name)(缺少合法 trigger)")
      }
    } catch {
      $errors.Add("$($f.Name)(读回失败: $($_.Exception.Message))")
    }
  }
  Write-Host "  [OK] rules/*.md 读回 $($files.Count) 件 · 总计 $total B · 单件上限 <24000B"
  foreach ($e in $errors) { Write-Err $e }
  return ($errors.Count -eq 0)
}

function Get-MemoryCenter {
  if ($MemoryCenter) { return $MemoryCenter }
  if ($env:BULUOTUO_MEMORY_CENTER) { return $env:BULUOTUO_MEMORY_CENTER }
  foreach ($d in @((Join-Path $HOME ".gemini\doenglingz"), (Join-Path $HOME ".workbuddy\doenglingz"))) {
    $j = Join-Path $d "runtime_paths.json"
    if (Test-Path $j) {
      try {
        $ar = (Get-Content $j -Raw -Encoding UTF8 | ConvertFrom-Json).archive_root
        if ($ar) { return $ar }
      } catch {}
    }
  }
  foreach ($d in (Get-ChildItem -Directory $HOME -ErrorAction SilentlyContinue)) {
    if ((Test-Path (Join-Path $d.FullName "脚本中心")) -or (Test-Path (Join-Path $d.FullName "记忆规则"))) {
      return $d.FullName
    }
  }
  return ""
}

function Render-IfAbsent([string]$src, [string]$dst, [string]$mcNorm) {
  $nm = Split-Path -Leaf $dst
  if (Test-Path $dst) {
    Write-Keep "$nm 已存在，未覆盖（本机真身优先）"
    return
  }
  if ($DryRun) {
    Write-Host "  [dry] 模板渲染 $nm -> $dst"
    return
  }
  $txt = Get-Content $src -Raw -Encoding UTF8
  $txt = $txt.Replace("[记忆共享中心]", $mcNorm).Replace("{记忆共享中心}", $mcNorm)
  if (Write-AtomicText $dst $txt) {
    Write-Ok "$nm 渲染落位"
  } else {
    $script:FAIL++
  }
}

Write-Step "=== Antigravity 端部署（Windows PowerShell · 7 步幂等）==="
Write-Host "    配置根: $AGY_HOME"

$PY_EXE = Find-Python
if (-not $PY_EXE) {
  Write-Err "未检测到可用的真实 python.exe（已跳过 WindowsApps Store 别名）。请先安装 Python 3 并加入 PATH。"
  exit 1
}
Write-Ok "Python 路径: $PY_EXE"

# ── [1/7] 记忆中心指纹三态（非布洛陀=拒 / BLT_INSTALL_CHAIN 空或未创建=放行 / 装完仍缺=红）──
$MC = Get-MemoryCenter
$MC_NORM = Convert-ToForwardPath ($MC.TrimEnd('\', '/'))
$mcExists = $false
$mcEmpty = $true
if ($MC) {
  $mcExists = Test-Path -LiteralPath $MC -PathType Container
  if ($mcExists) { $mcEmpty = (@(Get-ChildItem -LiteralPath $MC -Force).Count -eq 0) }
}
$midL1 = $false
if ($env:BLT_INSTALL_CHAIN -eq "1" -and (-not $mcExists -or $mcEmpty)) {
  $midL1 = $true
  Write-Keep "[1/7] 记忆中心尚未成型: $MC（装机链内·稍后创建）"
} elseif (-not $mcExists -or (-not (Test-Path -LiteralPath (Join-Path $MC ".install") -PathType Container) -and -not (Test-Path -LiteralPath (Join-Path $MC "核心层\CORE.md") -PathType Leaf))) {
  Write-Err "记忆中心不存在或非布洛陀指纹（无 .install 或 核心层/CORE.md）: $MC"
  exit 1
}
$coreFile = Join-Path $MC "核心层\CORE.md"
$step5File = Join-Path $MC ".install\step5-done.md"
if (-not (Test-NonEmptyFile $coreFile) -and -not (Test-NonEmptyFile $step5File)) { $midL1 = $true }
$fpFail = 0
$fpChecks = @(
  @{ Rel = "核心层\CORE.md"; Label = "L1核心层"; Keyword = "" },
  @{ Rel = "记忆规则\用户基本规则-铁律版.md"; Label = "行为规则"; Keyword = "铁律" }
)
foreach ($fp in $fpChecks) {
  if ($midL1) { Write-Keep "  $($fp.Label): $($fp.Rel)（装机中途态）"; continue }
  $f = Join-Path $MC $fp.Rel
  if (-not (Test-NonEmptyFile $f)) { Write-Err "  [缺] $($fp.Label): $($fp.Rel)"; $fpFail++; continue }
  if ($fp.Keyword -and -not ([System.IO.File]::ReadAllText($f).Contains($fp.Keyword))) {
    Write-Err "  [疑] $($fp.Label): $($fp.Rel)（无 $($fp.Keyword)）"; $fpFail++; continue
  }
  Write-Ok "  $($fp.Label)"
}
if ($fpFail -gt 0) {
  Write-Err "[1/7] $MC 不是完整的布洛陀五层记忆系统（$fpFail 项指纹缺失）"
  exit 1
}
Write-Ok "[1/7] 记忆中心指纹通过: $MC"

# ── [2/7] GEMINI.md 落位 ──
Write-Step "[2/7] GEMINI.md 落位..."
$gemTpl = Join-Path $AD_DIR "templates\GEMINI.md"
if (-not (Test-Path $gemTpl)) { Write-Err "包内模板缺失: templates\GEMINI.md"; exit 2 }
Render-IfAbsent $gemTpl (Join-Path $AGY_HOME "GEMINI.md") $MC_NORM

# ── [3/7] config/rules/ 六件套落位 ──
Write-Step "[3/7] config\rules\ 六件套落位..."
$rulesDir = Join-Path $AGY_CFG "rules"
if (-not $DryRun -and -not (Test-Path $rulesDir)) { New-Item -ItemType Directory -Path $rulesDir -Force | Out-Null }
$ruleFiles = @("core-identity.md", "core-soul.md", "core-user.md", "core-memory.md", "cross-end-guard.md", "context-snapshot.md")
$rFail = 0
foreach ($rf in $ruleFiles) {
  $rSrc = Join-Path (Join-Path $AD_DIR "rules") $rf
  if (-not (Test-Path $rSrc)) { Write-Err "包内规则承载件缺失: $rf"; $rFail++; continue }
  Render-IfAbsent $rSrc (Join-Path $rulesDir $rf) $MC_NORM
}
if ($rFail -gt 0) { Write-Err "[3/7] rules 承载件缺 $rFail 件 — 拒绝装残"; exit 2 }

# ── [4/7] K2 恒驻核组装 ──
Write-Step "[4/7] 数字分身 K2 恒驻核组装..."
$dtCore = Join-Path $rulesDir "doenglingz-core.md"
$slices = Join-Path $MC "数字分身\K2切片蒸馏\slices"
$sCore  = Join-Path $slices "core_slice.md"
$sL6    = Join-Path $slices "L6_反向约束.md"
$hdrTpl = Join-Path $AD_DIR "templates\doenglingz-core-header.md"
if (Test-Path $dtCore) {
  Write-Keep "doenglingz-core.md 已存在（本机真身优先）"
} elseif ((Test-Path $sCore) -and (Test-Path $sL6)) {
  if ($DryRun) {
    Write-Host "  [dry] 组装 doenglingz-core.md"
  } elseif (-not (Test-Path $hdrTpl)) {
    Write-Err "缺恒驻核头模板: $hdrTpl"; $script:FAIL++
  } else {
    $sliceHash = "（见 slices/manifest.json）"
    $mPath = Join-Path $slices "manifest.json"
    if (Test-Path $mPath) {
      try {
        $sh = (Get-Content $mPath -Raw -Encoding UTF8 | ConvertFrom-Json).src_hash
        if ($sh) { $sliceHash = $sh }
      } catch {}
    }
    $body = (Get-Content $hdrTpl -Raw -Encoding UTF8) + (Get-Content $sCore -Raw -Encoding UTF8) + "`n`n" + (Get-Content $sL6 -Raw -Encoding UTF8) + "`n"
    $body = $body.Replace("__SLICE_HASH__", $sliceHash).Replace("[记忆共享中心]", $MC_NORM).Replace("{记忆共享中心}", $MC_NORM)
    if (Write-AtomicText $dtCore $body) {
      Write-Ok "K2 恒驻核组装落盘（hash=$sliceHash）"
    } else {
      $script:FAIL++
    }
  }
} else {
  Write-Keep "K2 切片尚未生成——不落空壳，切片就位后重跑本脚本即可幂等组装。"
}

# ── [5/7] 统一适配器部署 ──
Write-Step "[5/7] 部署 Antigravity 统一适配器..."
$hooksDst   = Join-Path $AGY_CFG "hooks"
$adapterDst = Join-Path $hooksDst "antigravity_hook_adapter.py"
if ($DryRun) {
  Write-Host "  [dry] 复制 antigravity_hook_adapter.py / antigravity_title_namer.py -> $hooksDst"
} else {
  if (-not (Test-Path $hooksDst)) { New-Item -ItemType Directory -Path $hooksDst -Force | Out-Null }
  foreach ($fn in @("antigravity_hook_adapter.py", "antigravity_title_namer.py")) {
    $fSrc = Join-Path (Join-Path $AD_DIR "hooks") $fn
    if (-not (Test-Path $fSrc)) { Write-Err "包内适配器缺失: $fn"; $script:FAIL++; continue }
    $fDst = Join-Path $hooksDst $fn
    if (Copy-AtomicFile $fSrc $fDst) { Write-Ok "$fn -> $hooksDst" } else { $script:FAIL++ }
  }
  foreach ($extra in @("crossend_guard.py", "session_title_utils.py")) {
    $eSrc = Join-Path (Join-Path $PKG_DIR "references\hooks") $extra
    $eDst = Join-Path $hooksDst $extra
    if (Test-Path $eSrc) {
      if (Copy-AtomicFile $eSrc $eDst) { Write-Ok "$extra -> $hooksDst" } else { $script:FAIL++ }
    }
  }
  $scDir = Join-Path $MC "脚本中心"
  if (Test-Path $scDir) {
    $scAd = Join-Path $scDir "adapters"
    if (-not (Test-Path $scAd)) { New-Item -ItemType Directory -Path $scAd -Force | Out-Null }
    $scOk = $true
    foreach ($fn in @("antigravity_hook_adapter.py", "antigravity_title_namer.py")) {
      if (-not (Copy-AtomicFile (Join-Path $AD_DIR "hooks\$fn") (Join-Path $scAd $fn))) { $scOk = $false }
    }
    if ($scOk) { Write-Ok "同步适配器副本 -> $scAd" } else { $script:FAIL++ }
  }
}

# ── [6/7] 注册 hooks.json 与 skills.json ──
Write-Step "[6/7] 注册 hooks.json 与 skills.json..."
$regPy = Join-Path $AD_DIR "hooks\register_antigravity.py"
$regMode = if ($DryRun) { "plan" } else { "apply" }
& $PY_EXE $regPy $AGY_HOME $MC $adapterDst $regMode $PY_EXE
if ($LASTEXITCODE -ne 0) { $script:FAIL++ }

# ── [7/7] 读回自验证 ──
Write-Step "[7/7] 读回自验证..."
if ($DryRun) {
  Write-Host "  [dry] 跳过落盘读回（演练模式零写入）"
  exit 0
}
if (-not (Test-NonEmptyFile (Join-Path $AGY_HOME "GEMINI.md"))) { Write-Err "GEMINI.md 缺失或为空"; $script:FAIL++ }
if (-not (Test-RuleFiles $rulesDir $ruleFiles)) { $script:FAIL++ }
& $PY_EXE $regPy $AGY_HOME $MC $adapterDst "check" $PY_EXE
if ($LASTEXITCODE -ne 0) { $script:FAIL++ }

if ($script:FAIL -gt 0) {
  Write-Err "=== Antigravity 部署未通过（$($script:FAIL) 项失败）==="
  exit 1
}
Write-Host "=== Antigravity 端部署全部通过（幂等可重跑）===" -ForegroundColor Green
exit 0
