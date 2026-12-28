<#
.SYNOPSIS
    HXG-8 Windows 一键启动脚本（v0.5，hxg-code 单仓结构）。

.DESCRIPTION
    方向（用户 2026-12-27 确认）：Docker 只容器化 PostgreSQL + Redis；
    Django 后端保持原生 Python 3.11；前端与 ESP-IDF 都不进 Docker。
    单仓结构（hxg-code）：仓库根下 apps\backend\manage.py、apps\backend\requirements.txt、
    apps\backend\.env（模板 apps\backend\.env.example / 根 .env.example，42 个生效变量）。

    在 Windows PowerShell 5.1+ 下把 HXG 后端按顺序带到可访问状态：
      1) Python 3.11 检查 / 创建或校验虚拟环境（默认 apps\backend\venv）
      2) 按 apps\backend\requirements.txt 安装依赖（幂等，跳过已满足）
      3) 校验 apps\backend\.env（必填项/占位值/RUNNING_MAIN；不打印任何密钥）
      4) 基础设施 PostgreSQL + Redis：
         - 先检测 Docker Desktop / WSL2（不自动安装 Docker）；Docker CLI 不在系统 PATH 时
           自动探测常见安装目录（含 D:\Docker\DockerDesktop\resources\bin）且仅在脚本进程内临时前置 PATH
         - 已安装但 daemon 未就绪时，通过 explorer.exe 脱离当前终端会话启动 Docker Desktop 并等待就绪
         - Docker 可用（默认 auto）: docker compose 起 postgres:14 + redis:5（infra\docker-compose.hxg.yml），
           容器数据卷 bind 到 D 盘（-DataRoot）；镜像/数据盘存储位置读取 Docker Desktop 实际配置
           （settings-store.json、backend 日志 wslDataFolder、WSL Lxss 注册表 + docker_data.vhdx 实测）确认在 D 盘
         - Docker 不可用或 -DbMode native: 回退原生 PowerShell 路径
           （PostgreSQL 服务：管理员 Start-Service / 普通终端提示 / -UsePgCtl 备选；
             Redis 仅检测并说明可选/必选，不安装 Redis）
      5) 建库（如缺失）+ manage.py check + migrate
      6) 调用 scripts\seed-hxg.ps1 写入种子数据（可重复执行；默认 create_test_coupons，
         -ChildId 时按幂等保护执行 create_test_data）
      7) 仅在 runserver 子进程内注入 RUNNING_MAIN=true 并启动 runserver

    明确不做的事：
      - 不安装 Docker Desktop / WSL2 / Redis；不改 Docker Desktop 设置（镜像存储位置只检测+提示）
      - 不写注册表、不改用户级/系统级环境变量、不改 .env、不改 .env.example
      - 不自动修改 Windows 服务配置（例如 StartType=Disabled 的服务由用户手动处理）
      - 不把 PostgreSQL/Redis 替换成 SQLite/内存队列
      - 不执行 makemigrations、不 git commit/push

.PARAMETER RepoRoot
    仓库根目录（含 apps\backend\manage.py）。默认取脚本所在目录的上一级（scripts\ 的父目录）。

.PARAMETER VenvDir
    虚拟环境目录。默认 <RepoRoot>\apps\backend\venv。

.PARAMETER ChildId
    已存在的儿童 ID（传给 scripts\seed-hxg.ps1）。0（默认）只执行可重复的卡券种子；
    >0 时按幂等保护执行 create_test_data --child-id <ChildId> --days 1（已有该儿童习惯记录则跳过）。

.PARAMETER SkipSeed
    跳过种子数据步骤（不调用 scripts\seed-hxg.ps1）。

.PARAMETER SkipRunserver
    完成预检/迁移/种子后退出（退出码 0），用于预检或 CI 冒烟。

.PARAMETER ForceDeps
    忽略依赖指纹，强制重新执行 pip install -r apps\backend\requirements.txt。

.PARAMETER RequireRedis
    原生路径下将 Redis 不可达视为失败（默认仅告警，因为 runserver 本身不依赖 Redis）；
    Docker 路径下 Redis 由 compose 拉起，也会按本开关要求其就绪。

.PARAMETER DbMode
    基础设施运行方式：auto（默认，Docker 可用则用 Docker，否则回退原生）/ docker / native。

.PARAMETER DataRoot
    Docker 路径下容器数据卷宿主根目录，默认 D:\hxg-docker-data；必须位于 D 盘。

.PARAMETER ComposeFile
    compose 文件路径。默认依次查找 <脚本目录>\docker-compose.hxg.yml、
    <RepoRoot>\infra\docker-compose.hxg.yml、<RepoRoot>\scripts\docker-compose.hxg.yml。

.PARAMETER SkipImageRootCheck
    跳过“Docker 镜像存储位置是否在 D 盘”的检查（仅建议临时本机调试使用）。

.PARAMETER UsePgCtl
    原生路径下 PostgreSQL 服务未启动时，改用 pg_ctl 备选方式启动（必须在非管理员终端运行）。

.PARAMETER BindHost
    runserver 监听地址，默认 0.0.0.0。

.PARAMETER Port
    runserver 端口，默认 8000。

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview

.EXAMPLE
    # 只做预检/迁移/种子，不启动 runserver
    powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -SkipRunserver

.EXAMPLE
    # 强制走原生 PowerShell 路径（不使用 Docker），用 pg_ctl 备选启动 PostgreSQL
    powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -DbMode native -UsePgCtl
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = '',
    [string]$VenvDir = '',
    [int]$ChildId = 0,
    [switch]$SkipSeed,
    [switch]$SkipRunserver,
    [switch]$ForceDeps,
    [switch]$RequireRedis,
    [ValidateSet('auto', 'docker', 'native')]
    [string]$DbMode = 'auto',
    [string]$DataRoot = 'D:\hxg-docker-data',
    [string]$ComposeFile = '',
    [switch]$SkipImageRootCheck,
    [switch]$UsePgCtl,
    [string]$BindHost = '0.0.0.0',
    [int]$Port = 8000
)

# 说明：保持 Continue，避免 PowerShell 5 把原生命令的 stderr（如 pip / psql / docker 进度）升级成终止错误；
# 所有关键步骤都显式检查 $LASTEXITCODE。
$ErrorActionPreference = 'Continue'
$script:StepNo = 0
$script:ScriptVersion = 'HXG-8 start-hxg.ps1 v0.5'

# ---------------------------------------------------------------------------
# 输出辅助
# ---------------------------------------------------------------------------
function Write-Step([string]$Message) {
    $script:StepNo++
    Write-Host ''
    Write-Host ("[{0}] {1}" -f $script:StepNo, $Message) -ForegroundColor Cyan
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

function Stop-Hxg {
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

# ---------------------------------------------------------------------------
# 基础探测辅助
# ---------------------------------------------------------------------------
function Test-IsAdmin {
    try {
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
        $principal = New-Object -TypeName Security.Principal.WindowsPrincipal -ArgumentList $identity
        return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {
        return $false
    }
}

function Test-TcpPort {
    param(
        [Parameter(Mandatory = $true)][string]$TargetHost,
        [Parameter(Mandatory = $true)][int]$TargetPort,
        [int]$TimeoutMs = 1500
    )
    if ($TargetHost -eq 'localhost') { $TargetHost = '127.0.0.1' }
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect($TargetHost, $TargetPort, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne($TimeoutMs, $false)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        try { $client.Close() } catch { }
    }
}

function Get-PythonVersion {
    param([Parameter(Mandatory = $true)][string]$ExePath)
    try {
        $out = & $ExePath -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
        $line = $out | Select-Object -First 1
        if ($null -eq $line) { return $null }
        return ([string]$line).Trim()
    } catch {
        return $null
    }
}

function Get-Py311Executable {
    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if (-not $pyCmd) { return $null }
    try {
        $out = & py -3.11 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
        $line = $out | Select-Object -First 1
        if ($null -eq $line) { return $null }
        $exe = ([string]$line).Trim()
        if ($exe -and (Test-Path -LiteralPath $exe)) { return $exe }
        return $null
    } catch {
        return $null
    }
}

function Read-DotEnv {
    param([Parameter(Mandatory = $true)][string]$Path)
    $map = @{}
    foreach ($line in (Get-Content -LiteralPath $Path -Encoding UTF8 -ErrorAction Stop)) {
        $trimmed = $line.Trim()
        if ($trimmed -eq '' -or $trimmed.StartsWith('#')) { continue }
        $idx = $trimmed.IndexOf('=')
        if ($idx -lt 1) { continue }
        $key = $trimmed.Substring(0, $idx).Trim()
        $val = $trimmed.Substring($idx + 1).Trim()
        if ($val.Length -ge 2) {
            $first = $val.Substring(0, 1)
            $last = $val.Substring($val.Length - 1, 1)
            if (($first -eq '"' -and $last -eq '"') -or ($first -eq "'" -and $last -eq "'")) {
                $val = $val.Substring(1, $val.Length - 2)
            }
        }
        $map[$key] = $val
    }
    return $map
}

function Find-PgBinDir {
    param([string]$ServiceName = '')
    $candidates = @()
    if ($ServiceName) {
        try {
            $cim = Get-CimInstance -ClassName Win32_Service -Filter ("Name='" + $ServiceName + "'") -ErrorAction Stop
            if ($cim -and $cim.PathName -match '"([^"]+)\\pg_ctl\.exe"') {
                $candidates += (Split-Path -Parent $matches[1])
            }
        } catch { }
    }
    $base = Join-Path $env:ProgramFiles 'PostgreSQL'
    if (Test-Path -LiteralPath $base) {
        foreach ($d in (Get-ChildItem -LiteralPath $base -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending)) {
            $b = Join-Path $d.FullName 'bin'
            if (Test-Path -LiteralPath (Join-Path $b 'pg_ctl.exe')) { $candidates += $b }
        }
    }
    $psqlCmd = Get-Command psql -ErrorAction SilentlyContinue
    if ($psqlCmd) { $candidates += (Split-Path -Parent $psqlCmd.Source) }
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath (Join-Path $c 'pg_ctl.exe'))) { return $c }
    }
    return $null
}

