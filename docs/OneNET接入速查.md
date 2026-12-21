# DWGC OneNET 接入速查（2026-12-15 更新）

> 平台侧联调用。只记「抄进去就能用」的东西，不解释原理。
> 设备密钥 / 访问密钥 **不在本文件内**，去控制台查，禁止写进报告、截图、聊天、公开仓库。

## 0 一页结论（12-15 实测）

- 产品 `ISUd4u5eWs` / 设备 `DWGC-01`，MQTT 明文 1883。
- 物模型 **12 条属性 + 1 事件**：`fw_ver`、`cfg_type`、`cfg_archive`、`cfg_p1..cfg_p4`、`ota_url`、`ota_size`、`ota_crc`、`ota_cmd`、`ota_state`、事件 `ev_boot`。完整可导入文件 `docs/OneNET物模型_v0935.json`。
- 串口 `E` 导当前档案（**310 B**，含 `fw_ver`+`cfg_type`，ack **162 ms**）；串口 `F` 一次导四套（**923 B**，ack **646 ms**）；平台下发任一 `cfg_pN` 或 `cfg_archive` 即写入对应槽。
- 串口 `E`（当前套）→ 平台「设备属性」看到 184 hex；平台下发同串 → 5 ms 写完并重启（换机恢复，12-14 实测 6.9 s）。
- **OTA 已打通（12-15）**：下发 `ota_url/ota_size/ota_crc` + `ota_cmd=1` → 终端 HTTP 拉包 → 写另一 app 槽 → CRC32 对不上就 `abort` 不切换 → 成功重启报新 `fw_ver`；串口 `R` 手动回退。升级包托管在电脑静态 HTTP 服务（平台无文件存储）。

---

## 1 连接参数

| 项 | 值 |
| --- | --- |
| 地址 | `mqtts.heclouds.com` |
| 端口 | `1883`（明文；8883 才需要配 SSL/TLS） |
| Client ID | `DWGC-01`（必须等于设备名，**别点 Generate**） |
| Username | `ISUd4u5eWs`（产品 ID） |
| Password | `<MQTT_PASSWORD_TOKEN>`（控制台「MQTT 连接参数」原样抄） |

明文 1883 是本项目的既定口径：Flash 只剩约 260 KB 余量，mbedtls 进来会顶死 1.25 MB 上限，报告里写明「未启用 TLS」即可，不硬上。

`et` 是过期时间戳（Unix 秒），到期要回控制台重生成整串。本文这份与 `config.h` 里那份**不是同一个**，用哪份只影响有效期长短，别的完全等价。

---

## 2 订阅

一条通配就能把属性、事件的回执与下发全收：

```
$sys/ISUd4u5eWs/DWGC-01/thing/#
```

需要分开看时用精确版（固件实际订的就是这四条）：

```
$sys/ISUd4u5eWs/DWGC-01/thing/property/post/reply
$sys/ISUd4u5eWs/DWGC-01/thing/property/set
$sys/ISUd4u5eWs/DWGC-01/thing/property/set_reply
$sys/ISUd4u5eWs/DWGC-01/thing/event/post/reply
```

MQTT.fx 1.7 Free 没有 Scripts 页签，订阅不随 profile 保存；重连后粘一次即可，别指望它自己回来。

---

## 3 属性上报（导出档案）

发布主题：

```
$sys/ISUd4u5eWs/DWGC-01/thing/property/post
```

Payload（v0.9.33 起一条消息带上 `fw_ver` 与 `cfg_type`）：

```
{"id":"2","version":"1.0","params":{"fw_ver":{"value":"v0.9.36"},"cfg_type":{"value":"p1-竞速"},"cfg_archive":{"value":"<184 hex>"}}}
```

四套一起导（串口 `F`，约 923 B）：

```
{"id":"3","version":"1.0","params":{"fw_ver":{"value":"v0.9.36"},"cfg_type":{"value":"p1-竞速"},"cfg_p1":{"value":"<184 hex>"},"cfg_p2":{"value":"…"},"cfg_p3":{"value":"…"},"cfg_p4":{"value":"…"}}}
```

期望回执：

```
{"id":"2","code":200,"msg":"success"}
```

字符串型属性 `value` 直接是字符串；只有事件才在 `value` 里再套一层对象。`F` 会跳过空套（不推 184 个 0），四套全空时直接打印 `# onenet: F: no saved profile (press W first)`。

---

## 4 属性下发（导入档案）★ 12-14 踩过的坑

平台发到设备的形状是**纯字符串**：

```
{"id":"123","version":"1.0","params":{"cfg_archive":"<184 hex>"}}
```

