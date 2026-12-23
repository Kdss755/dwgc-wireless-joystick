import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
for f in [r'D:\DWGC\_t\figcheck\任务书1_conv.docx', r'D:\DWGC\_t\figcheck\任务书模版_conv.docx']:
    print('==========',f,'==========')
    d=docx.Document(f)
    for p in d.paragraphs:
        if p.text.strip(): print(p.text)
    for ti,t in enumerate(d.tables):
        print('--- TABLE',ti,'---')
        for row in t.rows:
            seen=set(); cells=[]
            for c in row.cells:
                if id(c._tc) in seen: continue
                seen.add(id(c._tc)); cells.append(c.text.strip().replace('\n',' / '))
            print(' || '.join(cells))
