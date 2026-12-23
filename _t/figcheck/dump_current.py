import json, sys
from pathlib import Path
from docx import Document

fetch = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_current.json').read_text(encoding='utf-8-sig'))
src = fetch['data']['document']['content']
print('SRC=', src)
doc = Document(src)
print('PARAS=', len(doc.paragraphs))
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if 15 <= i <= 45 or 285 <= i <= 325:
        print(i, '|', p.style.name, '|', t[:300])