**不是** `{"value":"..."}`。固件原解析器只认后者，日志打 `# onenet: no value field, ignored`，下发全被丢掉；现在两种形状都兼容（冒号后是 `{` 就找 `value`，是引号就直接取）。

回执必须发到：

```
$sys/ISUd4u5eWs/DWGC-01/thing/property/set_reply
```

```
{"id":"123","code":200,"msg":"success"}
```

设备回慢了平台会判 `dev replied but timeout`——所以固件导入完先 `delay(500)` 回执、再重启，别只给 150 ms。

下发被拒的四种排面顺序：① `{"value":...}` 形状 → 平台直接报 `string type error`；② hex 长度不是 184 / 含大写 / 含换行 → 固件长度校验挂；③ CRC16 不符 → 固件拒收（`crc` 字段必须真算，导出侧留 0 就是废档案）；④ 五路中位不在 0.2—2.95 V → 合理性校验挂。

**12-15 起一条消息可带多键**：`cfg_archive` 与 `cfg_p1..cfg_p4` 可以同时下发，固件逐键解析、逐键校验，哪个坏只跳哪个；只有 `cfg_archive` 落盘才重启，纯 `cfg_pN` 不重启（用串口 `1..4` 切）。

## 4b 升级下发（OTA）

一条消息把元信息与触发一起发也行（解析按 url→size→crc→cmd 顺序）：

```
{"id":"9","version":"1.0","params":{"ota_url":{"value":"http://<电脑IP>:8000/DWGC_v0937.bin"},"ota_size":{"value":1175920},"ota_crc":{"value":"1140704464"},"ota_cmd":{"value":1}}}
```

- `ota_crc` 是 **CRC32 十进制**（`python -c "import zlib;print(zlib.crc32(open('x.bin','rb').read())&0xffffffff)"`）。
- 触发后串口 `# ota: downloading` → `# ota: ok, rebooting`；失败留一句原因：`http 404` / `size 不符` / `crc 0FA2600D!=00003039` / `end err=N`。**失败不切换分区，老固件继续跑。**
- **CRC32 ≥ 2^31 的包（12-21 踩到，v0.9.55 已修）**：v0.9.35–v0.9.54 的 `onenetFindNum()` 用 `strtol()` 读 `ota_crc`，超过 `0x7FFFFFFF` 会被钳成 `2147483647`（实测报 `crc B2BD367B!=7FFFFFFF`）。**v0.9.55 起改用 `onenetFindU32()`（`strtoll`），正数十进制直接可用（已用 `2998744699` 实测通过）**；若还停在旧固件，可把 `ota_crc` 写成 32 位补码负数（`2998744699` → `-1296222597`）或写 `0` 跳过校验绕过。
- **v0.9.55 起 OTA 元信息回传**：收到 `ota_url/ota_size/ota_crc/ota_cmd` 后固件会 `publish` 回 `property/post`，OneNET 控制台属性页可直接看到这些值（旧固件只在串口打印，平台显示 `undefined` 属正常）。
- 包必须能被板子直接 HTTP GET 到（同一热点网段），Windows 防火墙要放行端口，否则固件拿到 `http -1`。

---

## 5 HTTP API（不装 MQTT 客户端也能测）

查询当前属性值（只读，能返回 `code:0` 就说明 token 有效）：

```
C:\Windows\System32\curl.exe -s -H "authorization: <token>" "https://iot-api.heclouds.com/thingmodel/query-device-property?product_id=ISUd4u5eWs&device_name=DWGC-01"
```

下发属性（等价于平台「属性设置」）：

```
C:\Windows\System32\curl.exe -s -X POST "https://iot-api.heclouds.com/thingmodel/set-device-property" -H "authorization: <token>" -H "Content-Type: application/json" -d "{\"product_id\":\"ISUd4u5eWs\",\"device_name\":\"DWGC-01\",\"params\":{\"cfg_archive\":\"<184 hex>\"}}"
```

PowerShell 版注意两点（12-14 实测）：① `DefaultRequestHeaders.Add("authorization", ...)` 会报 `The format of value ... is invalid`，必须 `TryAddWithoutValidation`；② 本机 `PATH` 缺 `System32`，`curl`、`powershell`、`netsh` 都得写全路径。

**访问密钥怎么用（12-15 踩清）**：控制台给的是 base64 的 32 字节 key，**每个产品一把，不能混用**——用旧产品 `061JZQe2c5` 的 key 查新产品，返回 `10403 invalid authorization`；换成旧产品查，返回的是「设备不存在」，说明 key 本身有效、只是作用域不对。

签名串顺序是 **`et\nmethod\nres\nversion`**（不是 version 在前）：

