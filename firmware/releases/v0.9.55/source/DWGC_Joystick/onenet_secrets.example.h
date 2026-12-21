// 本地私密凭据模板（可入库）
// 使用方法：复制本文件为 onenet_secrets.h，填入真实值；onenet_secrets.h 已被 .gitignore 忽略。
#ifndef ONENET_SECRETS_H
#define ONENET_SECRETS_H

// 手机热点（2.4 GHz），仅 ONENET_ENABLE=1 时使用
#define ONENET_STA_SSID "your-hotspot-ssid"
#define ONENET_STA_PASS "your-hotspot-password"

// OneNET 设备三元组：产品 ID / 设备名 / MQTT 密码 token（由设备密钥本地签发）
#define ONENET_PID   "your-product-id"
#define ONENET_DEVID "your-device-name"
#define ONENET_PASS  "your-mqtt-password-token"

#endif