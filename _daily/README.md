# 每日自动更新机制

每天 22:00 巡检一次：**有进展就更新八份文档并推 GitHub，没有就什么都不做。**

## 为什么放在 `_daily\`

`_daily\` 是本机制的自有目录，脚本、日志、快照都在里面，不污染 `firmware\`、`tools\`、`docs\` 的结构。

入库规则：**脚本入库**（换机器还能恢复这套机制），`日志\` 与 `快照\` 不入库（本机运行痕迹），`待归档\` 入库（那是待归的原始素材）。

## 八份文档的更新落点

| 文档 | 每日改哪里 | 改什么 |
| --- | --- | --- |
| `项目配置指令.md` | §0 事实基线、§4 参数基线、§8 口径漂移、§11 进度锚点 | 参数改了改 §4；代码与文档冲突记 §8；完成一项就把 §11 的勾打上 |
| `项目数据记录与理论对照.docx` | 表1 测试对象与固件状态、表2—表5 实测、表7 判定汇总、表8 原始数据文件 | 新测的数字进对应表；新 CSV 在表8 登记；判定汇总同步改结论 |
| `项目问题与解决记录.docx` | 表1 问题清单、表2 未闭合事项 | 新问题追加到表1（按价值降序插位）；关闭了就更新表2 状态 |
| `无线体感游戏摇杆系统-工程方案与指标量化书.docx` | 表1 功能指标量化总表（M1—M33） | 只在指标目标值或判据被实测修正时改，不因日常进展而改 |
| `docs\代码变更记录.md` | 第 1 章固件基线、第 2 章 Qt 基线、第 3 章变更流水、第 4 章跨平台契约、第 5 章已知问题 | 代码一改就记：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证，七项缺一不可 |
| `docs\项目状态.md` | 第 1 节当前阶段、第 2 节已否决方案、第 4 节实测数据索引、第 5 节待办、第 6 节口径漂移 | 它是动态页，只装"会变的东西"：进展进第 1 节、新否决项连同理由与证据位置进第 2 节、新数据文件登记第 4 节、做完的从第 5 节划掉；顶部「最后更新」改成当天。引脚/报文/参数这些静态规则不往这写，留在 `项目配置指令.md` |
| `README.md`（仓库根目录） | §1 系统结构、§2 引脚表、§5 报文表、§6 实测表、§7 已知限制 | 仓库门面，数字必须与内部文档一致：新实测数进 §6、限制解除或新增改 §7、引脚改了同步 §2 |
| `docs\接线表.md` | 模块→主控表、引脚总表、四条上电验证 | 引脚与接线是**三处同源**：`firmware\DWGC_Joystick\pins.h` / `docs\接线表.md` / `项目配置指令.md` §2。改一处必须同批改三处，漏一处就出现单边漂移 |

**代码变更记录是唯一按平台分章的那份**：Arduino（`firmware\DWGC_Joystick\`）与 Qt（`host\DWGC_Host\`）分开写，不许混在一起。改前改后只贴关键行，靠 `git diff` 取，不整文件粘贴。

`docs\` 下的同名副本是 12-02 的旧版，更新时以根目录那份为准。

## 什么算「有进展」

扫 `D:\DWGC` 下今天修改过的文件。**2026-12-22 起改为白名单**（只认这些目录）：`firmware\DWGC_Joystick\`、`host\DWGC_Host\`、`android\DWGC_Mobile\`、`tools\`、`docs\`、`_t\`、`_daily\待归档\`；其余目录（`_audit\`、`_ota\`、`_fmt\`、`_build\`、`android\build-*\`、`T3_app\`、`_ppt_work\` 等）一律不算进展。白名单内部再排除这些噪音：

- 只读与归档：`已有资源\`、`参考文献\`、`_prestudy\`、`_toolcheck\`、`_download\`、`_backup\`、`_work_taskbook\`、`_tools\`
- 构建产物：`firmware\_build*`、`firmware\DWGC_Joystick\build\`、`host\DWGC_Host\build\`
- **本机制的输出物**：八份文档本身、`.gitignore`、`_daily\` 下的脚本与日志、Office 的 `~$` 临时锁文件

最后一类必须排除，否则今晚改完文档，明晚就会把「文档变了」当成「有进展」，从此每天都更新，永远停不下来。这个坑实测验证过。白名单是因为黑名单会随目录膨胀漏项——跑一次 App 构建或往 `_ota\` 丢一个 bin 曾被判成「有进展」。

扫描起点取**上一次巡检快照的时间**（`_daily\快照\` 里最新的那个 json），不是「今天零点」。今天零点会漏掉前一晚 22:00 巡检之后到午夜之间的改动——那段时间没有任何一次扫描覆盖过，第二天再扫时文件时间已落到昨天，这部分真实进展就永久丢了。没有历史快照时（首次运行或快照被清空）退回今天零点。

判不出来的时候：**当天的东西丢进 `_daily\待归档\`**。一张接线照片、一段串口日志、一张手写草稿的拍照都算，当晚就会归到对应文档里。

## 手动执行

```powershell
# 只巡检：退出码 2 = 有进展，0 = 无进展
& D:\DWGC\_daily\daily_update.ps1 scan