```
sign = base64( HMAC-SHA1( base64decode(key), et + "\n" + "sha1" + "\n" + "products/<PID>" + "\n" + "2022-05-01" ) )
token = "version=2022-05-01&res=products%2F<PID>&et=<et>&method=sha1&sign=" + urlencode(sign)
```

`res` 用 `products/<PID>`（产品级）。12-15 实测这套能查、能下发。**12-21 补充**：用户重新生成的 access_key 只有用**设备级** `res=products/ISUd4u5eWs/devices/DWGC-01`（`version=2022-05-01`，签名串 `et\nsha1\nres\nversion` 不变）才返回 `code:0`；产品级 `products/ISUd4u5eWs` 报 `10403 invalid authorization`，`2018-10-31` 也无效。遇到 10403 先换设备级 res 再怀疑密钥。

返回 `code:0` + `data:{code:200,id,msg:"success"}` 表示设备已回执；`code:0` 但 `data.code` 非 200 说明消息发出去了、设备没回，去串口看。

---

## 6 四条铁律

1. 通配符 `#`、`+` 只能用在订阅；发布必须写全路径，写通配平台会静默丢弃。
2. `id` 是消息号，1—13 位数字；固件里用 1—999 自增，别用毫秒时间戳（会被 13 位限制截断）。
3. 属性上报是 `params→标识符→字符串/数值`，事件上报是 `params→标识符→value→{参数}`，两种结构不一样，别套用。
4. `cfg_archive` 只认 184 位**小写** hex（92 B 的 hex 编码），大小写混用、夹空格换行都会被固件拒。

---

## 7 出错怎么判

| 现象 | 原因 | 处置 |
| --- | --- | --- |
| 连不上 / 未授权 | 密码不是设备密钥原文，或 Client ID ≠ 设备名 | 抄控制台的「MQTT 连接参数」，别自己算 token |
| 连上就反复被踢 | 别处（平台设备调试页、真机、另一块板）用同一个 Client ID 在连 | 关掉另一处连接 |
| 回执 code ≠ 200 | 标识符拼错，或属性没开「可写」 | 回物模型页核对标识符与读写权限 |
| 发出去没回执 | 发布主题用了通配，或订阅丢了 | 主题写全，重新 Subscribe |
| 下发报 `string type error` | body 写成了 `{"cfg_archive":{"value":"..."}}` | 改成纯字符串 |
| 下发返回 success 但设备没动 | 固件 CRC 校验拒收，或开在「空板自动标定」守卫里 | 串口看有没有 `imported ->` 或 `boot auto-calibration` |
| 物模型改不了 / 加不了 | 产品已发布即锁定；`create-thing-model` 等 7 个写物模型 API 全 404 | 新建产品，再逐条手填物模型（本项目就是这么绕开的） |

---

## 8 物模型现状（`ISUd4u5eWs`，12-15 核对）

| 类型 | 标识符 | 名称 | 类型 | 读写 |
| --- | --- | --- | --- | --- |
| 属性 | `fw_ver` | 固件版本 | string(64) | r |
| 属性 | `cfg_type` | 档案类型 | string(32) | r |
| 属性 | `cfg_archive` | 当前生效档案 | string(256) | rw |
| 属性 | `cfg_p1` | 档案1-竞速 | string(256) | rw |
| 属性 | `cfg_p2` | 档案2-精准 | string(256) | rw |
| 属性 | `cfg_p3` | 档案3-格斗 | string(256) | rw |
| 属性 | `cfg_p4` | 档案4-自定义 | string(256) | rw |
| 属性 | `ota_url` | 升级包地址 | string(256) | rw |
| 属性 | `ota_size` | 升级包字节数 | int32 | rw |
| 属性 | `ota_crc` | 升级包CRC32 | string(16) | rw |
| 属性 | `ota_cmd` | 升级触发（写 1） | int32 | rw |
| 属性 | `ota_state` | 升级状态 | string(64) | r |
| 事件 | `ev_boot` | 设备启动 | `fw_ver` + `boot_cnt` | — |

**为什么四套拆成四条属性、而单套仍用整包 hex**：4×184 = 736 字符，一条 string 上限 256 装不下，只能拆；每一套内部仍是「92 B 快照 + CRC16 整包收或整包拒」，拆的是套、不是字段——拆字段一定会出现「半套新半套旧」。

## 9 还没做的

- 服务下发（`thing/service/{identifier}/invoke`）没用上，M33 与 OTA 都走属性，够用。
- 平台侧文件存储：OneNET 个人版没有，升级包只能挂外部 HTTP（本机 `python -m http.server`）。
- 若以后要接平台官方 OTA 协议，先以控制台「Topic 管理 → 物模型 Topic」实际列出的主题为准——新旧两版文档的 service 主题形态不一致，别照抄博客。