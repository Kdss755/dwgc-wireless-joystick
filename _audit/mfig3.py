import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.font_manager import FontProperties

CM = 1 / 2.54
FP10 = FontProperties(fname=r"C:\Windows\Fonts\simsun.ttc", size=10.5)
FP9 = FontProperties(fname=r"C:\Windows\Fonts\simsun.ttc", size=9)


def box(ax, x, y, w, h, lines, step=0.75, lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0",
                                linewidth=lw, edgecolor="black", facecolor="white"))
    n = len(lines)
    total = (n - 1) * step
    for i, ln in enumerate(lines):
        yy = y + h / 2 + total / 2 - i * step
        ax.text(x + w / 2, yy, ln, ha="center", va="center", fontproperties=FP10)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=9, linewidth=0.9, color="black",
                                 shrinkA=0, shrinkB=0))


def new_fig(W, H):
    fig = plt.figure(figsize=(W * CM, H * CM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    return fig, ax


def draw_func(path):
    W, H = 13.4, 10.0
    fig, ax = new_fig(W, H)
    box(ax, 3.2, 8.85, 7.0, 1.1, ["无线体感游戏摇杆系统"], lw=1.6)
    ax.plot([2.05, 11.35], [8.35, 8.35], color="black", lw=0.9)
    ax.plot([6.7, 6.7], [8.85, 8.35], color="black", lw=0.9)
    for cx in (2.05, 4.95, 7.85, 10.75):
        arrow(ax, cx, 8.35, cx, 7.92)

    cards = [
        (0.35, 5.4, ["采集模块", "ADC 四轴与扳机", "I2C 六轴体感 100 Hz", "三路按键+供电检测"]),
        (6.75, 5.4, ["处理模块", "中位值+三点平均", "一阶低通 τ≈7 ms", "死区与分段映射"]),
        (0.35, 2.2, ["通信模块", "UDP 100 帧/s", "USB HID 双模", "断线与三级退避"]),
        (6.75, 2.2, ["交互与存储", "OLED 显示与引导", "NVS 四套档案", "上位机 / 移动端"]),
    ]
    for x, y, lines in cards:
        box(ax, x, y, 6.0, 2.5, lines, step=0.68)

    ax.text(W / 2, 0.95, "采集—处理—通信为主链，交互与存储贯穿各环节",
            ha="center", va="center", fontproperties=FP10)

    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)


def draw_arch(path):
    W, H = 13.4, 7.6
    fig, ax = new_fig(W, H)
    lx, lw = 0.2, 2.55
    rows = [
        (5.90, "云平台\n配置层",
         [["OneNET 物模型", "4 套档案 + 摘要"], ["固件升级通道", "HTTP 分片 / CRC"]]),
        (4.10, "应用层",
         [["上位机 Qt 6", "坐标·曲线·参数"], ["移动端 Qt for Android", "引导·下发·备份"]]),
        (2.30, "无线链路层",
         [["2.4 GHz Wi-Fi / UDP", "100 帧/s，心跳 10 帧/s"], ["断线判定 + 三级退避", "200 / 400 / 800 ms"]]),
    ]
    bh = 1.5
    for y, label, blocks in rows:
        box(ax, lx, y, lw, bh, label.split("\n"), step=0.6, lw=1.1)
        n = len(blocks)
        avail = 13.0 - 3.05
        bw = (avail - 0.35 * (n - 1)) / n
        for i, lines in enumerate(blocks):
            box(ax, 3.05 + i * (bw + 0.35), y, bw, bh, lines, step=0.6, lw=1.0)

    # 终端层
    y = 0.50
    box(ax, lx, y, lw, bh, ["终端层", "ESP32-S3"], step=0.6, lw=1.1)
    blocks = [["ADC1 四轴与扳机", "I2C 六轴体感 · 5 ms"], ["三键 + OLED", "状态与引导"],
              ["USB HID / NVS", "免驱·四套配置"]]
    n = len(blocks)
    avail = 13.0 - 3.05
    bw = (avail - 0.35 * (n - 1)) / n
    for i, lines in enumerate(blocks):
        box(ax, 3.05 + i * (bw + 0.35), y, bw, bh, lines, step=0.6, lw=1.0)

    ax.text(W / 2, 0.22, "", ha="center", va="center", fontproperties=FP9)

    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)


def draw_flow(path):
    W, H = 13.4, 8.8
    fig, ax = new_fig(W, H)
    bw, bh = 3.9, 2.3
    x1, x2, x3 = 0.4, 4.75, 9.1
    y1, y2, y3 = 6.2, 3.4, 0.7

    box(ax, x1, y1, bw, bh, ["① 定时采样", "ADC1 四轴与扳机", "200 Hz"], step=0.68)
    box(ax, x2, y1, bw, bh, ["② 平滑去抖", "中位值 + 3 点平均"], step=0.68)
    box(ax, x3, y1, bw, bh, ["③ 一阶低通", "τ=7 ms，α≈0.51", "群延迟 ≈4.8 ms"], step=0.68)
    box(ax, x3, y2, bw, bh, ["④ 圆形死区", "半径 2%—10%", "默认 5%"], step=0.68)
    box(ax, x2, y2, bw, bh, ["⑤ 校准与映射", "五点校准", "分段线性映射"], step=0.68)
    box(ax, x1, y2, bw, bh, ["⑥ 归一化输出", "int16", "-1000 ～ +1000"], step=0.68)
    box(ax, x1, y3, bw, bh, ["⑦ 帧封装", "16 B 定长", "序号递增"], step=0.68)
    box(ax, x2, y3, 8.25, bh, ["输出与链路", "UDP 100 帧/s ｜ USB HID 1 ms", "断线 1 帧内回中"], step=0.68)

    arrow(ax, x1 + bw, y1 + bh / 2, x2, y1 + bh / 2)
    arrow(ax, x2 + bw, y1 + bh / 2, x3, y1 + bh / 2)
    arrow(ax, x3 + bw / 2, y1, x3 + bw / 2, y2 + bh)
    arrow(ax, x3, y2 + bh / 2, x2 + bw, y2 + bh / 2)
    arrow(ax, x2, y2 + bh / 2, x1 + bw, y2 + bh / 2)
    arrow(ax, x1 + bw / 2, y2, x1 + bw / 2, y3 + bh)
    arrow(ax, x1 + bw, y3 + bh / 2, x2, y3 + bh / 2)

    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)


draw_func(r"D:\DWGC\_audit\fig_func2.png")
draw_arch(r"D:\DWGC\_audit\fig_arch2.png")
draw_flow(r"D:\DWGC\_audit\fig_flow2.png")
print("done")

