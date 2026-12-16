# OneNET 环境监控 App —— 使用说明

工程目录：`D:\T3_app\untitled`（Qt 6.10.3 / qmake / MinGW 13.1）
当前状态：**桌面版编译通过；HTTP 读数链路 + MQTT 上报链路均已实测跑通**（云端数据 27.5℃ / 59.5%RH，设备状态 status=1 在线）

---

## 1. 已经做了什么

| 功能 | 说明 |
| --- | --- |
| 温湿度实时监测 | 每 5 秒（可改）调 OneNET 接口读一次，两个大数字卡片 |
| 设备在线状态 | 独立查 `/device/detail` 的 `status`（0 离线 / 1 在线 / 2 未激活），和「云端是否连通」分开显示 |
| 数据新鲜度 | 显示「数据时间」，超过 90 秒会标成橙色「x 小时前」，避免把旧数据当成实时值 |
| 趋势曲线 | 自绘双线（温度橙 / 湿度青），带阈值虚线，最多保留 60 个采样点 |
| 阈值预警 | 温度/湿度各有上下限，超限后顶部红条闪烁 + 曲线泛红 |
| 超限联动 | 可选：超限时自动把 LED / 蜂鸣器写成开，恢复写关；还能开「闪烁联动」每 1.2 秒翻转一次 |
| 远程控制 | LED 开关、蜂鸣器开关、自定义命令（写 string 属性） |
| 配置持久化 | 产品ID、设备名、token、功能点标识、阈值都存 `QSettings`，重启不丢 |
| 双接口模式 | 默认新版物模型；设置里可切旧版数据流（设备ID + api-key） |

代码结构：

```
untitled.pro       工程配置（QT += network，已去掉 .ui，界面全代码布局）
main.cpp           入口
mainwindow.*       主界面（卡片 / 曲线 / 阈值 / 控制 / 日志）
onenetclient.*     OneNET HTTP 客户端（签名、查询、写属性、命令）
settingsdialog.*   云端参数设置页
trendchart.*       自绘趋势图（不依赖 Qt Charts，省一个 Android 模块）
mainwindow.ui      旧空壳文件，已不在构建中，留着不影响
```

---

## 2. 已预填的参数（来自实测）

| 项 | 值 | 来源 |
| --- | --- | --- |
| 产品ID | `Emmy79L1pK` | 你给的 User Name |
| 设备名 | `device` | 你给的 client ID |
| 鉴权 | 设备级 token，有效期到 **2026-12-31 00:00** | 你给的 token（`version=version=` 那个笔误已修正为一个） |
| 温度标识 | `tmp`（类型 double，名称「温度」） | 接口实际返回 |
| 湿度标识 | `Humi`（类型 double，名称「湿度」） | 接口实际返回 |

> 实测请求：`GET https://iot-api.heclouds.com/thingmodel/query-device-property?product_id=Emmy79L1pK&device_name=device`
> 返回 `code=0`，数据 `tmp=30`、`Humi=60`，**最后上报时间 2026-11-19 11:38:24**。

### 2.1 物模型规格（实测，必须遵守）

`GET https://iot-api.heclouds.com/thingmodel/query-thing-model?product_id=Emmy79L1pK` 返回的真实定义：

| 标识 | 类型 | min | max | step | 单位 | 读写 |
| --- | --- | --- | --- | --- | --- | --- |
| `tmp` | double | 1 | 32 | **0.5** | 摄氏度 / °C | rw |
| `Humi` | double | 30 | 100 | **0.5** | 相对湿度 / %RH | rw |

⚠️ **step 是硬校验**：上报值必须是 0.5 的整数倍，且落在 min~max 内。
否则平台直接拒收，返回：

```json
{"code":2244,"msg":"double not conform step:identifier:tmp"}
```

数据不会落库，云端一直显示上一次的旧值 —— 这一条排查起来非常像「网络不通」，
实测中第一次用 26.6 / 27.2 上报就全被 2244 挡掉了，改成 26.5 / 27.5 立刻成功。

