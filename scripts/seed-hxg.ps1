<#
.SYNOPSIS
    HXG-8 种子数据独立入口（可重复执行，hxg-code 单仓结构）。

.DESCRIPTION
    种子入口说明（与 scripts\start-hxg.ps1 第 7 步等价，start-hxg.ps1 在未指定 -SkipSeed 时调用本脚本）：
      - 默认：只执行卡券种子 `manage.py create_test_coupons`（CouponType.get_or_create），
        可任意次重复执行，不会重复创建（当前模板固定 5 种卡券）。
      - 指定 -ChildId N（N>0，儿童必须已存在）：按幂等保护执行
        `manage.py create_test_data --child-id N --days <Days>`。
        注意：create_test_data 内部对 HabitRecord 使用 objects.create()，直接重复执行会产生重复记录；
        因此本脚本在“该儿童已有习惯或习惯记录”时默认跳过 create_test_data（并打印原因），
        只有显式加 -ForceChildSeed 才会强制追加（非幂等）。
      - 可选命令 create_test_records / backfill_statistics 不在本脚本默认范围（非幂等/耗时），
        如需要请按 apps\backend\README.md 步骤六手动执行。

    本脚本要求 apps\backend\venv 已存在（先跑 scripts\start-hxg.ps1 创建 venv 并安装依赖）；
    只写数据库，不改 .env、不改 .env.example、不写用户/系统环境变量、不安装依赖。

.PARAMETER RepoRoot
    仓库根目录（含 apps\backend\manage.py）。默认取脚本所在目录的上一级（scripts\ 的父目录）。

.PARAMETER VenvDir
    虚拟环境目录。默认 <RepoRoot>\apps\backend\venv。

.PARAMETER ChildId
    已存在的儿童 ID。0（默认）只执行可重复的卡券种子；>0 时按幂等保护执行 create_test_data。

.PARAMETER Days
    传给 create_test_data 的 --days，默认 1。

.PARAMETER ForceChildSeed
    跳过幂等保护，强制执行 create_test_data（会产生重复 habit_records，仅调试用）。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview

.EXAMPLE
    # 先注册家长并创建儿童，再对儿童 ID=1 写入习惯与最近 1 天记录（已有记录时自动跳过）
    powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview -ChildId 1
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = '',
    [string]$VenvDir = '',
    [int]$ChildId = 0,
    [int]$Days = 1,
    [switch]$ForceChildSeed
)

$ErrorActionPreference = 'Continue'
$script:SeedStepNo = 0

function Write-Step([string]$Message) {
    $script:SeedStepNo++
    Write-Host ''
    Write-Host ("[{0}] {1}" -f $script:SeedStepNo, $Message) -ForegroundColor Cyan
}

function Write-Ok([string]$Message) {
    Write-Host ("  [OK]   " + $Message) -ForegroundColor Green
}

function Write-WarnLine([string]$Message) {
    Write-Host ("  [WARN] " + $Message) -ForegroundColor Yellow
}

function Write-Info([string]$Message) {
    Write-Host ("         " + $Message)
}

function Stop-Seed {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [string[]]$Reasons = @(),
        [string[]]$Hints = @()
    )
    Write-Host ''
    Write-Host ("[FAIL] " + $Title) -ForegroundColor Red
    foreach ($r in $Reasons) {
        if (-not [string]::IsNullOrWhiteSpace($r)) { Write-Host ("  原因: " + $r) -ForegroundColor Red }
    }
    if ($Hints.Count -gt 0) {
        Write-Host '  修复建议:'
        foreach ($h in $Hints) {
            if (-not [string]::IsNullOrWhiteSpace($h)) { Write-Host ("    - " + $h) }
        }
    }
    Write-Host ''
    exit 1
}