# 提交并推送（自动探测本地代理）
& D:\DWGC\_daily\daily_update.ps1 commit -Message "2026-12-03 巡检：v0.7 接线表与固件更新"
```

## 看进度

22:00 是后台跑的，控制台看不见，所以进度写两处：运行时控制台打进度条，同时落一份 `_daily\日志\进度.json`。

```powershell
# 看当前跑到哪一步
& D:\DWGC\_daily\daily_update.ps1 status

# 实时盯，每 2 秒刷新，本轮结束自动停
& D:\DWGC\_daily\daily_update.ps1 watch
```

双击 `_daily\看进度.cmd` 就等同 `watch`，最省事。

百分比是**阶段进度**、不是耗时比例，刻意不均分：

| 百分比 | 阶段 | 量级 |
| --- | --- | --- |
| 10% | 加载上一次快照与排除规则 | 秒级 |
| 25% | 递归扫描工作区 | 秒级 |
| 35% | 逐个比对时间戳与排除规则 | 秒级 |
| 45% | 统计 git 分支、未提交数与区间提交 | 秒级 |
| 55% | **等 Agent 更新八份文档** | **最慢，常停在这里十几分钟** |
| 65—85% | 暂存、提交、推送 | 几秒到几十秒 |
| 100% | 结束，附判定 `HAS_PROGRESS` / `NO_PROGRESS` / `PUSH_FAIL` | — |

**停在 55% 是正常的**：脚本已交棒，Agent 正在写文档，不是卡死。只有超过 90 分钟没更新，`status` 才会提示可能中断。

## docx 怎么改

不手改 Word，用 `docx_append.py` 增量编辑，它克隆已有行的字体与段落格式，不破坏排版：

```powershell
$py = "C:\Users\Admin\AppData\Local\Doubao\User Data\sandbox_runtime\bases\fa694f517e5995233c80a9a8db5212c2\python\python.exe"

# 看结构
& $py D:\DWGC\_daily\docx_append.py list D:\DWGC\项目问题与解决记录.docx

# 表1 追加一行，六列用 | 分隔
& $py D:\DWGC\_daily\docx_append.py addrow D:\DWGC\项目问题与解决记录.docx --table 1 --cells "22·★★★★|问题名|现象与根因|解决动作|收益与代价|证据位置"

# 改单元格
& $py D:\DWGC\_daily\docx_append.py setcell D:\DWGC\项目数据记录与理论对照.docx --table 7 --row 3 --col 4 --text "已达标"