温度超 32℃ 或湿度超 100%RH 时，要么改物模型的 max，要么在 STM32 端把值夹到范围内再发。

⚠️ 两点注意：

1. **token 过期后**（2026-12-31 之后）接口会返回鉴权失败。到时去 OneNET 控制台重新生成设备 token，
   或者在设置里改填「API 访问密钥 access_key」（App 会按官方算法自动签名，不用手工算）。
2. **token 是明文写在 `onenetclient.h` 默认值里的**，方便你直接跑通。
   作业/对外提交前记得清掉，换成自己在设置页填。

---

## 3. 为什么「App 显示已连接」但平台上设备是离线

这是两套完全独立的状态，之前 App 只显示了前者，所以容易误判。现在已拆开：

| 状态 | 谁在维持 | 怎么看 |
| --- | --- | --- |
| 云端接口连通 | App 用 HTTP + token 调 `iot-api.heclouds.com` | App 顶部 chip（请求失败才显示「● 未连接」） |
| 设备在线 | **STM32 自己用 MQTT 长连 `mqtts.heclouds.com:1883`** | App 顶部 chip 的「● 设备在线 / ● 设备离线」，数据来自 `/device/detail` 的 `status` |

`status` 取值：**0 离线 / 1 在线 / 2 未激活**。

关键点：`query-device-property` 返回的是平台**缓存的最后一次属性值**，设备离线照样能读到
（所以会出现「有数据 30.0/60.0，但设备显示离线」这种矛盾）。真正代表设备活着的是
`status`，以及 `last_time`（最后一次连接时间）。

实测你之前的状态：`status=0`、`last_time=2026-11-23 14:48`（当天连过又断了），
而属性数据停在 2026-11-19 11:38 —— 说明 STM32 已经 4 天没成功上报。

---

## 4. 用 MQTT 调试（已实测通过）

这条链路完全不等 STM32：用电脑上的 MQTT 客户端冒充设备上线，就能验证「平台参数对不对、
上报能被接收、下行控制能收到」。

### 4.1 连接参数

| 项 | 值 |
| --- | --- |
| Broker | `mqtts.heclouds.com` |
| 端口 | `1883`（**非 TLS**，不要开 SSL；mqtts 域名走 1883 是明文） |
| Client ID | `device` |
| User Name | `Emmy79L1pK` |
| Password | `version=2018-10-31&res=products%2FEmmy79L1pK%2Fdevices%2Fdevice&et=1798646400&method=md5&sign=p26JlUZbTauqP1Wj1G29Rw%3D%3D` |

⚠️ Client ID 必须严格是 `device`：token 里的 `res` 已经绑死了这个设备名，换名字会鉴权失败。
⚠️ **同一个 Client ID 只能有一个连接**，你用电脑连上会顶掉 STM32；调试前先把板子断电，
或者调试完重启板子。

### 4.2 订阅 / 发布 topic

| 用途 | topic |
| --- | --- |
| 上报温湿度 | `$sys/Emmy79L1pK/device/thing/property/post` |
| 上报回执（排错必订） | `$sys/Emmy79L1pK/device/thing/property/post/reply` |
| 接收平台下发控制 | `$sys/Emmy79L1pK/device/thing/property/set` |
| 回复控制执行结果 | `$sys/Emmy79L1pK/device/thing/property/set_reply` |

上报报文（**值必须是 0.5 的倍数**）：

```json
{"id":"1001","version":"1.0","params":{"tmp":{"value":27.5},"Humi":{"value":59.5}}}
```

控制回执：

```json
{"id":"1001","code":200,"msg":"success"}
```

### 4.3 mqtt.fx 里怎么填

1. 左下齿轮 → `+` 新建配置 → Broker Address `mqtts.heclouds.com`，Port `1883`
2. Client ID `device`，勾掉「Use SSL/TLS」
3. User Name `Emmy79L1pK`，Password 粘上面的 token，Keep Alive 60
4. `Connect` → 成功后 `status` 立刻变 1（App 15 秒内会显示「● 设备在线」）
5. `Subscribe` 标签页订阅第 4.2 节四个 topic
6. `Publish` 标签页选 post topic，粘上报报文 → 发出去，看 post/reply 的回执

