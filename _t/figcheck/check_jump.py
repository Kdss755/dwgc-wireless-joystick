import zipfile, re, json
from pathlib import Path
j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_jump.json').read_text(encoding='utf-8-sig'))
src = j['data']['document']['content']
z = zipfile.ZipFile(src)
xml = z.read('word/document.xml').decode('utf-8')
print('hyperlinks', xml.count('<w:hyperlink'))
print('bookmarks', xml.count('<w:bookmarkStart'))
print('HYPERLINK', xml.count('HYPERLINK'))
print('anchor_attrs', len(re.findall(r'w:anchor="', xml)))
print('ref_field', xml.count('REF _Ref'))