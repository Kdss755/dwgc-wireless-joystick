# 固件版本归档目录

> 规则：**一个文件夹只对应一个版本**，文件夹名就是固件内部 `FW_VERSION` 的版本号。
> **从 v0.9.30（首个带回云 OneNET 功能的归档版本）起，版本目录内再按变体分两个子目录**：
> - `纯AP版\`：热点直连，`ONENET_ENABLE=0`，文件名 `DWGC_Joystick_vXXXX.bin`；
> - `联网版\`：可上 OneNET 云，`ONENET_ENABLE=1`，文件名 `DWGC_Joystick_vXXXX_onenet.bin`。
>
> 校验值见各变体子目录里的 `SHA256SUMS.txt`。各版本文件夹的 Windows 资源管理器“备注”列由目录内的 `desktop.ini`（`InfoTip`）写入，内容与本目录的版本号/包类型一致。
>
> `v0.9.25`–`v0.9.27` 是上云之前的版本，保持原样放在版本目录根下（v0.9.27 另含 legacy 旧包），不再分变体。
> `v0.9.25`–`v0.9.27`、`v0.9.30`、`v0.9.31`、`v0.9.35`、`v0.9.38`、`v0.9.41`–`v0.9.43`、`v0.9.45`、`v0.9.48`–`v0.9.56` 已在对应版本目录下补 `source\DWGC_Joystick\` 源码快照，代码内的版本注释跟随各自版本号（到本版本为止，不带入更高版本）；完整清单与仅有 bin 的旧版本（`v0.9.39`、`v0.9.40`、`v0.9.44`、`v0.9.46`、`v0.9.47`）见 `SOURCE_INDEX.md`。
> 源码头部版本注释已改为**累积内容**（当前版本包含自身及所有更早版本，按版本号新→旧合并，去重且不遗漏）；注释库 `_audit/version_notes.json`，维护脚本 `_audit/version_comments.py`，规则见 `SOURCE_INDEX.md`。

## 变体归属判定

- 2026-12-14 晚加入 OneNET 上云代码（当时版本串仍写 v0.9.27，未单独归档）；首个带 OneNET 并归档的版本是 **v0.9.30**。
- 逐 bin 查 ASCII 字符串确认：**v0.9.30–v0.9.45** 的单包均含 `onenet/mqtt/cfg_archive/$sys` 标记 → 属 **联网版**；**v0.9.46–v0.9.48** 的单包无 OneNET 标记 → 属 **纯AP版**；**v0.9.49 起** 两个文件分别对应纯AP/联网；**v0.9.56** 两个变体于 2026-12-22 归档齐全（纯AP 上午编，联网版傍晚补编）。
- 旧版缺的另一变体：**v0.9.30、v0.9.31、v0.9.38、v0.9.41、v0.9.42、v0.9.43、v0.9.45** 缺纯AP版，**v0.9.48** 缺联网版——都有完整源码快照，可补编但需整版重编（每版约 25 分钟，本次未编，列入待补）；**v0.9.35** 缺纯AP版但源码快照只有 `DWGC_Joystick.ino`（缺 `config.h`/`joystick_core`/`pins.h`）不可编；**v0.9.39、v0.9.40、v0.9.44** 缺纯AP版且无源码不可编；**v0.9.46、v0.9.47** 缺联网版且无源码不可编。

| 版本文件夹 | 变体/子目录 | 固件文件 | 大小 (B) | 编译时间 | 来源 | SHA256 前16位 |
|---|---|---|---:|---|---|---|
| `v0.9.25` | 根（上云前） | `DWGC_Joystick_v0925.bin` | 1024592 | 2026-12-13 16:52 | `firmware\_build_v11\DWGC_Joystick.ino.bin` | `efeddc6fc64c3183` |
| `v0.9.26` | 根（上云前） | `DWGC_Joystick_v0926.bin` | 1025680 | 2026-12-13 18:24 | `firmware\_build_v12\DWGC_Joystick.ino.bin` | `f61931a197bdbbd1` |
| `v0.9.27` | 根（上云前） | `DWGC_Joystick_v0927.bin` | 1031664 | 2026-12-13 20:27 | `firmware\_build_v13c\DWGC_Joystick.ino.bin` | `8505141232006b5b` |
| `v0.9.27` | 根（上云前） | `DWGC_Joystick_legacy_v0927.bin` | 1031776 | 2026-12-14 12:23 | `firmware\_build_legacy\DWGC_Joystick_legacy.ino.bin` | `27ccd3c707cf9fd0` |
| `v0.9.30` | 联网版\ | `DWGC_Joystick_v0930.bin` | 1043904 | 2026-12-14 23:24 | `firmware\_build_v0930_tinyusb\DWGC_Joystick.ino.bin` | `a411b857881a693f` |
| `v0.9.31` | 联网版\ | `DWGC_Joystick_v0931.bin` | 1044048 | 2026-12-15 09:36 | `firmware\_build_v0931_tinyusb\DWGC_Joystick.ino.bin` | `46f070f810953c17` |
| `v0.9.35` | 联网版\ | `DWGC_Joystick_v0935.bin` | 1175920 | 2026-12-15 21:10 | `firmware\_build_v0935\DWGC_Joystick.ino.bin` | `a92fe2361e7139c0` |
| `v0.9.38` | 联网版\ | `DWGC_Joystick_v0938.bin` | 1177008 | 2026-12-15 23:17 | `firmware\_build_v0938\DWGC_Joystick_v0938.bin` | `adf365c1e100b292` |
| `v0.9.39` | 联网版\ | `DWGC_Joystick_v0939.bin` | 1177024 | 2026-12-16 09:57 | `firmware\_build_v0939\DWGC_Joystick_v0939.bin` | `60a85d05c25a86b5` |
| `v0.9.40` | 联网版\ | `DWGC_Joystick_v0940.bin` | 1177600 | 2026-12-16 11:51 | `firmware\_build_v0940\DWGC_Joystick_v0940.bin` | `9fa676c75d488309` |
| `v0.9.41` | 联网版\ | `DWGC_Joystick_v0941.bin` | 1177792 | 2026-12-16 17:28 | `firmware\_build_v0941\DWGC_Joystick_v0941.bin` | `5d2bb72db2357de3` |
| `v0.9.42` | 联网版\ | `DWGC_Joystick_v0942.bin` | 1177792 | 2026-12-16 19:02 | `firmware\_build_v0942\DWGC_Joystick_v0942.bin` | `c04e0d4559eed9e5` |
| `v0.9.43` | 联网版\ | `DWGC_Joystick_v0943.bin` | 1178928 | 2026-12-16 22:44 | `firmware\_build_v0943\DWGC_Joystick_v0943.bin` | `7de7e313c6367e79` |
| `v0.9.44` | 联网版\ | `DWGC_Joystick_v0944.bin` | 1178928 | 2026-12-17 10:34 | `firmware\_build_v0943\DWGC_Joystick_v0944.bin` | `1ba1f036ff523c01` |
| `v0.9.45` | 联网版\ | `DWGC_Joystick_v0945.bin` | 1179648 | 2026-12-17 11:58 | `firmware\_build_v0943\DWGC_Joystick_v0945.bin` | `3133096a3f588ff9` |
| `v0.9.46` | 纯AP版\ | `DWGC_Joystick_v0946.bin` | 1033872 | 2026-12-17 17:16 | `firmware\_build_v0946\DWGC_Joystick_v0946.bin` | `eea471c0b09a80e9` |
| `v0.9.47` | 纯AP版\ | `DWGC_Joystick_v0947.bin` | 1033872 | 2026-12-17 17:27 | `firmware\_build_v0946\DWGC_Joystick_v0947.bin` | `d38853089b9994fe` |
| `v0.9.48` | 纯AP版\ | `DWGC_Joystick_v0948.bin` | 1034384 | 2026-12-17 19:11 | `firmware\_build_v0946\DWGC_Joystick_v0948.bin` | `ce78dbb991902b99` |
| `v0.9.49` | 纯AP版\ | `DWGC_Joystick_v0949.bin` | 1034576 | 2026-12-17 21:45 | `firmware\_build_v0946\DWGC_Joystick_v0949.bin` | `b8164e1a64edb3bc` |
| `v0.9.49` | 联网版\ | `DWGC_Joystick_v0949_onenet.bin` | 1180320 | 2026-12-17 22:30 | `firmware\_build_v0946\DWGC_Joystick_v0949_onenet.bin` | `c5c33e23d1f950e7` |
| `v0.9.50` | 纯AP版\ | `DWGC_Joystick_v0950.bin` | 1081184 | 2026-12-18 09:25 | `firmware\_build_v0946\DWGC_Joystick_v0950.bin` | `d3e9f000c43c5599` |
| `v0.9.50` | 联网版\ | `DWGC_Joystick_v0950_onenet.bin` | 1181824 | 2026-12-21 20:26 | 本次重建（v0.9.50 源码 7ac86c9） | `65964b838508737f` |
| `v0.9.51` | 纯AP版\ | `DWGC_Joystick_v0951.bin` | 1081136 | 2026-12-20 18:31 | `firmware\_build_v0946\DWGC_Joystick_v0951.bin` | `c5b1cc3fbc38e6c1` |
| `v0.9.51` | 联网版\ | `DWGC_Joystick_v0951_onenet.bin` | 1181744 | 2026-12-21 20:33 | 本次重建（按 7ac86c9..0821914 重建 v0.9.51） | `ca74a1edc2f9f29f` |
| `v0.9.52` | 纯AP版\ | `DWGC_Joystick_v0952.bin` | 1080960 | 2026-12-20 20:18 | `firmware\_build_v0946\DWGC_Joystick_v0952.bin` | `178c29ab5fdd00ba` |
| `v0.9.52` | 联网版\ | `DWGC_Joystick_v0952_onenet.bin` | 1181552 | 2026-12-21 20:40 | 本次重建（按 7ac86c9..0821914 重建 v0.9.52） | `24dbd2bacf7182d1` |
| `v0.9.53` | 纯AP版\ | `DWGC_Joystick_v0953.bin` | 1080992 | 2026-12-20 20:49 | `firmware\_build_v0946\DWGC_Joystick_v0953.bin` | `9a3bf72925601140` |
| `v0.9.53` | 联网版\ | `DWGC_Joystick_v0953_onenet.bin` | 1181600 | 2026-12-21 20:47 | 本次重建（v0.9.53 源码 0821914） | `4c2b1d4cf28effa3` |
| `v0.9.54` | 纯AP版\ | `DWGC_Joystick_v0954.bin` | 1082992 | 2026-12-20 23:13 | `_t\DWGC_v0954.bin` | `e6b77f291d62a30b` |
| `v0.9.54` | 联网版\ | `DWGC_Joystick_v0954_onenet.bin` | 1183568 | 2026-12-21 09:33 | `_t\DWGC_v0954_onenet.bin` | `20221acc15109cb1` |
| `v0.9.55` | 纯AP版\ | `DWGC_Joystick_v0955.bin` | 1082992 | 2026-12-21 10:34 | `_t\DWGC_v0955.bin` | `d00202f5c675d52c` |
| `v0.9.55` | 联网版\ | `DWGC_Joystick_v0955_onenet.bin` | 1184048 | 2026-12-21 10:22 | `_t\DWGC_v0955_onenet.bin` | `864b16307f685e33` |
| `v0.9.56` | 纯AP版\ | `DWGC_Joystick_v0956.bin` | 1083200 | 2026-12-22 11:45 | 本次编译（`_build_v0956`，Sketch 1,082,941 B/82%，RAM 96,068 B/29%） | `15fb63f54cdf98d3` |
| `v0.9.56` | 联网版\ | `DWGC_Joystick_v0956_onenet.bin` | 1184240 | 2026-12-22 18:51 | 本次补编（`_build_v0956_onenet`，`-DONENET_ENABLE=1`，Sketch 1,183,981 B/90%，RAM 100,852 B/30%） | `8ff29f9df8749c27` |

## 各版本缺变体一览

| 版本 | 已有 | 缺的变体 | 能否补编 |
|---|---|---|---|
| v0.9.30、v0.9.31、v0.9.38、v0.9.41、v0.9.42、v0.9.43、v0.9.45 | `联网版\` | 纯AP版 | 有完整源码，可补编（待办，需整版重编） |
| v0.9.35 | `联网版\` | 纯AP版 | 不可编：源码快照只有 `DWGC_Joystick.ino` |
| v0.9.39、v0.9.40、v0.9.44 | `联网版\` | 纯AP版 | 不可编：无源码快照 |
| v0.9.48 | `纯AP版\` | 联网版 | 有完整源码，可补编（待办，需整版重编） |
| v0.9.46、v0.9.47 | `纯AP版\` | 联网版 | 不可编：无源码快照 |
| v0.9.49–v0.9.56 | 两个变体齐全 | — | — |

## 当前构建缓存

> 2026-12-22 11:47—12:02 起，以下活动构建目录统一位于 `firmware/releases/` 下（由 `firmware/` 整体移入，内容未改）；新版本继续新建 `firmware/releases/_build_v<版本号>/`。

- `firmware/releases/_build_v0956/`：v0.9.56 纯 AP 的 `arduino-cli` 构建缓存（12-22 编译：Sketch 1,082,941 B / 82%、RAM 96,068 B / 29%，bin `DWGC_Joystick.ino.bin` 1,083,200 B、CRC32 `267215994`、SHA256 `15FB63F54CDF98D3D841E13D56E5AA05478F5FDE219F3F531A56E196855F6662`，内含 `v0.9.56` 不含 `v0.9.55`）。
- `firmware/releases/_build_v0956_onenet/`：v0.9.56 联网版构建缓存（12-22 18:44—18:51 编译，`-DONENET_ENABLE=1`；Sketch 1,183,981 B/90%、RAM 100,852 B/30%，bin 1,184,240 B，SHA256 `8FF29F9DF8749C27CEF4EB06D94B758BD72B0E9BA8E1D1C0041F1CEA25BC73B7`，含 `v0.9.56`、`onenet`、`mqtt`、`cfg_archive` 标记、不含 `v0.9.55`）。
- `firmware/releases/_build_v0955/`：v0.9.55 纯 AP 的 `arduino-cli` 增量构建缓存母本（已清掉 v0.9.56 产物，只留 `includes.cache`/`libraries.cache`/`core/`/`libraries/` 等缓存供复制；此前重建校验通过，缓存产物 SHA256 前缀 `59C5566D37A47C8D`）。
- `firmware/releases/_build_v0955_onenet/`：v0.9.55 上网版（`-DONENET_ENABLE=1`）的增量构建缓存（2026-12-21 重建校验通过；产物代码与归档 `v0.9.55` 上网版一致，本次缓存产物 SHA256 前缀 `30A545BEC1091769`）。
- `firmware/releases/_build_v0948_onenet/`、`firmware/releases/_build_v0945_ap/`：本次尝试给旧版补编变体时新建的缓存目录，只跑到库探测阶段（未出包）；里面的 `DWGC_Joystick.ino.bin` 仍是复制来的旧产物，不要当补编结果使用。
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
| `_build_v0930_tinyusb` / `_build_v0931_tinyusb` | v0.9.30 / v0.9.31（联网版） |
| `_build_v0935`、`_build_v0938`–`_build_v0942` | v0.9.35、v0.9.38–v0.9.42（联网版） |
| `_build_v0943` | v0.9.43、v0.9.44、v0.9.45（联网版） |
| `_build_v0946` | v0.9.46–v0.9.53（v0.9.46–v0.9.48 纯AP；v0.9.49 起含纯AP与联网版；v0.9.50–v0.9.53 联网版为 2026-12-21 按源码快照重建） |
| `_build_v0954` | v0.9.54 纯 AP 快照；缓存已更名 `_build_v0955`（v0.9.55） |
| `_build_v0954_onenet` | v0.9.54 联网版快照；缓存已更名 `_build_v0955_onenet`（v0.9.55） |

旧 `_build_v0954/DWGC_Joystick_v0954.bin` 与 `_build_v0954_onenet/DWGC_Joystick_v0954_onenet.bin` 两个快照已同时收入 `v0.9.54/`，原件留在 `D:\DWGC_backups\firmware_reorg_20261221\old_snapshots\`；`_t\DWGC_v0954*.bin`、`_t\DWGC_v0955*.bin` 归档副本保持原样。