### 4.4 实测结论（本次已跑通）

- 连接结果 `Success`，说明 **token、产品ID、设备名全部正确，不存在鉴权问题**
- 第一次上报被拒：`{"code":2244,"msg":"double not conform step:identifier:tmp"}` → 值是 26.6，不是 0.5 倍数
- 改成 26.5 / 27.5 / 28.0 后上报成功，云端属性立刻更新，`status` 变 1
- App 端同步显示「● 设备在线」、温度 28.0℃、湿度 55.0%RH、数据时间实时刷新

> 也就是说：**平台侧一切正常，之前「离线」纯粹是 STM32 没连上来 / 上报值被步长校验挡掉。**

---

## 5. 控制功能的前提（重要）

App 侧的写入接口是 `POST /thingmodel/set-device-property`，但**云端物模型里必须先有对应属性**，
否则平台会返回参数错误。

实测（现在就去写 LED）：

```json
POST /thingmodel/set-device-property
{"product_id":"Emmy79L1pK","device_name":"device","params":{"LED":true}}

→ {"code":10411,"data":null,"msg":"属性设置失败:identifier: LED, error: identifier not exist"}
```

物模型里**只有 `tmp` 和 `Humi`**，没有任何控制类属性，所以现在点 App 的 LED / 蜂鸣器按钮必然失败。
这不是 App 的 bug，是云端没建功能点。

需要在 OneNET 控制台 → 产品 → 物模型里补：

| 属性标识 | 类型 | 读写 | 说明 |
| --- | --- | --- | --- |
| `LED` | bool | 读写 | App 按钮写 true/false |
| `Buzzer` | bool | 读写 | 同上 |
| `cmd` | string | 读写（可选） | 自定义命令用 |

标识名可以改，改完到 App「设置 → 物模型功能点标识」里同步即可。

**STM32 端还要做两件事**（否则下发成功但设备不动）：

1. 订阅下行：
   ```
   $sys/Emmy79L1pK/device/thing/property/set
   ```
   收到：
   ```json
   {"id":"123","version":"1.0","params":{"LED":true,"Buzzer":true}}
   ```
   执行后**必须回复**（App 靠这个判断是否成功）：
   ```
   $sys/Emmy79L1pK/device/thing/property/set_reply
   {"id":"123","code":200,"msg":"success"}
   ```
   `id` 原样带回。

2. 上报属性（把温度湿度换成你的传感器值，**值必须是 0.5 的倍数且在 min~max 内**）：
   ```
   $sys/Emmy79L1pK/device/thing/property/post
   {"id":"1","version":"1.0","params":{"tmp":{"value":27.5},"Humi":{"value":59.5}}}
   ```

> 关于「闪烁」：真正的硬件闪烁建议放在 STM32 端（收到报警标志后本地闪 + 鸣）。
> App 的「闪烁联动」是每 1.2 秒发一次写请求，请求量大，只适合短时间演示。

---

## 6. 怎么跑

### 6.1 Qt Creator（推荐）

1. 打开 Qt Creator，会提示「项目文件已被外部修改」→ 点**重新加载**（`.pro` 结构变了）
2. Kit 选 **Desktop Qt 6.10.3 MinGW 64-bit**
3. `Ctrl+R`

### 6.2 命令行

```powershell
$env:PATH = "D:\QT\Tools\mingw1310_64\bin;D:\QT\6.10.3\mingw_64\bin;$env:PATH"
cd D:\T3_app\build-desktop
D:\QT\6.10.3\mingw_64\bin\qmake.exe D:\T3_app\untitled\untitled.pro -spec win32-g++
D:\QT\Tools\mingw1310_64\bin\mingw32-make.exe -j4
.\debug\untitled.exe
```

### 6.3 HTTPS 依赖已解决（2026-11-24）

**问题**：Qt 的 Android 包里只有 TLS 后端插件 `libplugins_tls_qopensslbackend`，没有
`libssl` / `libcrypto` 本体。装到手机上会这样：

