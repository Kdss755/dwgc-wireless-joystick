import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')

FONT_PATH = r'C:\Windows\Fonts\simsun.ttc'
assert Path(FONT_PATH).exists(), 'simsun font missing'
S = 12  # px per mm
W, H = 140.0, 74.5
img = Image.new('RGB', (int(W * S), int(H * S)), 'white')
d = ImageDraw.Draw(img)

def font(pt):
    return ImageFont.truetype(FONT_PATH, int(round(pt * S * 25.4 / 72.0)))

def pt(x, y):
    return (int(round(x * S)), int(round((H - y) * S)))

def box(x0, y0, x1, y1, text, ft, lw=1.2):
    p0 = pt(x0, y1); p1 = pt(x1, y0)
    width = max(1, int(round(lw * S * 25.4 / 72.0)))
    d.rectangle([p0, p1], outline='black', width=width)
    cx, cy = pt((x0 + x1) / 2, (y0 + y1) / 2)
    d.text((cx, cy), text, font=ft, fill='black', anchor='mm', align='center')

def line(pts, lw=1.2):
    width = max(1, int(round(lw * S * 25.4 / 72.0)))
    xy = [pt(x, y) for x, y in pts]
    d.line(xy, fill='black', width=width)

# Root
box(32, 64.5, 108, 72.5, '无线体感游戏摇杆系统', font(12), lw=1.4)
line([(70, 64.5), (70, 59.5)])
line([(46.5, 59.5), (116, 59.5)])
line([(46.5, 59.5), (46.5, 57.0)])
line([(116, 59.5), (116, 57.0)])

# Main headers
box(3, 50.5, 90, 57.0, '终端固件（ESP32-S3）', font(10.5), lw=1.4)
box(94, 50.5, 138, 57.0, '上位机与移动端', font(10.5), lw=1.4)

left_labels = [
    ('摇杆与扳机采集', '滤波与死区处理'),
    ('坐标映射与双模输出', '无线传输与链路保持'),
    ('校准模式', '电源与异常管理'),
    ('参数存储', '体感姿态输入'),
]
row_h = 8.2; row_gap = 2.2; top_y = 48.0
centers_left = []
for r in range(4):
    y1 = top_y - r * (row_h + row_gap)
    y0 = y1 - row_h
    centers_left.append((y0 + y1) / 2)
    box(5, y0, 45, y1, left_labels[r][0], font(8.5))
    box(49, y0, 89, y1, left_labels[r][1], font(8.5))
line([(47, 50.5), (47, centers_left[-1])])
for cy in centers_left:
    line([(45, cy), (49, cy)])

right_labels = ['实时显示', '按键映射与宏定义', '移动端配置与引导', '配置档案管理', '辅助诊断']
rh = 7.2; rg = 1.8; rtop = 48.4
centers_right = []
for r, lab in enumerate(right_labels):
    y1 = rtop - r * (rh + rg)
    y0 = y1 - rh
    centers_right.append((y0 + y1) / 2)
    box(98, y0, 136, y1, lab, font(8.5))
line([(96, 50.5), (96, centers_right[-1])])
for cy in centers_right:
    line([(96, cy), (98, cy)])

out = Path(r'D:\DWGC\_t\figcheck\func_modules_new.png')
img.save(out)
print(out, out.stat().st_size, img.size)