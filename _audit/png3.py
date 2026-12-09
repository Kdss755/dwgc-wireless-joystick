import pymupdf, pathlib
W = pathlib.Path(r"D:\DWGC\_audit")
pdf = pymupdf.open(str(W / "模板A.pdf"))
print("pages", pdf.page_count)
for i in (0, 1, 2, 3):
    pdf[i].get_pixmap(dpi=80).save(str(W / f"tpl_p{i+1}.png"))
print("ok")
