import sys, os, zipfile, shutil, tempfile
from pathlib import Path
from lxml import etree
from docx import Document
from docx.oxml.ns import qn
sys.stdout.reconfigure(encoding='utf-8')

SRC = Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
NEW_IMG = Path(r'D:\DWGC\_t\figcheck\func_modules_new.png')
BACKUP = Path(r'D:\DWGC\_backup\王阳-2025520957-李阳-物联网（3+2）-2023-01.20261224-三线表与功能图修改前.docx')
BACKUP.parent.mkdir(parents=True, exist_ok=True)
if not BACKUP.exists():
    shutil.copy2(SRC, BACKUP)
print('backup:', BACKUP, BACKUP.exists())

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def ptext(el): return ''.join(t.text or '' for t in el.iter(W+'t'))

def walk_tables(el, out):
    for ch in el:
        tag = etree.QName(ch).localname
        if tag == 'tbl':
            out.append(ch)
        if tag in ('tc','tr','body','txbxContent','sdt','sdtContent','tbl'):
            walk_tables(ch, out)

def child_before(parent, new_el, successors):
    for i, ch in enumerate(parent):
        if etree.QName(ch).localname in successors:
            return i
    return len(parent)

def make_border(tag, val, sz):
    e = etree.Element(W+tag)
    e.set(W+'val', val)
    if val != 'none':
        e.set(W+'sz', str(sz))
        e.set(W+'space', '0')
        e.set(W+'color', 'auto')
    else:
        e.set(W+'sz', '0')
        e.set(W+'space', '0')
        e.set(W+'color', 'auto')
    return e

def normalize_three_line_tbl(tbl):
    tblPr = tbl.find(W+'tblPr')
    if tblPr is None:
        tblPr = etree.Element(W+'tblPr'); tbl.insert(0, tblPr)
    old = tblPr.find(W+'tblBorders')
    if old is not None:
        tblPr.remove(old)
    borders = etree.Element(W+'tblBorders')
    for tag, val, sz in [('top','single',12),('left','none',0),('bottom','single',12),
                         ('right','none',0),('insideH','none',0),('insideV','none',0)]:
        borders.append(make_border(tag, val, sz))
    # tblBorders goes after tblInd and before shd/tblLayout/tblCellMar
    idx = child_before(tblPr, borders, {'shd','tblLayout','tblCellMar','tblLook','tblCaption','tblDescription'})
    tblPr.insert(idx, borders)

    trs = tbl.findall(W+'tr')
    for ri, tr in enumerate(trs):
        # row properties: repeat header row; forbid row splitting across pages
        trPr = tr.find(W+'trPr')
        if trPr is None:
            trPr = etree.Element(W+'trPr'); tr.insert(0, trPr)
        if trPr.find(W+'cantSplit') is None:
            cs = etree.Element(W+'cantSplit')
            idx = child_before(trPr, cs, {'trHeight','tblHeader','tblCellSpacing','jc','hidden','ins','del','trPrChange'})
            trPr.insert(idx, cs)
        if ri == 0 and trPr.find(W+'tblHeader') is None:
            th = etree.Element(W+'tblHeader')
            idx = child_before(trPr, th, {'tblCellSpacing','jc','hidden','ins','del','trPrChange'})
            trPr.insert(idx, th)

        for tc in tr.findall(W+'tc'):
            tcPr = tc.find(W+'tcPr')
            if tcPr is None:
                tcPr = etree.Element(W+'tcPr'); tc.insert(0, tcPr)
            oldb = tcPr.find(W+'tcBorders')
            if oldb is not None:
                tcPr.remove(oldb)
            if ri == 0:
                tcb = etree.Element(W+'tcBorders')
                tcb.append(make_border('bottom', 'single', 6))
                idx = child_before(tcPr, tcb, {'shd','noWrap','tcMar','textDirection','tcFitText','vAlign','hideMark','headers','cellIns','cellDel','cellMerge'})
                tcPr.insert(idx, tcb)
            # all runs: Songti, 10.5 pt (五号), keep bold/italic etc.
            for r in tc.iter(W+'r'):
                rPr = r.find(W+'rPr')
                if rPr is None:
                    rPr = etree.Element(W+'rPr'); r.insert(0, rPr)
                rf = rPr.find(W+'rFonts')
                if rf is None:
                    rf = etree.Element(W+'rFonts'); rPr.insert(0, rf)
                for attr in ('ascii','hAnsi','eastAsia','cs'):
                    rf.set(W+attr, '宋体')
                for tag in ('sz','szCs'):
                    e = rPr.find(W+tag)
                    if e is None:
                        e = etree.Element(W+tag)
                        idx = child_before(rPr, e, {'highlight','u','effect','bdr','shd','fitText','vertAlign','rtl','cs','em','lang','eastAsianLayout','specVanish','oMath'})
                        rPr.insert(idx, e)
                    e.set(W+'val', '21')