function Test-VenvDeps {
    param([Parameter(Mandatory = $true)][string]$PythonExe)
    & $PythonExe -c "import django, rest_framework, psycopg2, celery, redis, requests, dotenv, corsheaders, django_celery_beat, rest_framework_simplejwt, openai, qrcode" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

function Invoke-Manage {
    param(
        [Parameter(Mandatory = $true)][string[]]$ManageArgs,
        [Parameter(Mandatory = $true)][string]$FailTitle,
        [string[]]$FailHints = @()
    )
    Write-Info ("执行: python manage.py " + ($ManageArgs -join ' '))
    & $script:VenvPython $script:ManagePy @ManageArgs
    if ($LASTEXITCODE -ne 0) {
        Stop-Hxg -Title $FailTitle -Reasons @("python manage.py $($ManageArgs -join ' ') 退出码 $LASTEXITCODE") -Hints $FailHints
    }
}

function Get-DockerCliInstall {
    # 返回 @{ Cli = docker.exe 完整路径; BinDir = 所在目录; FromPath = 是否已在系统 PATH } 或 $null。
    # 安装器把 CLI 放在 <Docker Desktop 安装目录>\resources\bin 且可能未加入系统 PATH（本机实测 D:\Docker\DockerDesktop\resources\bin）。
    $dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
    if ($dockerCmd) {
        $dir = Split-Path -Parent $dockerCmd.Source
        return @{ Cli = $dockerCmd.Source; BinDir = $dir; FromPath = $true }
    }
    $dirs = @('D:\Docker\DockerDesktop\resources\bin')
    if ($env:ProgramFiles) { $dirs += (Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin') }
    if (${env:ProgramFiles(x86)}) { $dirs += (Join-Path ${env:ProgramFiles(x86)} 'Docker\Docker\resources\bin') }
    if ($env:LOCALAPPDATA) { $dirs += (Join-Path $env:LOCALAPPDATA 'Programs\Docker\Docker\resources\bin') }
    foreach ($d in $dirs) {
        if ($d -and (Test-Path -LiteralPath (Join-Path $d 'docker.exe'))) {
            return @{ Cli = (Join-Path $d 'docker.exe'); BinDir = $d; FromPath = $false }
        }
    }
    return $null
}

function Ensure-DockerCliInPath {
    # 仅在当前脚本进程内把 CLI 目录前置到 PATH（不改系统/用户 PATH），
    # 以便 docker 找到同目录的 docker-credential-desktop 与 compose 插件。
    param([string]$BinDir)
    if (-not $BinDir) { return $false }
    $has = $false
    try {
        $norm = [System.IO.Path]::GetFullPath($BinDir).TrimEnd('\')
        foreach ($p in (($env:PATH -split ';') | Where-Object { $_ -ne '' })) {
            try {
                if ([System.IO.Path]::GetFullPath($p).TrimEnd('\') -ieq $norm) { $has = $true; break }
            } catch { }
        }
    } catch { }
    if (-not $has) {
        $env:PATH = $BinDir + ';' + $env:PATH
        return $true
    }
    return $false
}

function Find-DockerDesktopExe {
    param([string]$CliBinDir = '')
    $candidates = @()
    if ($CliBinDir) {
        # <DockerDesktop>\resources\bin -> <DockerDesktop>\Docker Desktop.exe
        $resDir = Split-Path -Parent $CliBinDir
        if ($resDir) {
            $desktopDir = Split-Path -Parent $resDir
            if ($desktopDir) { $candidates += (Join-Path $desktopDir 'Docker Desktop.exe') }
        }
    }
    $candidates += 'D:\Docker\DockerDesktop\Docker Desktop.exe'
    if ($env:ProgramFiles) { $candidates += (Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe') }
    if ($env:LOCALAPPDATA) { $candidates += (Join-Path $env:LOCALAPPDATA 'Programs\Docker\Docker\Docker Desktop.exe') }
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath $c)) { return [System.IO.Path]::GetFullPath($c) }
    }
    return $null
}

function Start-DockerDesktopDetached {
    # 通过 explorer.exe 以 Shell 方式启动 Docker Desktop，使其脱离当前终端会话/作业对象：
    # 关闭终端不会带走 Docker Desktop 及其后台进程；不在当前进程直接拉子进程。
    param([string]$DesktopExe)
    try {
        Start-Process -FilePath 'explorer.exe' -ArgumentList @("`"$DesktopExe`"") -ErrorAction Stop
        return $true
    } catch {
        return $false
    }
}

function Get-DockerAvailability {
    $res = @{
        Cli          = $null
        CliBinDir    = $null
        CliFromPath  = $false
        CliPathAdded = $false
        DesktopExe   = $null
        DaemonOk     = $false
        ComposeOk    = $false
        WslCli       = $null
        WslOk        = $false
    }
    $cliInfo = Get-DockerCliInstall
    if ($cliInfo) {
        $res.Cli = $cliInfo.Cli
        $res.CliBinDir = $cliInfo.BinDir
        $res.CliFromPath = $cliInfo.FromPath
        if (-not $cliInfo.FromPath) {
            $res.CliPathAdded = Ensure-DockerCliInPath -BinDir $cliInfo.BinDir
        }
    }
    $res.DesktopExe = Find-DockerDesktopExe -CliBinDir $res.CliBinDir

    $wslCmd = Get-Command wsl -ErrorAction SilentlyContinue
    if ($wslCmd) {
        $res.WslCli = $wslCmd.Source
        $null = & wsl --status 2>&1
        $res.WslOk = ($LASTEXITCODE -eq 0)
    }

    if ($res.Cli) {
        $null = & $res.Cli info --format '{{.ServerVersion}}' 2>&1
        $res.DaemonOk = ($LASTEXITCODE -eq 0)
        $null = & $res.Cli compose version 2>&1
        $res.ComposeOk = ($LASTEXITCODE -eq 0)
    }
    return $res
}

function Find-ComposeFile {
    param(
        [string]$Explicit = '',
        [string]$ScriptDir = '',
        [string]$RepoRoot = ''
    )
    if ($Explicit) {
        if (Test-Path -LiteralPath $Explicit) { return [System.IO.Path]::GetFullPath($Explicit) }
        return $null
    }
    $candidates = @()
    if ($ScriptDir) { $candidates += (Join-Path $ScriptDir 'docker-compose.hxg.yml') }
    if ($RepoRoot) {
        $candidates += (Join-Path (Join-Path $RepoRoot 'infra') 'docker-compose.hxg.yml')
        $candidates += (Join-Path (Join-Path $RepoRoot 'scripts') 'docker-compose.hxg.yml')
    }
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath $c)) { return [System.IO.Path]::GetFullPath($c) }
    }
    return $null
}

function Get-DockerImageLocationCandidates {
    # 只读收集 Docker 数据（镜像/卷虚拟磁盘）存储位置候选；不修改任何设置。
    # 来源（本机 Docker Desktop 4.103 WSL2 实测：settings-store.json 不含路径字段）：
    #  1) %APPDATA%\Docker\settings-store.json / settings.json 的 DataFolder/DiskPath/... 字段（旧版/部分版本）
    #  2) backend 日志中 GET /app/settings/gui 的 settings.vm.resources.wslDataFolder（4.103 实测字段，如 D:\Docker\wsl）
    #  3) WSL Lxss 注册表中 docker-desktop 发行版 BasePath（<wslDataFolder>\main）的父目录，
    #     且确认 <父目录>\disk\docker_data.vhdx 存在（4.103 实测：D:\Docker\wsl\disk\docker_data.vhdx）
    $found = @()
    $dockerAppData = Join-Path $env:APPDATA 'Docker'
    foreach ($name in @('settings-store.json', 'settings.json')) {
        $p = Join-Path $dockerAppData $name
        if (-not (Test-Path -LiteralPath $p)) { continue }
        try {
            $raw = Get-Content -LiteralPath $p -Raw -ErrorAction Stop
            $obj = $raw | ConvertFrom-Json
            foreach ($prop in $obj.PSObject.Properties) {
                if ($prop.Name -match '^(DataFolder|dataFolder|DiskPath|diskPath|DockerRootDir|dockerRootDir|WslDataFolder)$') {
                    if ($null -ne $prop.Value -and -not [string]::IsNullOrWhiteSpace([string]$prop.Value)) {
                        $found += @{ Source = $name; Name = $prop.Name; Value = [string]$prop.Value; Vhdx = '' }
                    }
                }
            }
        } catch { }
    }

    $backendLog = Join-Path $env:LOCALAPPDATA 'Docker\log\host\com.docker.backend.exe.log'
    if (Test-Path -LiteralPath $backendLog) {
        try {
            $matchesList = Select-String -LiteralPath $backendLog -Pattern '"vm\.resources\.wslDataFolder"\s*:\s*"([^"]+)"' -ErrorAction SilentlyContinue | Select-Object -Last 3
            foreach ($m in $matchesList) {
                if ($m.Matches.Count -gt 0) {
                    $val = $m.Matches[0].Groups[1].Value -replace '\\\\', '\'
                    if ($val -and -not ($found | Where-Object { $_.Value -eq $val })) {
                        $vhdx = Join-Path (Join-Path $val 'disk') 'docker_data.vhdx'
                        $found += @{ Source = 'Docker backend log (/app/settings/gui)'; Name = 'wslDataFolder'; Value = $val; Vhdx = $(if (Test-Path -LiteralPath $vhdx) { $vhdx } else { '' }) }
                    }
                }
            }
        } catch { }
    }

    try {
        $lxss = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss'
        if (Test-Path -LiteralPath $lxss) {
            foreach ($key in (Get-ChildItem -LiteralPath $lxss -ErrorAction SilentlyContinue)) {
                try {
                    $props = Get-ItemProperty -LiteralPath $key.PSPath -ErrorAction SilentlyContinue
                    $bp = [string]$props.BasePath
                    if ($bp -and ($bp -match '(?i)\\main$')) {
                        $clean = $bp -replace '^\\\\\?\\', ''
                        if ($clean -match '^[A-Za-z]:\\') {
                            $parent = Split-Path -Parent $clean
                            if ($parent) {
                                $vhdx = Join-Path (Join-Path $parent 'disk') 'docker_data.vhdx'
                                if (Test-Path -LiteralPath $vhdx) {
                                    if (-not ($found | Where-Object { $_.Value -eq $parent })) {
                                        $found += @{ Source = 'WSL Lxss registry + docker_data.vhdx'; Name = 'wslDataFolder'; Value = $parent; Vhdx = $vhdx }
                                    }
                                }
                            }
                        }
                    }
                } catch { }
            }
        }
    } catch { }
    return $found
}

# ---------------------------------------------------------------------------
# 启动横幅
# ---------------------------------------------------------------------------
Write-Host ('=' * 72) -ForegroundColor DarkGray
Write-Host ("  HXG 后端 Windows 一键启动（{0}）" -f $script:ScriptVersion) -ForegroundColor White
Write-Host ("  当前终端管理员权限: " + (Test-IsAdmin)) -ForegroundColor DarkGray
Write-Host ('=' * 72) -ForegroundColor DarkGray

# ---------------------------------------------------------------------------
# 0. RUNNING_MAIN 现状探测 + 仅清理本进程环境（不改系统/用户变量、不改 .env）
#    AppConfig.ready()（apps/backend/backend/apps.py、habits/apps.py、coupons/apps.py）
#    只在 os.environ.get('RUNNING_MAIN') == 'true' 时执行写库初始化。
#    如果本机存在用户级/系统级永久 RUNNING_MAIN，每个 manage.py 命令（check/migrate/种子）
#    都会进入 ready() 读写数据库；本脚本只在当前进程内忽略它，并建议用户手动清理。
# ---------------------------------------------------------------------------
$userRm = [Environment]::GetEnvironmentVariable('RUNNING_MAIN', 'User')
$machineRm = [Environment]::GetEnvironmentVariable('RUNNING_MAIN', 'Machine')
if ($userRm -or $machineRm) {
    Write-Host ''
    Write-WarnLine '检测到永久 RUNNING_MAIN 环境变量（脚本不会修改系统/用户环境变量）:'
    if ($userRm) { Write-Info ("用户级 RUNNING_MAIN = '" + $userRm + "'") }
    if ($machineRm) { Write-Info ("系统级 RUNNING_MAIN = '" + $machineRm + "'") }
    Write-Info '风险: 每个 manage.py 命令（check/migrate/种子等）都会在 AppConfig.ready() 中读写数据库，'
    Write-Info '      日志出现 RuntimeWarning: Accessing the database during app initialization is discouraged，'
    Write-Info '      并可能重复创建当天的习惯记录。'
    Write-Info '本次运行: 脚本已在自身进程内清除 RUNNING_MAIN，不改动永久变量。'
    Write-Info '建议手动清理（执行后重开终端）:'
    Write-Info "  [Environment]::SetEnvironmentVariable('RUNNING_MAIN', `$null, 'User')"
    Write-Info '  （或在 系统属性 -> 环境变量 -> 用户变量 中删除 RUNNING_MAIN）'
}
if (Test-Path Env:RUNNING_MAIN) {
    Remove-Item Env:RUNNING_MAIN -Force -ErrorAction SilentlyContinue
}

# ---------------------------------------------------------------------------
# 1. 定位仓库与 apps\backend 目录（hxg-code 单仓结构）
# ---------------------------------------------------------------------------
Write-Step '定位仓库目录'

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
    Stop-Hxg -Title '未找到仓库根目录' `
        -Reasons @('脚本不在 hxg-code 仓库内（scripts\start-hxg.ps1）且未传 -RepoRoot') `
        -Hints @('用 -RepoRoot 指定仓库根目录，例如: .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview')
}

$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
$BackendDir = Join-Path (Join-Path $RepoRoot 'apps') 'backend'
$ManagePy = Join-Path $BackendDir 'manage.py'
if (-not (Test-Path -LiteralPath $ManagePy)) {
    Stop-Hxg -Title '仓库根目录无效（缺少 apps\backend\manage.py）' `
        -Reasons @("-RepoRoot = $RepoRoot") `
        -Hints @('确认 -RepoRoot 指向 hxg-code 仓库根目录（其下应有 apps\backend\manage.py）')
}
$script:ManagePy = $ManagePy
Write-Ok "仓库根目录: $RepoRoot"
Write-Info "后端目录: $BackendDir"

if ([string]::IsNullOrWhiteSpace($VenvDir)) {
    $VenvDir = Join-Path $BackendDir 'venv'
} elseif (-not [System.IO.Path]::IsPathRooted($VenvDir)) {
    $VenvDir = Join-Path (Get-Location).Path $VenvDir
}
$VenvDir = [System.IO.Path]::GetFullPath($VenvDir)
$VenvPython = Join-Path (Join-Path $VenvDir 'Scripts') 'python.exe'
$script:VenvPython = $VenvPython
Write-Info "虚拟环境目录: $VenvDir"

# ---------------------------------------------------------------------------
# 2. Python 3.11 检查 / 创建虚拟环境
# ---------------------------------------------------------------------------
Write-Step '检查 Python 3.11 与虚拟环境'

$defaultPyVer = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    $defaultPyVer = Get-PythonVersion -ExePath 'python'
}
if ($defaultPyVer) {
    if ($defaultPyVer -like '3.11.*') {
        Write-Info "PATH 中默认 python = $defaultPyVer"
    } else {
        Write-WarnLine "PATH 中默认 python = $defaultPyVer（不是 3.11）；本脚本只使用 py -3.11 或虚拟环境内解释器。"
        Write-Info '注意: requirements.txt 锁定 psycopg2-binary==2.9.9，没有 Python 3.14 (cp314) 的预编译轮子，'
        Write-Info '      用默认 python 3.14 安装会走源码编译并失败（常见报错: pg_config executable not found / metadata generation failed）。'
    }
}

$py311Path = Get-Py311Executable

if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Info "虚拟环境不存在，准备用 Python 3.11 创建: $VenvDir"
    if (-not $py311Path) {
        Stop-Hxg -Title '未找到 Python 3.11（py -3.11 不可用）' `
            -Reasons @("PATH 默认 python = $defaultPyVer；无法定位 3.11 解释器") `
            -Hints @(
                '安装 Python 3.11（保留现有 3.14 也可以），并确认 py -0p 能看到 3.11',
                '若刚安装完 Python 3.11，请重开终端后重新运行本脚本',
                '不要用默认 python 3.14 建虚拟环境: psycopg2-binary==2.9.9 没有 3.14 轮子'
            )
    }
    Write-Info "执行: `"$py311Path`" -m venv `"$VenvDir`""
    & $py311Path -m venv $VenvDir
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $VenvPython)) {
        Stop-Hxg -Title '创建虚拟环境失败' `
            -Reasons @("退出码 $LASTEXITCODE；目标: $VenvDir") `
            -Hints @(
                '确认目标目录可写，且该目录不是损坏的残留 venv（可手动改名/删除后重试）',
                "手动执行: & `"$py311Path`" -m venv `"$VenvDir`""
            )
    }
}

$venvVer = Get-PythonVersion -ExePath $VenvPython
if (-not $venvVer) {
    Stop-Hxg -Title '无法读取虚拟环境 Python 版本' `
        -Reasons @("解释器无法执行: $VenvPython") `
        -Hints @('虚拟环境可能损坏；删除该目录后用 py -3.11 -m venv 重建（脚本不会自动删除）')
}
if ($venvVer -notlike '3.11.*') {
    Stop-Hxg -Title "虚拟环境 Python 版本不是 3.11（当前 $venvVer）" `
        -Reasons @("$VenvPython") `
        -Hints @(
            '该 venv 可能是用默认 python 3.14 创建的；psycopg2-binary==2.9.9 没有 3.14 轮子',
            '手动删除或改名该 venv 后重跑本脚本，或使用 -VenvDir 指定新的 3.11 虚拟环境',
            "重建命令: py -3.11 -m venv `"$VenvDir`""
        )
}
Write-Ok "虚拟环境 Python 版本: $venvVer（$VenvPython）"

# ---------------------------------------------------------------------------
# 3. 依赖安装（幂等：requirements.txt 指纹 + 关键模块导入探测）
# ---------------------------------------------------------------------------
Write-Step '安装 Python 依赖'

$RequirementsPath = Join-Path $BackendDir 'requirements.txt'
if (-not (Test-Path -LiteralPath $RequirementsPath)) {
    Stop-Hxg -Title '缺少 apps\backend\requirements.txt' -Reasons @($RequirementsPath)
}
$reqHash = (Get-FileHash -LiteralPath $RequirementsPath -Algorithm SHA256).Hash
$stampPath = Join-Path $VenvDir '.hxg-requirements.sha256'
$stampOk = $false
if (Test-Path -LiteralPath $stampPath) {
    $stampVal = (Get-Content -LiteralPath $stampPath -Raw -ErrorAction SilentlyContinue)
    if ($stampVal) { $stampOk = ($stampVal.Trim() -eq $reqHash) }
}
$depsOk = Test-VenvDeps -PythonExe $VenvPython

if ($depsOk -and $stampOk -and (-not $ForceDeps)) {
    Write-Ok '依赖已满足且 requirements.txt 未变化，跳过 pip install（-ForceDeps 可强制重装）'
} else {
    if ($ForceDeps) { Write-Info '已指定 -ForceDeps，强制重装依赖' }
    elseif (-not $depsOk) { Write-Info '关键依赖模块导入探测失败，开始安装依赖' }
    else { Write-Info 'requirements.txt 指纹变化（或首次运行），开始安装依赖' }
    & $VenvPython -m pip install -r $RequirementsPath --disable-pip-version-check
    if ($LASTEXITCODE -ne 0) {
        Stop-Hxg -Title '依赖安装失败（pip install -r requirements.txt）' `
            -Reasons @("pip 退出码 $LASTEXITCODE") `
            -Hints @(
                "确认虚拟环境内 Python 为 3.11.x（当前 $venvVer）",
                '若日志出现 pg_config executable not found / metadata generation failed：说明用了 Python 3.14，psycopg2-binary==2.9.9 无 cp314 轮子，需 3.11 venv',
                '确认网络与 pip 源可用后重试'
            )
    }
    if (-not (Test-VenvDeps -PythonExe $VenvPython)) {
        Stop-Hxg -Title '依赖安装后校验失败（关键模块无法导入）' `
            -Reasons @('pip 退出码为 0，但 django/psycopg2/celery/redis/requests 等模块导入失败') `
            -Hints @('重新执行本脚本（或加 -ForceDeps）', "手动验证: `"$VenvPython`" -m pip list")
    }
    Set-Content -LiteralPath $stampPath -Value $reqHash -Encoding ASCII
    Write-Ok '依赖安装完成，已记录 requirements.txt 指纹'
}

# ---------------------------------------------------------------------------
# 4. 校验 apps\backend\.env（不打印任何密钥值）
# ---------------------------------------------------------------------------
Write-Step '校验 apps\backend\.env'

$EnvPath = Join-Path $BackendDir '.env'
if (-not (Test-Path -LiteralPath $EnvPath)) {
    Stop-Hxg -Title '缺少 apps\backend\.env' `
        -Reasons @($EnvPath) `
        -Hints @(
            '复制模板后填入本地配置: Copy-Item apps\backend\.env.example apps\backend\.env',
            '模板与仓库根 .env.example 同步（42 个生效变量）；至少填写 SECRET_KEY、DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT',
            '.env 已被 .gitignore 忽略，严禁把真实密钥提交到仓库'
        )
}

try {
    $dotenv = Read-DotEnv -Path $EnvPath
} catch {
    Stop-Hxg -Title '读取 apps\backend\.env 失败' -Reasons @($_.Exception.Message)
}

if ($dotenv.ContainsKey('RUNNING_MAIN')) {
    Stop-Hxg -Title 'apps\backend\.env 中不应包含 RUNNING_MAIN' `
        -Reasons @('settings.py 的 load_dotenv() 会把 .env 里的 RUNNING_MAIN 注入每个 manage.py 进程') `
        -Hints @(
            '删除 .env 中的 RUNNING_MAIN 行；它只在启动 runserver 的子进程里临时设置',
            '否则 check/migrate/种子命令都会在 AppConfig.ready() 读写数据库，可能重复创建当天记录'
        )
}

$requiredKeys = @('SECRET_KEY', 'DB_NAME', 'DB_USER', 'DB_PASSWORD', 'DB_HOST', 'DB_PORT')
$missingKeys = @()
$placeholderKeys = @()
foreach ($k in $requiredKeys) {
    if ((-not $dotenv.ContainsKey($k)) -or [string]::IsNullOrWhiteSpace([string]$dotenv[$k])) {
        $missingKeys += $k
    } elseif ([string]$dotenv[$k] -like '*replace-with*') {
        $placeholderKeys += $k
    }
}
if ($missingKeys.Count -gt 0 -or $placeholderKeys.Count -gt 0) {
    $reasons = @()
    if ($missingKeys.Count -gt 0) { $reasons += ('缺少或为空: ' + ($missingKeys -join ', ')) }
    if ($placeholderKeys.Count -gt 0) { $reasons += ('仍是模板占位值: ' + ($placeholderKeys -join ', ')) }
    Stop-Hxg -Title 'apps\backend\.env 必填配置不完整' -Reasons $reasons -Hints @(
        '按 apps\backend\README.md 步骤三补齐 SECRET_KEY 与 DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT',
        'SECRET_KEY 可用 python -c "import secrets; print(secrets.token_urlsafe(50))" 生成（不要沿用模板占位值）',
        '模板见 apps\backend\.env.example（与根 .env.example 同步，42 个生效变量；脚本不修改模板）'
    )
}

$dbName = [string]$dotenv['DB_NAME']
$dbUser = [string]$dotenv['DB_USER']
$dbPass = [string]$dotenv['DB_PASSWORD']
$dbHost = [string]$dotenv['DB_HOST']
$dbPortStr = [string]$dotenv['DB_PORT']

if ($dbName -notmatch '^[A-Za-z0-9_]+$') {
    Stop-Hxg -Title 'DB_NAME 含不安全字符' -Reasons @("仅允许字母/数字/下划线，当前值长度 $($dbName.Length)") `
        -Hints @('修改 apps\backend\.env 中的 DB_NAME')
}
if ($dbPortStr -notmatch '^\d+$' -or [int]$dbPortStr -lt 1 -or [int]$dbPortStr -gt 65535) {
    Stop-Hxg -Title 'DB_PORT 非法' -Reasons @("DB_PORT='$dbPortStr'，应为 1-65535 的整数")
}
$dbPort = [int]$dbPortStr
Write-Ok "apps\backend\.env 必填项齐全（DB_NAME=$dbName, DB_HOST=$dbHost, DB_PORT=$dbPort, DB_USER=$dbUser, SECRET_KEY/密码已隐藏）"

# ---------------------------------------------------------------------------
# 5. 基础设施：PostgreSQL + Redis
#    先检测 Docker Desktop / WSL2（不自动安装 Docker）；
#    Docker 可用（auto/docker）→ compose 起 postgres:14 + redis:5，数据卷/镜像存储在 D 盘；
#    不可用或 -DbMode native → 原生 PowerShell 路径（PG 服务/权限提示/pg_ctl 备选 + Redis 检测说明）。
# ---------------------------------------------------------------------------
Write-Step '准备基础设施（PostgreSQL + Redis）'

$docker = Get-DockerAvailability

if ($docker.Cli -and (-not $docker.CliFromPath)) {
    Write-Info ("Docker CLI 不在系统 PATH（检测到: " + $docker.Cli + "）；已在本次脚本进程内临时前置 PATH: " + $docker.CliBinDir + "（不改系统 PATH）")
}
$cliTxt = if ($docker.Cli) { '已安装' } else { '未安装' }
$deskTxt = if ($docker.DesktopExe) { '已安装' } else { '未安装' }
$daemonTxt = if ($docker.DaemonOk) { '可用' } else { '不可用' }
$composeTxt = if ($docker.ComposeOk) { '可用' } else { '不可用' }
$wslTxt = if (-not $docker.WslCli) { '未安装' } elseif ($docker.WslOk) { '可用' } else { '不可用' }
Write-Info ("Docker 检测: docker CLI=$cliTxt | Docker Desktop=$deskTxt | daemon=$daemonTxt | compose=$composeTxt | WSL=$wslTxt")
if ($docker.Cli) { Write-Info ("Docker CLI 路径: " + $docker.Cli) }
if ($docker.DesktopExe) { Write-Info ("Docker Desktop 路径: " + $docker.DesktopExe) }

$dockerUsable = ($docker.Cli -and $docker.DaemonOk -and $docker.ComposeOk)

# 已安装 Docker CLI + Docker Desktop 且 WSL 可用，但 daemon 未就绪：
# 通过 explorer.exe 以 Shell 方式脱离当前终端会话启动 Docker Desktop 并等待 daemon 就绪
# （不安装 Docker、不改系统 PATH、不改 Docker Desktop 设置）。
$dockerStartAttempted = $false
$dockerStartErr = ''
if ((-not $dockerUsable) -and ($DbMode -ne 'native') -and $docker.Cli -and $docker.WslOk) {
    if ($docker.DesktopExe) {
        $dockerStartAttempted = $true
        $cliForProbe = $docker.Cli
        Write-Info 'Docker daemon 未就绪，尝试启动 Docker Desktop（explorer.exe 脱离当前终端会话，关闭终端不会带走它）...'
        if (-not (Start-DockerDesktopDetached -DesktopExe $docker.DesktopExe)) {
            $dockerStartErr = '调用 explorer.exe 启动 Docker Desktop 失败'
        } else {
            $daemonReady = $false
            for ($i = 0; $i -lt 90; $i++) {
                & $cliForProbe info --format '{{.ServerVersion}}' 2>$null | Out-Null
                if ($LASTEXITCODE -eq 0) { $daemonReady = $true; break }
                Start-Sleep -Seconds 2
            }
            if ($daemonReady) {
                $docker.DaemonOk = $true
                & $cliForProbe compose version 2>$null | Out-Null
                $docker.ComposeOk = ($LASTEXITCODE -eq 0)
                Write-Ok 'Docker daemon 已就绪'
            } else {
                $dockerStartErr = '等待 Docker daemon 就绪超时（180 秒）'
            }
        }
        if ($dockerStartErr) { Write-WarnLine ("Docker Desktop 启动/就绪失败: " + $dockerStartErr) }
    } else {
        $dockerStartErr = '检测到 docker CLI，但未找到 Docker Desktop.exe，无法自动启动'
        Write-WarnLine $dockerStartErr
    }
    $daemonTxt = if ($docker.DaemonOk) { '可用' } else { '不可用' }
    $composeTxt = if ($docker.ComposeOk) { '可用' } else { '不可用' }
    $dockerUsable = ($docker.Cli -and $docker.DaemonOk -and $docker.ComposeOk)
    if ($dockerStartAttempted) { Write-Info ("Docker 检测（启动尝试后）: daemon=$daemonTxt | compose=$composeTxt") }
}

$effectiveMode = 'native'
if ($DbMode -eq 'native') {
    $effectiveMode = 'native'
    Write-Info '运行方式: 原生 PowerShell 路径（-DbMode native）'
    if ($UsePgCtl) { Write-Info '已指定 -UsePgCtl（原生路径生效）' }
} elseif ($DbMode -eq 'docker') {
    if (-not $dockerUsable) {
        $reasons = @(
            "docker CLI: $cliTxt；Docker Desktop: $deskTxt；daemon: $daemonTxt；compose: $composeTxt；WSL: $wslTxt"
        )
        if ($docker.Cli -and (-not $docker.CliFromPath)) { $reasons += ("Docker CLI 路径: " + $docker.Cli + "（不在系统 PATH，已在脚本进程内临时前置）") }
        if ($dockerStartErr) { $reasons += ("启动尝试: " + $dockerStartErr) }
        Stop-Hxg -Title '无法使用 Docker 路径（-DbMode docker）' -Reasons $reasons -Hints @(
            '本脚本不会自动安装 Docker Desktop / WSL2；请手动安装 Docker Desktop（WSL2 后端）。脚本已尝试通过 explorer.exe 脱离终端启动已安装的 Docker Desktop 并等待 180 秒',
            '若 Docker Desktop 未运行：先手动启动并待 daemon 就绪后重跑本脚本；查看 Docker Desktop 日志定位启动失败原因',
            '或改用原生路径: 去掉 -DbMode docker，或加 -DbMode native（需要本机 PostgreSQL 服务，普通权限用管理员或 -UsePgCtl 备选）'
        )
    }
    $effectiveMode = 'docker'
} else {
    if ($dockerUsable) {
        $effectiveMode = 'docker'
        Write-Info '运行方式: Docker Compose 起 PostgreSQL + Redis（Django 后端仍在本机 Python 3.11 原生运行）'
    } else {
        $effectiveMode = 'native'
        Write-WarnLine '未检测到可用的 Docker Desktop + WSL2；脚本不会自动安装 Docker，将提示并回退到原生 PowerShell 路径。'
        if ($dockerStartErr) { Write-Info ("Docker 自动启动/就绪未成功: " + $dockerStartErr) }
        Write-Info '若要使用 Docker 路径: 手动安装并启动 Docker Desktop（WSL2 后端）后重跑本脚本（auto 模式会自动启用 compose）'
        Write-Info '当前回退原生路径: PostgreSQL 走本机服务（普通权限需管理员 Start-Service 或 -UsePgCtl 备选），Redis 仅检测不安装'
    }
}

$pgBinDir = $null
if ($effectiveMode -eq 'docker') {
    if ($UsePgCtl) { Write-WarnLine '已指定 -UsePgCtl，但当前为 Docker 路径，该开关被忽略（仅原生路径生效）' }

    if ([string]::IsNullOrWhiteSpace($DataRoot)) { $DataRoot = 'D:\hxg-docker-data' }
    $DataRoot = [System.IO.Path]::GetFullPath($DataRoot)
    if ($DataRoot -notmatch '^[Dd]:\\') {
        Stop-Hxg -Title 'Docker 数据卷目录必须位于 D 盘' `
            -Reasons @("-DataRoot = $DataRoot") `
            -Hints @('用 -DataRoot D:\hxg-docker-data 指定 D 盘目录（HXG-8 要求容器数据卷与镜像存储放 D 盘）')
    }

    $pgDataOnD = Join-Path $DataRoot 'postgres'
    $redisDataOnD = Join-Path $DataRoot 'redis'
    foreach ($d in @($pgDataOnD, $redisDataOnD)) {
        if (-not (Test-Path -LiteralPath $d)) {
            New-Item -ItemType Directory -Path $d -Force | Out-Null
        }
    }
    Write-Ok "Docker 容器数据卷宿主目录（D 盘）: $pgDataOnD ; $redisDataOnD"

    $imgLocs = @(Get-DockerImageLocationCandidates)
    $imgOnNonD = @()
    $imgConfirmed = $null
    foreach ($loc in $imgLocs) {
        $val = [string]$loc.Value
        if ($val -match '^[A-Za-z]:[\\/]') {
            if ($val -match '^[Dd]:[\\/]') {
                if ($null -eq $imgConfirmed) { $imgConfirmed = $loc }
            } else {
                $imgOnNonD += ($loc.Source + ' -> ' + $loc.Name + '=' + $val)
            }
        }
    }
    if ($imgOnNonD.Count -gt 0 -and (-not $SkipImageRootCheck)) {
        Stop-Hxg -Title 'Docker 镜像存储位置不在 D 盘' -Reasons $imgOnNonD -Hints @(
            '打开 Docker Desktop -> Settings -> Resources -> Advanced -> Disk image location，改到 D 盘（例如 D:\Docker\wsl），Apply & restart 后重跑',
            '脚本不会自动修改 Docker Desktop 设置；确需临时跳过检查可加 -SkipImageRootCheck'
        )
    } elseif ($imgConfirmed) {
        Write-Ok ("已从实际配置确认 Docker 镜像/数据盘存储位置在 D 盘: " + $imgConfirmed.Value + "（来源: " + $imgConfirmed.Source + "）")
        if ($imgConfirmed.Vhdx) { Write-Info ("数据盘 vhdx 已存在: " + $imgConfirmed.Vhdx) }
    } else {
        Write-WarnLine '未能从 Docker Desktop 实际配置自动确认镜像存储位置在 D 盘（已检查 settings-store.json/settings.json、backend 日志 wslDataFolder、WSL Lxss 注册表 + docker_data.vhdx）。'
        Write-Info '请人工确认: Docker Desktop -> Settings -> Resources -> Advanced -> Disk image location 指向 D 盘（如 D:\Docker\wsl）。'
        Write-Info '脚本只检测与提示，不自动修改 Docker Desktop 设置。'
    }

    $composePath = Find-ComposeFile -Explicit $ComposeFile -ScriptDir $PSScriptRoot -RepoRoot $RepoRoot
    if (-not $composePath) {
        Stop-Hxg -Title '找不到 docker-compose.hxg.yml' `
            -Reasons @("未在 脚本目录 / $RepoRoot\infra / $RepoRoot\scripts 找到") `
            -Hints @('用 -ComposeFile 指定 compose 文件路径（草案位于脚本同目录）')
    }
    Write-Info "Compose 文件: $composePath"

    # 端口占用预检：若占用者正是本 compose 项目已启动的 hxg-postgres / hxg-redis 容器，
    # 则不算冲突（由后续 docker compose up -d 幂等复用）；否则报冲突。
    $ownPgRunning = $false
    $ownRedisRunning = $false
    $pgStateOut = & $docker.Cli inspect --format '{{.State.Running}}' hxg-postgres 2>$null
    if ($pgStateOut -and ([string]$pgStateOut).Trim() -eq 'true') { $ownPgRunning = $true }
    $redisStateOut = & $docker.Cli inspect --format '{{.State.Running}}' hxg-redis 2>$null
    if ($redisStateOut -and ([string]$redisStateOut).Trim() -eq 'true') { $ownRedisRunning = $true }

    if ((Test-TcpPort -TargetHost '127.0.0.1' -TargetPort $dbPort -TimeoutMs 800) -and (-not $ownPgRunning)) {
        Stop-Hxg -Title "端口 $dbPort 已被占用，Docker PostgreSQL 无法绑定" `
            -Reasons @("127.0.0.1:$dbPort 已有进程监听（可能是本机原生 PostgreSQL 服务已在运行）") `
            -Hints @(
                "先停止占用 $dbPort 的原生服务（管理员: Stop-Service postgresql-x64-14），或改用 -DbMode native 复用现有 PostgreSQL",
                '或修改 apps\backend\.env 的 DB_PORT 后重试（compose 会按该端口映射）'
            )
    } elseif ($ownPgRunning -and (Test-TcpPort -TargetHost '127.0.0.1' -TargetPort $dbPort -TimeoutMs 800)) {
        Write-Info '检测到本项目已有运行中的 hxg-postgres 容器占用该端口，将复用（docker compose up -d 幂等）'
    }
    if ((Test-TcpPort -TargetHost '127.0.0.1' -TargetPort 6379 -TimeoutMs 800) -and (-not $ownRedisRunning)) {
        Stop-Hxg -Title '端口 6379 已被占用，Docker Redis 无法绑定' `
            -Reasons @('127.0.0.1:6379 已有进程监听') `
            -Hints @('停止占用 6379 的进程（原生 Redis 等）后重试')
    } elseif ($ownRedisRunning -and (Test-TcpPort -TargetHost '127.0.0.1' -TargetPort 6379 -TimeoutMs 800)) {
        Write-Info '检测到本项目已有运行中的 hxg-redis 容器占用该端口，将复用（docker compose up -d 幂等）'
    }

    # HXG_DATA_ROOT 只在脚本进程内传给 compose；DB_* 由 compose 通过 --env-file 读取 apps\backend\.env，不写任何文件
    $env:HXG_DATA_ROOT = $DataRoot
    Write-Info "执行: docker compose -f `"$composePath`" -p hxg-infra --env-file `"$EnvPath`" up -d"
    $upOut = & $docker.Cli compose -f $composePath -p hxg-infra --env-file $EnvPath up -d 2>&1
    $upRc = $LASTEXITCODE
    foreach ($line in @($upOut)) {
        if ($null -ne $line) {
            $t = ([string]$line).Trim()
            if ($t) { Write-Info $t }
        }
    }
    if ($upRc -ne 0) {
        Stop-Hxg -Title 'docker compose up -d 失败' -Reasons @("退出码 $upRc") -Hints @(
            "查看日志: docker compose -f `"$composePath`" -p hxg-infra logs --tail 50",
            '确认 Docker Desktop 已启动且 WSL2 后端正常（docker info / docker compose version）',
            '确认 apps\backend\.env 的 DB_NAME/DB_USER/DB_PASSWORD/DB_PORT 有效（compose 通过 --env-file 读取）',
            '首次拉起需拉取 postgres:14 / redis:5 镜像；若拉取卡住可重试（Docker 会复用已下载层）；镜像存储位置须在 D 盘'
        )
    }

    # 端口映射/容器 running 可能早于数据库初始化完成（实测：刚 Started 时 psql 会连接失败），
    # 先等 compose healthcheck 变为 healthy 再探测端口与连库。
    $pgHealthy = $false
    for ($i = 0; $i -lt 60; $i++) {
        $healthOut = & $docker.Cli inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' hxg-postgres 2>$null
        if ($healthOut -and ([string]$healthOut).Trim() -eq 'healthy') { $pgHealthy = $true; break }
        Start-Sleep -Milliseconds 1000
    }
    if (-not $pgHealthy) {
        Stop-Hxg -Title 'Docker PostgreSQL 容器未在 60 秒内变为 healthy' `
            -Reasons @('容器可能仍在初始化或初始化失败（首次初始化需在 D 盘写入数据文件）') `
            -Hints @(
                "查看状态: docker compose -f `"$composePath`" -p hxg-infra ps",
                "查看日志: docker compose -f `"$composePath`" -p hxg-infra logs --tail 80 postgres",
                "检查 D 盘数据目录权限/可写性: $pgDataOnD（Docker Desktop 需能访问 D 盘）"
            )
    }
    Write-Ok 'Docker PostgreSQL 容器 healthcheck=healthy'

    $pgReady = $false
    for ($i = 0; $i -lt 30; $i++) {
        if (Test-TcpPort -TargetHost '127.0.0.1' -TargetPort $dbPort -TimeoutMs 1000) { $pgReady = $true; break }
        Start-Sleep -Milliseconds 1000
    }
    if (-not $pgReady) {
        Stop-Hxg -Title "Docker PostgreSQL 端口 $dbPort 在 30 秒内未就绪" `
            -Reasons @('容器 healthy 但宿主机端口映射未生效') `
            -Hints @(
                "查看状态: docker compose -f `"$composePath`" -p hxg-infra ps",
                "确认 Docker Desktop 端口转发正常、无其他进程占用 $dbPort",
                "检查 D 盘数据目录权限/可写性: $pgDataOnD（Docker Desktop 需能访问 D 盘）"
            )
    }
    Write-Ok "Docker PostgreSQL 已监听 $dbHost`:$dbPort"

    $redisReady = $false
    for ($i = 0; $i -lt 20; $i++) {
        $redisHealth = & $docker.Cli inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' hxg-redis 2>$null
        if (($redisHealth -and ([string]$redisHealth).Trim() -eq 'healthy') -and (Test-TcpPort -TargetHost '127.0.0.1' -TargetPort 6379 -TimeoutMs 800)) { $redisReady = $true; break }
        Start-Sleep -Milliseconds 500
    }
    if ($redisReady) {
        Write-Ok 'Docker Redis 已监听 127.0.0.1:6379（healthcheck=healthy，Celery worker/beat 可用）'
        Write-Info '本脚本不自动启动 Celery；需要定时任务时按 apps\backend\README.md 步骤八另开终端启动 worker(--pool=solo) 与 beat。'
    } elseif ($RequireRedis) {
        Stop-Hxg -Title 'Docker Redis 未就绪（已指定 -RequireRedis）' -Reasons @('容器 healthcheck 未通过或 127.0.0.1:6379 10 秒内不可达') -Hints @(
            "查看日志: docker compose -f `"$composePath`" -p hxg-infra logs --tail 50 redis",
            '确认 6379 端口未被其他进程占用'
        )
    } else {
        Write-WarnLine 'Docker Redis 暂未就绪；runserver 可继续，Celery 需要 Redis 就绪（查看 docker compose logs redis）'
    }
    Write-Info "停止容器（保留 D 盘数据）: docker compose -f `"$composePath`" -p hxg-infra --env-file `"$EnvPath`" down"
} else {
    # ------------------------- 原生 PowerShell 路径 -------------------------
    $svcList = @(Get-Service -Name 'postgresql*' -ErrorAction SilentlyContinue)
    $pgSvc = $svcList | Where-Object { $_.Status -eq 'Running' } | Select-Object -First 1
    $svcRunning = ($null -ne $pgSvc)
    if (-not $svcRunning) { $pgSvc = $svcList | Select-Object -First 1 }

    $pgBinDir = Find-PgBinDir -ServiceName $(if ($pgSvc) { $pgSvc.Name } else { '' })
    $pgCtlPath = if ($pgBinDir) { Join-Path $pgBinDir 'pg_ctl.exe' } else { $null }
    $pgDataDir = if ($pgBinDir) { Join-Path (Split-Path -Parent $pgBinDir) 'data' } else { $null }
    $pgCtlManual = if ($pgCtlPath) { "& '$pgCtlPath' start -D '$pgDataDir' -l `"`$env:TEMP\hxg-pg.log`"" } else { "& 'C:\Program Files\PostgreSQL\14\bin\pg_ctl.exe' start -D 'C:\Program Files\PostgreSQL\14\data' -l `"`$env:TEMP\hxg-pg.log`"" }
    $svcNameForHint = if ($pgSvc) { $pgSvc.Name } else { 'postgresql-x64-14' }

    $localHosts = @('localhost', '127.0.0.1', '::1')
    $pgAlreadyListening = $false
    if ($localHosts -contains $dbHost) {
        $pgAlreadyListening = Test-TcpPort -TargetHost '127.0.0.1' -TargetPort $dbPort -TimeoutMs 800
    }

    if ($pgAlreadyListening) {
        Write-Ok "PostgreSQL 已在监听 $dbHost`:$dbPort（已有实例在运行，跳过服务/pg_ctl 启动）"
    } elseif ($svcRunning) {
        Write-Ok "PostgreSQL 服务 $($pgSvc.Name) 已在运行"
    } elseif ($UsePgCtl) {
        if (Test-IsAdmin) {
            Stop-Hxg -Title '-UsePgCtl 不能在管理员终端运行' `
                -Reasons @('PostgreSQL 在 Windows 上拒绝以管理员权限启动服务进程，pg_ctl 会直接退出') `
                -Hints @(
                    '请在普通（非管理员）PowerShell 中重新运行本脚本并保留 -UsePgCtl',
                    "或在管理员终端改用方案 A: Start-Service $svcNameForHint"
                )
        }
        if (-not $pgCtlPath -or -not (Test-Path -LiteralPath $pgCtlPath) -or -not $pgDataDir -or -not (Test-Path -LiteralPath $pgDataDir)) {
            Stop-Hxg -Title '找不到 pg_ctl.exe 或 PostgreSQL 数据目录' `
                -Reasons @("pg_ctl: $pgCtlPath", "data: $pgDataDir") `
                -Hints @('确认已安装 PostgreSQL 14（默认 C:\Program Files\PostgreSQL\14）', '或使用管理员终端 Start-Service 方案')
        }
        $pgLogPath = Join-Path $env:TEMP 'hxg-pg.log'
        Write-Info "执行: & '$pgCtlPath' start -D '$pgDataDir' -l '$pgLogPath' -w"
        # 用独立隐藏窗口启动 pg_ctl/postgres，避免 postgres 继承当前脚本的 stdout/stderr 管道：
        # 否则在 CI/管道重定向（如 | Tee-Object）下，postgres 长期持有管道写端导致上游命令无法结束。
        # 注意：不能用 Start-Process -Wait（它会等待 postgres 子孙进程，永远不返回），只等待 pg_ctl 本身退出。
        $pgCtlProc = Start-Process -FilePath $pgCtlPath -ArgumentList @('start', '-D', "`"$pgDataDir`"", '-l', "`"$pgLogPath`"", '-w') -WindowStyle Hidden -PassThru
        $pgCtlProc.WaitForExit()
        $pgCtlRc = $pgCtlProc.ExitCode
        if ($pgCtlRc -ne 0) {
            Stop-Hxg -Title 'pg_ctl 启动 PostgreSQL 失败' `
                -Reasons @("退出码 $pgCtlRc", "日志文件: $pgLogPath") `
                -Hints @(
                    "查看日志: Get-Content `"$pgLogPath`" -Tail 30",
                    "确认当前普通用户对数据目录有权限: $pgDataDir",
                    '若日志提示 already running，先检查端口 5432 是否已可用（可能已有实例在运行）',
                    "停止该实例: & '$pgCtlPath' stop -D '$pgDataDir'"
                )
        }
        Write-Ok "已通过 pg_ctl 启动 PostgreSQL（停止命令: & '$pgCtlPath' stop -D '$pgDataDir'）"
    } elseif (-not $pgSvc) {
        Stop-Hxg -Title '未找到 PostgreSQL Windows 服务（postgresql*）' `
            -Reasons @('Get-Service postgresql* 为空') `
            -Hints @(
                '确认已安装 PostgreSQL 14（必需，不能用 SQLite 代替）',
                "或在普通终端用 pg_ctl 备选启动: $pgCtlManual",
                '或手动安装 Docker Desktop（WSL2）后用 -DbMode docker，由 compose 起 PostgreSQL + Redis（脚本不自动安装 Docker）'
            )
    } elseif (Test-IsAdmin) {
        Write-Info "当前终端为管理员权限，执行 Start-Service $($pgSvc.Name) ..."
        $startErr = $null
        try {
            Start-Service -Name $pgSvc.Name -ErrorAction Stop
        } catch {
            $startErr = $_.Exception.Message
        }
        $pgSvc.Refresh()
        if ($null -ne $startErr -or $pgSvc.Status -ne 'Running') {
            $reasonList = @(
                "服务状态: Status=$($pgSvc.Status), StartType=$($pgSvc.StartType)",
                "Start-Service 报错: $startErr"
            )
            Stop-Hxg -Title "无法启动 PostgreSQL 服务 $($pgSvc.Name)" -Reasons $reasonList -Hints @(
                "若 StartType=Disabled：管理员执行 Set-Service -Name $($pgSvc.Name) -StartupType Manual 后重试（本脚本不自动修改服务配置）",
                '或在普通（非管理员）终端改用 pg_ctl 备选: 重新运行本脚本并加 -UsePgCtl',
                "手动 pg_ctl 备选（普通终端）: $pgCtlManual"
            )
        }
        Write-Ok "PostgreSQL 服务 $($pgSvc.Name) 已启动"
    } else {
        $st = $pgSvc.Status
        $stType = $pgSvc.StartType
        $reasons = @("服务 $($pgSvc.Name) 当前 Status=$st, StartType=$stType；普通权限 Start-Service 会失败")
        $hints = @()
        if ($stType -eq 'Disabled') {
            $hints += "该服务启动类型为 Disabled；管理员需先执行 Set-Service -Name $($pgSvc.Name) -StartupType Manual（本脚本不自动改服务配置）"
        }
        $hints += "方案 A（管理员）: 右键 Windows PowerShell -> 以管理员身份运行，执行 Start-Service $($pgSvc.Name)（或直接以管理员重跑本脚本）"
        $hints += "方案 B（pg_ctl 备选，普通终端）: 重新运行本脚本并加 -UsePgCtl"
        $hints += "手动 pg_ctl 备选（普通终端，注意不要用管理员运行）: $pgCtlManual"
        $hints += '方案 C（Docker）: 安装并启动 Docker Desktop（WSL2）后用 -DbMode docker，由 compose 起 PostgreSQL + Redis（脚本不自动安装 Docker）'
        Stop-Hxg -Title "PostgreSQL 服务 $($pgSvc.Name) 未启动，且当前终端不是管理员权限" -Reasons $reasons -Hints $hints
    }

    if ($localHosts -contains $dbHost) {
        if (-not $pgAlreadyListening) {
            $pgReachable = $false
            for ($i = 0; $i -lt 15; $i++) {
                if (Test-TcpPort -TargetHost '127.0.0.1' -TargetPort $dbPort -TimeoutMs 1000) {
                    $pgReachable = $true
                    break
                }
                Start-Sleep -Milliseconds 1000
            }
            if (-not $pgReachable) {
                Stop-Hxg -Title "PostgreSQL 端口 $dbPort 未监听" `
                    -Reasons @("服务状态已检查，但 127.0.0.1:$dbPort 在 15 秒内不可达") `
                    -Hints @(
                        "确认 .env 的 DB_HOST=$dbHost / DB_PORT=$dbPort 与服务端一致",
                        "查看 PostgreSQL 日志或服务状态: Get-Service $svcNameForHint",
                        '若刚用 pg_ctl 启动，检查 pg 日志（%TEMP%\hxg-pg.log）'
                    )
            }
        }
        Write-Ok "PostgreSQL 已监听 $dbHost`:$dbPort"
    } else {
        Write-WarnLine "DB_HOST=$dbHost 非本机地址，跳过本地端口探测"
    }

    # 原生路径的 Redis：只检测与说明，不安装
    $redisReachable = Test-TcpPort -TargetHost '127.0.0.1' -TargetPort 6379 -TimeoutMs 2000
    if ($redisReachable) {
        Write-Ok 'Redis 127.0.0.1:6379 可达（Celery worker/beat 可用）'
    } else {
        $redisMsg = 'Redis 未运行或未安装（127.0.0.1:6379 不可达）'
        if ($RequireRedis) {
            Stop-Hxg -Title $redisMsg -Reasons @('已指定 -RequireRedis') -Hints @(
                '原生路径下脚本不安装 Redis；Redis 5.x 为 Celery broker/result backend 必需（redis://localhost:6379/0）',
                '可自行安装 Memurai / WSL / Redis Windows 移植版并启动（redis-cli ping 返回 PONG）',
                '或安装 Docker Desktop（WSL2）后使用 -DbMode docker，由 compose 同时起 PostgreSQL + Redis（脚本不自动安装 Docker）',
                '如只需要 HTTP API（runserver），去掉 -RequireRedis 重新运行'
            )
        }
        Write-WarnLine $redisMsg
        Write-Info '口径说明:'
        Write-Info '  - runserver / HTTP API: Redis 非必需，本脚本继续启动 API'
        Write-Info '  - Celery worker/beat 与定时任务: Redis 必需；未启动时 Celery 会反复打印连接失败并重试'
        Write-Info '  - 原生路径下脚本不安装 Redis；需要定时任务时请自行安装启动 Redis（redis-cli ping 应返回 PONG），'
        Write-Info '    或安装 Docker Desktop 后走 compose 路径；再按 apps\backend\README.md 步骤八启动 Celery（worker 需 --pool=solo）。'
    }
}

# ---------------------------------------------------------------------------
# 6. 数据库存在性检查 + manage.py check + migrate
# ---------------------------------------------------------------------------
Write-Step '数据库检查与迁移'

$psqlCmd = Get-Command psql -ErrorAction SilentlyContinue
$psqlExe = $null
if ($psqlCmd) { $psqlExe = $psqlCmd.Source }
elseif ($pgBinDir -and (Test-Path -LiteralPath (Join-Path $pgBinDir 'psql.exe'))) { $psqlExe = Join-Path $pgBinDir 'psql.exe' }

if (-not $psqlExe) {
    if ($effectiveMode -eq 'docker') {
        Write-WarnLine '未找到 psql.exe，跳过数据库存在性检查（Docker PostgreSQL 已由 POSTGRES_DB 自动建库），直接执行 migrate'
    } else {
        Write-WarnLine '未找到 psql.exe，跳过“数据库不存在时自动创建”，直接执行 migrate（数据库不存在时会失败并提示）'
    }
} else {
    # psql 使用 host 连接：localhost/::1 归一到 127.0.0.1，避免 Windows 下 localhost 优先解析到 ::1 造成连接波动
    $psqlHost = $dbHost
    if ($psqlHost -in @('localhost', '::1')) { $psqlHost = '127.0.0.1' }
    # PGPASSWORD 仅在本脚本进程内临时存在，并在 finally 中清除；不打印密码
    $env:PGPASSWORD = $dbPass
    try {
        $existsOut = $null
        $existsRc = 1
        for ($attempt = 0; $attempt -lt 10; $attempt++) {
            $existsOut = & $psqlExe -X -q -t -A -h $psqlHost -p $dbPort -U $dbUser -d postgres -c "SELECT 1 FROM pg_database WHERE datname = '$dbName'" 2>$null
            $existsRc = $LASTEXITCODE
            if ($existsRc -eq 0) { break }
            Start-Sleep -Milliseconds 1500
        }
        if ($existsRc -ne 0) {
            Stop-Hxg -Title '连接 PostgreSQL 失败（psql 查询数据库列表）' -Reasons @("psql 退出码 $existsRc（已重试 10 次）") -Hints @(
                '确认 apps\backend\.env 的 DB_USER/DB_PASSWORD/DB_HOST/DB_PORT 正确',
                '确认 PostgreSQL 已启动且端口可达（Docker 路径可查 docker compose ps / logs）',
                "可手动验证（会提示输入密码）: psql -h $psqlHost -p $dbPort -U $dbUser -d postgres -c `"SELECT 1`""
            )
        }
        $existsVal = ''
        if ($existsOut) {
            $existsVal = (($existsOut | ForEach-Object { [string]$_ }) -join "`n").Trim()
        }
        if ($existsVal -ne '1') {
            Write-Info "数据库 $dbName 不存在，执行创建..."
            & $psqlExe -X -q -v ON_ERROR_STOP=1 -h $psqlHost -p $dbPort -U $dbUser -d postgres -c "CREATE DATABASE `"$dbName`""
            if ($LASTEXITCODE -ne 0) {
                Stop-Hxg -Title "创建数据库 $dbName 失败" -Reasons @("psql 退出码 $LASTEXITCODE") -Hints @(
                    "确认 DB_USER=$dbUser 有 CREATEDB 权限",
                    "或手动执行: psql -U postgres -c `"CREATE DATABASE $dbName;`""
                )
            }
            Write-Ok "已创建数据库 $dbName"
        } else {
            Write-Ok "数据库 $dbName 已存在"
        }
    } finally {
        Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    }
}

Invoke-Manage -ManageArgs @('check') -FailTitle 'manage.py check 失败' -FailHints @(
    '检查 apps\backend\.env 的 DB_* 是否与服务端一致，且数据库已创建',
    '确认虚拟环境 Python 为 3.11 且依赖完整（可加 -ForceDeps 重跑）',
    '若报 ModuleNotFoundError: No module named ''requests''，说明依赖未装全',
    'Docker 路径可先看 docker compose ps / logs；原生路径确认 PostgreSQL 服务已运行'
)

Invoke-Manage -ManageArgs @('migrate', '--noinput') -FailTitle 'manage.py migrate 失败' -FailHints @(
    '不要执行 makemigrations；迁移文件已入库',
    '若出现 SQLite/TRUNCATE 相关报错，说明连到了 SQLite，检查 .env 的 DB_* 是否为空',
    '数据库必须是 PostgreSQL 14.x'
)

Invoke-Manage -ManageArgs @('migrate', '--check') -FailTitle '存在未应用的迁移（migrate --check 退出码非 0）' -FailHints @(
    '重新执行 migrate 后再运行本脚本'
)
Write-Ok '迁移已是最新'

# ---------------------------------------------------------------------------
# 7. 种子数据：调用独立脚本 scripts\seed-hxg.ps1（可重复执行）
# ---------------------------------------------------------------------------
Write-Step '写入种子数据'

if ($SkipSeed) {
    Write-Info '已指定 -SkipSeed，跳过种子数据步骤'
} else {
    $seedScript = $null
    $seedCandidates = @()
    if ($PSScriptRoot) { $seedCandidates += (Join-Path $PSScriptRoot 'seed-hxg.ps1') }
    if ($RepoRoot) { $seedCandidates += (Join-Path (Join-Path $RepoRoot 'scripts') 'seed-hxg.ps1') }
    foreach ($c in $seedCandidates) {
        if ($c -and (Test-Path -LiteralPath $c)) { $seedScript = [System.IO.Path]::GetFullPath($c); break }
    }
    if (-not $seedScript) {
        Stop-Hxg -Title '找不到种子脚本 scripts\seed-hxg.ps1' `
            -Reasons @('未在 脚本目录 或 <RepoRoot>\scripts 找到 seed-hxg.ps1') `
            -Hints @('确认 scripts\seed-hxg.ps1 已随仓库检出（种子入口说明见 README）', '或使用 -SkipSeed 跳过种子步骤')
    }
    Write-Info ("调用种子脚本: " + $seedScript)
    $seedArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $seedScript, '-RepoRoot', $RepoRoot, '-VenvDir', $VenvDir, '-ChildId', [string]$ChildId)
    & powershell @seedArgs
    if ($LASTEXITCODE -ne 0) {
        Stop-Hxg -Title '种子脚本执行失败（scripts\seed-hxg.ps1）' `
            -Reasons @("退出码 $LASTEXITCODE") `
            -Hints @(
                '查看上方输出定位失败命令（create_test_coupons 或 create_test_data）',
                '确认迁移已完成（上一步）且 apps\backend\.env 的 DB_* 正确',
                '可单独重跑: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\seed-hxg.ps1 -RepoRoot <repo>'
            )
    }
}

# ---------------------------------------------------------------------------
# 8. 启动 runserver（RUNNING_MAIN=true 只注入该子进程环境）
# ---------------------------------------------------------------------------
if ($SkipRunserver) {
    Write-Host ''
    Write-Ok '已完成预检/迁移/种子；已指定 -SkipRunserver，未启动 runserver（退出码 0）'
    exit 0
}

Write-Step '启动 Django 开发服务器'

if (Test-TcpPort -TargetHost '127.0.0.1' -TargetPort $Port -TimeoutMs 800) {
    Stop-Hxg -Title "端口 $Port 已被占用" -Reasons @("127.0.0.1:$Port 已有进程监听") -Hints @(
        "换端口: .\start-hxg.ps1 -Port 8001",
        "或先结束占用 $Port 的进程"
    )
}

if ($userRm -or $machineRm) {
    Write-WarnLine '再次提醒: 本机存在永久 RUNNING_MAIN，脚本不会修改它；建议按上文命令手动清理。'
}
Write-Info 'RUNNING_MAIN=true 仅通过 ProcessStartInfo 注入本次 runserver 子进程，'
Write-Info '不写用户/系统环境变量、不改 .env；脚本父进程内 RUNNING_MAIN 已清除。'

$runserverUrl = "http://127.0.0.1:$Port/"
Write-Info "访问地址: $runserverUrl    管理后台: ${runserverUrl}admin/"
Write-Info '按 Ctrl+C 结束。'

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $VenvPython
$psi.Arguments = "manage.py runserver $BindHost`:$Port"
$psi.WorkingDirectory = $BackendDir
$psi.UseShellExecute = $false
$psi.EnvironmentVariables['RUNNING_MAIN'] = 'true'

$proc = $null
try {
    $proc = [System.Diagnostics.Process]::Start($psi)
    if ($null -eq $proc) {
        Stop-Hxg -Title '无法启动 runserver 子进程' -Reasons @('Process.Start 返回 null')
    }
    $proc.WaitForExit()
} finally {
    if ($proc -and (-not $proc.HasExited)) {
        try { $proc.Kill() } catch { }
    }
}

if ($proc) { exit $proc.ExitCode }
exit 0
