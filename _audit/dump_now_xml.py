import zipfile, os, re
import xml.etree.ElementTree as ET

W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def ptext(p):
    parts=[]
    for t in p.iter(W+'t'):
        parts.append(t.text or '')
    for br in p.iter(W+'br'):
        pass
    return ''.join(parts).strip()

def celltext(tc):
    out=[]
    for child in tc:
        if child.tag==W+'p':
            t=ptext(child)
            if t: out.append(t)
        elif child.tag==W+'tbl':
            pass
    return ' '.join(out).strip()

def walk(path, out):
    z=zipfile.ZipFile(path)
    root=ET.fromstring(z.read('word/document.xml'))
    body=root.find(W+'body')
    lines=[]
    for child in body:
        if child.tag==W+'p':
            t=ptext(child)
            if t: lines.append(t)
        elif child.tag==W+'tbl':
            lines.append('[TABLE]')
            for tr in child.findall(W+'tr'):
                cells=[]
                for tc in tr.findall(W+'tc'):
                    cells.append(' '.join(celltext(tc).split()))
                lines.append(' | '.join(cells))
            lines.append('[/TABLE]')
    txt='\n'.join(lines)
    with open(out,'w',encoding='utf-8') as f:
        f.write(txt)
    return txt

files = {
    'taskbook': r'D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统设计与实现（含技术指标）.docx',
    'feasibility': r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx',
    'quant': r'D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx',
}
out_dir=r'D:\DWGC\_audit\now_dump'; os.makedirs(out_dir,exist_ok=True)
for tag,path in files.items():
    txt=walk(path, os.path.join(out_dir, tag+'.txt'))
    print(tag, 'chars', len(txt), 'lines', txt.count('\n')+1)