```
W qt.tlsbackend.ossl: Failed to load libssl/libcrypto.
W qt.network.ssl: The backend "cert-only" does not support QSslKey
W qt.network.ssl: QSslSocket::connectToHostEncrypted: TLS initialization failed
```

表现就是 App 能打开、但一直「● 未连接 / 读取失败」。

**已处理**：KDAB 的 `android_openssl` 已下载并放到 `D:\QT\android_openssl`，
`untitled.pro` 里的引用已改成正确的入口文件：

```qmake
ANDROID_OPENSSL_PRI = D:/QT/android_openssl/openssl.pri
exists($$ANDROID_OPENSSL_PRI) { android: include($$ANDROID_OPENSSL_PRI) }
```

⚠️ 两个容易搞错的点：

1. 入口文件叫 **`openssl.pri`**，不是 `ssl.pri`（旧版本 KDAB 包才叫 ssl.pri，写错就静默跳过）。
2. Qt 6.5+ 用的是 `ssl_3/` 目录下的 `libssl_3.so` / `libcrypto_3.so`，不是 `libssl.so`。

装好后 APK 会从 ~28.6 MB 涨到 ~33 MB，`lib/x86_64/` 下能看到这两个文件：

```
lib/x86_64/libcrypto_3.so   3.71 MB
lib/x86_64/libssl_3.so      0.65 MB
```

Debug 构建会走 `no-asm/` 那套 so（`openssl.pri` 里按 `CONFIG(release)` 分支选），包里同样有，
不用额外处理。

⚠️ 改了 `.pro` 必须**重新执行 qmake**（Qt Creator 右键 → Run qmake），否则 `.so` 不会进包。

打包命令（真机 arm64）：

```powershell
$env:JAVA_HOME="D:/QT/jdk-21.0.13+9"; $env:ANDROID_HOME="D:/QT"
$env:ANDROID_SDK_ROOT="D:/QT"; $env:ANDROID_NDK_ROOT="D:/QT/ndk/27.2.12479018"
$env:PATH="D:\QT\Tools\mingw1310_64\bin;D:\QT\platform-tools;D:\QT\jdk-21.0.13+9\bin;$env:PATH"

mkdir D:\T3_app\build-android-arm64
cd D:\T3_app\build-android-arm64
D:\QT\6.10.3\android_arm64_v8a\bin\qmake.bat D:\T3_app\untitled\untitled.pro -spec android-clang
D:\QT\Tools\mingw1310_64\bin\mingw32-make.exe -j4 apk
```

产物在 `android-build\build\outputs\apk\debug\`。

### 6.4 部署到模拟器 Turbo3_app（已实测跑通）

**为什么点绿色三角一直跑不通**，实测是两个独立原因叠在一起：

| 现象 | 真实原因 |
| --- | --- |
| 点运行后"应用程序输出"只有 `Turbo3_app` 的系统日志（`D/SatelliteController: ...`），没有 App 的输出 | Qt 的自动安装那一步没成功，模拟器上装的还是旧包 `org.qtproject.example.T3_app` |
| 就算装上了也一直「● 未连接 / 读取失败」 | 缺 libssl，HTTPS 握手失败（见 6.3） |

排查时先分清这两件事：**设备通不通**和**包装没装**是两回事。

```powershell
# 1. 设备在不在
adb devices                 # 要看到 emulator-5554  device

