# -*- coding: utf-8 -*-
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
xml = open(r"D:\DWGC\_t\edit_check\word_document.xml", encoding="utf-8").read()
paras = list(re.finditer(r'<w:p[ >].*?</w:p>', xml, flags=re.S))
print(paras[74].group(0))
print("\n\n########## 104 drawing ##########\n")
print(paras[104].group(0)[:3000])
