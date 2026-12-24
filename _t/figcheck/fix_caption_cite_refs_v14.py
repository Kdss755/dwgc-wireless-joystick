import sys, zipfile, copy, re
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
XML='{http://www.w3.org/XML/1998/namespace}'
def q(t): return W+t

src=Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
dst=Path(r'D:\DWGC\_t\figcheck\updated_20261224_fix_v14.docx')
with zipfile.ZipFile(src) as z: parts={n:z.read(n) for n in z.namelist()}
root=etree.fromstring(parts['word/document.xml']); body=root.find(q('body'))
styles=etree.fromstring(parts['word/styles.xml'])

def ensure_ppr(p):
    ppr=p.find(q('pPr'))
    if ppr is None:
        ppr=etree.Element(q('pPr')); p.insert(0,ppr)
    return ppr

# ---------- 1. 内容表样式由 Table Grid(9) 改为 Normal Table(8)，避免编辑视图把样式网格线当成表线 ----------
cnt=0
for t in body.iter(q('tbl')):
    tblPr=t.find(q('tblPr'))
    if tblPr is None: continue
    b=tblPr.find(q('tblBorders'))
    if b is None: continue
    top=b.find(q('top'))
    if top is not None and top.get(q('val'))=='single' and top.get(q('sz'))=='12':
        ps=tblPr.find(q('tblStyle'))
        if ps is not None:
            ps.set(q('val'),'8')
            cnt+=1
print('content tables style ->8:',cnt)

# ---------- 2. 题注/图注全部显式设为宋体五号，并把 caption 样式里的西文 Arial 改掉 ----------
for s in styles.findall(q('style')):
    if s.get(q('styleId'))=='2':
        rpr=s.find(q('rPr'))
        rf=rpr.find(q('rFonts'))
        for attr in ('ascii','hAnsi','eastAsia','cs'):
            rf.set(q(attr),'宋体')
        rf.set(q('hint'),'eastAsia')

RPR_ORDER=['rStyle','rFonts','b','bCs','i','iCs','caps','smallCaps','strike','dstrike','outline','shadow','emboss','imprint','noProof','snapToGrid','vanish','webHidden','color','spacing','w','kern','position','sz','szCs','highlight','u','effect','bdr','shd','fitText','vertAlign','rtl','cs','em','lang','eastAsianLayout','specVanish','oMath']
def reorder_rpr(rpr):
    kids=list(rpr)
    def key(el):
        tag=el.tag.split('}')[1]
        return RPR_ORDER.index(tag) if tag in RPR_ORDER else 999
    for el in sorted(kids,key=key): rpr.append(el)
def style_rpr_font(rpr, sz='21'):
    rf=rpr.find(q('rFonts'))
    if rf is None:
        rf=etree.Element(q('rFonts')); rpr.append(rf)
    for attr in ('ascii','hAnsi','eastAsia','cs'):
        rf.set(q(attr),'宋体')
    rf.set(q('hint'),'eastAsia')
    for tag in ('sz','szCs'):
        el=rpr.find(q(tag))
        if el is None:
            el=etree.Element(q(tag)); rpr.append(el)
        el.set(q('val'),sz)
    col=rpr.find(q('color'))
    if col is None:
        col=etree.Element(q('color')); rpr.append(col)
    col.set(q('val'),'000000')
    reorder_rpr(rpr)
def set_run_font(r, sz='21'):
    rpr=r.find(q('rPr'))
    if rpr is None:
        rpr=etree.Element(q('rPr')); r.insert(0,rpr)
    style_rpr_font(rpr,sz)

cap_count=0
for p in body.iter(q('p')):
    ppr=p.find(q('pPr'))
    if ppr is None: continue
    ps=ppr.find(q('pStyle'))
    if ps is None or ps.get(q('val'))!='2': continue
    txt=''.join(t.text or '' for t in p.iter(q('t')))
    if not re.match(r'^(表|图)\s*\d',txt.strip()): continue
    cap_count+=1
    for r in p.findall(q('r')):
        set_run_font(r)
    # 段落标记也统一
    p_rpr=ppr.find(q('rPr'))
    if p_rpr is None:
        p_rpr=etree.SubElement(ppr,q('rPr'))
    style_rpr_font(p_rpr,'21')
