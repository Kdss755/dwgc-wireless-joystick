# DWGC OneNET 接入速查（2026-12-11）

> 平台侧联调用。只记 "抄进去就能用" 的东西，不解释原理。
> 设备密钥
> **不在本文件内**
> ，去控制台设备详情查，禁止写进报告、截图、聊天。



***

## 1 连接参数



| 项         | 值                                                                                                                                 |
| --------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 地址        | `mqtts.heclouds.com`                                                                                                              |
| 端口        | `1883`（明文；8883 才需要配 SSL/TLS）                                                                                                      |
| Client ID | `DWGC-01`（必须等于设备名，**别点 Generate**）                                                                                                |
| Username  | `061JZQe2c5`（产品 ID）                                                                                                               |
| Password  | version=2018-10-31\&res=products%2F061JZQe2c5%2Fdevices%2FDWGC-01\&et=1828540800\&method=md5\&sign=vPOHvsbtCgCR%2F7VMlGWAVQ%3D%3D |

明文 1883 是本项目的既定口径：Flash 只剩约 280 KB，mbedtls 进来会顶死 1.25 MB 上限。报告里写明 "未启用 TLS" 即可，不硬上。



***

## 2 订阅

只订这一条，属性与事件的回执全收：



```
$sys/061JZQe2c5/DWGC-01/thing/#
```

需要分开看时用精确版：



```
$sys/061JZQe2c5/DWGC-01/thing/property/post/reply
$sys/061JZQe2c5/DWGC-01/thing/event/post/reply
```

MQTT.fx 1.7 Free 没有 Scripts 页签，订阅不随 profile 保存；重连后粘一次即可，别指望它自己回来。



***

## 3 属性上报

发布主题：



```
$sys/061JZQe2c5/DWGC-01/thing/property/post
```

Payload：



```
{"id":"1","version":"1.0","params":{"fw_ver":{"value":"v0.9.23"}}}
```

期望回执：



```
{"id":"1","code":200,"msg":"success"}
```

嵌套层级：`params` → `fw_ver` → `value`（value 直接是字符串）。



***

## 4 事件上报

发布主题：



```
$sys/061JZQe2c5/DWGC-01/thing/event/post
```

Payload：



```
{"id":"2","version":"1.0","params":{"ev_boot":{"value":{"fw_ver":"v0.9.23","boot_cnt":1}}}}
```

期望回执：



```
{"id":"2","code":200,"msg":"success"}
```

嵌套层级：`params` → `ev_boot` → `value` → `{fw_ver, boot_cnt}`。**中间的&#x20;**`value`**&#x20;层不能省**，省了必报 "参数不存在"，这是本项目最容易错的一处。



***

## 5 三条铁律



1. 通配符 `#`、`+` 只能用在订阅；发布必须写全路径，写通配平台会静默丢弃。

2. `id` 是消息号，1—13 位数字；固件里用 1—999 自增，别用毫秒时间戳（会被 13 位限制截断）。

3. 属性是 `params→标识符→value`；事件是 `params→标识符→value→{参数}`，两种结构不一样，别套用。



***

## 6 出错怎么判



| 现象            | 原因                              | 处置                           |
| ------------- | ------------------------------- | ---------------------------- |
| 连不上 / 未授权     | 密码不是设备密钥原文，或 Client ID ≠ 设备名    | 抄控制台的 "MQTT 连接参数"，别自己算 token |
| 连上就反复被踢       | 别处（平台设备调试页、真机）用同一个 Client ID 在连 | 关掉另一处连接                      |
| 回执 code ≠ 200 | 标识符拼错，或物模型没 "发布"                | 回物模型页核对标识符与发布状态              |
| 发出去没回执        | 发布主题用了通配，或订阅丢了                  | 主题写全，重新 Subscribe            |



***

## 7 以后要补的（服务下发）



```
订阅：$sys/061JZQe2c5/DWGC-01/thing/service/{identifier}/invoke
回复：$sys/061JZQe2c5/DWGC-01/thing/service/{identifier}/invoke_reply
```

固件（当前 v0.9.23）尚未实现 `set_reply` / `invoke_reply`，平台会显示 "下发失败"，属正常现象。做 OneNET 旁路托管时按 `cfg_pull`、`cfg_push`、`cfg_reset`、`ota_start`、`reboot` 五个服务逐个补。

注意：OneNET 新旧两版文档的 serve 主题形态不一致，一版是 `.../thing/service/{identifier}`，另一版是 `.../thing/service/{identifier}/invoke`。实现前以控制台「Topic 管理 → 物模型 Topic」里实际列出的为准，不要照抄博客。



***

## 8 物模型现状



| 类型 | 标识符       | 数据类型                                      | 状态     |
| -- | --------- | ----------------------------------------- | ------ |
| 属性 | `fw_ver`  | string(32)                                | 已建、已发布 |
| 事件 | `ev_boot` | 输出参数 `fw_ver`(string) + `boot_cnt`(int32) | 已建、已发布 |

后续四套档案（校准、死区、映射、按键）按 `docs/项目状态.md` 与 `项目配置指令.md` 的口径建，标识符与 NVS 键名必须逐字对齐。