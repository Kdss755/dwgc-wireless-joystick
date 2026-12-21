# App v0.1.9「新版 APP 连接不稳定」排查记录

> 日期：2026-12-21 晚　｜　状态：**只做排查与复现，未改任何代码**
> 对象：`android/DWGC_Mobile`（Qt Quick / QML，v0.1.9 / versionCode 10，APK `android/dist/DWGC_Mobile_v0.1.9.apk`）

---

## 0 结论速览

| # | 结论 | 证据级别 |
|---|---|---|
| 1 | **v0.1.9 的联网层与 v0.1.8 完全一致**，界面改版没有引入任何会断链的逻辑（无新增定时器、切页不 stop/start、无周期性调用 `link.*`）；APK 权限/ABI/包名一致，仅多出图标资源 | 已证（git + APK 对比） |
| 2 | 本机模拟设备长跑 150 s、期间点 23 次页签/手风琴：**绿灯常亮、0 次变红**，进程 CPU 约 0.06 核 | 已证（长跑日志） |
| 3 | 复现出一个能精确解释「红绿来回闪」的机制：**固件 30 s 无摇杆/按键动作进入待机 → 停发 0xA5/0xA6，只剩 APP 每秒 1 次 FWVER 轮询的 0xA9 应答在续命，而看门狗阈值 1.2 s，余量只有约 200 ms**。模拟「待机 + 25% 应答丢失」34 s 内红绿翻转 7 次；0 丢失时 0 次 | 已证（`sim_standby.py` 复现） |
| 4 | 其它现场主因（都在历史记录里出现过）：板上若是 **v0.9.55 联网版（ONENET_ENABLE=1，APSTA 连热点）** AP 会受 STA 扫描/信道影响；手机对无外网的 DWGC-AP 自动切回移动数据/校园网；15 min 无操作深睡（设计行为）；20 dBm 满功率下弱 USB 掉压 | 高度疑似（待现场确认） |

> 一句话：**不是新版 UI 把连接改坏了**；当前最像「红绿闪」的解释是「30 s 待机后只剩 1 Hz 轮询 → 1.2 s 看门狗余量太窄」，其次是固件/手机侧的 Wi-Fi 切换。

---

## 1 为什么说不是 v0.1.9 改坏的

| 检查项 | 结果 |
|---|---|
| `git diff HEAD~1..HEAD -- udpclient.cpp udpclient.h main.cpp` | **空**（联网层与 v0.1.8 逐字节一致） |
| `Main.qml` 调用的 `link.*` 接口 | 新旧共有 49 个，**完全同名同数量**；多出的引用全是 `link.connected` 的 UI 绑定（顶栏胶囊/呼吸点/禁用态） |
| 全局定时器/动画 | 新版无 `Timer`；唯一动画是断连才跑的呼吸点 `SequentialAnimation on opacity { running: !link.connected }` |
| 切页/切手风琴 | 只改 `win.tab` / `win.toolOpen`，不调用 `link.start/stop/refresh/setRawPolling` |
| `Connections` | 两处（调参页 `onParamsChanged`、根级 `onCalibrationFinished`）合并为根级一处，函数体等价；桌面测试 stderr 无 QML 报错 |
| v0.1.8 vs v0.1.9 APK | 包名 `com.dwgc.mobile`、`arm64-v8a`、权限（INTERNET / ACCESS_NETWORK_STATE / 读写外存）全部一致；0.1.9 仅多 16 个图标资源 + 版本号 + 含新 QML 的 `libappDWGC_Mobile_arm64-v8a.so` |

**桌面长跑**（`_t/app_v019_soak.ps1` → `_t/soak_v019_run.log`）：Python 模拟设备（`_audit/test_app_v019/sim2.py`，0xA5 50 Hz + 0xA6 2 Hz）＋ 桌面 exe，150 s 内每 6 s 自动点一次页签/手风琴（共 23 次）：

```
soak seconds=150 clicks=23  GREEN=1 RED=0  cpu_total_s=9.09 (per-second=0.061)  stderr_bytes=32
DWGC_STATE GREEN 1797850460169
```

（另用 100 Hz / 10 Hz 的心跳速率跑过 8 s 正常段，同样稳定常绿，见 §2 日志。）

---

## 2 复现出的机制：30 s 待机 + 1 Hz 轮询 vs 1.2 s 看门狗

### 2.1 固件侧行为（v0.9.55，`firmware/DWGC_Joystick/DWGC_Joystick.ino` / `config.h`）

- `IDLE_SLEEP_MS 30000`（`config.h:119`）：30 s 无操作 → `g_standby=1`，**关屏、停发 0xA5 遥测与 0xA6 心跳**（`.ino:3086`、`.ino:1783`、`.ino:3194`）。
- 「操作」只认摇杆过阈值或按键（`.ino:602-616`，连续 3 拍 15 ms）；**在 App 里点按钮、拖滑条不算动作**（`.ino:3288-3291` 注释写明）。
- 待机期间 UART 查询仍照常应答：`handleParamReq()` 不受 `g_standby` 门控（`.ino:3241-3243`），所以 App 每秒 1 次的 FWVER 轮询（`udpclient.cpp` `m_poll` 1000 ms）还能收到 0xA9。
- 15 min 无操作 → `IDLE_POWEROFF_MS 900000` 深睡，整条链路断（设计行为，A 键唤醒）。

### 2.2 App 侧判定（`android/DWGC_Mobile/udpclient.cpp`）

