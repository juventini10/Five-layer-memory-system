# amber-weekly-popup.ps1 — 琥珀周报弹窗（加强渠道，保底仍是唤醒Skill读盘）
# 真源（2026-11-16 入册 mirror-manifest: amber-weekly-popup-ps1）：本文件由 mirror-sync
#   单向派生到发布包 references/记忆琥珀/scripts/，⛔不再手抄包内件（#C0364 真源唯一）
# 设计：每周日 19:30 由 Task Scheduler 定时触发（amber-install-dualtrack.ps1 注册）
#   出口 = WinForms MessageBox 中央模态框 + 系统提示音（对齐成就系统 Windows 弹窗先例，
#          等价 macOS 版 display dialog：中间弹出+确认按钮）
#   文案规范：大白话——零AI基础、零电脑基础的人也能看懂要做什么
#     禁用词：pin / 滚动区 / 永久区 / major —— 对人只说"临时备份 / 永久收藏"
#     行动指引必须带位置：说了怎么存，就要说存在哪
#   ⚠️ 只提醒不代判：收藏与否永远由人决定
$ErrorActionPreference = 'Continue'

# === 路径配置（2026-11-16 二轮根治·对齐 Mac 版结构自定位）===
# 🔌 G2-2 改判（与 Mac 版 amber_weekly_popup.sh 同判据·同批夹具⑧腿抓出）：
#   原实现 $MC = Join-Path $HomeDir '［记忆共享中心］' —— 中心路径**完全依赖 step6.5b2 的占位符替换**，
#   漏替换 ⇒ 目录不存在 ⇒ 临时备份恒 0、永久收藏恒 0 ⇒ 弹窗照弹＝把假数据送到用户眼前。
#   我第一版补的守卫更糟：`if ($MC.Contains('［记忆共享中心］')) { exit 1 }` 的检测串就是那个字面量，
#   会被同一次 .Replace 一起改成 Contains(真路径) ⇒ 替换成功后恒真 ⇒ **每次必 exit 1**
#   ⇒ Windows 真实用户永远看不到弹窗（守卫自己成了新的最大病根·装机会全量踩）。
#   ⇒ 归位：中心路径靠**结构特征**自定位（须同时具备 记忆琥珀\engine 与 记忆规则 才认定），
#     占位符替换不再是运行前提（step6.5b2 漏跑也能正常工作＝去人工）；
#     假路径过不了结构闸 ⇒ 全落空时 fail-loud exit 2 ⇒ Task Scheduler 历史显红，
#     ⛔不拿假读数弹窗。口径链：环境变量 > 装载位自定位 > 具名候选 > 结构扫描 > exit 2。
$HomeDir = $env:USERPROFILE
if (-not $HomeDir) { $HomeDir = $HOME }
function Test-AmberCenter($p) {
    if (-not $p) { return $false }
    (Test-Path -LiteralPath (Join-Path $p '记忆琥珀/engine')) -and
    (Test-Path -LiteralPath (Join-Path $p '记忆规则'))
}
$MC = $null
$_cands = @($env:AMBER_MC, $env:MEMORY_CENTER)
if ($PSScriptRoot) {                       # engine 装载位（[中心]\记忆琥珀\engine\本文件）上跳两级 = 中心
    $_gp = Split-Path -Parent $PSScriptRoot
    if ($_gp) { $_cands += (Split-Path -Parent $_gp) }
}
foreach ($_n in '记忆共享中心','共享中心','记忆中心','布洛陀记忆中心') { $_cands += (Join-Path $HomeDir $_n) }
foreach ($_c in $_cands) { if (Test-AmberCenter $_c) { $MC = $_c; break } }
if (-not $MC) {                            # 结构兜底：扫 $HomeDir 一层子目录，按结构特征认中心
    $_hit = @(Get-ChildItem -LiteralPath $HomeDir -Directory -ErrorAction SilentlyContinue |
              Where-Object { Test-AmberCenter $_.FullName } | Select-Object -First 1).FullName
    if ($_hit) { $MC = $_hit[0] }
}
if (-not $MC) {
    Write-Error "amber-weekly-popup.ps1：未探测到记忆中心（须同时包含 记忆琥珀/engine 与 记忆规则）——请设 AMBER_MC=<绝对路径> 或 MEMORY_CENTER=<绝对路径> 后重跑；⛔不静默按假路径读数（防弹窗数据错位）"
    exit 2
}
$AmberDir = Join-Path $MC '记忆琥珀'
$PermDir  = Join-Path $AmberDir '永久收藏'
$LogFile  = Join-Path $AmberDir 'engine/logs/weekly-popup.log'
$ErrFile  = Join-Path $AmberDir 'engine/logs/weekly-popup.err'

