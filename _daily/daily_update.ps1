<#
.SYNOPSIS
    DWGC 无线体感游戏摇杆系统 —— 每日进展巡检与 GitHub 同步

.DESCRIPTION
    供每天 22:00 的定时任务调用。只做机械活：找出「今天到底有没有新东西」，
    写成快照供 Agent 判断；判断该改哪份文档交给 Agent，不在这里做。

    排除 项目文档/指令/README 之外的自身产物与缓存目录，避免 Agent 更新文档后
    时间戳变化被误判成新进展，形成自我触发的死循环。

.PARAMETER Mode
    scan    生成当日快照，判定有无进展（默认）。退出码 2=有进展，0=无进展
    commit  提交并推送（仅在确认有进展后调用）
    init    首次初始化：建目录、补 .gitignore

.EXAMPLE
    .\daily_update.ps1 scan
    .\daily_update.ps1 commit -Message "2026-12-03 巡检：v0.7 接线表与固件更新"
#>
param(
    [ValidateSet('scan', 'commit', 'init')]
    [string]$Mode = 'scan',
    [string]$Message = ''
)

$ErrorActionPreference = 'Stop'
$Root = 'D:\DWGC'
$Git = 'D:\Tools\Git\cmd\git.exe'
$Daily = Join-Path $Root '_daily'
$LogDir = Join-Path $Daily '日志'
$SnapDir = Join-Path $Daily '快照'
$Inbox = Join-Path $Daily '待归档'

foreach ($d in @($LogDir, $SnapDir, $Inbox)) {
    if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
}

$Now = Get-Date
$Today = $Now.ToString('yyyy-MM-dd')

# 扫描起点取「上一次巡检的快照时间」，而不是今天零点。
# 今天零点会漏掉前一晚 22:00 巡检之后到午夜之间的改动——那段时间没有任何一次扫描覆盖过，
# 第二天再扫时文件时间已落在昨天，这些真实进展就永久丢失。
# 没有历史快照（首次运行或快照被清）时，退回今天零点。
$Since = (Get-Date).Date
$prevSnaps = @()
if (Test-Path -LiteralPath $SnapDir) {
    $prevSnaps = @(Get-ChildItem -LiteralPath $SnapDir -Filter '*.json' -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^\d{4}-\d{2}-\d{2}\.json$' } |
        Sort-Object LastWriteTime -Descending)
}
if ($prevSnaps.Count -gt 0) {
    try {
        $prevSnap = Get-Content -LiteralPath $prevSnaps[0].FullName -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($prevSnap.scanned_at) {
            $prevTime = [datetime]::ParseExact($prevSnap.scanned_at, 'yyyy-MM-dd HH:mm:ss', $null)
            if ($prevTime -lt $Now) { $Since = $prevTime }
        }
    } catch { }
}

# 不算项目进展的路径：只读资料、归档、缓存、构建产物、本机制自身
$ExcludeDirs = @(
    '.git', '_backup', '_download', '_prestudy', '_toolcheck', '_tools',
    '_work_taskbook', '_release', '.qoder', '.workbuddy', '已有资源', '参考文献',
    'firmware\DWGC_Joystick\build', 'host\DWGC_Host\build'
)
$ExcludePatterns = @(
    '^firmware\\_build',
    '^_daily\\日志',
    '^_daily\\快照',
    '^_daily\\[^\\]+\.(ps1|py|md)$',
    # 以下几份是巡检的输出物，改它们不能算「项目进展」，否则次日自我触发
    '^项目配置指令\.md$',
    '^项目数据记录与理论对照\.docx$',
    '^项目问题与解决记录\.docx$',
    '^无线体感游戏摇杆系统-工程方案与指标量化书\.docx$',
    '^docs\\(项目配置指令|项目数据记录与理论对照|项目问题与解决记录|工程方案与指标量化书)',
    '^docs\\代码变更记录\.md$',
    '^docs\\项目状态\.md$',
    '^docs\\接线表\.md$',
    '^README\.md$',
    '^\.gitignore$',
    # Office 打开文档时生成的临时锁文件（~$xxx.docx），内容为空壳，不算进展
    '^~\$'
)

