/**
 * FireGuard 判定引擎的数值验证程序
 *  只跑纯逻辑，不联网；每条用例打印实际值，方便和预期比对
 */
#include "fireguard.h"

#include <QCoreApplication>
#include <QTextStream>

static QTextStream out(stdout);

static const char *levelText(FireLevel lv)
{
    switch (lv) {
    case FireLevel::Gone: return "Gone(不值得挽救)";
    case FireLevel::Fire: return "Fire(火警)";
    case FireLevel::Warn: return "Warn(烟雾预警)";
    default:              return "Safe(安全)";
    }
}

static void caseTilt(double pitch, double roll)
{
    GuardConfig c;                       // 默认 tiltLimit = 30°
    FireGuard g;
    g.setConfig(c);

    GuardInput in;
    in.hasPitch = true; in.pitch = pitch;
    in.hasRoll  = true; in.roll  = roll;

    const GuardDecision d = g.evaluate(in, 0.0);
    out << QString("倾角 pitch=%1 roll=%2 -> 合成=%3° 不安全=%4\n")
               .arg(pitch, 0, 'f', 1)
               .arg(roll, 0, 'f', 1)
               .arg(d.tiltAngle, 0, 'f', 2)
               .arg(d.tiltUnsafe ? "是" : "否");
}

static void caseFire(double smoke, int flame)
{
    GuardConfig c;
    FireGuard g;
    g.setConfig(c);

    GuardInput in;
    in.hasSmoke = true; in.smoke = smoke;
    in.hasFlame = true; in.flame = flame;

    const GuardDecision d = g.evaluate(in, 0.0);
    out << QString("烟雾=%1ppm 火焰=%2 -> 等级=%3 建议断电=%4\n")
               .arg(smoke, 0, 'f', 0)
               .arg(flame)
               .arg(levelText(d.level))
               .arg(d.shouldCutPower ? "是" : "否");
}

/** 模拟一条火情时间线，每秒评估一次，看损失分怎么涨、什么时候判定放弃 */
static void caseLossTimeline()
{
    GuardConfig c;                       // lossLimit = 100
    FireGuard g;
    g.setConfig(c);

    out << "\n损失累计时间线（每秒一次，dt=1s）：\n";
    out << "  秒 | 烟雾 火焰 | 等级              | 损失分 | 超阈值\n";

    // 前 10 秒正常，接着 10 秒烟雾预警(380)，之后一直是火警(950 + 火焰)
    int goneAt = -1;
    for (int sec = 1; sec <= 60; ++sec) {
        GuardInput in;
        in.hasSmoke = true;
        in.hasFlame = true;
        if (sec <= 10)       { in.smoke = 100.0; in.flame = 0; }
        else if (sec <= 20)  { in.smoke = 380.0; in.flame = 0; }
        else                 { in.smoke = 950.0; in.flame = 1; }

        const GuardDecision d = g.evaluate(in, 1.0);
        if (d.lossExceeded && goneAt < 0)
            goneAt = sec;

        // 只打印关键节点，避免刷屏
        if (sec <= 3 || sec == 10 || sec == 20 || sec == 25 || sec == 30
            || (goneAt > 0 && sec >= goneAt - 2 && sec <= goneAt + 2) || sec == 60) {
            out << QString("%1 | %2 %3 | %4 | %5 | %6\n")
                       .arg(sec, 3)
                       .arg(in.smoke, 4, 'f', 0)
                       .arg(in.flame)
                       .arg(QString(levelText(d.level)).leftJustified(17))
                       .arg(d.lossScore, 6, 'f', 0)
                       .arg(d.lossExceeded ? "是" : "否");
        }
    }
    out << QString("→ 第 %1 秒判定「不值得挽救」，锁定后不再回落\n").arg(goneAt);
}

/** 掉线保护：dt 太大（数据中断很久）时不该白涨损失分 */
static void caseGapProtect()
{
    GuardConfig c;
    FireGuard g;
    g.setConfig(c);

    GuardInput in;
    in.hasSmoke = true; in.smoke = 950.0; in.hasFlame = true; in.flame = 1;

    const GuardDecision d1 = g.evaluate(in, 60.0);   // 断了 60 秒
    out << QString("\n掉线 60 秒后火警：损失分=%1（预期 0，不计时）\n")
               .arg(d1.lossScore, 0, 'f', 1);

    const GuardDecision d2 = g.evaluate(in, 1.0);    // 正常 1 秒
    out << QString("恢复正常 1 秒后：损失分=%1（预期 5）\n")
               .arg(d2.lossScore, 0, 'f', 1);
}

/** 数据缺失：没有任何安全属性时不应误判 */
static void caseMissing()
{
    GuardConfig c;
    FireGuard g;
    g.setConfig(c);

    GuardInput in;                  // 全部 has*=false
    const GuardDecision d = g.evaluate(in, 1.0);
    out << QString("\n无任何安全数据：等级=%1 断电=%2 损失分=%3（预期 Safe/否/0）\n")
               .arg(levelText(d.level))
               .arg(d.shouldCutPower ? "是" : "否")
               .arg(d.lossScore, 0, 'f', 1);
}

int main(int argc, char *argv[])
{
    QCoreApplication app(argc, argv);

    out << "=== 1. 倾角合成 ===\n";
    caseTilt(0, 0);
    caseTilt(30, 0);
    caseTilt(40, 0);
    caseTilt(20, 20);
    caseTilt(0, 45);

    out << "\n=== 2. 火情分级 ===\n";
    caseFire(100, 0);
    caseFire(290, 0);
    caseFire(310, 0);
    caseFire(790, 0);
    caseFire(820, 0);
    caseFire(50, 1);

    caseLossTimeline();
    caseGapProtect();
    caseMissing();

    out.flush();
    return 0;
}
