import sys, zipfile, copy
from pathlib import Path
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def q(t): return W+t

src=Path(r'D:\DWGC\_t\figcheck\current_review.docx')
dst=Path(sys.argv[1] if len(sys.argv)>1 else r'D:\DWGC\_t\figcheck\updated_20261224_fix_v11.docx')
b1=int(sys.argv[2]) if len(sys.argv)>2 else 5
b2=int(sys.argv[3]) if len(sys.argv)>3 else 3
b3=int(sys.argv[4]) if len(sys.argv)>4 else 4
with zipfile.ZipFile(src) as z: parts={n:z.read(n) for n in z.namelist()}
root=etree.fromstring(parts['word/document.xml']); body=root.find(q('body'))

def find_table(rows_len, tokens):
    for t in body.iter(q('tbl')):
        rows=t.findall(q('tr'))
        if len(rows)==rows_len:
            txt=''.join(x.text or '' for x in rows[0].iter(q('t')))
            if all(tok in txt for tok in tokens):
                return t
    raise RuntimeError(f'table not found {rows_len} {tokens}')

def ensure_ppr(p):
    ppr=p.find(q('pPr'))
    if ppr is None:
        ppr=etree.Element(q('pPr')); p.insert(0,ppr)
    return ppr

def add_keepnext(p):
    ppr=ensure_ppr(p)
    if ppr.find(q('keepNext')) is None:
        kn=etree.Element(q('keepNext'))
        ps=ppr.find(q('pStyle'))
        if ps is not None: ps.addnext(kn)
        else: ppr.insert(0,kn)

def split_table(tbl, break_idx, cont_caption):
    par=tbl.getparent(); idx=par.index(tbl)
    rows=tbl.findall(q('tr'))
    assert 1 < break_idx < len(rows)
    # original caption paragraph immediately before table
    cap_src=par[idx-1]
    cap=copy.deepcopy(cap_src)
    first=True
    for t in cap.iter(q('t')):
        if first:
            t.text=cont_caption; first=False
        else:
            t.text=''
    add_keepnext(cap)
    # part A
    tblA=copy.deepcopy(tbl)
    for tr in tblA.findall(q('tr')): tblA.remove(tr)
    for tr in rows[:break_idx]: tblA.append(copy.deepcopy(tr))
    # part B with repeated header
    tblB=copy.deepcopy(tbl)
    for tr in tblB.findall(q('tr')): tblB.remove(tr)
    hdr=copy.deepcopy(rows[0])
    for p in hdr.iter(q('p')): add_keepnext(p)
    tblB.append(hdr)
    for tr in rows[break_idx:]: tblB.append(copy.deepcopy(tr))
    # empty paragraph carrying an explicit page break -> forces continuation table to next page
    pbr=etree.Element(q('p'))
    r=etree.SubElement(pbr,q('r'))
    br=etree.SubElement(r,q('br')); br.set(q('type'),'page')
    par.remove(tbl)
    par.insert(idx, tblA)
    par.insert(idx+1, pbr)
    par.insert(idx+2, cap)
    par.insert(idx+3, tblB)
    print(f'split break={break_idx}: A rows={len(tblA.findall(q("tr")))} B rows={len(tblB.findall(q("tr")))} total_orig={len(rows)}')

t1=find_table(14,['信号','ADC'])
t2=find_table(10,['字段','长度/B'])
t3=find_table(7,['任务书条款'])
t4=find_table(8,['指标（任务书条款）'])

split_table(t1,b1,'表2.1（续）  引脚分配')
split_table(t2,b2,'表2.2（续）  上行数据帧格式')
split_table(t3,b3,'表2.3（续）  主要指标与验证方法')

# 表2.4整表高度略紧一点，补偿续表标题与重复表头带来的纵向增量
for p in t4.iter(q('p')):
    ppr=ensure_ppr(p)
    sp=ppr.find(q('spacing'))
    if sp is None: sp=etree.SubElement(ppr,q('spacing'))
    sp.set(q('line'),'250'); sp.set(q('lineRule'),'exact')

parts['word/document.xml']=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
parts['word/media/image2.png']=Path(r'D:\DWGC\_t\figcheck\figs_simple\image2_connected.png').read_bytes()
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as zo:
    for n,data in parts.items(): zo.writestr(n,data)
print('saved',dst)
