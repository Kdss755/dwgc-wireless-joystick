"""在 F407 实物图上标注摇杆/按键接线位置（v5 定稿）。

底图：已有资源/f407开发板正面.jpg (1080x2400)，竖构图。

关键突破（由用户指出 UART1/2/3 跳线座后核实）：
  三个 UART 座都是 2 列 x 3 行的二选一跳线结构，中排固定接 MCU。
  丝印实读：左=A WIFI A、中=A 485 A、右=TO USB，即从左到右 UART3/UART2/UART1：
      UART3  上=P6 排针   中=PB10/PB11   下=ESP8266
      UART2  上=P5 排针   中=PA2/PA3     下=RS485 芯片
      UART1  上=CH340G    中=PA9/PA10    下=P4 排针
  引脚号：左列 1/3/5 = 上/中/下，右列 2/4/6 = 上/中/下（对应 TX、RX 两列）。

  因此把【中间 485 座 = UART2】跳线改插【上+中】（左列 1-3、右列 2-4），
  PA2(ADC1_IN2)/PA3(ADC1_IN3) 就直通 P5 排针的 TX2/RX2 孔，零焊接。
  这比原来"扳机去焊 RP1 中间脚(PA5)"好得多，PA5 降为备用。

  【最右 TO USB 座也必须插满上+中】它是板载 CH340G 的通道，
  printf 的唯一出口；这个座空着，串口一条日志都不会出来。

最终 4 路全插孔：
  摇杆X -> PA2 (P5 的 TX2 孔)      跳线 UART2 左列 1-3
  摇杆Y -> PA3 (P5 的 RX2 孔)      跳线 UART2 右列 2-4
  扳机  -> PB0 (TFTLCD 排母 34 脚)  无跳线要求
  (备用) PB1 (TFTLCD 排母 31 脚)
  供电  -> P3 的 VDD3V3 / GND（万用表确认）
  按键  -> 板载 KEY1/2/3 (PE2/PE3/PE4)
"""

from PIL import Image, ImageDraw, ImageFont
import math

SRC = r"d:\DWGC\已有资源\f407开发板正面.jpg"
OUT = r"d:\DWGC\_prestudy\接线标注_F407.png"

RED = (215, 25, 25)
BLUE = (15, 85, 200)
GREEN = (0, 125, 55)
ORANGE = (225, 115, 0)
PURPLE = (130, 40, 160)

im = Image.open(SRC).convert("RGB")
d = ImageDraw.Draw(im)
FB = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 30)


def box(xy, color, w=7):
    d.rectangle(xy, outline=color, width=w)


def tag(x, y, text, color, font=FB, pad=11):
    bb = d.textbbox((0, 0), text, font=font)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    d.rectangle((x - pad, y - pad, x + w + pad, y + h + pad),
                fill=(255, 255, 255), outline=color, width=4)
    d.text((x, y), text, font=font, fill=color)


def arrow(x1, y1, x2, y2, color, w=6, head=15):
    d.line((x1, y1, x2, y2), fill=color, width=w)
    a = math.atan2(y2 - y1, x2 - x1)
    p = [(x2, y2),
         (x2 - head * math.cos(a - 0.55), y2 - head * math.sin(a - 0.55)),
         (x2 - head * math.cos(a + 0.55), y2 - head * math.sin(a + 0.55))]
    d.polygon(p, fill=color)


def dot(cx, cy, color, r=15, w=5):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=w)


# ===== ① 右摇杆 -> TFTLCD 排母：X=34脚(PB0), Y=31脚(PB1) =====
# 偶数脚 2..34 在上排（靠板边），奇数脚 1..33 在下排（靠芯片）。
# 34 脚是最右；31 脚在下排从右数第 2 个（33 在最右）。
box((258, 700, 642, 792), RED, w=5)
dot(631, 714, RED)          # 34 = CLK = PB0
dot(608, 776, RED)          # 31 = T_PEN = PB1
tag(40, 372, "① 右摇杆: X->34脚(PB0)  Y->31脚(PB1)", RED)
tag(40, 450, "   31 脚 = 下排从右数第 2 个", RED)
arrow(430, 496, 596, 758, RED)

# ===== ② 跳线座：丝印实读 左->右 = A WIFI A / A 485 A / TO USB =====
# 即 UART3(WIFI) / UART2(RS485) / UART1(CH340G)。要改的是【中间 485 座】。
box((432, 1490, 620, 1592), BLUE)
box((497, 1506, 556, 1584), BLUE, w=5)      # 重点：中间 485 座 = UART2
tag(40, 1318, "② 三座左->右 = WIFI(3) / 485(2) / USB(1)", BLUE)
tag(40, 1398, "   改中间 485 座：插【上+中】", BLUE)
tag(40, 1478, "   最右 USB 座也要插满，否则无串口", BLUE)
arrow(350, 1530, 492, 1545, BLUE)

# ===== ③ 左摇杆 -> P5 排针：丝印 TXD2 / RXD2 那两个孔 =====
box((574, 1848, 676, 1926), GREEN)
tag(40, 1962, "③ 左摇杆: X->TXD2孔  Y->RXD2孔", GREEN)
tag(40, 2042, "   P4 / P6 的孔一个都不要接（无 ADC）", GREEN)
arrow(340, 1954, 600, 1932, GREEN)

# ===== ④ 摇杆供电 -> 排母 24/28 脚 (3.3V)、22/26 脚 (GND) =====
# 绝对不要用 P4/P5/P6 的 5V 孔：摇杆会输出 0~5V，把 ADC 打满甚至损脚。
dot(518, 714, PURPLE)       # 24 = VDD
dot(563, 714, PURPLE)       # 28 = VDD
dot(495, 776, PURPLE)       # 22 = GND
dot(541, 776, PURPLE)       # 26 = GND
tag(40, 560, "④ 摇杆 VCC -> 24/28脚(3.3V)，GND -> 22/26脚", PURPLE)
tag(40, 638, "   插之前先用万用表量 24 脚对 GND 是不是 3.3V", PURPLE)
arrow(420, 622, 520, 704, PURPLE)

# ===== ⑤ 板载按键 =====
box((95, 1842, 470, 1932), ORANGE)
tag(40, 2320, "A/B/C = 板载 KEY1/2/3", ORANGE)
arrow(300, 2312, 300, 1938, ORANGE)

# ===== ⑥ 电源警告 =====
tag(40, 190, "警告：摇杆VCC必须 3.3V！P4/P5/P6 的 5V 孔一律拔掉", RED)

im.save(OUT)
print("saved", OUT, im.size)
