#ifndef TRENDCHART_H
#define TRENDCHART_H

#include <QWidget>
#include <QVector>
#include <QPointF>

/**
 * 自绘温湿度趋势图
 *  - 不依赖 Qt Charts（Android 部署时少一个模块，打包更省事）
 *  - 温度按 0~50℃ 归一，湿度按 0~100%RH 归一，两条线共用画布
 *  - 阈值以虚线标出，超限时底色微红
 */
class TrendChart : public QWidget
{
    Q_OBJECT
public:
    explicit TrendChart(QWidget *parent = nullptr);

    void appendSample(double temperature, double humidity);
    void clearSamples();

    void setThresholds(double tempHigh, double humHigh);
    void setAlarm(bool on);

    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;

protected:
    void paintEvent(QPaintEvent *event) override;

private:
    QVector<double> m_temp;
    QVector<double> m_hum;
    int    m_capacity   = 60;    // 最多保留的点数
    double m_tempLimit  = 35.0;  // 温度上限（画虚线）
    double m_humLimit   = 80.0;  // 湿度上限（画虚线）
    bool   m_alarm      = false;
};

#endif // TRENDCHART_H
