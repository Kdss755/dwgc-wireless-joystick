# -*- coding: utf-8 -*-
p = r"D:\DWGC\_audit\mfig3.py"
s = open(p, encoding="utf-8").read()
a = '["采集模块", "ADC 四轴与扳机", "三路按键扫描", "供电分压监测"]'
b = '["采集模块", "ADC 四轴与扳机", "I2C 六轴体感 100 Hz", "三路按键+供电检测"]'
assert a in s
s = s.replace(a, b)

c = '["ADC1 四轴与扳机", "5 ms 定时采样"], ["三键 + OLED", "状态与引导"],'
d = '["ADC1 四轴与扳机", "I2C 六轴体感 · 5 ms"], ["三键 + OLED", "状态与引导"],'
assert c in s
s = s.replace(c, d)

s = s.replace(r"fig_func.png", r"fig_func2.png").replace(r"fig_arch.png", r"fig_arch2.png").replace(r"fig_flow.png", r"fig_flow2.png")
open(p, "w", encoding="utf-8").write(s)
print("patched")
