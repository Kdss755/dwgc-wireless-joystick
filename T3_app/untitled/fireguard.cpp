#include "fireguard.h"

#include <QtMath>
#include <QtGlobal>
#include <QStringList>

void FireGuard::setConfig(const GuardConfig &cfg)
{
    m_cfg = cfg;
}

void FireGuard::reset()
{
    m_loss         = 0.0;
    m_everExceeded = false;
}

GuardDecision FireGuard::evaluate(const GuardInput &in, double dtSec)
{
    GuardDecision d;
    d.lossLimit = m_cfg.lossLimit;

    // ---------------- 1. 姿态：两个角度分量合成总倾角 ----------------
    if (in.hasPitch || in.hasRoll) {
        d.hasTilt = true;
        const double p = in.hasPitch ? in.pitch : 0.0;
        const double r = in.hasRoll  ? in.roll  : 0.0;

        // 相对水平面的总偏转角：arccos(cos(pitch)·cos(roll))
        // 单轴倾斜时退化为 |pitch| 或 |roll|，两轴同时倾斜会给出更大的合成角
        double c = qCos(qDegreesToRadians(p)) * qCos(qDegreesToRadians(r));
        c = qBound(-1.0, c, 1.0);                 // 浮点误差可能让 c 略微越界
        d.tiltAngle  = qRadiansToDegrees(qAcos(c));
        d.tiltUnsafe = (d.tiltAngle > m_cfg.tiltLimit);
    }

    // ---------------- 2. 火情瞬时等级 ----------------
    d.hasSmoke = in.hasSmoke;
    d.smoke    = in.smoke;
    d.hasFlame = in.hasFlame;
    d.flame    = in.flame;

    FireLevel lv = FireLevel::Safe;
    if ((in.hasFlame && in.flame != 0)
        || (in.hasSmoke && in.smoke >= m_cfg.smokeFire)) {
        lv = FireLevel::Fire;                     // 见到明火，或烟雾已到火警浓度
    } else if (in.hasSmoke && in.smoke >= m_cfg.smokeWarn) {
        lv = FireLevel::Warn;                     // 只有烟雾但已超预警线
    }

    if (m_everExceeded)
        lv = FireLevel::Gone;                     // 一旦判定放弃，保持锁定

    // ---------------- 3. 损失累计 ----------------
    // dtSec <= 0 或 > 10 秒都不计时：设备掉线时不能凭空白涨损失分
    if (!m_everExceeded && dtSec > 0.0 && dtSec <= 10.0) {
        switch (lv) {
        case FireLevel::Safe: m_loss = qMax(0.0, m_loss - 2.0 * dtSec); break;
        case FireLevel::Warn: m_loss += 1.0 * dtSec; break;
        case FireLevel::Fire: m_loss += 5.0 * dtSec; break;
        case FireLevel::Gone: break;
        }

        if (m_loss >= m_cfg.lossLimit) {
            m_everExceeded = true;
            lv = FireLevel::Gone;
        }
    }

    d.level          = lv;
    d.lossScore      = m_loss;
    d.lossExceeded   = m_everExceeded;
    d.salvageable    = (lv != FireLevel::Gone);
    d.shouldCutPower = (lv != FireLevel::Safe);   // 只要火情不是「安全」就建议断电

    // ---------------- 4. 结论文案 ----------------
    QStringList bits;
    if (d.hasTilt) {
        bits << QStringLiteral("倾角 %1°（上限 %2°）")
                    .arg(d.tiltAngle, 0, 'f', 1)
                    .arg(m_cfg.tiltLimit, 0, 'f', 0);
    }
    if (d.hasSmoke)
        bits << QStringLiteral("烟雾 %1 ppm").arg(d.smoke, 0, 'f', 0);
    if (d.hasFlame)
        bits << (d.flame != 0 ? QStringLiteral("检测到明火")
                              : QStringLiteral("无明火"));
    d.detail = bits.join(QStringLiteral(" · "));

    switch (lv) {
    case FireLevel::Gone:
        d.headline = QStringLiteral("损失累计 %1 分，已超过 %2 分阈值 → 判定不值得挽救，"
                                    "保持断电，仅继续报警")
                         .arg(d.lossScore, 0, 'f', 0)
                         .arg(m_cfg.lossLimit, 0, 'f', 0);
        break;
    case FireLevel::Fire:
        d.headline = QStringLiteral("火警：检测到明火或浓烟 → 已立即切断设备电源");
        break;
    case FireLevel::Warn:
        d.headline = QStringLiteral("烟雾预警：烟雾 %1 ppm 超过 %2 ppm → 火灾可能波及设备，"
                                    "已立即断电")
                         .arg(d.smoke, 0, 'f', 0)
                         .arg(m_cfg.smokeWarn, 0, 'f', 0);
        break;
    default:
        if (d.tiltUnsafe) {
            d.headline = QStringLiteral("设备放置不安全：倾角 %1° 超过 %2° → 请固定设备")
                             .arg(d.tiltAngle, 0, 'f', 1)
                             .arg(m_cfg.tiltLimit, 0, 'f', 0);
        } else {
            d.headline = QStringLiteral("环境正常，设备放置安全");
        }
        break;
    }

    return d;
}
