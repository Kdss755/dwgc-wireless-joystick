# -*- coding: utf-8 -*-
import docx, re
from docx.table import Table
from docx.shared import Pt
d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
out=[]
def paras_of(doc):
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    yield p
                for tt in c.tables:
                    for r2 in tt.rows:
                        for c2 in r2.cells:
                            for p in c2.paragraphs:
                                yield p
from collections import Counter
sp=Counter(); digitfont=Counter(); bodyfont=Counter()
for p in paras_of(d):
    txt=p.text.strip()
    if not txt: continue
    pf=p.paragraph_format
    r=pf.line_spacing
    if r is None: key='None'
    elif isinstance(r,float) or isinstance(r,int): key=f'倍数{r}'
    else: key=f'固定{r.pt:.1f}pt'
    if len(txt)>30:
        sp[key]+=1
    for run in p.runs:
        if not run.text.strip(): continue
        ea=None
        if run._element.rPr is not None and run._element.rPr.rFonts is not None:
            ea=run._element.rPr.rFonts.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia')
        ascii_=run.font.name
        if re.search(r'\d', run.text):
            digitfont[f'ascii={ascii_} ea={ea} size={run.font.size.pt if run.font.size else None}']+=1
        bodyfont[f'ascii={ascii_} ea={ea} size={run.font.size.pt if run.font.size else None}']+=1
out.append('长段落行距分布: '+str(sp.most_common(8)))
out.append('含数字run字体(前8): '+str(digitfont.most_common(8)))
out.append('全部run字体(前8): '+str(bodyfont.most_common(8)))
# 表2.3 延续表结构
for ti,t in enumerate(d.tables):
    for row in t.rows:
        for c in row.cells:
            for tt in c.tables:
                if '（续）' in '\n'.join(x.text for x in tt.rows[0].cells):
                    out.append(f'续表格 {ti}: rows={len(tt.rows)} cols={len(tt.columns)}')
                    for r2 in tt.rows[:3]:
                        out.append('   | '+ ' | '.join(x.text.strip()[:14] for x in r2.cells))
open(r"D:\DWGC\_audit\fmt2.txt","w",encoding="utf-8").write('\n'.join(out))
print('ok')
