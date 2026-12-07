import docx
from docx.oxml.ns import qn
p = r"李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = docx.Document(p)
out=[]
idx=0
for ch in d.element.body.iterchildren():
    if ch.tag == qn('w:p'):
        txt = "".join(n.text or "" for n in ch.iter(qn('w:t')))
        st = ch.find(qn('w:pPr'))
        style=''
        if st is not None:
            ps = st.find(qn('w:pStyle'))
            if ps is not None: style = ps.get(qn('w:val'))
        out.append(f"[{idx}] P style={style} :: {txt}")
        idx+=1
    elif ch.tag == qn('w:tbl'):
        out.append(f"[{idx}] === TABLE ===")
        idx+=1
open('_t/rev.txt','w',encoding='utf-8').write("\n".join(out))
print(len(out))
