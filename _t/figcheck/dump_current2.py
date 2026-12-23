import json
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

fetch = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_current.json').read_text(encoding='utf-8-sig'))
src = fetch['data']['document']['content']
doc = Document(src)
body = doc.element.body
print('BODY_CHILDREN=', len(body))
count = 0
for el in body.iter():
    if el.tag == qn('w:p'):
        # get direct text
        texts = [t.text or '' for t in el.iter(qn('w:t'))]
        txt = ''.join(texts)
        if count < 10 or '参考文献' in txt or 'ESP32' in txt or '周嘉驰' in txt or '吴丽娟' in txt:
            print(count, '|', txt[:220].replace('\n', ' '))
        count += 1
print('TOTAL_P=', count)