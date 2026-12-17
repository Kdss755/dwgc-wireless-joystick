# -*- coding: utf-8 -*-
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
xml = open(r"D:\DWGC\_t\edit_check\word_document.xml", encoding="utf-8").read()
paras = list(re.finditer(r'<w:p[ >].*?</w:p>', xml, flags=re.S))
def ptext(s):
    return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', s))
targets = [25, 74, 94, 183, 264]
for i in targets:
    s = paras[i].group(0)
    print("="*25, i, "="*25)
    runs = re.findall(r'<w:r[ >].*?</w:r>', s, flags=re.S)
    for j, r in enumerate(runs):
        t = ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', r))
        rpr = re.search(r'<w:rPr>.*?</w:rPr>', r, flags=re.S)
        rprs = rpr.group(0)[:120] if rpr else '(none)'
        if t or j < 2:
            print(f"  r{j}: {t!r}   rPr={rprs}")
