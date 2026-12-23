import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
for f in [r'D:\DWGC\_t\figcheck\任务书1.docx', r'D:\DWGC\_t\figcheck\任务书模版.docx']:
    print('==========',f,'==========')
    d=docx.Document(f)
    for p in d.paragraphs:
        if p.text.strip(): print(p.text)
    for ti,t in enumerate(d.tables):
        print('--- TABLE',ti,'---')
        seen=set()
        for row in t.rows:
            cells=[]
            for c in row.cells:
                if id(c._tc) in seen: continue
                seen.add(id(c._tc)); cells.append(c.text.strip())
            print(' || '.join(cells))