- 任意收到的 UDP 包都会刷新 `m_lastRxNs`（0xA5 / 0xA6 / 0xA9 都算）。
- 看门狗 `m_watch` 50 ms 一跳、阈值 `1200000000 ns = 1.2 s`（`udpclient.cpp:909`）。
- 也就是说：**待机时遥测和心跳全停，唯一续命的是 1 s 一次的 0xA9 应答** → 两次应答间隔约 1.0 s，离 1.2 s 阈值只剩约 200 ms 余量；只要丢 1 帧应答（或手机侧延迟 >200 ms），就变红，下一帧应答又变绿。

### 2.3 复现结果（`_audit/test_app_v019/sim_standby.py` + `_t/app_v019_standby_test.ps1`）

模拟设备前 8 s 按固件真实速率发 0xA5 100 Hz + 0xA6 10 Hz；第 8 s 起模拟 30 s 待机：停 0xA5/0xA6，只回 1 Hz 轮询应答，并按给定概率随机丢应答。

| 场景 | 运行时长 | GREEN→RED 翻转 | 日志 |
|---|---|---|---|
| 待机 + 25% 轮询应答丢失 | 42 s | **7 次红、7 次绿**（约每 1–4 s 闪一次） | `_t/standby_v019/` |
| 待机 + 0% 丢失 | 38 s | 0 次（1 绿 0 红） | `_t/standby_v019_drop0/` |

25% 丢失那次的 `app.err.txt` 节选：

```
DWGC_STATE GREEN 1797850708536
DWGC_STATE RED   1797850710754
DWGC_STATE GREEN 1797850711502
DWGC_STATE RED   1797850712759
DWGC_STATE GREEN 1797850713501
...
```

**判定口径**：如果用户看到的是「不动摇杆几十秒后开始红绿来回闪，推一下摇杆立刻恢复常绿」，基本就是这条；如果移动摇杆时也频繁掉，那不是这条，查 §3。

---

## 3 其它现场主因（按可能性排序）

1. **板上固件是 v0.9.55 联网版（`ONENET_ENABLE=1`，APSTA）**：当前板上运行的就是它（12-21 10:31 起，APSTA 连热点 `dwgc`，MQTT 在线）。`config.h:171-179` 写明「ONENET_ENABLE=1 时 AP 会跟着 STA 热点换信道，不要与固定信道 AP 混用」；STA 重连/扫描会让 AP 抖动。**验收/稳定复测请烧纯 AP v0.9.55**：`firmware/_build_v0954/DWGC_Joystick.ino.bin`（副本 `_t/DWGC_v0955.bin`，CRC32 461796689）。
2. **手机智能切网**：DWGC-AP 无外网出口，Android 判「无 Internet」后会切回移动数据/校园 Wi-Fi（12-17 记录过：切移动数据变红、重连 DWGC-AP 恢复）。需在手机 WLAN 设置里关闭 WLAN 助理/智能选网/自动切换移动数据/双 Wi-Fi 加速，必要时开飞行模式再开 Wi-Fi 只留 DWGC-AP。
3. **锁屏/省电**：锁屏后系统休眠 Wi-Fi，心跳停 → 红；亮屏恢复。复测时保持亮屏（开发者选项「不锁定屏幕」）。
4. **供电**：v0.9.52 起撤掉 11 dBm 恢复 20 dBm 满功率，峰值电流约 350 mA，弱 USB 口/集线器可能掉压导致复位或 AP 掉。
5. **15 min 深睡**：静置 15 min 后深睡断链，属设计行为，A 键唤醒。

---

## 4 建议的现场确认步骤

1. **A/B 观察**：打开 App 变绿后**不动摇杆**，等 35–40 s，看是否开始红绿闪；此时推一下摇杆，是否立刻恢复常绿。→ 是：§2 机制。
2. **看板上固件**：是否仍为联网版（热点 `dwgc` 开着、AP 信道可能变）；若是，烧纯 AP 包后复测。
3. **手机设置**：关 WLAN 助理/智能切网，保持亮屏，只连 DWGC-AP 复测。
4. **抓真机日志**：手机开 USB 调试并插电脑，可跑 `adb logcat -s DWGC`（或看 App 日志页里 `收到心跳，链路已建立` / `收到参数应答，设备在线` 是否反复出现）与 `adb shell dumpsys wifi` 对照时间戳，一次就能区分是 App 判红还是系统把 Wi-Fi 切走了。

## 5 可选的 App 侧加固（v0.1.10，待用户确认后再改）

不改协议、不动 1.2 s 断电判定（保持 M15「断电 1.5 s 内变红」口径），只做：

- 连续 ≥1.5 s 没收到 0xA5/0xA6、但 0xA9 仍在回 → 判定「设备待机」，状态栏显示「设备待机 · 动一下摇杆唤醒」（仍算已连接），同时把 FWVER 轮询临时提速到 300–400 ms，避免 1.2 s 看门狗因丢 1 帧应答误闪红；
- 真正断电/断网（连 0xA9 都没有）→ 仍按 1.2 s 变红，行为不变；
- 待机期间冻结/置灰轴值，避免把定格数值当实时值。

> 影响面：`udpclient.h/.cpp`（新增待机标志、动态轮询间隔、状态文案）+ `Main.qml`（顶栏/连接卡显示待机态）+ 版本 0.1.10 / versionCode 11 + 重打包 APK；同步 `docs/代码变更记录.md`、`docs/项目状态.md`、`android/README.md`。