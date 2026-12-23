import re, sys
sys.stdout.reconfigure(encoding='utf-8')
s = open(r'D:\DWGC\_t\figcheck\unz\word\styles.xml', encoding='utf-8').read()
for sid in ['2', 'a', '1']:
    for m in re.finditer(r'<w:style [^>]*w:styleId="%s"[^>]*>.*?</w:style>' % sid, s, re.S):
        print('STYLE', sid, ':', m.group(0)[:1200])
        print()
d = open(r'D:\DWGC\_t\figcheck\unz\word\document.xml', encoding='utf-8').read()
# caption paragraphs 图2.1 and 图2.3 runs rPr
for label in ['图2.1', '图2.2', '2.3  终端数据处理流程']:
    i = d.find(label)
    print('=====', label, i)
    print(d[max(0, i - 900):i + 80])
    print()