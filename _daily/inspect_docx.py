# -*- coding: utf-8 -*-
"""列出三份 docx 的章节结构与表格数量，供确定「每日在哪追加」。"""
from docx import Document
from pathlib import Path

files = [
    r'D:\DWGC\项目数据记录与理论对照.docx',
    r'D:\DWGC\项目问题与解决记录.docx',
    r'D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx',
]

for f in files:
    p = Path(f)
    print('=' * 70)
    print(p.name, '|', p.stat().st_size, 'B')
    print('=' * 70)
    d = Document(f)
    n_tbl = len(d.tables)
    print('段落数 %d，表格数 %d' % (len(d.paragraphs), n_tbl))
    print('--- 标题/短段（前 60 条） ---')
    cnt = 0
    for para in d.paragraphs:
        t = para.text.strip()
        if not t:
            continue
        st = para.style.name or ''
        if st.startswith('Heading') or len(t) <= 40:
            print('  [%s] %s' % (st, t[:60]))
            cnt += 1
            if cnt >= 60:
                break
    print('--- 表格规模 ---')
    for i, tb in enumerate(d.tables):
        head = ' | '.join(c.text.strip().replace('\n', ' ')[:12] for c in tb.rows[0].cells)
        print('  表%d: %d行 x %d列  首行: %s' % (i + 1, len(tb.rows), len(tb.columns), head[:110]))
    print()