function Invoke-Manage {
    param(
        [Parameter(Mandatory = $true)][string[]]$ManageArgs,
        [Parameter(Mandatory = $true)][string]$FailTitle,
        [string[]]$FailHints = @()
    )
    Write-Info ("执行: python manage.py " + ($ManageArgs -join ' '))
    Push-Location -LiteralPath $script:BackendDir
    try {
        & $script:VenvPython 'manage.py' @ManageArgs
        $rc = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    if ($rc -ne 0) {
        Stop-Seed -Title $FailTitle -Reasons @("python manage.py $($ManageArgs -join ' ') 退出码 $rc") -Hints $FailHints
    }
}

function Invoke-ManageShell {
    param(
        [Parameter(Mandatory = $true)][string]$Code,
        [Parameter(Mandatory = $true)][string]$FailTitle
    )
    Push-Location -LiteralPath $script:BackendDir
    try {
        $out = & $script:VenvPython 'manage.py' 'shell' '-c' $Code 2>&1
        $rc = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    if ($rc -ne 0) {
        Stop-Seed -Title $FailTitle -Reasons @("python manage.py shell -c 退出码 $rc", (($out | ForEach-Object { [string]$_ }) -join ' | ')) -Hints @(
            '确认 apps\backend\.env 的 SECRET_KEY / DB_* 正确且 PostgreSQL 已启动',
            '确认迁移已完成（先跑 scripts\start-hxg.ps1）'
        )
    }
    return @($out | ForEach-Object { [string]$_ })
}

Write-Host ('=' * 72) -ForegroundColor DarkGray
Write-Host '  HXG 种子数据入口（HXG-8 seed-hxg.ps1 v1.0）' -ForegroundColor White
Write-Host ('=' * 72) -ForegroundColor DarkGray

# 0. 永久 RUNNING_MAIN 只告警 + 清理本进程环境（不改系统/用户变量、不改 .env）
$userRm = [Environment]::GetEnvironmentVariable('RUNNING_MAIN', 'User')
$machineRm = [Environment]::GetEnvironmentVariable('RUNNING_MAIN', 'Machine')
if ($userRm -or $machineRm) {
    Write-WarnLine '检测到永久 RUNNING_MAIN 环境变量（本脚本不会修改系统/用户环境变量）:'
    if ($userRm) { Write-Info ("用户级 RUNNING_MAIN = '" + $userRm + "'") }
    if ($machineRm) { Write-Info ("系统级 RUNNING_MAIN = '" + $machineRm + "'") }
    Write-Info '种子命令（manage.py shell/create_test_coupons）不应触发 AppConfig.ready() 写库；'
    Write-Info '本脚本已在自身进程内清除 RUNNING_MAIN；建议手动清理永久变量（见 README 第 7 节）。'
}
if (Test-Path Env:RUNNING_MAIN) {
    Remove-Item Env:RUNNING_MAIN -Force -ErrorAction SilentlyContinue
}

# 1. 定位仓库、apps\backend 与虚拟环境
Write-Step '定位仓库与虚拟环境'

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $probeRoots = @()
    if ($PSScriptRoot) { $probeRoots += (Split-Path -Parent $PSScriptRoot) }
    if ($PSScriptRoot) { $probeRoots += $PSScriptRoot }
    $probeRoots += (Get-Location).Path
    foreach ($r in $probeRoots) {
        if ($r -and (Test-Path -LiteralPath (Join-Path (Join-Path (Join-Path $r 'apps') 'backend') 'manage.py'))) {
            $RepoRoot = $r
            break
        }
    }
}
if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    Stop-Seed -Title '未找到仓库根目录' -Reasons @('脚本不在 hxg-code 仓库内（scripts\seed-hxg.ps1）且未传 -RepoRoot') -Hints @(
        '用 -RepoRoot 指定仓库根目录，例如: .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview'
    )
}

$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
$BackendDir = Join-Path (Join-Path $RepoRoot 'apps') 'backend'
$ManagePy = Join-Path $BackendDir 'manage.py'
if (-not (Test-Path -LiteralPath $ManagePy)) {
    Stop-Seed -Title '仓库根目录无效（缺少 apps\backend\manage.py）' -Reasons @("-RepoRoot = $RepoRoot") -Hints @(
        '确认 -RepoRoot 指向 hxg-code 仓库根目录（其下应有 apps\backend\manage.py）'
    )
}
$EnvironmentFile = Join-Path $BackendDir '.env'
if (-not (Test-Path -LiteralPath $EnvironmentFile)) {
    Stop-Seed -Title '缺少 apps\backend\.env' -Reasons @($EnvironmentFile) -Hints @(
        '复制模板后填入本地配置: Copy-Item apps\backend\.env.example apps\backend\.env',
        '至少填写 SECRET_KEY 与 DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT；.env 严禁提交'
    )
}

if ([string]::IsNullOrWhiteSpace($VenvDir)) {
    $VenvDir = Join-Path $BackendDir 'venv'
} elseif (-not [System.IO.Path]::IsPathRooted($VenvDir)) {
    $VenvDir = Join-Path (Get-Location).Path $VenvDir
}
$VenvDir = [System.IO.Path]::GetFullPath($VenvDir)
$VenvPython = Join-Path (Join-Path $VenvDir 'Scripts') 'python.exe'
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Stop-Seed -Title '虚拟环境不存在（缺少 venv\Scripts\python.exe）' -Reasons @($VenvPython) -Hints @(
        '先运行一键脚本完成 venv 创建与依赖安装: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start-hxg.ps1 -RepoRoot <repo> -SkipRunserver',
        '或使用 -VenvDir 指定已有的 Python 3.11 虚拟环境'
    )
}
$script:BackendDir = $BackendDir
$script:VenvPython = $VenvPython
Write-Ok "仓库根目录: $RepoRoot"
Write-Info "后端目录: $BackendDir"
Write-Info "虚拟环境: $VenvDir"

# 2. 卡券种子（get_or_create，可重复执行）
Write-Step '写入卡券种子（create_test_coupons，可重复执行）'

