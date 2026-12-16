#ifndef FIREGUARD_H
#define FIREGUARD_H

#include <QString>

/**
 * 安全策略阈值
 * 全部暴露到界面上让用户可调，默认值来自常见 MQ2 / 火焰传感器的经验值。
 */
struct GuardConfig
{
    double tiltLimit  = 30.0;    // 倾角上限(°)，超过即判定「放置不安全」
    double smokeWarn  = 300.0;   // 烟雾预警阈值(ppm)
    double smokeFire  = 800.0;   // 烟雾火警阈值(ppm)
    double lossLimit  = 100.0;   // 损失累计阈值(分)，超过即判定「不值得挽救」
};

/** 一次采样的原始输入（可能缺项，缺项表示该传感器这次没数据） */
struct GuardInput
{
    bool   hasPitch = false;
    bool   hasRoll  = false;
    bool   hasSmoke = false;
    bool   hasFlame = false;
    double pitch    = 0.0;       // 俯仰角(°)
    double roll     = 0.0;       // 横滚角(°)
    double smoke    = 0.0;       // 烟雾浓度(ppm)
    int    flame    = 0;         // 0 无火 / 1 检测到火焰
};

/** 火情等级，数值越大越危险 */
enum class FireLevel
{
    Safe = 0,    // 安全
    Warn = 1,    // 烟雾预警：火灾可能影响设备，应立即断电
    Fire = 2,    // 明火 / 浓烟
    Gone = 3     // 损失超过阈值，判定不值得挽救
};

/** 决策输出 */
struct GuardDecision
{
    // 姿态
    bool    hasTilt     = false;
    double  tiltAngle   = 0.0;     // 合成倾角(°)
    bool    tiltUnsafe  = false;   // 是否超过倾角上限

    // 火情
    bool    hasSmoke    = false;
    double  smoke       = 0.0;
    bool    hasFlame    = false;
    int     flame       = 0;
    FireLevel level     = FireLevel::Safe;

    // 损失评估
    double  lossScore     = 0.0;   // 累计损失分
    double  lossLimit     = 100.0;
    bool    lossExceeded  = false; // 已判定不值得挽救
    bool    salvageable   = true;  // 当前是否还值得挽救

    // 动作建议
    bool    shouldCutPower = false; // 是否应当立即断电
    QString headline;               // 一句话结论（界面横幅）
    QString detail;                 // 细节说明（倾角/烟雾/火焰原始值）
};

/**
 * 火情与姿态决策引擎（纯逻辑，不碰网络）
 *
 * 判定规则：
 *  1. 倾角：pitch/roll 两个角度分量合成为总倾角，超过 tiltLimit 判「放置不安全」。
 *     合成方式：total = arccos(cos(pitch)·cos(roll))，即相对水平面的实际偏转。
 *  2. 火情分级：
 *        flame=1 或 smoke>=smokeFire  → Fire
 *        smoke>=smokeWarn             → Warn
 *        其余                          → Safe
 *  3. 损失累计（每秒）：
 *        Safe → -2 分（环境恢复后缓慢回退，最低 0）
 *        Warn → +1 分
 *        Fire → +5 分
 *     累计值超过 lossLimit 后锁定为 Gone，表示设备已不值得继续抢救。
 *  4. 断电：等级达到 Warn 即建议断电（火灾迟早会波及设备，先断电保命）。
 */
class FireGuard
{
public:
    void        setConfig(const GuardConfig &cfg);
    GuardConfig config() const { return m_cfg; }

    /** 清零累计状态（换设备、手动复位、开始新一轮监控时调用） */
    void reset();

    /**
     * 评估一次
     * @param in    本次采样
     * @param dtSec 距上次评估的实际秒数；<=0 或 >10 秒（认为数据中断）都不累计损失分
     */
    GuardDecision evaluate(const GuardInput &in, double dtSec);

private:
    GuardConfig m_cfg;
    double      m_loss        = 0.0;               // 累计损失分
    bool        m_everExceeded = false;            // 一旦判定放弃就锁定，不因数据恢复而解除
};

#endif // FIREGUARD_H
