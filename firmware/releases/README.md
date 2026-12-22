# 固件版本归档目录

> 规则：**一个文件夹只对应一个版本**，文件夹名就是固件内部 `FW_VERSION` 的版本号。
> 每个版本目录内是 `DWGC_Joystick_vXXXX.bin`（纯 AP，`ONENET_ENABLE=0`）；`v0.9.50` 起（以及 `v0.9.49`）同时提供 `_onenet.bin`（上网版，`ONENET_ENABLE=1`）。
> 各版本文件夹的 Windows 资源管理器“备注”列由目录内的 `desktop.ini`（`InfoTip`）写入，内容与本目录的版本号/包类型一致。
> 校验值见各版本文件夹里的 `SHA256SUMS.txt`。
> `v0.9.25`–`v0.9.27`、`v0.9.30`、`v0.9.31`、`v0.9.35`、`v0.9.38`、`v0.9.41`–`v0.9.43`、`v0.9.45`、`v0.9.48`–`v0.9.55` 已在对应版本目录下补 `source\DWGC_Joystick\` 源码快照，代码内的版本注释跟随各自版本号（到本版本为止，不带入更高版本）；完整清单与仅有 bin 的旧版本（`v0.9.39`、`v0.9.40`、`v0.9.44`、`v0.9.46`、`v0.9.47`）见 `SOURCE_INDEX.md`。
> 源码头部版本注释已改为**累积内容**（当前版本包含自身及所有更早版本，按版本号新→旧合并，去重且不遗漏）；注释库 `_audit/version_notes.json`，维护脚本 `_audit/version_comments.py`，规则见 `SOURCE_INDEX.md`。

| 版本文件夹 | 固件文件 | 备注 | 大小 (B) | 编译时间 | 原路径 | SHA256 前16位 |
|---|---|---|---:|---|---|---|
| `v0.9.25` | `DWGC_Joystick_v0925.bin` | 纯AP（ONENET_ENABLE=0） | 1024592 | 2026-12-13 16:52 | `firmware\_build_v11\DWGC_Joystick.ino.bin` | `efeddc6fc64c3183` |
| `v0.9.26` | `DWGC_Joystick_v0926.bin` | 纯AP（ONENET_ENABLE=0） | 1025680 | 2026-12-13 18:24 | `firmware\_build_v12\DWGC_Joystick.ino.bin` | `f61931a197bdbbd1` |
| `v0.9.27` | `DWGC_Joystick_v0927.bin` | 纯AP（ONENET_ENABLE=0） | 1031664 | 2026-12-13 20:27 | `firmware\_build_v13c\DWGC_Joystick.ino.bin` | `8505141232006b5b` |
| `v0.9.27` | `DWGC_Joystick_legacy_v0927.bin` | 纯AP（legacy 旧包） | 1031776 | 2026-12-14 12:23 | `firmware\_build_legacy\DWGC_Joystick_legacy.ino.bin` | `27ccd3c707cf9fd0` |
| `v0.9.30` | `DWGC_Joystick_v0930.bin` | 纯AP（ONENET_ENABLE=0） | 1043904 | 2026-12-14 23:24 | `firmware\_build_v0930_tinyusb\DWGC_Joystick.ino.bin` | `a411b857881a693f` |
| `v0.9.31` | `DWGC_Joystick_v0931.bin` | 纯AP（ONENET_ENABLE=0） | 1044048 | 2026-12-15 09:36 | `firmware\_build_v0931_tinyusb\DWGC_Joystick.ino.bin` | `46f070f810953c17` |
| `v0.9.35` | `DWGC_Joystick_v0935.bin` | 纯AP（ONENET_ENABLE=0） | 1175920 | 2026-12-15 21:10 | `firmware\_build_v0935\DWGC_Joystick.ino.bin` | `a92fe2361e7139c0` |
| `v0.9.38` | `DWGC_Joystick_v0938.bin` | 纯AP（ONENET_ENABLE=0） | 1177008 | 2026-12-15 23:17 | `firmware\_build_v0938\DWGC_Joystick_v0938.bin` | `adf365c1e100b292` |
| `v0.9.39` | `DWGC_Joystick_v0939.bin` | 纯AP（ONENET_ENABLE=0） | 1177024 | 2026-12-16 09:57 | `firmware\_build_v0939\DWGC_Joystick_v0939.bin` | `60a85d05c25a86b5` |
| `v0.9.40` | `DWGC_Joystick_v0940.bin` | 纯AP（ONENET_ENABLE=0） | 1177600 | 2026-12-16 11:51 | `firmware\_build_v0940\DWGC_Joystick_v0940.bin` | `9fa676c75d488309` |
| `v0.9.41` | `DWGC_Joystick_v0941.bin` | 纯AP（ONENET_ENABLE=0） | 1177792 | 2026-12-16 17:28 | `firmware\_build_v0941\DWGC_Joystick_v0941.bin` | `5d2bb72db2357de3` |
| `v0.9.42` | `DWGC_Joystick_v0942.bin` | 纯AP（ONENET_ENABLE=0） | 1177792 | 2026-12-16 19:02 | `firmware\_build_v0942\DWGC_Joystick_v0942.bin` | `c04e0d4559eed9e5` |
| `v0.9.43` | `DWGC_Joystick_v0943.bin` | 纯AP（ONENET_ENABLE=0） | 1178928 | 2026-12-16 22:44 | `firmware\_build_v0943\DWGC_Joystick_v0943.bin` | `7de7e313c6367e79` |
| `v0.9.44` | `DWGC_Joystick_v0944.bin` | 纯AP（ONENET_ENABLE=0） | 1178928 | 2026-12-17 10:34 | `firmware\_build_v0943\DWGC_Joystick_v0944.bin` | `1ba1f036ff523c01` |
| `v0.9.45` | `DWGC_Joystick_v0945.bin` | 纯AP（ONENET_ENABLE=0） | 1179648 | 2026-12-17 11:58 | `firmware\_build_v0943\DWGC_Joystick_v0945.bin` | `3133096a3f588ff9` |
| `v0.9.46` | `DWGC_Joystick_v0946.bin` | 纯AP（ONENET_ENABLE=0） | 1033872 | 2026-12-17 17:16 | `firmware\_build_v0946\DWGC_Joystick_v0946.bin` | `eea471c0b09a80e9` |
| `v0.9.47` | `DWGC_Joystick_v0947.bin` | 纯AP（ONENET_ENABLE=0） | 1033872 | 2026-12-17 17:27 | `firmware\_build_v0946\DWGC_Joystick_v0947.bin` | `d38853089b9994fe` |
| `v0.9.48` | `DWGC_Joystick_v0948.bin` | 纯AP（ONENET_ENABLE=0） | 1034384 | 2026-12-17 19:11 | `firmware\_build_v0946\DWGC_Joystick_v0948.bin` | `ce78dbb991902b99` |
| `v0.9.49` | `DWGC_Joystick_v0949.bin` | 纯AP（ONENET_ENABLE=0） | 1034576 | 2026-12-17 21:45 | `firmware\_build_v0946\DWGC_Joystick_v0949.bin` | `b8164e1a64edb3bc` |
| `v0.9.49` | `DWGC_Joystick_v0949_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1180320 | 2026-12-17 22:30 | `firmware\_build_v0946\DWGC_Joystick_v0949_onenet.bin` | `c5c33e23d1f950e7` |
| `v0.9.50` | `DWGC_Joystick_v0950.bin` | 纯AP（ONENET_ENABLE=0） | 1081184 | 2026-12-18 09:25 | `firmware\_build_v0946\DWGC_Joystick_v0950.bin` | `d3e9f000c43c5599` |
| `v0.9.50` | `DWGC_Joystick_v0950_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1181824 | 2026-12-21 20:26 | `本次重建（v0.9.50 源码 7ac86c9）` | `65964b838508737f` |
| `v0.9.51` | `DWGC_Joystick_v0951.bin` | 纯AP（ONENET_ENABLE=0） | 1081136 | 2026-12-20 18:31 | `firmware\_build_v0946\DWGC_Joystick_v0951.bin` | `c5b1cc3fbc38e6c1` |
| `v0.9.51` | `DWGC_Joystick_v0951_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1181744 | 2026-12-21 20:33 | `本次重建（按 7ac86c9..0821914 重建 v0.9.51）` | `ca74a1edc2f9f29f` |
| `v0.9.52` | `DWGC_Joystick_v0952.bin` | 纯AP（ONENET_ENABLE=0） | 1080960 | 2026-12-20 20:18 | `firmware\_build_v0946\DWGC_Joystick_v0952.bin` | `178c29ab5fdd00ba` |
| `v0.9.52` | `DWGC_Joystick_v0952_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1181552 | 2026-12-21 20:40 | `本次重建（按 7ac86c9..0821914 重建 v0.9.52）` | `24dbd2bacf7182d1` |
| `v0.9.53` | `DWGC_Joystick_v0953.bin` | 纯AP（ONENET_ENABLE=0） | 1080992 | 2026-12-20 20:49 | `firmware\_build_v0946\DWGC_Joystick_v0953.bin` | `9a3bf72925601140` |
| `v0.9.53` | `DWGC_Joystick_v0953_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1181600 | 2026-12-21 20:47 | `本次重建（v0.9.53 源码 0821914）` | `4c2b1d4cf28effa3` |
| `v0.9.54` | `DWGC_Joystick_v0954.bin` | 纯AP（ONENET_ENABLE=0） | 1082992 | 2026-12-20 23:13 | `_t\DWGC_v0954.bin` | `e6b77f291d62a30b` |
| `v0.9.54` | `DWGC_Joystick_v0954_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1183568 | 2026-12-21 09:33 | `_t\DWGC_v0954_onenet.bin` | `20221acc15109cb1` |
| `v0.9.55` | `DWGC_Joystick_v0955.bin` | 纯AP（ONENET_ENABLE=0） | 1082992 | 2026-12-21 10:34 | `_t\DWGC_v0955.bin` | `d00202f5c675d52c` |
| `v0.9.55` | `DWGC_Joystick_v0955_onenet.bin` | 上网版（ONENET_ENABLE=1） | 1184048 | 2026-12-21 10:22 | `_t\DWGC_v0955_onenet.bin` | `864b16307f685e33` |

## 当前构建缓存

> 2026-12-22 11:47—12:02 起，以下三个活动构建目录统一位于 `firmware/releases/` 下（由 `firmware/` 整体移入，内容未改）；新版本继续新建 `firmware/releases/_build_v<版本号>/`。

- `firmware/releases/_build_v0956/`：当前 v0.9.56 纯 AP 的 `arduino-cli` 增量构建缓存（12-22 新建并编译：Sketch 1,082,941 B / 82%、RAM 96,068 B / 29%，bin `DWGC_Joystick.ino.bin` 1,083,200 B、CRC32 `267215994`、SHA256 `15FB63F54CDF98D3D841E13D56E5AA05478F5FDE219F3F531A56E196855F6662`，内含 `v0.9.56` 不含 `v0.9.55`；联网版尚未编译）。
- `firmware/releases/_build_v0955/`：v0.9.55 纯 AP 的 `arduino-cli` 增量构建缓存母本（已清掉 v0.9.56 产物，只留 `includes.cache`/`libraries.cache`/`core/`/`libraries/` 等缓存供复制；此前重建校验通过，缓存产物 SHA256 前缀 `59C5566D37A47C8D`）。
- `firmware/releases/_build_v0955_onenet/`：v0.9.55 上网版（`-DONENET_ENABLE=1`）的增量构建缓存（2026-12-21 重建校验通过；产物代码与归档 `v0.9.55` 上网版一致，本次缓存产物 SHA256 前缀 `30A545BEC1091769`）。
- 两个 v0.9.55 缓存由 `_build_v0954` / `_build_v0954_onenet` 更名而来；已同步把缓存文本（`includes.cache`、`libraries.cache`、`compile_commands.json`、`*.d`、`*.map`）里的旧路径替换为 `_build_v0955[_onenet]`，否则 `arduino-cli` 会重新做库探测并卡住。
- 注意：ESP32 固件的 app 描述符里含编译时间/日期与 ELF SHA，每次重编译整包 SHA256 都会变；判断两份固件是否同源代码需忽略镜像头/时间串/尾部 SHA。
- 下次升版本号若要再改缓存目录名，也必须同步替换这些缓存文件中的绝对路径（保持目录名与 `FW_VERSION` 一致的约定）。
- 旧版无版本串/无有效 app bin 的缓存（`_build_v06`–`v10`、`_build_v0931`、`_build_wifidiag`、`_build_legacy2/3`、`_build_m33` 等）不属于某个正式版本，未生成 releases 目录，完整保留在备份区。

## 旧目录对照

原 `firmware/_build_*` 目录已整体移到 `D:\DWGC_backups\firmware_reorg_20261221\old_build_dirs\`：

| 旧构建目录（已移备份） | 对应版本 / 现归档位置 |
|---|---|
| `_build_v11` / `_build_v12` | v0.9.25 / v0.9.26 |
| `_build_v13c`、`_build_legacy` | v0.9.27（`v13`/`v13b`/`v14` 为同版本不同变体，留备份） |
| `_build_v0930_tinyusb` / `_build_v0931_tinyusb` | v0.9.30 / v0.9.31 |
| `_build_v0935`、`_build_v0938`–`_build_v0942` | v0.9.35、v0.9.38–v0.9.42 |
| `_build_v0943` | v0.9.43、v0.9.44、v0.9.45 |
| `_build_v0946` | v0.9.46–v0.9.53（含 v0.9.49 联网版；v0.9.50–v0.9.53 上网版为 2026-12-21 按源码快照重建） |
| `_build_v0954` | v0.9.54 纯 AP 快照；缓存已更名 `_build_v0955`（v0.9.55） |
| `_build_v0954_onenet` | v0.9.54 联网版快照；缓存已更名 `_build_v0955_onenet`（v0.9.55） |

旧 `_build_v0954/DWGC_Joystick_v0954.bin` 与 `_build_v0954_onenet/DWGC_Joystick_v0954_onenet.bin` 两个快照已同时收入 `v0.9.54/`，原件留在 `D:\DWGC_backups\firmware_reorg_20261221\old_snapshots\`；`_t\DWGC_v0954*.bin`、`_t\DWGC_v0955*.bin` 归档副本保持原样。
