import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
for f in [r'D:\DWGC\已有资源\参考文献撰写规范.docx', r'D:\DWGC\已有资源\题目及其要求.docx', r'D:\DWGC\已有资源\李阳-2025520957-无线体感游戏摇杆系统设计与实现.docx']:
    print('==========', f, '==========')
    d=docx.Document(f)
    for p in d.paragraphs:
        if p.text.strip(): print(p.text)
    for ti,t in enumerate(d.tables):
        print('--- TABLE',ti,'---')
        for row in t.rows:
            print(' | '.join(c.text.strip().replace('\n',' / ') for c in row.cells))
