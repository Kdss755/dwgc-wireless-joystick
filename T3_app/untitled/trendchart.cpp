#include "trendchart.h"

#include <QPainter>
#include <QPainterPath>
#include <QFont>

namespace {

/** 画一条归一化后的折线 + 最新点高亮 */
void drawSeries(QPainter &p, const QRectF &plot, const QVector<double> &data,
                double fullScale, const QColor &color)
{
    if (data.isEmpty())
        return;

    const int    n     = data.size();
    const double stepX = (n > 1) ? plot.width() / double(n - 1) : 0.0;

    QPainterPath path;
    for (int i = 0; i < n; ++i) {
        const double x = plot.left() + stepX * i;
        const double v = qBound(0.0, data.at(i), fullScale);
        const double y = plot.bottom() - (v / fullScale) * plot.height();
        if (i == 0)
            path.moveTo(x, y);
        else
            path.lineTo(x, y);
    }

    p.setPen(QPen(color, 2.2));
    p.setBrush(Qt::NoBrush);
    p.drawPath(path);

    // 最新点
    const double xLast = plot.left() + stepX * (n - 1);
    const double vLast = qBound(0.0, data.last(), fullScale);
    const double yLast = plot.bottom() - (vLast / fullScale) * plot.height();
    p.setPen(QPen(color.lighter(150), 1.0));
    p.setBrush(color);
    p.drawEllipse(QPointF(xLast, yLast), 3.2, 3.2);
}

} // namespace

TrendChart::TrendChart(QWidget *parent)
    : QWidget(parent)
{
    setMinimumHeight(150);
}

QSize TrendChart::sizeHint() const
{
    return QSize(340, 200);
}

QSize TrendChart::minimumSizeHint() const
{
    return QSize(240, 150);
}

void TrendChart::appendSample(double temperature, double humidity)
{
    m_temp.append(temperature);
    m_hum.append(humidity);
    while (m_temp.size() > m_capacity) m_temp.removeFirst();
    while (m_hum.size()  > m_capacity) m_hum.removeFirst();
    update();
}

void TrendChart::clearSamples()
{
    m_temp.clear();
    m_hum.clear();
    update();
}

void TrendChart::setThresholds(double tempHigh, double humHigh)
{
    m_tempLimit = tempHigh;
    m_humLimit  = humHigh;
    update();
}

void TrendChart::setAlarm(bool on)
{
    if (m_alarm == on)
        return;
    m_alarm = on;
    update();
}

void TrendChart::paintEvent(QPaintEvent *event)
{
    Q_UNUSED(event)

    QPainter p(this);
    p.setRenderHint(QPainter::Antialiasing, true);

    const QRectF r = QRectF(rect()).adjusted(0.5, 0.5, -0.5, -0.5);

    // 背景（预警时泛红）
    p.setPen(Qt::NoPen);
    p.setBrush(m_alarm ? QColor(58, 22, 26) : QColor(26, 31, 38));
    p.drawRoundedRect(r, 14, 14);

    const QRectF plot = r.adjusted(16, 34, -16, -20);
    if (plot.width() < 8 || plot.height() < 8)
        return;

    // 网格
    p.setPen(QPen(QColor(56, 64, 76), 1, Qt::SolidLine));
    for (int i = 0; i <= 4; ++i) {
        const double y = plot.top() + plot.height() * i / 4.0;
        p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y));
    }

    const auto yForTemp = [&](double v) {
        return plot.bottom() - (qBound(0.0, v, 50.0) / 50.0) * plot.height();
    };
    const auto yForHum = [&](double v) {
        return plot.bottom() - (qBound(0.0, v, 100.0) / 100.0) * plot.height();
    };

    // 阈值虚线
    p.setPen(QPen(QColor(255, 122, 92, 170), 1, Qt::DashLine));
    p.drawLine(QPointF(plot.left(), yForTemp(m_tempLimit)),
               QPointF(plot.right(), yForTemp(m_tempLimit)));
    p.setPen(QPen(QColor(94, 205, 205, 170), 1, Qt::DashLine));
    p.drawLine(QPointF(plot.left(), yForHum(m_humLimit)),
               QPointF(plot.right(), yForHum(m_humLimit)));

    // 曲线
    drawSeries(p, plot, m_temp, 50.0, QColor(255, 159, 67));    // 温度：橙
    drawSeries(p, plot, m_hum,  100.0, QColor(34, 193, 195));   // 湿度：青

    // 标题 + 图例
    QFont f = p.font();
    f.setPointSizeF(8.0);
    p.setFont(f);

    p.setPen(QColor(160, 170, 185));
    p.drawText(QPointF(r.left() + 16, r.top() + 20),
               QStringLiteral("温湿度趋势（温 0~50℃ / 湿 0~100%RH）"));

    // 右上角图例：色点 + 文字，逐块排布，避免叠字
    const QFontMetrics fm(f);
    double lx = r.right() - fm.horizontalAdvance(QStringLiteral("温度")) * 2
                - fm.horizontalAdvance(QStringLiteral("湿度")) - 46;
    const double cy = r.top() + 20;

    p.setPen(Qt::NoPen);
    p.setBrush(QColor(255, 159, 67));
    p.drawEllipse(QPointF(lx, cy - 3), 3.5, 3.5);
    p.setPen(QColor(160, 170, 185));
    p.drawText(QPointF(lx + 8, cy), QStringLiteral("温度"));
    lx += 8 + fm.horizontalAdvance(QStringLiteral("温度")) + 14;

    p.setPen(Qt::NoPen);
    p.setBrush(QColor(34, 193, 195));
    p.drawEllipse(QPointF(lx, cy - 3), 3.5, 3.5);
    p.setPen(QColor(160, 170, 185));
    p.drawText(QPointF(lx + 8, cy), QStringLiteral("湿度"));

    if (m_temp.isEmpty()) {
        p.setPen(QColor(110, 118, 130));
        p.drawText(plot, Qt::AlignCenter, QStringLiteral("等待数据…"));
    }
}
