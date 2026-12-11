from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
s = d.sections[0]
print("页宽", s.page_width, "左", s.left_margin, "右", s.right_margin)
print("版面文字宽(twips)", int((s.page_width - s.left_margin - s.right_margin)/635))
for ti, t in enumerate(d.tables):
    print("表", ti, "行", len(t.rows), "列", len(t.columns),
          "grid", [int(g.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}w')) for g in t._tbl.tblGrid])
