# -*- coding: utf-8 -*-
import docx, re
from docx.shared import Pt
from docx.table import Table

path = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = docx.Document(path)

secs = d.sections
print("节数:", len(secs))
for i, s in enumerate(secs):
    print(f"  S{i+1}: page={s.page_width.cm:.2f}x{s.page_height.cm:.2f}cm "
          f"margin L{s.left_margin.cm:.2f} R{s.right_margin.cm:.2f} T{s.top_margin.cm:.2f} B{s.bottom_margin.cm:.2f} "
          f"header{s.header_distance.cm:.2f} footer{s.footer_distance.cm:.2f}")
    xml = s._sectPr.xml
    print("     pgBorders:", "有" if 'pgBorders' in xml else "无")

# 章节字数统计
def cell_texts(tbl):
    return [p.text for row in tbl.rows for c in row.cells for p in c.paragraphs]

body = d.element.body
from docx.text.paragraph import Paragraph
chunks = []
for child in body.iterchildren():
    tag = child.tag.split('}')[-1]
    if tag == 'tbl':
        t = Table(child, d)
        txt = []
        for row in t.rows:
            for c in row.cells:
                txt.extend(p.text for p in c.paragraphs)
                for tt in c.tables:
                    for r2 in tt.rows:
                        for c2 in r2.cells:
                            txt.extend(p.text for p in c2.paragraphs)
        chunks.append(('TBL', '\n'.join(txt)))

# 按一级标题切分
alltxt = []
for k, v in chunks:
    alltxt.append(v)
full = '\n'.join(alltxt)
marks = ['1.本课题的目的', '1.1 本课题目的', '1.2 国内外研究现状', '2.本课题的任务', '2.1 本课题的任务',
         '2.2  本课题的重点内容', '2.3 本课题的实现途径', '2.3.2', '2.3.3', '2.3.4', '3.完成本课题所需工作条件',
         '3.1 工作条件', '3.2 解决办法', '3.3  参考文献', '指导教师意见']
pos = [(m, full.find(m)) for m in marks]
pos = [p for p in pos if p[1] >= 0]
pos.sort(key=lambda x: x[1])
for i, (m, p) in enumerate(pos):
    end = pos[i+1][1] if i+1 < len(pos) else len(full)
    seg = re.sub(r'\s', '', full[p:end])
    print(f"{m[:18]:<20} {len(seg):>6} 字")

print("\n总字数(去空白):", len(re.sub(r'\s','',full)))

# 字体检查：统计 run 字体
from collections import Counter
def iter_paras(doc):
    for p in doc.paragraphs:
        yield p
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    yield p
                for tt in c.tables:
                    for r2 in tt.rows:
                        for c2 in r2.cells:
                            for p in c2.paragraphs:
                                yield p

fonts = Counter(); sizes = Counter(); spacing = Counter()
for p in iter_paras(d):
    pf = p.paragraph_format
    if pf.line_spacing: spacing[str(pf.line_spacing)+('pt' if pf.line_spacing_rule==4 else '')] += 1
    for r in p.runs:
        if not r.text.strip(): continue
        f = r.font.name or (r._element.rPr.rFonts.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia') if r._element.rPr is not None and r._element.rPr.rFonts is not None else None)
        fonts[str(f)] += 1
        sizes[str(r.font.size.pt if r.font.size else None)] += 1
print("\n字体统计(前10):", fonts.most_common(10))
print("字号统计(前10):", sizes.most_common(10))
print("行距统计(前6):", spacing.most_common(6))
