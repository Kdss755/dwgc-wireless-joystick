# -*- coding: utf-8 -*-
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
p = r"D:\DWGC\_t\edit_check\word_document.xml"
xml = open(p, encoding="utf-8").read()
paras = list(re.finditer(r'<w:p[ >].*?</w:p>', xml, flags=re.S))
print("paragraphs:", len(paras))
def ptext(s):
    return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', s))
keys = ['8888','8889','192.168.4','三级退避','退避','丢','心跳','200 ms','400 ms','800 ms','图 2.2','图2.2','100 Hz','200 Hz','采样周期','4210','升级','OTA','应用层','上位机与移动端层']
for i, m in enumerate(paras):
    s = m.group(0); t = ptext(s)
    hit = [k for k in keys if k in t]
    if 'graphicData' in s or 'blip' in s:
        print(f"--- [{i}] DRAWING")
        for mm in re.finditer(r'<wp:extent[^>]*/>|<wp:docPr[^>]*/>|<a:ext [^>]*/>|<a:blip[^>]*/>|<pic:cNvPr[^>]*/>', s):
            print("   ", mm.group(0)[:240])
    if hit:
        print(f"[{i}] {hit} :: {t[:160]}{'...' if len(t)>160 else ''}")