function Get-RelPath([string]$full) {
    return $full.Substring($Root.Length).TrimStart('\')
}

function Test-Excluded([string]$rel) {
    foreach ($d in $ExcludeDirs) {
        if ($rel -eq $d -or $rel.StartsWith($d + '\')) { return $true }
    }
    foreach ($p in $ExcludePatterns) {
        if ($rel -match $p) { return $true }
    }
    return $false
}

# 探测本地代理：GitHub 直连常不通，用户开了代理就自动借用
function Get-WorkingProxy {
    foreach ($port in 10808, 7890, 7897, 1080, 2080) {
        $ok = $false
        try {
            $c = New-Object System.Net.Sockets.TcpClient
            $ok = $c.ConnectAsync('127.0.0.1', $port).Wait(300)
            $c.Close()
        } catch { $ok = $false }
        if ($ok) { return "http://127.0.0.1:$port" }
    }
    return $null
}

function Invoke-Scan {
    $signals = @()
    $inboxItems = @()

    $all = Get-ChildItem -LiteralPath $Root -Recurse -File -Force -ErrorAction SilentlyContinue
    foreach ($f in $all) {
        $rel = Get-RelPath $f.FullName
        if (Test-Excluded $rel) { continue }
        if ($f.LastWriteTime -lt $Since) { continue }

        $isInbox = $rel.StartsWith('_daily\待归档\')
        $item = [pscustomobject]@{
            path     = $rel
            size     = $f.Length
            modified = $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')
            inbox    = $isInbox
        }
        $signals += $item
        if ($isInbox) { $inboxItems += $item }
    }

    $gitInfo = [pscustomobject]@{
        is_repo = $false; branch = ''; dirty_files = 0
        today_commits = 0; has_remote = $false; remote_url = ''; last_commit = ''
    }
    if (Test-Path -LiteralPath (Join-Path $Root '.git')) {
        $gitInfo.is_repo = $true
        try {
            $gitInfo.branch = (& $Git -C $Root rev-parse --abbrev-ref HEAD 2>$null | Out-String).Trim()
            $statusLines = @(& $Git -C $Root status --porcelain 2>$null)
            $dirty = @()
            foreach ($line in $statusLines) {
                if ([string]::IsNullOrWhiteSpace($line)) { continue }
                $p = $line.Substring(3).Trim('"')
                if (-not (Test-Excluded ($p -replace '/', '\'))) { $dirty += $p }
            }
            $gitInfo.dirty_files = $dirty.Count
            $todayCommits = @(& $Git -C $Root log --since "$($Since.ToString('yyyy-MM-dd HH:mm:ss'))" --oneline 2>$null)
            $gitInfo.today_commits = @($todayCommits | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count
            $url = (& $Git -C $Root remote get-url origin 2>$null | Out-String).Trim()
            if ($url) { $gitInfo.has_remote = $true; $gitInfo.remote_url = $url }
            $gitInfo.last_commit = (& $Git -C $Root log -1 --pretty=format:'%h %ad %s' --date=short 2>$null | Out-String).Trim()
        } catch {
            $gitInfo.is_repo = $false
        }
    }

    $hasProgress = ($signals.Count -gt 0) -or ($gitInfo.dirty_files -gt 0)

    $result = [pscustomobject]@{
        date         = $Today
        scanned_at   = $Now.ToString('yyyy-MM-dd HH:mm:ss')
        root         = $Root
        has_progress = $hasProgress
        signal_count = $signals.Count
        inbox_count  = $inboxItems.Count
        signals      = $signals
        git          = $gitInfo
        verdict      = if ($hasProgress) { 'HAS_PROGRESS' } else { 'NO_PROGRESS' }
    }
    $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $SnapDir "$Today.json") -Encoding UTF8

    $lines = @()
    $lines += "巡检日期: $Today"
    $lines += "扫描起点: $($Since.ToString('yyyy-MM-dd HH:mm:ss'))（上一次巡检时间）"
    $lines += "判定: $($result.verdict)"
    $lines += "新增/修改文件: $($signals.Count) 个（其中待归档 $($inboxItems.Count) 个）"
    if ($signals.Count -gt 0) {
        $lines += '--- 文件清单 ---'
        foreach ($s in $signals) {
            $tag = if ($s.inbox) { '[待归档]' } else { '' }
            $lines += ("  {0} {1}  {2} B  {3}" -f $tag, $s.path, $s.size, $s.modified)
        }
    }
    $lines += '--- git ---'
    if ($gitInfo.is_repo) {
        $lines += ("  分支 {0}｜未提交 {1} 个｜区间提交 {2} 个｜远程 {3}" -f $gitInfo.branch, $gitInfo.dirty_files, $gitInfo.today_commits, $(if ($gitInfo.has_remote) { $gitInfo.remote_url } else { '未配置' }))
        if ($gitInfo.last_commit) { $lines += "  最近提交: $($gitInfo.last_commit)" }
    } else {
        $lines += '  不是 git 仓库'
    }
    $summary = $lines -join "`n"
    Write-Output $summary
    Write-Output ''
    Write-Output "快照: $(Join-Path $SnapDir "$Today.json")"

    $logLine = "$($Now.ToString('yyyy-MM-dd HH:mm:ss'))`t$($result.verdict)`t文件 $($signals.Count) 个`t待归档 $($inboxItems.Count) 个`t未提交 $($gitInfo.dirty_files) 个"
    Add-Content -LiteralPath (Join-Path $LogDir '巡检日志.tsv') -Value $logLine -Encoding UTF8

    if (-not $hasProgress) {
        Write-Output ''
        Write-Output '[NO_PROGRESS] 今日无进展，不更新任何文档。'
        exit 0
    }
    exit 2
}

function Write-RunLog([string]$line) {
    $stamp = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    Add-Content -LiteralPath (Join-Path $LogDir '执行日志.tsv') -Value "$stamp`t$line" -Encoding UTF8
}

function Invoke-Commit {
    param([string]$Msg)
    if (-not (Test-Path -LiteralPath (Join-Path $Root '.git'))) {
        Write-Output '[FAIL] 不是 git 仓库'
        Write-RunLog 'COMMIT_FAIL 不是 git 仓库'
        exit 1
    }
    if ([string]::IsNullOrWhiteSpace($Msg)) { $Msg = "$Today 归档：当日代码与文档进展" }

    & $Git -C $Root add -A
    $staged = @(& $Git -C $Root diff --cached --name-only 2>$null) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    if (@($staged).Count -eq 0) {
        Write-Output '[SKIP] 没有可提交的变更'
        Write-RunLog 'COMMIT_SKIP 无变更'
        exit 0
    }
    & $Git -C $Root commit -m $Msg | Out-Null
    Write-Output '[OK] 已提交：'
    & $Git -C $Root log --oneline -1
    Write-RunLog "COMMIT_OK $($Msg)"

    # 同样原因：get-url 失败会往 stderr 写内容，需临时放宽错误策略
    $prevEa0 = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { $url = (& $Git -C $Root remote get-url origin 2>$null | Out-String).Trim() }
    catch { $url = '' }
    finally { $ErrorActionPreference = $prevEa0 }
    if (-not $url) {
        Write-Output '[WARN] 未配置远程仓库，本次只提交到本地'
        Write-RunLog 'PUSH_SKIP 无远程'
        exit 0
    }

    # 通道选择：
    # - remote 是 git@ / ssh:// → 走 SSH（~/.ssh/config 已把它转到 ssh.github.com:443，
    #   这条通道不受 DNS 污染影响，也不再需要代理）
    # - remote 是 https → 直连优先、代理兜底（代理端口在听 != 代理可用，节点挂了也占端口）
    $proxy = $null
    $modes = @()
    if ($url -match '^(git@|ssh://)') {
        Write-Output '[..] SSH 通道推送（443 端口）'
        $modes += ,@('ssh', @('-C', $Root, '-c', 'core.sshCommand=ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20', 'push'))
    } else {
        $proxy = Get-WorkingProxy
        $modes += ,@('direct', @('-C', $Root, '-c', 'http.sslBackend=openssl', '-c', 'http.lowSpeedLimit=1000', '-c', 'http.lowSpeedTime=15', 'push'))
        if ($proxy) {
            $modes += ,@("proxy:$proxy", @('-C', $Root, '-c', "http.proxy=$proxy", '-c', "https.proxy=$proxy", '-c', 'http.sslBackend=openssl', '-c', 'http.lowSpeedLimit=1000', '-c', 'http.lowSpeedTime=15', 'push'))
            Write-Output "[..] 先试直连，失败再借代理 $proxy"
        } else {
            Write-Output '[..] 尝试直连推送'
        }
    }

    # 5.1 下 ErrorActionPreference=Stop 会把 git 的 stderr 当成终止异常，
    # 而 git 把进度和 "To github.com:..." 这类正常信息也写到 stderr，
    # 所以推送段必须临时切到 SilentlyContinue（不中断、也不刷一屏假报错），
    # 用结果文件 + $LASTEXITCODE 判断成败。
    $pushOut = Join-Path $LogDir 'push_result.txt'
    $prevEa = $ErrorActionPreference
    $ErrorActionPreference = 'SilentlyContinue'
    $pushCode = 1
    $usedMode = ''
    try {
        foreach ($m in $modes) {
            $usedMode = $m[0]
            $a = $m[1]
            & $Git @a *> $pushOut
            $pushCode = $LASTEXITCODE
            if ($pushCode -eq 0) { break }
            Write-Output "   方式 [$usedMode] 失败，$(if($m[0] -eq 'direct'){'换代理再试'}else{'放弃'})"
        }
    } finally {
        $ErrorActionPreference = $prevEa
    }
    if (Test-Path -LiteralPath $pushOut) {
        Get-Content -LiteralPath $pushOut -Encoding UTF8 | Where-Object { $_ -ne '' } | ForEach-Object { Write-Output "   $_" }
    }

    if ($pushCode -ne 0) {
        Write-Output '[FAIL] 推送失败。本地提交已保留，下次巡检会继续尝试。'
        Write-Output '       常见原因：SSH 密钥未加到 GitHub 账号；~/.ssh/config 的 443 转发被删；'
        Write-Output '       https 模式下则是 DNS 污染复发、代理节点失效或凭据过期。'
        Write-RunLog "PUSH_FAIL mode=$usedMode proxy=$proxy"
        exit 1
    }
    Write-Output "[OK] 推送完成（方式：$usedMode）"
    Write-RunLog "PUSH_OK mode=$usedMode proxy=$proxy"
}

function Invoke-Init {
    $ignorePath = Join-Path $Root '.gitignore'
    $add = @(
        '',
        '# 每日巡检机制：脚本与日志不入库，待归档内容入库',
        '_daily/日志/',
        '_daily/快照/',
        '',
        '# arduino-cli 在 sketch 目录生成的构建缓存',
        'firmware/DWGC_Joystick/build/'
    ) -join "`n"
    $cur = Get-Content -LiteralPath $ignorePath -Raw -Encoding UTF8
    if ($cur -notmatch '_daily/日志') {
        Set-Content -LiteralPath $ignorePath -Value ($cur.TrimEnd() + $add) -Encoding UTF8
        Write-Output '[OK] 已补充 .gitignore'
    } else {
        Write-Output '[SKIP] .gitignore 已包含巡检条目'
    }
}

switch ($Mode) {
    'scan' { Invoke-Scan }
    'init' { Invoke-Init }
    'commit' { Invoke-Commit -Msg $Message }
}
