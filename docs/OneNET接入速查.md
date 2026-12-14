# DWGC OneNET 接入速查（2026-12-14 更新）

> 平台侧联调用。只记「抄进去就能用」的东西，不解释原理。
> 设备密钥 **不在本文件内**，去控制台设备详情查，禁止写进报告、截图、聊天。

## 0 一页结论（12-14 实测）

- 产品 `ISUd4u5eWs` / 设备 `DWGC-01`，MQTT 明文 1883；档案走**一条**属性 `cfg_archive`（184 位小写 hex = 92 B 快照）。
- 串口按 `E` → 平台「设备属性」里能看到 184 hex（导出）；平台「属性设置」下发同一串 hex → 设备 5 ms 写完并重启，参数生效（换机恢复）。
- 实测：导出回执 **143 ms**、空板换机恢复 **6.9 s**。详见 `docs/验收规格台账.md` §1.3 M33 与 §2 F。

---

## 1 连接参数

| 项 | 值 |
| --- | --- |
| 地址 | `mqtts.heclouds.com` |
| 端口 | `1883`（明文；8883 才需要配 SSL/TLS） |
| Client ID | `DWGC-01`（必须等于设备名，**别点 Generate**） |
| Username | `ISUd4u5eWs`（产品 ID） |
| Password | `version=2018-10-31&res=products%2FISUd4u5eWs%2Fdevices%2FDWGC-01&et=1828540800&method=md5&sign=...`（控制台「MQTT 连接参数」原样抄） |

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

Payload：

```
{"id":"2","version":"1.0","params":{"cfg_archive":"<184 hex>"}}
```

期望回执：

```
{"id":"2","code":200,"msg":"success"}
```

字符串型属性 `value` 直接是字符串；只有事件才在 `value` 里再套一层对象。`fw_ver` 同理：`{"fw_ver":"v0.9.27"}`。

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

## 8 物模型现状（`ISUd4u5eWs`，12-14 核对）

| 类型 | 标识符 | 数据类型 | 读写 | fid |
| --- | --- | --- | --- | --- |
| 属性 | `cfg_archive` | string(256) | rw | 1 |
| 属性 | `fw_ver` | string(64) | r | 2 |
| 事件 | `ev_boot` | 输出 `fw_ver`(string) + `boot_cnt`(int32) | — | 3 |

**只建一条属性承载整份档案**，不拆成「校准 / 死区 / 映射 / 按键」四条：带 CRC16 的快照必须整包收或整包拒，拆开一定会出现「半套新半套旧」的坏状态（旧文档里那个四套方案已作废）。

---

## 9 还没做的（服务下发 / OTA）

```
订阅：$sys/ISUd4u5eWs/DWGC-01/thing/service/{identifier}/invoke
回复：$sys/ISUd4u5eWs/DWGC-01/thing/service/{identifier}/invoke_reply
```

M33 走的是属性而不是服务，够用；OTA 升级包分片 + 双分区回退**不在任务书七项内，决定不做**。若将来要补，先以控制台「Topic 管理 → 物模型 Topic」里实际列出的主题为准——OneNET 新旧两版文档的 serve 主题形态不一致，别照抄博客。