print('caption paragraphs set to SimSun 10.5pt:',cap_count)

# ---------- 3. 参考文献段落改为左对齐，消除两端对齐造成的英文单词间距过大 ----------
inref=False; ref_count=0
for p in body.iter(q('p')):
    txt=''.join(t.text or '' for t in p.iter(q('t'))).strip()
    if txt=='3.3  参考文献' or ('参考文献' in txt and len(txt)<20):
        inref=True; continue
    if inref and txt.startswith('['):
        ppr=ensure_ppr(p)
        jc=ppr.find(q('jc'))
        if jc is None: jc=etree.SubElement(ppr,q('jc'))
        jc.set(q('val'),'left')
        ref_count+=1
    if inref and ('指导教师' in txt or '教师意见' in txt):
        break
print('reference paragraphs set left-aligned:',ref_count)

# ---------- 4. 正文上标引文 [n] 套上 HYPERLINK 域，Ctrl+单击跳到参考文献 refn 书签 ----------
def make_run(child):
    r=etree.Element(q('r')); r.append(child); return r

cite_count=0
for r in list(body.iter(q('r'))):
    rpr=r.find(q('rPr'))
    if rpr is None: continue
    va=rpr.find(q('vertAlign'))
    if va is None or va.get(q('val'))!='superscript': continue
    txt=''.join(t.text or '' for t in r.iter(q('t')))
    m=re.fullmatch(r'\[(\d+)\]',txt)
    if not m: continue
    n=m.group(1)
    # 跳过参考文献区（正常参考文献的[n]不在上标，这里只做双保险）
    disp=copy.deepcopy(r)
    runs=[]
    r1=etree.Element(q('r')); fc1=etree.SubElement(r1,q('fldChar')); fc1.set(q('fldCharType'),'begin'); runs.append(r1)
    r2=etree.Element(q('r')); it=etree.SubElement(r2,q('instrText')); it.set(XML+'space','preserve'); it.text=f' HYPERLINK \\l "ref{n}" '; runs.append(r2)
    r3=etree.Element(q('r')); fc2=etree.SubElement(r3,q('fldChar')); fc2.set(q('fldCharType'),'separate'); runs.append(r3)
    runs.append(disp)
    r4=etree.Element(q('r')); fc3=etree.SubElement(r4,q('fldChar')); fc3.set(q('fldCharType'),'end'); runs.append(r4)
    cur=r
    for nr in runs:
        cur.addnext(nr); cur=nr
    r.getparent().remove(r)
    cite_count+=1
print('citation hyperlink fields added:',cite_count)

# ---------- 5. 图2.1明确为终端功能模块图，正文同步改成“终端功能划分” ----------
for p in body.iter(q('p')):
    ts=p.findall('.//'+q('t'))
    txt=''.join(t.text or '' for t in ts)
    if '功能划分如图2.1所示' in txt and len(ts)==1:
        ts[0].text=ts[0].text.replace('功能划分如图2.1所示','终端功能划分如图2.1所示')
        print('updated text -> 终端功能划分')
    if txt.strip()=='图2.1功能模块图':
        nonempty=[t for t in ts if (t.text or '').strip()]
        if nonempty:
            nonempty[0].text='图2.1  终端功能模块图'
            for t in nonempty[1:]:
                t.text=''
        print('updated caption fig2.1')

parts['word/document.xml']=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
parts['word/styles.xml']=etree.tostring(styles,xml_declaration=True,encoding='UTF-8',standalone=True)
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as zo:
    for n,data in parts.items(): zo.writestr(n,data)
print('saved',dst)