def replace_para(p, text):
    # assert simple paragraph: direct runs only, no hyperlinks/bookmarks
    assert p.find('.//'+W+'hyperlink') is None and p.find('.//'+W+'bookmarkStart') is None, ptext(p)[:50]
    runs = [ch for ch in p if ch.tag == W+'r']
    assert runs, 'no run: '+ptext(p)[:30]
    first = runs[0]
    for extra in runs[1:]:
        p.remove(extra)
    # remove any non-run children that carry text? keep pPr
    ts = first.findall(W+'t')
    assert ts, 'no t in first run'
    ts[0].text = text
    ts[0].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    for extra in ts[1:]:
        first.remove(extra)

doc = Document(str(SRC))
body = doc.element.body
tables = []
walk_tables(body, tables)
print('tables total:', len(tables))
three_line = []
for tbl in tables:
    trs = tbl.findall(W+'tr')
    if len(trs) >= 2:
        cells = trs[0].findall(W+'tc')
        if len(cells) >= 2:
            three_line.append(tbl)
print('three-line tables:', len(three_line), [(len(t.findall(W+'tr')), len(t.findall(W+'tr')[0].findall(W+'tc'))) for t in three_line])
for tbl in three_line:
    normalize_three_line_tbl(tbl)

new_texts = {
    '（1）摇杆与扳机采集。': '（1）摇杆与扳机采集。采集左右摇杆两个二维轴的模拟量、第三只摇杆的扳机行程以及三路按键状态，形成摇杆、扳机与按键的统一输入。',
    '（2）滤波与死区处理。': '（2）滤波与死区处理。对采集到的摇杆与扳机信号进行平滑滤波和回中死区处理，并对按键信号消抖，抑制抖动与误触发。',
    '（3）坐标映射与双模输出。': '（3）坐标映射与双模输出。将校准后的四轴与扳机行程映射为归一化控制量，并通过USB HID游戏控制器和UDP数据流两种方式输出。',
    '（4）无线传输与链路保持。': '（4）无线传输与链路保持。将摇杆坐标、按键与供电状态上报上位机，维持心跳与断线检测；链路中断时自动回中，恢复后继续上报。',
    '（5）校准模式。': '（5）校准模式。提供摇杆零点与行程端点标定，生成并保存各轴校准参数，用于修正零点漂移和行程差异。',
    '（6）电源与异常管理。': '（6）电源与异常管理。监测供电电压与无线链路状态，提供欠压、断链和漂移提示，并支持待机、深度休眠与按键唤醒。',
    '（7）参数存储。': '（7）参数存储。保存校准参数、死区半径、映射曲线和按键配置等多套方案，掉电保存，上电自动加载。',
    '（8）体感姿态输入。': '（8）体感姿态输入。采集六轴姿态数据，解算俯仰角与横滚角，输出倾斜转向量和甩动事件。',
}
replaced = []
for p in body.iter(W+'p'):
    t = ptext(p).strip()
    for prefix, new in new_texts.items():
        if t.startswith(prefix):
            replace_para(p, new)
            replaced.append(prefix)
            break
assert len(replaced) == 8, replaced
print('replaced paragraphs:', len(replaced))

tmp_doc = SRC.with_name(SRC.stem + '.tmp_edit.docx')
doc.save(str(tmp_doc))

# Replace image1.png inside package
with zipfile.ZipFile(tmp_doc, 'r') as zin, zipfile.ZipFile(SRC.with_name(SRC.stem + '.new.docx'), 'w', zipfile.ZIP_DEFLATED) as zout:
    names = zin.namelist()
    assert 'word/media/image1.png' in names
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == 'word/media/image1.png':
            data = NEW_IMG.read_bytes()
        zout.writestr(item, data)
os.replace(SRC.with_name(SRC.stem + '.new.docx'), SRC)
try:
    tmp_doc.unlink()
except Exception as e:
    print('tmp cleanup failed:', e)
print('saved:', SRC, SRC.stat().st_size)