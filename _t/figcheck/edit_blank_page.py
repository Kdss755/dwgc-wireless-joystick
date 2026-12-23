import json, os, sys, shutil
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.oxml.ns import qn

j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_blank.json').read_text(encoding='utf-8-sig'))
SRC = j['data']['document']['content']
shutil.copyfile(SRC, SRC + '.before_blank_fix.docx')
doc = Document(SRC)
ps = list(doc.element.body.iter(qn('w:p')))
p = ps[61]
old = ''.join(t.text or '' for t in p.iter(qn('w:t')))
new = '现有方案仍有不足：商用产品封闭，原始数据不可获取、用户不可校准；开源DIY方案多停留在“能连通”，缺少对采样同步、滤波延迟、死区形状与映射误差的系统处理；缓变量采集系统未考虑回中抖动与扳机线性度等游戏特有问题。外设正从封闭成品走向开放可编程，从出厂校准走向自助校准与在线诊断，评价也从主观手感转向可测的时延与丢包。'
assert old.startswith('同时也存在明显不足。') and len(old) == 178, (len(old), old[:30])
print('old_len', len(old), 'new_len', len(new))
runs = [r for r in p if r.tag == qn('w:r')]
assert runs, 'no runs'
# keep first run and its rPr; set its text; remove other direct runs
first = runs[0]
for extra in runs[1:]:
    p.remove(extra)
ts = first.findall(qn('w:t'))
assert ts
ts[0].text = new
ts[0].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
for extra in ts[1:]:
    first.remove(extra)
doc.save(SRC)
print('saved', SRC, os.path.getsize(SRC))