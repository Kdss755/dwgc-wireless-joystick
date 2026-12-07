# -*- coding: utf-8 -*-
import shutil, zipfile, os, re, sys
src = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
dst = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_统一字体版.docx"
shutil.copy2(src, dst)
from docx import Document
from lxml import etree
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
d = Document(dst)
mapping = {"楷体":"宋体","KaiTi":"宋体","楷体_GB2312":"宋体","隶书":"黑体","LiSu":"黑体"}
cnt = {"楷体":0,"隶书":0}
for el in d.element.body.iter(W+"rFonts"):
    for k, v in list(el.attrib.items()):
        if v in mapping:
            el.set(k, mapping[v])
            if v.startswith("楷"): cnt["楷体"] += 1
            elif v.startswith("隶"): cnt["隶书"] += 1
d.save(dst)
print("替换属性数:", cnt)
# 复核
d2 = Document(dst)
left = 0
for el in d2.element.body.iter(W+"rFonts"):
    for v in el.attrib.values():
        if v in ("楷体","隶书"): left += 1
print("残留楷体/隶书属性:", left)
print("大小(KB):", round(os.path.getsize(dst)/1024))
print("输出:", dst)
