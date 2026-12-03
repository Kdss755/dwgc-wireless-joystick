# 每日自动更新机制

每天 22:00 巡检一次：**有进展就更新五份文档并推 GitHub，没有就什么都不做。**

## 为什么放在 `_daily\`

`_daily\` 是本机制的自有目录，脚本、日志、快照都在里面，不污染 `firmware\`、`tools\`、`docs\` 的结构。

入库规则：**脚本入库**（换机器还能恢复这套机制），`日志\` 与 `快照\` 不入库（本机运行痕迹），`待归档\` 入库（那是待归的原始素材）。

## 四份文档的更新落点

| 文档 | 每日改哪里 | 改什么 |
| --- | --- | --- |
| `项目配置指令.md` | §0 事实基线、§4 参数基线、§8 口径漂移、§11 进度锚点 | 参数改了改 §4；代码与文档冲突记 §8；完成一项就把 §11 的勾打上 |
| `项目数据记录与理论对照.docx` | 表1 测试对象与固件状态、表2—表5 实测、表7 判定汇总、表10 表8 数据文件 | 新测的数字进对应表；新 CSV 在表8 登记；判定汇总同步改结论 |
| `项目问题与解决记录.docx` | 表1 问题清单、表2 未闭合事项 | 新问题追加到表1（按价值降序插位）；关闭了就更新表2 状态 |
| `无线体感游戏摇杆系统-工程方案与指标量化书.docx` | 表1 功能指标量化总表（M1—M33） | 只在指标目标值或判据被实测修正时改，不因日常进展而改 |
| `docs\代码变更记录.md` | 第 1 章固件基线、第 2 章 Qt 基线、第 3 章变更流水、第 4 章跨平台契约、第 5 章已知问题 | 代码一改就记：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证，七项缺一不可 |

**代码变更记录是唯一按平台分章的那份**：Arduino（`firmware\DWGC_Joystick\`）与 Qt（`host\DWGC_Host\`）分开写，不许混在一起。改前改后只贴关键行，靠 `git diff` 取，不整文件粘贴。

`docs\` 下的同名副本是 12-02 的旧版，更新时以根目录那份为准。

## 什么算「有进展」

扫 `D:\DWGC` 下今天修改过的文件，排除这些噪音：

- 只读与归档：`已有资源\`、`参考文献\`、`_prestudy\`、`_toolcheck\`、`_download\`、`_backup\`、`_work_taskbook\`、`_tools\`
- 构建产物：`firmware\_build*`、`firmware\DWGC_Joystick\build\`、`host\DWGC_Host\build\`
- **本机制的输出物**：五份文档本身、`README.md`、`.gitignore`、`_daily\` 下的脚本与日志、Office 的 `~$` 临时锁文件

最后一类必须排除，否则今晚改完文档，明晚就会把「文档变了」当成「有进展」，从此每天都更新，永远停不下来。这个坑实测验证过。

判不出来的时候：**当天的东西丢进 `_daily\待归档\`**。一张接线照片、一段串口日志、一张手写草稿的拍照都算，当晚就会归到对应文档里。

## 手动执行

```powershell
# 只巡检：退出码 2 = 有进展，0 = 无进展
& D:\DWGC\_daily\daily_update.ps1 scan

# 提交并推送（自动探测本地代理）
& D:\DWGC\_daily\daily_update.ps1 commit -Message "2026-12-03 巡检：v0.7 接线表与固件更新"
```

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

远程是 `https://github.com/Kdss755/dwgc-wireless-joystick.git`，分支 `main`。

国内直连 github.com:443 经常不通，脚本会按 `10808 → 7890 → 7897 → 1080 → 2080` 顺序探测本地代理端口，通了就临时借用推送，不通就直连。**推送失败不影响本地提交**，历史不会丢。

### 本机已解决的连通性问题（2026-12-03）

实测结论：这台机器**不需要代理也能推**。两个坑都堵上了：

1. **DNS 污染**：`github.com` 被解析成 `127.0.0.1`，而到 GitHub 真实 IP 的 TLS 完全正常（`20.205.243.166` 返回 200 OK）。已在 `C:\WINDOWS\System32\drivers\etc\hosts` 加入：
   ```
   20.205.243.166 github.com
   ```
   原文件备份在 `_daily\hosts.bak`。若哪天推送又报连接失败，先用 `[System.Net.Dns]::GetHostAddresses("github.com")` 看解析结果——如果又变回 `127.0.0.1`，说明条目被删了；如果 IP 变了但连不通，就换一个能通的 IP（`api.github.com`、`ssh.github.com` 的解析值通常可信）。
2. **证书吊销检查超时**：Git for Windows 默认用 schannel，会去连 CRL 服务器，国内连不上就报 `CRYPT_E_REVOCATION_OFFLINE (0x80092013)`，卡 45 秒后失败。改用 OpenSSL 后端绕过：
   ```powershell
   git -C D:\DWGC config http.sslBackend openssl
   ```
   仓库级已配好，脚本里也显式带了 `-c http.sslBackend=openssl` 双保险。

`ssh.github.com:443` 也是通的（`Permission denied (publickey)` 属于正常应答），配了 SSH 密钥的话走 SSH 通道同样可以绕开这些问题，当前用 hosts 方案就够。

### 登录时自动补推

除了每晚 22:00，开机登录后也会静默试一次推送：

- 启动项：`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DWGC-push.vbs`
- 行为：登录后等 30 秒（等网络就绪），静默执行 `daily_update.ps1 commit`，窗口不可见
- 效果：晚上提交了但没代理推不上去，第二天开机挂着代理就会自动补推；没有待推送内容时立刻跳过，不产生空提交

所以**不需要为了推送每天专门开代理**：平时本地照常提交，哪天开着代理开机或手动跑一次 `commit`，积压的提交会一次推完。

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
