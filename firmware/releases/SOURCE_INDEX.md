# 各版本源码快照清单

> 打开路径：`firmware\releases\vX.Y.Z\source\DWGC_Joystick\DWGC_Joystick.ino`。  
> 每个快照的源码版本注释（第 2 行）、OLED 版本串、串口 banner、`config.h` 的 `FW_VERSION` / `FW_VER_NUM` 都已核对为对应版本号。  
> 公开快照不含 `onenet_secrets.h`；`config.h` 里的 OneNET 账号类宏已统一脱敏为占位符。`v0.9.53` 起附带 `onenet_secrets.example.h`。

## 累积版本注释的生成与维护

- 权威注释库：`_audit/version_notes.json`（每个版本一条 `// vX.Y.Z 的改动…` 块，只收已有出处的原文/文档要点）。
- 维护脚本：`_audit/version_comments.py`。
- 合并规则：对目标版本 `vX.Y.Z`，只取注释库中所有 `<= vX.Y.Z` 的版本，按版本号从新到旧排序（与源码头部现有风格一致），每块之间用一行 `//` 分隔；目标版本自身必须存在；同一版本只出现一次，不遗漏更早版本，也**不带入高于该版本的任何版本注释或版本号**（脚本会检查整个文件头，出现 `vX.Y.Z` 以上的版本号直接报错）。例如 `v0.9.52` 的头部最高只到 `v0.9.52`，不会出现 `v0.9.53`–`v0.9.55`；只有当前主源码 `firmware/DWGC_Joystick/DWGC_Joystick.ino` 才到 `v0.9.55`。
- 写入范围：只替换源码头部从第一个 `// vX.Y.Z …` 到 `// 编译口径` 之前的版本注释区，不动主控说明、编译口径、串口指令或代码。
- 当前已对 `firmware/DWGC_Joystick/DWGC_Joystick.ino`（v0.9.55，51 个版本块）、`DWGC_Joystick_legacy.ino`（v0.9.27）以及下列 19 个版本快照统一执行；其中旧版缺失的 v0.9.30 正确条目、v0.9.36–v0.9.48、v0.9.55 注释块均从 `docs/代码变更记录.md` 已有条目提炼，未新增未记载的技术事实。
- 新增版本流程：在 `version_notes.json` 增加该版本注释块 → 运行 `python _audit/version_comments.py`；只校验可运行 `python _audit/version_comments.py --check`；单文件更新用 `--file <ino路径> --version vX.Y.Z`。

## 已补源码快照（共 19 个版本）

> 2026-12-21 晚补录：从 Arduino 构建缓存 `sketch/`（编译当时原样拷贝的 `.ino` 合并稿 + `config.h`/`pins.h`/`joystick_core.*`）和 Git 未引用对象中又找回 7 个旧版本的真实源码，补齐 `v0.9.25`、`v0.9.26`、`v0.9.27`、`v0.9.31`、`v0.9.35`、`v0.9.42`、`v0.9.45`；每个快照头部注释累计到它自己的版本为止（不含更高版本）。

| 版本 | 源码目录 | 版本串核验 | 源码来源 |
|---|---|---|---|
| `v0.9.25` | `v0.9.25/source/DWGC_Joystick/` | 头部/OLED/banner = `v0.9.25` | `_build_v11/sketch/`（12-13 16:52 编译时缓存副本，5 个文件齐全） |
| `v0.9.26` | `v0.9.26/source/DWGC_Joystick/` | 头部/OLED/banner = `v0.9.26` | `_build_v12/sketch/`（12-13 18:24 编译时缓存副本，5 个文件齐全） |
| `v0.9.27` | `v0.9.27/source/DWGC_Joystick/` | 头部/OLED/banner = `v0.9.27` | `_build_v13c/sketch/`（12-13 20:27 纯 AP 编译时缓存副本，与 Git 对象 `e27136d` 逐行一致；legacy 对照版源码在 `firmware/DWGC_Joystick_legacy/`） |
| `v0.9.30` | `v0.9.30/source/DWGC_Joystick/` | 头部/OLED/banner = `v0.9.30` | Git `cf08cd5` |
| `v0.9.31` | `v0.9.31/source/DWGC_Joystick/` | 头部/OLED/banner = `v0.9.31` | `_build_v0931/sketch/`（12-15 09:36 编译时缓存副本，5 个文件齐全） |
| `v0.9.35` | `v0.9.35/source/DWGC_Joystick/` | 头部/OLED/banner = `v0.9.35` | Git 未引用对象 `af9561e`（与 `_audit/v0935_check.cpp` 同源）；**仅恢复出 `DWGC_Joystick.ino`**，`config.h`/`joystick_core.*`/`pins.h` 当时未留存 |
| `v0.9.38` | `v0.9.38/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.38` | Git `fe70847` |
| `v0.9.41` | `v0.9.41/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.41` | Git `36033d2` |
| `v0.9.42` | `v0.9.42/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.42` | `_build/sketch/`（12-16 19:02 编译缓存副本，`config.h` 与 Git 对象 `1bd8d58` 同文） |
| `v0.9.43` | `v0.9.43/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.43` | Git `17387d5` |
| `v0.9.45` | `v0.9.45/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.45` | `_build_v0943/sketch/`（12-17 11:55 v0.9.45 编译时缓存副本，5 个文件齐全） |
| `v0.9.48` | `v0.9.48/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.48` | `_audit/backup_before_v0949/`（`pins.h` 取相邻同版） |
| `v0.9.49` | `v0.9.49/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.49` | Git `03b5a79` |
| `v0.9.50` | `v0.9.50/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.50` | Git `7ac86c9` |
| `v0.9.51` | `v0.9.51/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.51` | 按 `7ac86c9..0821914` 重建（`rebuild_v0950_53.py` 的 `make_v51`） |
| `v0.9.52` | `v0.9.52/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.52` | 按 `7ac86c9..0821914` 重建（`make_v52`） |
| `v0.9.53` | `v0.9.53/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.53` | Git `0821914` |
| `v0.9.54` | `v0.9.54/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.54` | Git `3525150` |
| `v0.9.55` | `v0.9.55/source/DWGC_Joystick/` | 头部/OLED/banner/FW = `v0.9.55` | 当前 `firmware/DWGC_Joystick/` 工作区源码 |

## 仅有归档 bin、确实没留下源码的版本

以下 5 个旧版本当时只归档了 `.bin`；已查遍 Git 历史与未引用对象、构建缓存 `sketch/`、`D:\DWGC_backups` 与回收站，均没有它们各自的源码文本，不拿相邻版本改个版本号来冒充原件：

`v0.9.39`、`v0.9.40`、`v0.9.44`、`v0.9.46`、`v0.9.47`

另外 `v0.9.27` 的 legacy 对照版源码在 `firmware/DWGC_Joystick_legacy/DWGC_Joystick_legacy.ino`，版本为 `v0.9.27`，对应 `v0.9.27/DWGC_Joystick_legacy_v0927.bin`。