# 2. 包装没装（注意包名是 untitled，不是 T3_app）
adb shell pm list packages | findstr untitled
# 期望：package:org.qtproject.example.untitled
```

如果只看到 `org.qtproject.example.T3_app`，说明装的是老项目，新包没进去 —— 手动装：

```powershell
$apk = "D:\T3_app\build-android-x86_64\android-build\build\outputs\apk\debug\android-build-debug.apk"
adb install -r $apk
adb shell monkey -p org.qtproject.example.untitled -c android.intent.category.LAUNCHER 1
```

Debug 包用 Android Debug 证书签名，模拟器可直接装，**检查签名**：

```powershell
D:\QT\build-tools\36.0.0\apksigner.bat verify --print-certs $apk
# 期望 Signer #1 certificate DN: C=US, O=Android, CN=Android Debug
```

Release 包是 `android-build-release-unsigned.apk`，**未签名装不上**，要么用 Debug 包，
要么自己用 `apksigner` 签。

**adb 掉线时的处理**（模拟器窗口还开着但 `adb devices` 为空）：

```powershell
adb kill-server
adb start-server
adb devices
```

模拟器被关掉后重启（AVD 已迁到 D 盘：`D:\AndroidAVD\Turbo3_app.avd`，C 盘只留 117 字节的
`C:\Users\Admin\.android\avd\Turbo3_app.ini` 指向它）：

```powershell
$env:ANDROID_SDK_ROOT="D:\QT"; $env:ANDROID_HOME="D:\QT"
D:\QT\emulator\emulator.exe -avd Turbo3_app -no-snapshot-load -gpu host
```

⚠️ Gradle 缓存也已迁到 D 盘（`D:\gradle`），并设了用户级环境变量 `GRADLE_USER_HOME=D:\gradle`。
**迁移后必须重启一次 Qt Creator**，否则它还是按旧环境找 `C:\Users\Admin\.gradle`，
会重新在 C 盘建一份缓存。

> 本次实测：装机后不再出现 `TLS initialization failed`，界面显示「● 设备在线」、
> 温度 28.0℃ / 湿度 55.0%RH，倾角 0.0°「放置安全」，烟雾 0 ppm、火焰「无」，
> 火情横幅绿色「环境正常，设备放置安全」。
> 注：pitch/roll/smoke/flame 显示 0 是因为 **STM32 还没上报这几项**，云端对已建但无数据的属性返回 0。

---

## 7. 常见问题

| 现象 | 原因 / 处理 |
| --- | --- |
| chip 显示「● 设备离线」，但温度湿度有数 | 正常现象：数据是平台缓存值。设备没连 MQTT → 看 STM32 是否上电联网、clientId 是否被别的客户端顶掉 |
| 上报后云端数据不更新，日志里没报错 | 订 `post/reply` 看回执。`code:2244` 就是值不满足 step=0.5 的倍数 |
| mqtt.fx 连不上，返回 not authorized | token 过期、或 Client ID 不是 `device`（token 的 res 绑死了设备名） |
| 日志「还没填 access_key」 | 设置里 access_key 和 token 都空着。本机已预置 token，若被清空就粘回去 |
| 日志「code=401 / 鉴权失败」 | token 过期（2026-12-31），重新生成 |
| 日志「云端没有返回温湿度属性」 | 功能点标识写错了，当前应为 `tmp` / `Humi` |
| 显示「数据时间 11-19 11:38（4 天前）」 | 接口通、设备没在上报。检查 STM32 是否开机联网 |
| 点 LED 报 `code 10411 identifier not exist` | 物模型没建 `LED` 属性，见第 5 节 |
| 点 LED 报「设备返回 xxx」/ 一直超时 | 属性建了，但设备没订阅 `thing/property/set`，或没回 `set_reply` |
| 界面右侧被切 | 窗口太窄，拖动加宽即可（手机上走 QScrollArea 纵向滚动） |
| 打 APK 后一直转圈 | 缺 android_openssl，见 6.3 |

---

## 8. 新增：设备姿态 / 烟雾 / 火焰 / 自动断电（2026-11-24）

### 8.1 界面新增了什么

| 模块 | 内容 |
| --- | --- |
| 设备姿态卡片 | 大数字显示合成倾角，右上 chip「放置安全 / 放置不安全」，下方显示俯仰/横滚原始分量 |
| 烟雾 / 火焰卡片 | 烟雾浓度（ppm）、火焰检测（有 / 无） |
| 火情结论卡 | 一条彩色横幅（安全绿 / 预警橙 / 火警红 / 放弃深红）+ 损失累计进度条 |
| 姿态与火情判定 | 四个可调阈值：倾角上限 30°、烟雾预警 300ppm、烟雾火警 800ppm、损失阈值 100 分 |
| 自动断电 | 勾选后，火情判定成立立即写 `power=false`，不需要人盯着 |
| 设备电源按钮 | 在「远程控制」里，手动通 / 断电（红=已断电，绿=通电） |
| 演示数据 | 勾选后本地每秒造一组数据，不联网，用来验证判定逻辑 |

### 8.2 判定规则（都在 `fireguard.cpp` 里，纯本地计算不打网络）

**倾角**：云端只上传 pitch / roll 两个分量，App 侧合成：

```
总倾角 = arccos( cos(pitch) · cos(roll) )
```

单轴倾斜时退化为该轴的绝对值，两轴同时倾斜给出更大的合成角。
超过「倾角上限」（默认 30°）→ 判「放置不安全」，**只提示、不断电**（倾斜不是火情）。

**火情四级**：

| 等级 | 触发条件 | 动作 |
| --- | --- | --- |
| Safe 安全 | 烟雾 < 300ppm 且无明火 | 不动 |
| Warn 烟雾预警 | 烟雾 ≥ 300ppm（但没到 800、没见火） | **立即断电** |
| Fire 火警 | 火焰=1 或 烟雾 ≥ 800ppm | 已断电，继续报警 |
| Gone 不值得挽救 | 损失累计 ≥ 100 分 | 保持断电，只报警 |

断电时机对应你的要求「火灾可能影响设备正常工作时立即断电」：**只要烟雾超过预警线就先断电**，
不等明火出现 —— 火烧到设备再断就晚了。

**损失累计**（每秒结算一次，全部在 App 本地算）：

| 当前等级 | 每秒变化 |
| --- | --- |
| Safe | −2 分（环境恢复后缓慢回退，最低 0） |
| Warn | +1 分 |
| Fire | +5 分 |

累计到 `lossLimit`（默认 100 分）→ 锁定「不值得挽救」，**一旦判定就锁定，不因数据恢复而解除**。

⚠️ 掉线保护：两次采样的间隔 ≤0 或 >10 秒时不计损失分。
否则设备离线半小时后重新上线，一个火警就会凭空涨出 150 分。

### 8.3 ⚠️ 云端必须补 5 个属性，否则这些卡片永远显示「--」

实测当前物模型（`GET /thingmodel/query-thing-model?product_id=Emmy79L1pK`）**仍然只有 `tmp` 和 `Humi`**：

```json
"properties":[{"identifier":"Humi",...},{"identifier":"tmp",...}]
```

新功能要取的 5 个属性一个都没有。去 OneNET 控制台 → 产品 → 物模型，逐个添加：

| 标识 | 名称 | 类型 | 范围 | step | 读写 |
| --- | --- | --- | --- | --- | --- |
| `pitch` | 俯仰角 | double | −180 ~ 180 | **0.1** | 读写 |
| `roll` | 横滚角 | double | −180 ~ 180 | **0.1** | 读写 |
| `smoke` | 烟雾浓度 | double | 0 ~ 1000 | **1** | 读写 |
| `flame` | 火焰检测 | int32 | 0 ~ 1 | 1 | 读写 |
| `power` | 电源 | bool | — | — | **读写** |

⚠️ **step 千万不能设成 0.5**。平台对 double 做 step 硬校验，值不是 step 的整数倍直接返回
`code 2244` 且不落库。角度要精确到 0.1°，所以 step 必须是 0.1（若遇到 2244，改 0.01 更保险）。

属性名可以自己改，改完到 App「设置 → 物模型功能点标识」里同步，这 5 个标识都能单独填。

### 8.4 STM32 端上报格式

```json
$sys/Emmy79L1pK/device/thing/property/post
{"id":"1","version":"1.0","params":{
  "tmp":{"value":27.5},
  "Humi":{"value":59.5},
  "pitch":{"value":12.3},
  "roll":{"value":-5.7},
  "smoke":{"value":380},
  "flame":{"value":1}
}}
```

断电指令走下行，板子要订阅 `thing/property/set` 并照 `set_reply` 回复：

```json
{"id":"123","version":"1.0","params":{"power":false}}
```

收到就**立刻切断负载继电器**（或进低功耗），再回：

```json
{"id":"123","code":200,"msg":"success"}
```

> 只断 App 里的显示没用 —— `power` 最终得由 STM32 收到后真正执行。
> 想更保险，可以在 STM32 上再加一道本地兜底：只要 smoke 连续 3 秒超阈值，不等云端直接断电。

### 8.5 演示模式（不联网也能验收）

勾选「演示数据（不联网，本地造数据验证判定逻辑）」后，App 每秒自造一组数据，按时间轴推进：

| 时间 | 数据 | 预期界面 |
| --- | --- | --- |
| 0–8 秒 | 倾角 5.8°，烟雾 110ppm，无火 | 绿色「环境正常，设备放置安全」，损失 0 |
| 9–18 秒 | 俯仰 40° / 横滚 2°（合成 ≈40.0°） | chip 转红「放置不安全」，横幅橙「请固定设备」，**不断电** |
| 19–32 秒 | 烟雾 380ppm | 橙「烟雾预警 → 已立即断电」，电源按钮变红，损失开始 +1/秒 |
| 33–60 秒 | 烟雾 900ppm + 火焰=1 | 红「火警」，损失 +5/秒 |
| 约 38 秒累计点 | 损失到 100 分 | 深红「不值得挽救，保持断电，仅继续报警」 |

演示模式全程**不写云端**，断电只改本地界面状态，不会打扰真实设备。

### 8.6 本次验证记录（实测数值）

独立测试程序（`D:\T3_app\fireguard_test`，纯逻辑、不联网）跑出来的实际值：

| 用例 | 实际结果 |
| --- | --- |
| pitch=0, roll=0 | 合成 0.00°，安全 |
| pitch=30, roll=0 | 合成 30.00°，**不安全=否**（边界值，超 30 才算） |
| pitch=40, roll=0 | 合成 40.00°，不安全=是 |
| pitch=20, roll=20 | 合成 27.99°，安全（两轴合成后仍未超限） |
| pitch=0, roll=45 | 合成 45.00°，不安全=是 |
| 烟雾 290ppm 无火 | Safe |
| 烟雾 310ppm 无火 | Warn，建议断电 |
| 烟雾 790ppm 无火 | Warn（未到 800） |
| 烟雾 820ppm 无火 | Fire |
| 烟雾 50ppm + 火焰=1 | Fire（见火即火警，与烟雾值无关） |
| 火情时间线（10s 正常 → 10s 预警 → 火警持续） | 第 38 秒累计到 100 分，判定「不值得挽救」，之后锁定不回落 |
| 掉线 60 秒后火警 | 损失分 0（不计时）；恢复 1 秒后 +5 |
| 四个属性全缺 | Safe / 不断电 / 0 分（不误判） |

界面部分已在本机桌面版截图确认：倾角卡片、烟雾/火焰卡片、四级彩色横幅、红色损失条、
红色的「设备电源：已断电」按钮均按预期变化。

### 8.7 顺手修掉的一个坑

QDoubleSpinBox 默认吃滚轮事件：**鼠标停在阈值输入框上滚动页面，会把阈值改掉**（实测把 300 滚成 240）。
自动断电依赖这些阈值，误改等于关掉了保护。现已换成 `NoWheelSpinBox`（`wheelEvent` 直接
`ignore()`），滚轮只滚页面、不改数值。

### 8.8 新增文件清单

```
untitled/fireguard.h        判定引擎接口（阈值 / 输入 / 等级 / 决策，全中文注释）
untitled/fireguard.cpp      判定实现（倾角合成、分级、损失累计、四套文案）
untitled/pro                已加入 fireguard.cpp / fireguard.h
fireguard_test/             独立的数值验证程序（不影响主工程，可随时删）
```

Qt Creator 里会提示「项目文件被外部修改」→ 点**重新加载**，然后 `Ctrl+R` 即可。
