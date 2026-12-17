# -*- coding: utf-8 -*-
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
xml = open(r"D:\DWGC\_t\edit_check\word_document.xml", encoding="utf-8").read()
paras = list(re.finditer(r'<w:p[ >].*?</w:p>', xml, flags=re.S))
def ptext(s):
    return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', s))
for i in (25, 74, 94, 103, 183, 215, 232, 264):
    s = paras[i].group(0)
    print("="*20, i, "="*20)
    print(ptext(s))