# 改段落
& $py D:\DWGC\_daily\docx_append.py setpara D:\DWGC\项目数据记录与理论对照.docx --match "截至 2026 年 12 月" --text "新副标题"
```

## GitHub 同步

远程是 `git@github.com:Kdss755/dwgc-wireless-joystick.git`（**SSH 通道**），分支 `main`。

2026-12-03 起改用 SSH，原因见下：`github.com` 的 HTTPS 通道在本地被 DNS 污染 + 动态封锁，而 `ssh.github.com:443`（GitHub 官方备用端口）稳定可用。**这条通道不需要任何代理**。

脚本按 remote 地址自动选路：`git@` / `ssh://` 走 SSH；`https://` 才会去探测 `10808 → 7890 → 7897 → 1080 → 2080` 的本地代理。**推送失败不影响本地提交**，历史不会丢。

### SSH 通道怎么配的（2026-12-03）

`C:\Users\Admin\.ssh\config`：

```
Host github.com
    HostName ssh.github.com
    Port 443
    User git
    IdentityFile C:/Users/Admin/.ssh/id_ed25519
    IdentitiesOnly yes
```

密钥 `id_ed25519` 已加到 GitHub 账号（标题 `DWGC-DESKTOP`，类型 Authentication Key），**私钥无密码短语**——带密码在定时任务里没法自动用。验证命令：

```powershell
ssh -T -p 443 git@ssh.github.com     # 期望：Hi Kdss755! You've successfully authenticated
```

注意 `ssh-keygen` 用 `-N '""'` 会把密码设成**两个字面引号**而不是空密码，结果就是「服务器 accepted key 但仍 Permission denied」。要免密得用 `-N ""`（经 ProcessStartInfo 精确传参），或事后用 `ssh-keygen -p` 清除。

### 本机踩过的另外两个坑（保留记录）

1. **DNS 污染**：`github.com` 曾被解析成 `127.0.0.1`。已往 hosts 写了 `20.205.243.166 github.com`（备份在 `_daily\hosts.bak`），但该 IP 的封锁是动态的，时通时不通——所以改用 SSH，hosts 这条只当 https 模式的救急。
2. **证书吊销检查超时**：Git for Windows 默认 schannel，连不上 CRL 服务器就报 `CRYPT_E_REVOCATION_OFFLINE (0x80092013)`，卡 45 秒后失败。https 模式需 `git config http.sslBackend openssl`（已配）。SSH 模式不受影响。

### 登录时自动补推

除了每晚 22:00，开机登录后也会静默试一次推送：

- 启动项：`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DWGC-push.vbs`
- 行为：登录后等 30 秒（等网络就绪），静默执行 `daily_update.ps1 commit`，窗口不可见
- 效果：晚上提交了但推送失败，第二天开机就会自动补推；没有待推送内容时立刻跳过，不产生空提交

因此**平时完全不用管代理**，本地提交会自动补推。

手动补推一条命令即可：

```powershell
& D:\DWGC\_daily\daily_update.ps1 commit
```

## 运行环境注意

这台机器只有 Windows PowerShell 5.1（无 pwsh 7）。`daily_update.ps1` 必须存成 **UTF-8 带 BOM**，否则 5.1 按 GBK 解析中文会报语法错。改完脚本记得转一次：

```powershell
$p = "D:\DWGC\_daily\daily_update.ps1"
$c = [System.IO.File]::ReadAllText($p, [System.Text.Encoding]::UTF8)
[System.IO.File]::WriteAllText($p, $c, (New-Object System.Text.UTF8Encoding($true)))
```

另一个 5.1 的坑：脚本开头是 `$ErrorActionPreference = 'Stop'`，git 往 stderr 写内容（比如推送失败）会被当成终止异常，把脚本打断在半路。所有可能失败的 git 调用都临时切到 `Continue` 并显式判断 `$LASTEXITCODE`。

## 注意

- 方案书里 M1 的口径：采样率 200 Hz 已达成，但抖动 −474/+526 µs 未达 ±0.2 ms，只能写「采样率达成、抖动未达成」。这类口径差异记在 `项目配置指令.md` §8。
- 未实测不得写「已达标」。数值必须能指到 `docs\` 或 `tools\` 下的原始文件。
- 固件结构改了要同步三处：`pins.h` / `docs\接线表.md` / `项目配置指令.md` §2。