# 临时备份：本周（7天内）新增数
$bakWeek = @(Get-ChildItem -Path $AmberDir -Filter '*.bak' -File -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -gt (Get-Date).AddDays(-7) }).Count

# 永久收藏：总件数 + 最近一次主动收藏距今天数
$permTotal = @(Get-ChildItem -Path $PermDir -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -notlike '归档清单*' -and $_.Name -ne '.DS_Store' }).Count
$newestPin = Get-ChildItem -Path $PermDir -Filter '*_major_*.bak' -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $newestPin) {
    $permMsg = "「永久收藏」里有 $permTotal 份文件，但你还没主动收藏过新东西。"
} else {
    $ageDays = [int]((Get-Date) - $newestPin.LastWriteTime).TotalDays
    $permMsg = "「永久收藏」里有 $permTotal 份文件，最近一次收藏是 $ageDays 天前。"
}

$body = @"
这一周，我自动帮你临时备份了 $bakWeek 次。
（临时备份只保留 7 天，之后会自动清掉）

$permMsg

如果这周有写完、改好的重要文件，想永远留住——
就对 AI 说：帮我永久保存某某文件。

收藏好的文件都在这里：
$(Split-Path $MC -Leaf) → 记忆琥珀 → 永久收藏
"@
$title = "🟠 每周备份小管家 · $(Get-Date -Format 'MM月dd日')"

# 补偿守卫（错过补弹·静默幂等·与 Mac 版 amber_weekly_popup.sh 同型同判据）：
# 只在「最近一个周日 19:30 已过 且 该周期还没送达」时才弹。台账口径=点击确认才算送达。
$Now = Get-Date
$Target = $Now.Date.AddDays(-[int]$Now.DayOfWeek).AddHours(19).AddMinutes(30)   # 先归到本周日再定 19:30（与 Mac `date -v-{dow}d` 同锚）
if ($Target -gt $Now) { $Target = $Target.AddDays(-7) }
$LastPop = $null
if (Test-Path $LogFile) {
    $Tail = Get-Content -LiteralPath $LogFile -Tail 1 -Encoding UTF8 -ErrorAction SilentlyContinue
    if ($Tail -and $Tail -match '^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]') {
        $LastPop = [DateTime]::ParseExact($Matches[1], 'yyyy-MM-dd HH:mm:ss',
            [System.Globalization.CultureInfo]::InvariantCulture)
    }
}
if ($LastPop -and $LastPop -ge $Target) { exit 0 }

$logDir = Split-Path $LogFile -Parent
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
$Result = 'None'
# ⛔ Add-Type/Show 必须包在 try 里：抛异常（无桌面会话／程序集缺失）时若直接崩，
#   台账与 err 两头都不落＝本周期永缺记录＝下次又补弹，与 Mac 版 120s -1712 同一种病。
try { [System.Media.SystemSounds]::Asterisk.Play() } catch {}
try {
    Add-Type -AssemblyName System.Windows.Forms
    $Result = [System.Windows.Forms.MessageBox]::Show($body, $title,
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Information)
} catch {
    $Result = "Exception:$($_.Exception.GetType().Name)"
}
# 回执化（写数据去 BOM）：点击确认=已送达入台账；未确认只落 err 不记台账，等下次触发补弹
# 未确认的真实场景＝任务在非交互式桌面被跑起来（MessageBox 拿不到对话框）——此时 ⛔不记假送达
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
if ($Result -eq 'OK') {   # 字符串比较（左操作数定型）：不引用类型 ⇒ 类型缺失时仍走 err 分支落痕
    $logLine = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] 周报弹窗已送达（点击确认）：临时备份+$bakWeek / $permMsg`n"
    [System.IO.File]::AppendAllText($LogFile, $logLine, $Utf8NoBom)
} else {
    $errLine = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] 周报弹窗未确认（Result=$Result）——未记送达，等下次触发补弹`n"
    [System.IO.File]::AppendAllText($ErrFile, $errLine, $Utf8NoBom)
}