Invoke-Manage -ManageArgs @('create_test_coupons') -FailTitle '种子命令 create_test_coupons 失败' -FailHints @(
    '确认迁移已完成（先跑 scripts\start-hxg.ps1）',
    '该命令为 get_or_create，可重复执行'
)
$couponOut = Invoke-ManageShell -Code "from coupons.models import CouponType; print('COUPON_TYPES=' + str(CouponType.objects.count()))" -FailTitle '查询卡券数量失败'
$couponCount = ''
foreach ($line in $couponOut) {
    if ($line -match '^COUPON_TYPES=(\d+)$') { $couponCount = $matches[1] }
}
if (-not $couponCount) {
    Stop-Seed -Title '无法统计卡券类型数量' -Reasons @('manage.py shell 输出未包含 COUPON_TYPES=<n>') -Hints @('手动检查: python manage.py shell -c "from coupons.models import CouponType; print(CouponType.objects.count())"')
}
Write-Ok "卡券种子完成：coupon_types=$couponCount（重复执行不重复创建）"

# 3. 儿童习惯种子（仅 -ChildId > 0；默认幂等保护）
if ($ChildId -gt 0) {
    Write-Step ("写入儿童习惯种子（-ChildId $ChildId --days $Days，幂等保护）")

    $probeCode = "from users.models import Child; from habits.models import Habit, HabitRecord; cid=$ChildId; print('CHILD_EXISTS=' + str(Child.objects.filter(id=cid).exists())); print('HABIT_COUNT=' + str(Habit.objects.filter(child_id=cid).count())); print('RECORD_COUNT=' + str(HabitRecord.objects.filter(habit__child_id=cid).count()))"
    $probeOut = Invoke-ManageShell -Code $probeCode -FailTitle '查询儿童种子状态失败'
    $childExists = $false
    $habitCount = -1
    $recordCount = -1
    foreach ($line in $probeOut) {
        if ($line -match '^CHILD_EXISTS=(True|False)$') { $childExists = ($matches[1] -eq 'True') }
        elseif ($line -match '^HABIT_COUNT=(\d+)$') { $habitCount = [int]$matches[1] }
        elseif ($line -match '^RECORD_COUNT=(\d+)$') { $recordCount = [int]$matches[1] }
    }
    if ($habitCount -lt 0 -or $recordCount -lt 0) {
        Stop-Seed -Title '无法读取儿童种子状态' -Reasons @('manage.py shell 输出未包含 CHILD_EXISTS/HABIT_COUNT/RECORD_COUNT') -Hints @('确认迁移已完成且数据库可达')
    }
    if (-not $childExists) {
        Stop-Seed -Title "找不到ID为$ChildId 的儿童" -Reasons @("Child(id=$ChildId) 不存在") -Hints @(
            '先在 /api/users/ 注册家长并创建儿童（或 Django admin），再用其儿童 ID 重跑本脚本',
            '不传 -ChildId 时只执行可重复的卡券种子'
        )
    }

    if (($habitCount -gt 0 -or $recordCount -gt 0) -and (-not $ForceChildSeed)) {
        Write-Ok "儿童 ID=$ChildId 已有习惯 $habitCount 个、习惯记录 $recordCount 条，跳过 create_test_data（幂等保护，避免重复 habit_records）"
        Write-Info '如确需强制追加（会产生重复 habit_records）: 加 -ForceChildSeed 重跑 scripts\seed-hxg.ps1'
    } else {
        if ($ForceChildSeed -and ($habitCount -gt 0 -or $recordCount -gt 0)) {
            Write-WarnLine "已指定 -ForceChildSeed：该儿童已有习惯 $habitCount 个、记录 $recordCount 条，create_test_data 非幂等，将追加重复记录"
        }
        Invoke-Manage -ManageArgs @('create_test_data', '--child-id', [string]$ChildId, '--days', [string]$Days) -FailTitle "种子命令 create_test_data --child-id $ChildId 失败" -FailHints @(
            "确认 ID=$ChildId 的儿童已存在",
            '注意: create_test_data 产生的习惯记录不是幂等的；本脚本下次会自动跳过（除非 -ForceChildSeed）'
        )
        $afterOut = Invoke-ManageShell -Code $probeCode -FailTitle '复查儿童种子状态失败'
        foreach ($line in $afterOut) {
            if ($line -match '^HABIT_COUNT=(\d+)$') { $habitCount = [int]$matches[1] }
            elseif ($line -match '^RECORD_COUNT=(\d+)$') { $recordCount = [int]$matches[1] }
        }
        Write-Ok "儿童习惯种子完成：child_id=$ChildId，habits=$habitCount，habit_records=$recordCount"
    }
} else {
    Write-Info '未指定 -ChildId，只执行卡券种子（可重复）；如需儿童习惯种子:'
    Write-Info '  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\seed-hxg.ps1 -RepoRoot <repo> -ChildId <儿童ID>'
    Write-Info '可选（默认不执行，非幂等/耗时）: python manage.py create_test_records / backfill_statistics（见 apps\backend\README.md 步骤六）'
}

Write-Host ''
Write-Ok '种子数据脚本完成（退出码 0）'
exit 0
