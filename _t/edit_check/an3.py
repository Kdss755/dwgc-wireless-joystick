# -*- coding: utf-8 -*-
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
xml = open(r"D:\DWGC\_t\edit_check\word_document.xml", encoding="utf-8").read()
paras = list(re.finditer(r'<w:p[ >].*?</w:p>', xml, flags=re.S))
def ptext(s):
    return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', s))
pat = re.compile(r'退避|重连|三个心跳|丢三个|8888|8889|4210|192\.168\.4|端口|网关|心跳|ack|ACK|断线')
for i, m in enumerate(paras):
    t = ptext(m.group(0))
    if pat.search(t):
        print(f"[{i}] {t[:300]}")
        print()
